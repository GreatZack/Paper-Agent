#!/usr/bin/env bash
# 手动回滚：切到指定 tag 并探健康。用法：bash scripts/rollback.sh <tag>
# 中文注释：与 deploy.sh 共用 .current_tag/.previous_tag 账本；可独立演示。
set -euo pipefail
cd "$(dirname "$0")/.."
TAG="${1:?usage: bash scripts/rollback.sh <tag>}"
COMPOSE_ARGS="${COMPOSE_FILE_ARGS:--f compose.yaml}"
HEALTH_URL="http://127.0.0.1:${HOST_PORT:-8000}/healthz"
IMAGE="ghcr.io/greatzack/paper-agent:${TAG}"

prev="$(cat .current_tag 2>/dev/null || true)"
if [ -n "$prev" ] && [ "$prev" != "$TAG" ]; then printf '%s\n' "$prev" > .previous_tag; fi

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  TAG="$TAG" docker compose $COMPOSE_ARGS pull
fi
TAG="$TAG" docker compose $COMPOSE_ARGS up -d

for _ in $(seq 1 30); do
  if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then
    printf '%s\n' "$TAG" > .current_tag
    echo "[rollback] healthy on ${TAG}"
    exit 0
  fi
  sleep 2
done
echo "[rollback] health check failed on ${TAG}" >&2
exit 1
