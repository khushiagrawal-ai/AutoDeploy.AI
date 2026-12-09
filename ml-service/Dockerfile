FROM python:3.12-slim AS builder

WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

COPY train_and_eval.py .
RUN PYTHONPATH=/install/lib/python3.12/site-packages python train_and_eval.py

FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MODEL_VERSION=v1.0.0 \
    RELEASE_TRACK=stable

COPY --from=builder /install /usr/local
COPY --from=builder /build/model.joblib /build/golden_test.npz /build/baseline_metrics.json ./
COPY app.py eval_gate.py ./

RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
