import os
import io
import zipfile
import httpx
from github import Github, Auth

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
REPO_NAME = os.getenv("GITHUB_REPO", "khushiagrawal-ai/AutoDeploy.AI")

def fetch_failed_run_logs(run_id: int) -> tuple[str, str, str]:
    """Downloads GitHub Actions logs for run_id and returns (branch, sha, truncated_error_log)."""
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    base_url = f"https://api.github.com/repos/{REPO_NAME}/actions/runs/{run_id}"

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        run_meta = client.get(base_url, headers=headers).json()
        branch = run_meta.get("head_branch", "feat/v2-agentic-mlops")
        sha = run_meta.get("head_sha", "")

        logs_resp = client.get(f"{base_url}/logs", headers=headers)
        if logs_resp.status_code != 200:
            return branch, sha, f"Could not fetch logs (HTTP {logs_resp.status_code})"

        extracted_errors = []
        with zipfile.ZipFile(io.BytesIO(logs_resp.content)) as zf:
            for name in zf.namelist():
                if not name.endswith(".txt"):
                    continue
                text = zf.read(name).decode("utf-8", errors="ignore")
                lines = text.splitlines()
                for idx, line in enumerate(lines):
                    if any(k in line for k in ("##[error]", "FAILED", "Error:", "Exception", "EVAL GATE FAILED")):
                        start = max(0, idx - 15)
                        end = min(len(lines), idx + 25)
                        snippet = "\n".join(lines[start:end])
                        extracted_errors.append(f"--- File: {name} ---\n{snippet}")

        combined = "\n\n".join(extracted_errors)[-4500:] if extracted_errors else "No explicit error marker found."
        return branch, sha, combined

def create_fix_pull_request(
    base_branch: str,
    run_id: int,
    file_path: str,
    new_content: str,
    root_cause: str,
    verification_log: str,
) -> str:
    """Commits the sandbox-verified file to branch ai-fix/run-<id> and opens a PR."""
    gh = Github(auth=Auth.Token(GITHUB_TOKEN))
    repo = gh.get_repo(REPO_NAME)

    fix_branch = f"ai-fix/run-{run_id}"
    base_ref = repo.get_git_ref(f"heads/{base_branch}")

    try:
        repo.create_git_ref(ref=f"refs/heads/{fix_branch}", sha=base_ref.object.sha)
    except Exception:
        pass  # Branch already exists on retry

    existing_file = repo.get_contents(file_path, ref=fix_branch)
    repo.update_file(
        path=file_path,
        message=f"fix(ci): autonomous remediation for workflow run #{run_id}",
        content=new_content,
        sha=existing_file.sha,
        branch=fix_branch,
    )

    pr_body = (
        f"## Autonomous CI/CD Self-Healing Report (Run `#{run_id}`)\n\n"
        f"### Root Cause Analysis\n{root_cause}\n\n"
        f"### Modified File\n`{file_path}`\n\n"
        f"### Sandbox Verification Output\n```text\n{verification_log[:1500]}\n```\n\n"
        f"_Generated & sandbox-verified automatically by **AutoDeploy.AI LangGraph Agent**._"
    )

    pr = repo.create_pull(
        title=f"[AutoDeploy.AI] Fix CI failure in `{file_path}` (Run #{run_id})",
        body=pr_body,
        head=fix_branch,
        base=base_branch,
    )
    return pr.html_url
