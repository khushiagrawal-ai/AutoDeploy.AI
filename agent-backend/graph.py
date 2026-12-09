import os
import shutil
import tempfile
import subprocess
from typing import TypedDict
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from github_client import fetch_failed_run_logs, create_fix_pull_request

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

class PatchProposal(BaseModel):
    root_cause: str = Field(..., description="Concise technical root cause of the CI failure")
    target_file: str = Field(..., description="Relative repo path to fix, e.g. ml-service/app.py")
    patched_code: str = Field(..., description="Complete, valid replacement content for target_file")

class HealingState(TypedDict):
    run_id: int
    branch: str
    sha: str
    error_logs: str
    attempt: int
    max_attempts: int
    root_cause: str
    target_file: str
    patched_code: str
    sandbox_passed: bool
    verification_log: str
    pr_url: str
    status: str

def node_fetch_logs(state: HealingState) -> HealingState:
    branch, sha, logs = fetch_failed_run_logs(state["run_id"])
    return {
        **state,
        "branch": branch or state.get("branch", "feat/v2-agentic-mlops"),
        "sha": sha,
        "error_logs": logs,
        "attempt": 0,
        "sandbox_passed": False,
        "status": "diagnosing",
    }

def node_diagnose_and_patch(state: HealingState) -> HealingState:
    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0.1,
        api_key=os.getenv("GROQ_API_KEY"),
    ).with_structured_output(PatchProposal)

    # Provide current ml-service file listing + code context so Groq generates exact fixes
    context_files = []
    for rel_path in ["ml-service/app.py", "ml-service/eval_gate.py", "ml-service/train_and_eval.py", "ml-service/tests/test_api.py"]:
        full_p = os.path.join(REPO_ROOT, rel_path)
        if os.path.exists(full_p):
            with open(full_p, "r", encoding="utf-8") as f:
                context_files.append(f"=== {rel_path} ===\n{f.read()}")

    retry_hint = ""
    if state["attempt"] > 0:
        retry_hint = f"\nPrevious patch failed sandbox verification with:\n{state['verification_log']}\nFix that issue now."

    prompt = (
        "You are an autonomous DevOps & MLOps self-healing engineer.\n"
        "Analyze the failing GitHub Actions error logs and repository source files below, "
        "then output the exact root cause and complete corrected file content.\n\n"
        f"CI ERROR LOGS:\n{state['error_logs']}\n\n"
        f"REPOSITORY FILES:\n{chr(10).join(context_files)}\n"
        f"{retry_hint}"
    )

    proposal: PatchProposal = llm.invoke(prompt)
    return {
        **state,
        "attempt": state["attempt"] + 1,
        "root_cause": proposal.root_cause,
        "target_file": proposal.target_file.lstrip("./"),
        "patched_code": proposal.patched_code,
        "status": "verifying_in_sandbox",
    }

def node_sandbox_verify(state: HealingState) -> HealingState:
    tmp_dir = tempfile.mkdtemp(prefix="autodeploy_sandbox_")
    try:
        shutil.copytree(
            os.path.join(REPO_ROOT, "ml-service"),
            os.path.join(tmp_dir, "ml-service"),
            ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache"),
        )
        target_full = os.path.join(tmp_dir, state["target_file"])
        os.makedirs(os.path.dirname(target_full), exist_ok=True)
        with open(target_full, "w", encoding="utf-8") as f:
            f.write(state["patched_code"])

        # Run pytest + eval_gate in the isolated sandbox directory
        cmd = "python train_and_eval.py && python -m pytest -v && python eval_gate.py"
        proc = subprocess.run(
            cmd,
            cwd=os.path.join(tmp_dir, "ml-service"),
            shell=True,
            capture_output=True,
            text=True,
            timeout=90,
        )
        output = (proc.stdout + "\n" + proc.stderr).strip()
        passed = proc.returncode == 0
        return {
            **state,
            "sandbox_passed": passed,
            "verification_log": output[-2000:],
            "status": "opening_pr" if passed else "retrying_patch",
        }
    except Exception as exc:
        return {
            **state,
            "sandbox_passed": False,
            "verification_log": f"Sandbox execution error: {exc}",
            "status": "retrying_patch",
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def node_open_pr(state: HealingState) -> HealingState:
    if not state["sandbox_passed"]:
        return {**state, "status": "escalated_to_human"}

    pr_url = create_fix_pull_request(
        base_branch=state["branch"],
        run_id=state["run_id"],
        file_path=state["target_file"],
        new_content=state["patched_code"],
        root_cause=state["root_cause"],
        verification_log=state["verification_log"],
    )
    return {**state, "pr_url": pr_url, "status": "pr_opened"}

def route_after_sandbox(state: HealingState) -> str:
    if state["sandbox_passed"]:
        return "open_pr"
    if state["attempt"] < state["max_attempts"]:
        return "diagnose_and_patch"
    return "open_pr"

def build_healing_graph():
    workflow = StateGraph(HealingState)
    workflow.add_node("fetch_logs", node_fetch_logs)
    workflow.add_node("diagnose_and_patch", node_diagnose_and_patch)
    workflow.add_node("sandbox_verify", node_sandbox_verify)
    workflow.add_node("open_pr", node_open_pr)

    workflow.set_entry_point("fetch_logs")
    workflow.add_edge("fetch_logs", "diagnose_and_patch")
    workflow.add_edge("diagnose_and_patch", "sandbox_verify")
    workflow.add_conditional_edges(
        "sandbox_verify",
        route_after_sandbox,
        {
            "open_pr": "open_pr",
            "diagnose_and_patch": "diagnose_and_patch",
        },
    )
    workflow.add_edge("open_pr", END)
    return workflow.compile()

healing_agent = build_healing_graph()
