<div align="center">

<!-- <img src="assets/readme/brand-mark.svg" width="72" height="72" alt="Paper Agent" /> -->

<h1>Paper-Agent</h1>

**从研究主题，到一份可追溯的领域综述。**

输入一个研究主题，Paper-Agent 会在同一工作台里完成检索、阅读、分析、大纲、写作与整理，<br />
让研究进度、阶段产物和最终成稿都清晰可见。

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Vue 3](https://img.shields.io/badge/Vue%203-42B883?style=flat-square&logo=vuedotjs&logoColor=white)](https://vuejs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)](https://vite.dev/)

[界面预览](#preview) · [为什么选择](#why) · [核心能力](#features) · [工作流](#workflow) · [快速开始](#quickstart) · [模型配置](#config)

</div>

<a id="preview"></a>

## 界面预览

> 以下均为当前版本的本地真实界面截图；模型设置页使用演示值，API Key 仅以掩码显示。

<p align="center">
  <img src="assets/readme/welcome.webp" width="880" alt="Paper-Agent 欢迎页：今天想研究什么？" />
  <br />
  <sub>从一个研究问题开始，检索、阅读、分析、大纲、写作与整理都在同一个工作台完成</sub>
</p>

### 执行过程，一眼看清

从论文检索、阅读、分析到逐节写作，工作台按真实顺序展示六个阶段的进展与耗时；右侧汇总本次运行时长、完成阶段、候选论文、研究方向、Token 用量和可点击的阶段产物。

<p align="center">
  <img src="assets/readme/workspace.webp" width="880" alt="Paper-Agent 会话工作台：六阶段执行流程、运行统计、Token 用量和阶段产物" />
  <br />
  <sub>会话工作台：左侧专注研究过程，右侧掌握任务全貌</sub>
</p>

### 最终综述，直接在工作台阅读

完成后呈现排版好的最终综述，摘要、章节标题、正文与引用可以边读边滚动；底部输入框仍然保留，方便继续提出补充要求。

<p align="center">
  <img src="assets/readme/review.webp" width="880" alt="Paper-Agent 最终综述：在工作台内渲染摘要、章节标题和正文" />
  <br />
  <sub>最终综述以 Markdown 排版直接呈现，无需另开文件才能阅读</sub>
</p>

### 有结果，也有可回看的轨迹

「运行轨迹」抽屉把一次运行拆成可检查的细节：左侧是各阶段执行树，右侧可以在 LLM 调用、工具调用、状态历史、原始事件与产物之间切换，也支持切换历史回合或下载完整轨迹包。

<p align="center">
  <img src="assets/readme/trace.webp" width="880" alt="Paper-Agent 运行轨迹抽屉：执行树、工具调用记录与运行摘要" />
  <br />
  <sub>运行轨迹：从论文检索、全文下载到 Markdown 转换，每一步都可回看</sub>
</p>

### 模型服务，在一个页面里配置

在「系统设置」的「模型设置」页，选择服务商预设或自定义接口协议，填写 Base URL、API Key 与模型即可。页面支持拉取模型列表，并以一次最小真实调用测试连接；有未保存的修改时，可以直接「保存并测试」。

<p align="center">
  <img src="assets/readme/settings.webp" width="880" alt="Paper-Agent 模型设置页：服务商预设、接口协议、Base URL、API Key、模型与连通性测试" />
  <br />
  <sub>模型设置：图中为演示数据，密钥已隐藏</sub>
</p>

<a id="why"></a>

## 为什么是 Paper-Agent？

做学术调研时，你一定经历过这些：

| 场景 | 传统方式 | **Paper-Agent** |
|------|---------|-----------------|
| 初步了解陌生研究方向 | 手动搜索多个来源，逐个打开论文判断相关度，**耗时费力** | 从 arXiv / OpenAlex / Semantic Scholar 自动检索，按主题和约束去重、筛选、整理 |
| 论文阅读与资料积累 | 读完一篇记一篇笔记，资料散落在各处，**容易丢失和重复** | 先读摘要判断相关性，再按条件下载全文、解析、切分，建立本地可检索资料 |
| 撰写领域综述 | 边读边写，反复调整结构，**常常写到一半推倒重来** | 从子主题分析和全局分析生成结构化大纲，再逐节按证据写作 |
| 管理长流程任务 | 每跑一步都担心进度、状态和重启后丢失，**不敢中途停下** | 会话、运行状态、阶段产物和实时进度都在工作台可见，可随时保存与恢复 |
| 控制模型成本 | 全程用一个模型档位，**不清楚每个环节花了多少 token** | 支持按角色配置模型档位，并在工作台展示实际 Token 用量 |

> **Paper-Agent 不只是论文摘要工具，而是一个完整的 AI 研究助理——它找得到论文、读得懂全文、理得清脉络、写得出综述。**

<a id="features"></a>

## 核心能力

| 能力 | 它做了什么 |
|------|-----------|
| **多来源论文检索** | 内置 arXiv、OpenAlex、Semantic Scholar 连接器，统一为 `PaperDocument`，按年份、来源、数量和排除词筛选并去重评分 |
| **从摘要到全文的渐进式阅读** | 先读摘要判断相关性，满足条件的论文走下载 → PDF 转 Markdown → 分块 → 抽取 → 写入本地向量库；依赖不可用时保存恢复现场 |
| **分层研究分析** | 先按子主题逐篇分析，再做全局综合，形成研究现状、共识、争议、空白、时间演化与展望等结构化内容 |
| **证据约束下的综述写作** | 生成大纲与证据映射，逐节写作；证据不足时补充检索，完成后审查并限次修改 |
| **实时可观察的工作台** | SSE 实时推送研究进度，界面展示六阶段执行流程、任务概览、Token 用量和阶段产物；最终综述直接在工作台渲染，运行轨迹可逐项回查 |
| **可视化模型配置** | 在浏览器里配置服务商预设、接口协议、Base URL、密钥与模型，可拉取模型列表、测试连通性，保存后下一次请求直接生效 |

<a id="upgrade"></a>

## 2.0：为长流程研究而重写

Paper-Agent 2.0 保留了旧版「检索 → 阅读 → 分析 → 写作」的多智能体核心思路，并在工程实现上全面升级：

| 维度 | 2.0 的变化 |
|------|------------|
| **前端体验** | 改为 Vue 3 + TypeScript + Vite：会话工作台、运行轨迹与模型设置集中在一个工作台，界面采用暖纸感底色与低饱和绿色状态色 |
| **Python 工具链** | 统一使用 `uv` 管理虚拟环境与依赖 |
| **论文来源** | 从单一 arXiv 扩展到 arXiv、OpenAlex、Semantic Scholar 三源检索 |
| **会话持久化** | 改用 SQLite + 文件系统，浏览器刷新后历史会话与阶段产物不丢失 |
| **异常重启恢复** | 服务启动时对账孤儿后台任务，解除永久运行锁并保留中断审计事件 |
| **实时进度** | 基于 SSE 推送到工作台，从检索到写作每一步都可观察 |

<a id="workflow"></a>

## 工作流

研究过程在界面上归并为六个阶段：**论文检索 → 论文阅读 → 论文分析 → 写作大纲 → 正文写作 → 回复整理**。底层的 Agent 协作与证据流转如下：

```mermaid
flowchart LR
    U[研究主题] --> S[SearchAgent\n生成检索计划]
    S --> R[多来源检索\narXiv / OpenAlex / Semantic Scholar]
    R --> RA[ReadAgent\n摘要阅读与相关性判断]
    RA --> FT[全文处理\n下载 / Markdown / 分块 / 向量索引]
    FT --> A[AnalyseAgent\n子主题分析与全局分析]
    A --> O[WritingOutlineAgent\n生成章节与证据映射]
    O --> W[WritingAgent\n逐节写作与审查]
    W --> P[会话产物\n综述正文与引用]
    FT -. 依赖不可用 .-> C[保存恢复现场]
    C -. 修复配置后继续 .-> RA
```

<a id="stack"></a>

## 技术栈

| 层级 | 技术选型 |
|------|---------|
| 运行时 | Python 3.12+、`uv`、Uvicorn |
| 后端 API | FastAPI、REST、Server-Sent Events（SSE） |
| 工作流 | LangGraph、TypedDict 共享状态 |
| Agent | Search、Read、Analyse、Writing Outline、Writing |
| LLM 适配 | OpenAI 兼容协议、Anthropic Messages 协议 |
| 论文来源 | arXiv、OpenAlex、Semantic Scholar |
| 全文处理 | `pypdf`、Markdown 转换、文本分块 |
| 向量检索 | ChromaDB |
| 会话存储 | SQLite + 本地 JSON / Markdown / 向量文件 |
| 前端 | Vue 3、TypeScript、Vite、Vue Router、Lucide、markdown-it、DOMPurify |

<a id="structure"></a>

## 项目结构

```text
Paper-Agent/
├── main.py                          # FastAPI 本地启动入口
├── pyproject.toml                   # Python 项目元数据与依赖
├── package.json                     # 根目录前端快捷命令
├── assets/readme/                   # README 使用的当前界面截图
├── config/
│   ├── model.example.json           # 模型配置示例
│   ├── model.json                   # 本地模型配置，不入库
│   └── system.yaml                  # 系统默认参数
├── front/                           # Vue 3 + TypeScript 前端
│   ├── src/
│   │   ├── api/                     # 会话与设置 API 客户端
│   │   ├── components/              # 工作台、状态、轨迹等组件
│   │   ├── composables/             # 模型设置页面逻辑
│   │   ├── router/                  # /sessions 与 /settings 路由
│   │   └── views/                   # 会话工作台、模型设置页
│   └── vite.config.ts               # 开发服务器、端口与代理
├── src/
│   ├── agents/                      # Search / Read / Analyse / Writing Agent
│   ├── api/                         # FastAPI 应用与路由
│   ├── graph/                       # LangGraph 主流程与节点
│   ├── llm/                         # Provider 适配与模型配置
│   ├── models/                      # 会话、协议与领域模型
│   ├── paper_retrieval/             # 论文模型、检索服务与来源连接器
│   ├── repositories/                # SQLite、JSON、Chroma 等持久化
│   ├── services/                    # 会话、运行、设置与指标服务
│   ├── trace/                       # 运行轨迹与事件结构
│   └── utils/                       # 日志、缓存、全文解析与分块工具
├── data/                            # 本地数据库、论文缓存、会话与向量数据
├── logs/                            # 运行日志
└── test/                            # 单元测试与联调用例
```

<a id="quickstart"></a>

## 快速开始

开始前请准备：**Python 3.12+**、[`uv`](https://docs.astral.sh/uv/)、**Node.js 与 npm**。

### 1. 安装依赖

在项目根目录执行：

```powershell
uv sync
npm run front:install
```

### 2. 启动后端

```powershell
uv run python main.py
```

后端默认监听 `127.0.0.1:8000`，开发模式自动重载。接口文档位于 <http://127.0.0.1:8000/docs>。

### 3. 启动前端

另开一个终端，在项目根目录执行：

```powershell
npm run front:dev
```

打开 <http://127.0.0.1:5173/>。首次使用，点击左下角「系统设置」，在「模型设置」页填写并测试模型，再回到工作台输入研究主题。

开发服务器默认只监听本机，并将 `/api`、`/webui`、`/docs`、`/openapi.json`、`/redoc` 代理到 `127.0.0.1:8000`。需要让同一局域网的其他设备访问时，可以执行：

```powershell
npm run front:dev:network
```

> 局域网模式只建议在可信网络中使用。

### 前端脚本

| 命令（仓库根目录） | 作用 |
|------|------|
| `npm run front:install` | 安装前端依赖 |
| `npm run front:dev` | 启动仅本机可访问的开发服务器 |
| `npm run front:dev:network` | 允许局域网设备访问开发服务器 |
| `npm run front:build` | 运行 TypeScript 类型检查并构建到 `front/dist` |
| `npm run front:preview` | 本地预览构建产物 |

<a id="config"></a>

## 模型配置

### 在模型设置页配置

「模型设置」页只需要填写一份模型服务信息（接口协议、API 地址、密钥、模型），所有节点默认共用它：

- **服务商预设**：选择后自动填充接口协议和 Base URL，不影响密钥和模型。
- **接口协议与 Base URL**：可使用 OpenAI、Anthropic 或其兼容协议，并指向相应服务地址。
- **API Key 与模型**：密钥默认隐藏；模型可直接填写，也可从服务商拉取列表后选择。
- **保存与测试连接**：保存后下一次请求直接生效。测试连接会用已保存的配置发起一次最小真实调用；有未保存改动时，按钮变为「保存并测试」，一步完成保存与验证。

页面只维护表单上的默认模型服务字段，配置文件里的其他参数保持不变。如果配置文件里另有独立配置的角色档位，页面会给出提示，这些档位不跟随此处修改。

也可以复制配置示例后手动编辑：

```powershell
Copy-Item config/model.example.json config/model.json
```

手动配置时至少确认：

1. `providers` 中存在一个可用 Provider，并填写 `api_base`；
2. `api_key` 或 `api_key_env` 能提供有效密钥；
3. `agents.default_agent` 已配置；
4. （可选）`embedding_profiles.default_embedding` 指向可用的 embedding Provider。不配置时阅读节点会跳过向量索引，其余流程不受影响。

### 按角色分配模型档位

系统支持每个 Agent 独立指定模型档位（需要手动编辑配置文件）：

| Agent | 默认档位 | 主要职责 |
| --- | --- | --- |
| `SearchAgent` | `luna_agent` | 从研究主题生成关键词、子主题和检索约束 |
| `ReadAgent` | `default_agent` | 阅读摘要，判断相关性并整理笔记 |
| `AnalyseAgent` | `solar_agent` | 分析子主题，并综合研究现状与趋势 |
| `WritingOutlineAgent` | `default_agent` | 生成正文大纲和证据映射 |
| `WritingAgent` | `default_agent` | 逐节写作、调用资料工具和审查修改 |

没有配置 `luna_agent` / `solar_agent` 时回退到必需的 `default_agent`；`default_agent` 缺失时配置无法工作。

### Provider 后端

支持 `backend` 类型：`openai`、`openai_compat`、`anthropic`、`anthropic_compat`。示例：

```json
{
  "providers": {
    "my_provider": {
      "backend": "openai_compat",
      "api_key_env": "OPENAI_API_KEY",
      "api_base": "https://api.openai.com/v1",
      "extra_headers": {},
      "extra_body": {}
    }
  }
}
```

`api_key` 与 `api_key_env` 二选一即可。使用兼容网关时通常需要同时填写 `backend`、`api_base` 和模型名称。

### 系统参数

`config/system.yaml` 主要影响阅读节点：缓存目录、连接 / 下载超时、最大文件大小、文本分块、向量库路径与集合名等参数均可在此调整。

<a id="community"></a>

## 交流社群

加入 Paper-Agent 用户交流群，获取最新动态、使用技巧与技术讨论：

<p align="center">
  <img src="assets/paper-agent-QQ.jpg" width="280" alt="QQ 交流群二维码" />
  <br />
  <em>QQ 群号：340020097</em>
</p>

<a id="thanks"></a>

## 特别致谢

感谢 **@GreatZack** 对 Paper-Agent 的持续投入与核心贡献：

<p align="center">
  <a href="https://github.com/GreatZack">
    <img src="https://github.com/GreatZack.png" width="80" height="80" style="border-radius:50%" alt="GreatZack" />
  </a>
  <br />
  <strong><a href="https://github.com/GreatZack">@GreatZack</a></strong>
</p>

<a id="contributing"></a>

## 参与贡献

欢迎提交 Issue 和 Pull Request。建议贡献前先完成：

1. 在 `test/` 中补充或更新对应行为的测试；
2. 运行 `uv run python -m unittest discover -s test -v`；
3. 运行 `npm run front:build`，确保前端类型检查和构建通过；
4. 在 PR 描述中说明改动范围、配置影响和复现步骤。

项目地址：<https://github.com/Tswoen/Paper-Agent>

<a id="star-history"></a>

## Star History

<p align="center">
  <a href="https://www.star-history.com/#Tswoen/Paper-Agent&Date">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Tswoen/Paper-Agent&type=Date&theme=dark" />
      <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=Tswoen/Paper-Agent&type=Date" />
      <img alt="Paper-Agent Star History Chart" src="https://api.star-history.com/svg?repos=Tswoen/Paper-Agent&type=Date" width="720" />
    </picture>
  </a>
  <br />
  <em>如果 Paper-Agent 对你有帮助，欢迎点个 Star</em>
</p>

---

<div align="center">

**让论文检索更快，让研究脉络更清楚。**

</div>
*** End Patch
