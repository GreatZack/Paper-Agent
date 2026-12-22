# 部署 Runbook（P2）

## 架构一句话

Dockerfile 两阶段造镜像 → CI 冒烟验收 → GHCR 存镜像 → 部署脚本切 tag＋健康探针＋失败自动回滚。
**密钥与数据从不进镜像**：`config/model.json`、`data/` 全靠 volume 挂载。

## CI 冒烟（docker-smoke job）证明了什么

1. 镜像能构建、能起服务、`/healthz` 绿
2. `deploy.sh` 切版本成功（smoke-a → smoke-b）
3. `rollback.sh` 手动回滚成功（smoke-b → smoke-a）
4. **坏镜像（只睡不起服务）触发健康失败 → 自动回滚上一 tag**，回滚后健康绿

job 日志即演示证据。本地无 Docker 也能验——全在 CI runner 跑。

## 服务器准备（P3 接真服务器时做）

1. Linux 服务器装 Docker Engine＋compose plugin
2. `git clone` 本仓库到 `/opt/paper-agent`
3. `mkdir -p data config`；把 `config/model.json`（含密钥）放进 `config/`；
   `chown -R` 到运行用户或 chmod 保证容器非 root 可写
4. 仓库 Settings → Secrets and variables → Actions 配：
   - secrets：`DEPLOY_HOST`、`DEPLOY_USER`、`DEPLOY_SSH_KEY`
   - variables：`DEPLOY_ENABLED=true`（开关，不配则 deploy-ssh 跳过）
5. 合并 main 后自动：build-push → retention → ssh 部署 → 健康失败自动回滚

## 手动操作命令（服务器或任何有 Docker 的机器）

```bash
bash scripts/deploy.sh sha-xxxxxxxx   # 部署指定 tag（失败自动回滚）
bash scripts/rollback.sh sha-yyyyyyyy # 手动回滚
cat .current_tag .previous_tag        # 当前/上一版本账本
curl -fsS http://127.0.0.1:8000/healthz
```

## 镜像保留策略

- GHCR：最近 **10 个 sha-\* tag**＋**全部 release-\* tag**＋latest；其余与无 tag 版本删除（retention job）
- 服务器本地：只 prune dangling；**当前＋上一 tag 镜像保留**（回滚弹药）
- 发版：手动 dispatch Deploy 或打 release tag 流程（后续可加）

## 安全口径

- 镜像公开（GHCR public）：不含密钥/论文内容/模型输出，可放心公开
- `model.json` 仅 volume；泄露 remedy＝换 key（与 trace 导出口径一致）
- 非 root 运行；bind mount 权限按上面 chown/chmod 处理

## 后置项

- **Render 免费档公网冒烟**（可选）：部署 GHCR 预构建镜像；注意免费档临时磁盘/休眠/内存限制，只作无状态冒烟与公网 URL 证据；CMD 已兼容 `PORT`
- **ssh 腿**：本批留桩（`DEPLOY_ENABLED` 未设即跳过），P3 接真服务器
