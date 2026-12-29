#!/usr/bin/env bash
set -euo pipefail

HEALTH_URL="${HEALTH_URL:-http://localhost:8000/health}"
CONTAINER="${CONTAINER:-neosophical-app}"
RETRIES=3

for attempt in $(seq 1 "$RETRIES"); do
  if curl --fail --silent --show-error "$HEALTH_URL" >/dev/null; then
    echo "Health check passed: $HEALTH_URL"
    echo
    docker ps
    echo
    docker stats --no-stream
    exit 0
  fi
  echo "Health check attempt $attempt/$RETRIES failed" >&2
  sleep 2
done

echo "Health check failed after $RETRIES attempts" >&2
echo "--- recent logs for $CONTAINER ---" >&2
docker logs --tail 100 "$CONTAINER" >&2 || true
exit 1
