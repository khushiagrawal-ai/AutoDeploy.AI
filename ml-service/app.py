import os
import time
import joblib
import numpy as np
from typing import List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
MODEL_VERSION = os.getenv("MODEL_VERSION", "v1.0.0")
RELEASE_TRACK = os.getenv("RELEASE_TRACK", "stable")

app = FastAPI(title="AutoDeploy.AI Fraud Inference Service", version=MODEL_VERSION)

PREDICTION_COUNTER = Counter(
    "ml_predictions_total",
    "Total fraud predictions served",
    ["outcome", "track", "version"],
)
PREDICTION_LATENCY = Histogram(
    "ml_inference_duration_seconds",
    "Model inference latency in seconds",
    ["track"],
)

Instrumentator().instrument(app).expose(app, endpoint="/metrics")

model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None

class TransactionRequest(BaseModel):
    features: List[float] = Field(..., min_length=30, max_length=30)

@app.get("/healthz")
def healthz():
    if model is None:
        raise HTTPException(status_code=503, detail="Model artifact not loaded")
    return {"status": "healthy", "version": MODEL_VERSION, "track": RELEASE_TRACK}

@app.post("/predict")
def predict(payload: TransactionRequest):
    if model is None:
        raise HTTPException(status_code=503, detail="Model unavailable")

    t0 = time.perf_counter()
    arr = np.array(payload.features, dtype=np.float64).reshape(1, -1)
    prob = float(model.predict_proba(arr)[0][1])
    is_fraud = prob >= 0.5
    elapsed = time.perf_counter() - t0

    outcome = "fraud" if is_fraud else "legit"
    PREDICTION_COUNTER.labels(outcome=outcome, track=RELEASE_TRACK, version=MODEL_VERSION).inc()
    PREDICTION_LATENCY.labels(track=RELEASE_TRACK).observe(elapsed)

    return {
        "is_fraud": is_fraud,
        "fraud_probability": round(prob, 4),
        "inference_ms": round(elapsed * 1000, 3),
        "model_version": MODEL_VERSION,
        "release_track": RELEASE_TRACK,
    }
