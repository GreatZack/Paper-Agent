# syntax=docker/dockerfile:1
# 阶段 1：前端厨房——node 环境编译 Vue 工作台。
# 中文注释：front/package.json 里有 "papers-agents": "file:.." 依赖，
# 所以根 package.json 必须一起进构建上下文，npm ci 才能解析该链接。
FROM node:22-slim AS front-build
WORKDIR /build
COPY package.json ./package.json
COPY front/package.json front/package-lock.json ./front/
RUN cd front && npm ci
COPY front/ ./front/
RUN cd front && npm run build

# 阶段 2：主厨房——python 运行时＋依赖＋前端产物。
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
ENV UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project
COPY main.py ./
COPY src/ ./src/
COPY config/system.yaml ./config/system.yaml
COPY --from=front-build /build/front/dist ./front/dist

# 中文注释：版本身份经 build args 注入（容器内无 .git），接 P1 指标账本的 env 覆盖。
ARG GIT_COMMIT=unknown
ARG GIT_BRANCH=unknown
ARG APP_VERSION=0.1.0
ENV PAPER_AGENT_GIT_COMMIT=${GIT_COMMIT} \
    PAPER_AGENT_GIT_BRANCH=${GIT_BRANCH} \
    PAPER_AGENT_VERSION=${APP_VERSION} \
    PATH="/app/.venv/bin:${PATH}"

# 中文注释：密钥不进镜像——config/model.json 靠 volume 挂载；data/ 同理。
RUN useradd --create-home app \
    && mkdir -p /app/data /app/logs \
    && chown -R app:app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/healthz', timeout=4)"
# 中文注释：prod 入口——0.0.0.0、无 reload；PORT 环境变量兼容 Render 等平台。
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
