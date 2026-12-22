#!/usr/bin/env bash
# 一键部署：记旧 tag → 切新 tag → 健康探针 → 失败自动回滚上一 tag。
# 中文注释：CI smoke 与实验室服务器 ssh 腿共用本脚本；在仓库根目录运行。
# 用法：bash scripts/deploy.sh <tag>
# 可选环境变量：COMPOSE_FILE_ARGS（附加 compose 文件，冒烟坏镜像用）、HOST_PORT。
set -euo pipefail
cd "$(dirname "$0")/.."
TAG="${1:?usage: bash scripts/deploy.sh <tag>}"
COMPOSE_ARGS="${COMPOSE_FILE_ARGS:--f compose.yaml}"
HEALTH_URL="http://127.0.0.1:${HOST_PORT:-8000}/healthz"
IMAGE="ghcr.io/greatzack/paper-agent:${TAG}"

prev="$(cat .current_tag 2>/dev/null || true)"
if [ -n "$prev" ]; then printf '%s\n' "$prev" > .previous_tag; fi

health() {
  for _ in $(seq 1 30); do
    if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then return 0; fi
    sleep 2
  done
  return 1
}

echo "[deploy] switching to ${TAG} (previous: ${prev:-none})"
# 中文注释：本地已有镜像（CI 冒烟）则不 pull；远端 tag 才拉取。
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  TAG="$TAG" docker compose $COMPOSE_ARGS pull
fi
TAG="$TAG" docker compose $COMPOSE_ARGS up -d

if health; then
  printf '%s\n' "$TAG" > .current_tag
  echo "[deploy] healthy on ${TAG}"
  exit 0
fi

echo "[deploy] health check failed on ${TAG}" >&2
if [ -n "$prev" ] && [ "$prev" != "$TAG" ]; then
  echo "[deploy] auto-rollback to ${prev}" >&2
  # 中文注释：回滚必须摘掉坏镜像覆盖文件，否则回滚自身也起不来。
  COMPOSE_FILE_ARGS="-f compose.yaml" bash scripts/rollback.sh "$prev"
fi
exit 1
