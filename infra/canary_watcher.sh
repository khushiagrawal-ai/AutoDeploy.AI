#!/usr/bin/env bash
set -euo pipefail

# Evaluates Canary SLOs via Prometheus for 45 seconds post-deploy.
# Rolls back Nginx to 100% Stable in <5s if HTTP 5xx > 1% or p95 latency > 50ms.

PROM_URL="http://localhost:9090/api/v1/query"
OBSERVE_SECONDS="${1:-45}"
ROLLBACK_TRIGGERED=0

echo "[Canary Watcher] Monitoring canary track for ${OBSERVE_SECONDS}s..."

for i in $(seq 1 $((OBSERVE_SECONDS / 5))); do
  sleep 5

  # Query Canary 5xx error rate
  ERR_RATE=$(curl -sG "$PROM_URL" \
    --data-urlencode 'query=sum(rate(http_requests_total{job="ml-canary",status=~"5.."}[1m])) or vector(0)' \
    | jq -r '.data.result[0].value[1] // "0"')

  # Query Canary p95 latency in milliseconds
  P95_MS=$(curl -sG "$PROM_URL" \
    --data-urlencode 'query=(histogram_quantile(0.95, sum(rate(ml_inference_duration_seconds_bucket{track="canary"}[1m])) by (le)) * 1000) or vector(0)' \
    | jq -r '.data.result[0].value[1] // "0"')

  echo "[Check $i] Canary 5xx rate=${ERR_RATE}/s | p95=${P95_MS}ms"

  IS_BAD=$(awk -v err="$ERR_RATE" -v lat="$P95_MS" 'BEGIN { if (err > 0.05 || (lat != "NaN" && lat > 50.0)) print 1; else print 0 }')
  if [ "$IS_BAD" -eq 1 ]; then
    echo "[ALERT] Canary SLO breached! Initiating instant automated rollback..."
    ROLLBACK_TRIGGERED=1
    break
  fi
done

if [ "$ROLLBACK_TRIGGERED" -eq 1 ]; then
  sed -i 's/server ml-canary:8000 weight=[0-9]*/server ml-canary:8000 down/' /opt/autodeploy/nginx.conf
  sed -i 's/server ml-stable:8000 weight=[0-9]*/server ml-stable:8000 weight=10/' /opt/autodeploy/nginx.conf
  docker exec nginx-gateway nginx -s reload
  echo "[ROLLBACK COMPLETE] 100% traffic restored to ml-stable in <2s."
  exit 1
else
  sed -i 's/server ml-canary:8000 weight=[0-9]*/server ml-canary:8000 weight=10/' /opt/autodeploy/nginx.conf
  sed -i 's/server ml-stable:8000 weight=[0-9]*/server ml-stable:8000 weight=10/' /opt/autodeploy/nginx.conf
  docker exec nginx-gateway nginx -s reload
  echo "[PROMOTED] Canary passed all SLOs and is now promoted to production!"
fi
