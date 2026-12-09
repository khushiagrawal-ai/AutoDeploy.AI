import os
import json
import time
from datetime import datetime, timezone
from fastapi import FastAPI, BackgroundTasks, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from graph import healing_agent

load_dotenv()

app = FastAPI(title="AutoDeploy.AI LangGraph Self-Healing Control Plane")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "runs_history.json")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "autodeploy-secret")

class HealTriggerPayload(BaseModel):
    run_id: int
    branch: str = "feat/v2-agentic-mlops"
    workflow_name: str = "AutoDeploy.AI Dual-Gate ML Pipeline"

def load_history() -> list[dict]:
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_run(record: dict):
    history = load_history()
    history = [r for r in history if r.get("run_id") != record.get("run_id")]
    history.insert(0, record)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[:50], f, indent=2)

def execute_self_heal(payload: HealTriggerPayload):
    t0 = time.perf_counter()
    save_run({
        "run_id": payload.run_id,
        "branch": payload.branch,
        "workflow_name": payload.workflow_name,
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    result = healing_agent.invoke({
        "run_id": payload.run_id,
        "branch": payload.branch,
        "sha": "",
        "error_logs": "",
        "attempt": 0,
        "max_attempts": 3,
        "root_cause": "",
        "target_file": "",
        "patched_code": "",
        "sandbox_passed": False,
        "verification_log": "",
        "pr_url": "",
        "status": "started",
    })

    duration_s = round(time.perf_counter() - t0, 2)
    save_run({
        "run_id": payload.run_id,
        "branch": payload.branch,
        "workflow_name": payload.workflow_name,
        "status": result.get("status", "completed"),
        "attempts": result.get("attempt", 1),
        "root_cause": result.get("root_cause", ""),
        "target_file": result.get("target_file", ""),
        "sandbox_passed": result.get("sandbox_passed", False),
        "pr_url": result.get("pr_url", ""),
        "duration_seconds": duration_s,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

@app.get("/healthz")
def healthz():
    return {"status": "healthy", "agent": "langgraph-self-healer"}

@app.get("/api/healing-runs")
def get_healing_runs():
    return {"runs": load_history()}

@app.post("/webhook/ci-failure")
def trigger_healing(
    payload: HealTriggerPayload,
    background_tasks: BackgroundTasks,
    x_webhook_secret: str = Header(default=""),
):
    if WEBHOOK_SECRET and x_webhook_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    background_tasks.add_task(execute_self_heal, payload)
    return {"accepted": True, "run_id": payload.run_id, "message": "LangGraph self-healing agent dispatched"}
