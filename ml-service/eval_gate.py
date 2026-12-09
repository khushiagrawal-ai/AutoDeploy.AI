import os
import sys
import json
import time
import joblib
import numpy as np
from sklearn.metrics import roc_auc_score

BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE_DIR, "model.joblib")
GOLDEN_PATH = os.path.join(BASE_DIR, "golden_test.npz")
METRICS_PATH = os.path.join(BASE_DIR, "baseline_metrics.json")

MAX_AUC_DROP = float(os.getenv("MAX_AUC_DROP", "0.005"))
MAX_P95_LATENCY_MS = float(os.getenv("MAX_P95_LATENCY_MS", "15.0"))

def run_gate():
    if not os.path.exists(MODEL_PATH) or not os.path.exists(GOLDEN_PATH):
        print("EVAL GATE FAILED: Missing model artifact or golden dataset.")
        sys.exit(1)

    baseline_auc = 0.940
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH) as f:
            baseline_auc = json.load(f).get("roc_auc", baseline_auc)

    min_allowed_auc = round(baseline_auc - MAX_AUC_DROP, 4)

    model = joblib.load(MODEL_PATH)
    data = np.load(GOLDEN_PATH)
    X_test, y_test = data["X_test"], data["y_test"]

    latencies = []
    for i in range(200):
        sample = X_test[i : i + 1]
        t0 = time.perf_counter()
        _ = model.predict_proba(sample)
        latencies.append((time.perf_counter() - t0) * 1000)

    p95_ms = float(np.percentile(latencies, 95))
    probs = model.predict_proba(X_test)[:, 1]
    auc = float(roc_auc_score(y_test, probs))

    print(
        f"Eval Results -> ROC-AUC: {auc:.4f} (baseline {baseline_auc:.4f}, min {min_allowed_auc:.4f}) | "
        f"p95 Latency: {p95_ms:.2f}ms (SLO max {MAX_P95_LATENCY_MS}ms)"
    )

    if auc < min_allowed_auc:
        print(f"EVAL GATE FAILED: ROC-AUC {auc:.4f} regressed below {min_allowed_auc:.4f}")
        sys.exit(1)

    if p95_ms > MAX_P95_LATENCY_MS:
        print(f"EVAL GATE FAILED: p95 latency {p95_ms:.2f}ms exceeded {MAX_P95_LATENCY_MS}ms SLO")
        sys.exit(1)

    print("EVAL GATE PASSED: Model approved for container build & canary rollout.")

if __name__ == "__main__":
    run_gate()
