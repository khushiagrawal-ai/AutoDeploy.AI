# AutoDeploy.AI Control Plane (v2.0 Agentic MLOps)

[![Live Control Plane] https://vercel.com/khushi-agrawal/autodeploy-ai
<img width="1897" height="905" alt="image" src="https://github.com/user-attachments/assets/6c33bc9f-5003-48b5-8056-50f272111965" />
<img width="1897" height="892" alt="image" src="https://github.com/user-attachments/assets/5ca9041f-14d5-46d1-b1e2-fc1e07b0b06c" />


[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Terraform](https://img.shields.io/badge/Terraform-AWS%20EC2-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)](https://www.terraform.io/)

**Dual-Gate ML CI/CD • Nginx 90/10 Weighted Canary Rollouts • LangGraph Autonomous Self-Healing**

AutoDeploy.AI is an end-to-end, self-healing MLOps delivery platform and real-time observability control plane. It automates model validation, container security gating, weighted canary traffic splitting on AWS EC2, SLO-driven Prometheus rollbacks, and LLM-powered CI failure remediation.

🔗 **Live Dashboard:** [https://autodeploy-ai-beige.vercel.app](https://autodeploy-ai-beige.vercel.app)

---

## Key Engineering Outcomes

| Metric | Impact | Mechanism |
| :--- | :--- | :--- |
| **Deploy Lead Time Reduction** | **`-85%`** | `18m` manual SSH workflows reduced to `2m 40s` automated CI/CD |
| **CI Auto-Remediation Rate** | **`75%`** | LangGraph sandbox-verified pull requests powered by Groq |
| **Canary SLO Rollback** | **`<12s`** | Nginx `90/10` weighted split with Prometheus `5xx < 1.0%` auto-revert |
| **Docker Footprint Reduction** | **`-62%`** | Multi-stage slim builds gated by Trivy zero-critical CVE scanning |

---

## System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                        GitHub Actions Dual-Gate CI/CD                        │
│  [1] Model Quality Gate (Golden ROC-AUC ≥ 0.9381) ──▶ [2] Trivy CVE Scan     │
└──────────────────────────────────────┬───────────────────────────────────────┘
                                       │
           ┌───────────────────────────┴───────────────────────────┐
           ▼ (On CI Failure)                                       ▼ (On Pass)
┌─────────────────────────┐                         ┌──────────────────────────┐
│ LangGraph Self-Healing  │                         │   AWS EC2 + Terraform    │
│ 4-Node Agentic Loop     │                         │   Nginx Canary Upstream  │
│ (Groq + Sandbox Verify) │                         │  90% Stable / 10% Canary │
└──────────┬──────────────┘                         └────────────┬─────────────┘
           │ Opens Automated Fix PR                              │
           └───────────────────┐                    ┌────────────┘
                               ▼                    ▼
                  ┌──────────────────────────────────────────┐
                  │   AutoDeploy.AI Control Plane (Next.js)  │
                  │   • Live Canary Gateway Probe (/predict) │
                  │   • Real-Time GitHub Actions Telemetry   │
                  │   • Prometheus 5s SLO & Latency Monitor  │
                  └──────────────────────────────────────────┘


AutoDeploy.AI/
├── .github/workflows/       # Dual-gate CI/CD pipelines & self-healing triggers
├── agent-backend/           # 4-node LangGraph autonomous CI remediation agent (Groq)
├── dashboard/               # Next.js 15 + React 19 Control Plane & /api/telemetry
├── infra/                   # Terraform IaC for AWS EC2, Nginx 90/10 upstream & Prometheus
└── ml-service/              # Fraud inference API, training pipeline & dynamic eval gate
    ├── app.py               # FastAPI / Flask low-latency inference server (/predict)
    ├── train_and_eval.py    # Model training & candidate artifact generation
    ├── eval_gate.py         # Golden ROC-AUC regression gate (Floor: 0.9381)
    ├── baseline_metrics.json# Production baseline benchmarks
    ├── Dockerfile           # Multi-stage slim production image
    └── tests/               # Unit & inference contract tests

Core Subsystems
1. Dual-Gate ML CI/CD (ml-service/ & .github/)
Model Quality Gate (eval_gate.py): Evaluates candidate models against baseline_metrics.json before packaging, enforcing a strict Golden ROC-AUC floor of 0.9381 (current baseline: 0.9431).

Container Security Gate: Builds multi-stage slim Docker images (-62% footprint) and blocks promotion on any critical CVE detected by Trivy.

2. AWS EC2 Canary Topology & SLO Auto-Rollback (infra/)
Weighted Traffic Routing: Nginx upstream balances live inference traffic 90% to ml-stable (v1.0.0) and 10% to ml-canary (v1.0.1).

Automated SLO Protection: Prometheus scrapes telemetry every 5s (p95 latency SLO ≤ 15.0 ms, 5xx error budget < 1.0%), triggering an automated rollback in <12s if thresholds breach.

3. LangGraph Autonomous Self-Healing (agent-backend/)
When a CI workflow fails, a 4-node LangGraph state machine ingests build logs, diagnoses root causes via Groq, validates candidate patches inside an isolated sandbox, and opens a verified pull request automatically.

4. AutoDeploy.AI Control Plane (dashboard/)
Built with Next.js 15.5, React 19, TypeScript, and Tailwind CSS, hosted on Vercel.

Exposes /api/telemetry to stream live GitHub Actions workflow runs, self-healing PR activity, and an interactive Canary Gateway Probe simulating 30-feature credit card transactions through /predict.

Local Development
Control Plane Dashboard
Bash
cd dashboard
npm install
npm run dev
Open http://localhost:3000 to view the dashboard locally.

ML Inference Service & Evaluation Gate
Bash
cd ml-service
pip install -r requirements.txt
python train_and_eval.py
python eval_gate.py
uvicorn app:app --host 0.0.0.0 --port 8000

License
MIT License — built by Khushi Agrawal.


---

### 2. Push `README.md` to `main` (PowerShell)

Run this from your repository root (`AutoDeploy.AI`) to create and push the file directly to `main`:

```powershell
# Ensure you are on main and up to date
git checkout main
git pull origin main

# Paste the README content into README.md (UTF-8 without BOM)
$readme = @'
<PASTE_THE_MARKDOWN_ABOVE_HERE>
'@
[System.IO.File]::WriteAllText("$PWD\README.md", $readme, [System.Text.UTF8Encoding]::new($false))

# Commit and push to main
git add README.md
git commit -m "docs: add master v2.0 Agentic MLOps README"
git push origin main
