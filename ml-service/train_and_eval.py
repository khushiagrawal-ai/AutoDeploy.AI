import os
import json
import time
import joblib
import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, f1_score

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
GOLDEN_PATH = os.path.join(os.path.dirname(__file__), "golden_test.npz")
METRICS_PATH = os.path.join(os.path.dirname(__file__), "baseline_metrics.json")

def train():
    X, y = make_classification(
        n_samples=15000,
        n_features=30,
        n_informative=22,
        n_redundant=4,
        n_clusters_per_class=2,
        weights=[0.97, 0.03],
        flip_y=0.002,
        random_state=42,
    )
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=16,
        class_weight="balanced",
        n_jobs=-1,
        random_state=42,
    )
    clf.fit(X_train, y_train)

    # Set n_jobs=1 after training to avoid thread-pool overhead on single-row API inference
    clf.n_jobs = 1

    start = time.perf_counter()
    probs = clf.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    latency_ms = ((time.perf_counter() - start) / len(X_test)) * 1000

    auc = float(roc_auc_score(y_test, probs))
    f1 = float(f1_score(y_test, preds))

    joblib.dump(clf, MODEL_PATH)
    np.savez_compressed(GOLDEN_PATH, X_test=X_test, y_test=y_test)

    metrics = {
        "roc_auc": round(auc, 4),
        "f1_score": round(f1, 4),
        "avg_inference_ms": round(latency_ms, 4),
        "model_version": os.getenv("MODEL_VERSION", "v1.0.0"),
    }
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    print("Trained & saved model:", json.dumps(metrics))

if __name__ == "__main__":
    train()
