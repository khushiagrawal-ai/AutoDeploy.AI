from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

def test_predict_valid_transaction():
    payload = {"features": [0.1] * 30}
    res = client.post("/predict", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "is_fraud" in body
    assert 0.0 <= body["fraud_probability"] <= 1.0

def test_predict_rejects_bad_feature_length():
    res = client.post("/predict", json={"features": [0.1, 0.2]})
    assert res.status_code == 422
