# AI GPU Commerce Agent Platform

基于 **LangGraph 多 Agent 编排** 的显卡电商演示平台：覆盖售前推荐、知识库 RAG 客服、订单退款、改址与付款后地址审核、模拟钱包支付等流程。适合作为 **LLM / Agent 方向实习作品** 展示。

> **声明**：本项目为演示环境，支付与钱包均为模拟逻辑，非真实交易。

---

## 项目介绍

用户在 Next.js 商城浏览 GPU 商品、下单（模拟支付），通过悬浮 **AI 客服** 完成咨询与售后。商家端可管理订单、知识库与聊天会话。后端以 **FastAPI + LangGraph** 为核心，将用户意图路由到不同 Agent / 业务服务，并结合 **ChromaDB** 对商家知识库做 RAG 检索。

**核心能力**

| 模块 | 说明 |
|------|------|
| 智能客服编排 | 规则 + LLM 意图分类 → 推荐 / 退款 / 改址 / 分类 RAG / 通用对话 |
| 商家知识库 RAG | 内置 + 商家上传文档，按 `doc_type` 分分类检索 |
| 改址 & 付款后审核 | 地址格式校验、知识库运费/偏远规则、聊天内补运费 |
| 退款 Agent | 订单状态、信用分、政策校验的自动化退款流程 |
| 数据层 | PostgreSQL（优先）+ JSON 文件回退 |

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Next.js (App Router)、TypeScript、Tailwind CSS、shadcn/ui |
| 后端 | FastAPI、Pydantic、SQLAlchemy |
| Agent | LangGraph、LangChain、DeepSeek API（OpenAI 兼容） |
| 向量库 | ChromaDB（持久化本地目录） |
| 数据库 | PostgreSQL 16；不可用时回退 JSON |
| 部署 | Docker Compose（`postgres` / `backend` / `frontend`） |

---

## 系统架构

```mermaid
flowchart TB
  subgraph client [Browser]
    Web[Next.js 商城 + 客服浮窗]
    Merchant[商家后台]
  end

  subgraph fe [Frontend :3000]
    Rewrite["/api/* → 后端代理"]
  end

  subgraph be [Backend :8000]
    API[FastAPI /api/v1]
    Orch[Orchestrator LangGraph]
    Svc[业务 Services]
    RAG[Chroma RAG]
  end

  subgraph data [Data]
    PG[(PostgreSQL)]
    JSON[JSON 回退文件]
    Chroma[(ChromaDB)]
  end

  Web --> Rewrite
  Merchant --> Rewrite
  Rewrite --> API
  API --> Orch
  API --> Svc
  Orch --> Svc
  Svc --> RAG
  Svc --> PG
  Svc --> JSON
  RAG --> Chroma
```

**仓库结构**

```
├── frontend/          # Next.js 用户端 + 商家端
├── backend/
│   ├── app/
│   │   ├── agents/    # LangGraph Agent（编排、推荐、退款）
│   │   ├── api/       # REST API
│   │   ├── rag/       # Chroma 存储与入库
│   │   ├── services/  # 订单、改址、知识库、钱包等
│   │   └── data/      # JSON 回退与种子数据
│   ├── scripts/       # 如 reset_data.py
│   └── .env.example
├── docs/              # 分阶段开发文档
├── docker-compose.yml
└── .env.example
```

更细的目录说明见 [docs/PROJECT_STRUCTURE.md](./docs/PROJECT_STRUCTURE.md)。

---

## Agent 架构

入口：`POST /api/v1/agents/orchestrate` → `run_orchestrator()`（`backend/app/agents/orchestrator/graph.py`）。

```mermaid
flowchart LR
  User[用户消息] --> Classify[classify 意图分类]
  Classify -->|recommend| Rec[推荐 Agent]
  Classify -->|refund| Ref[退款服务]
  Classify -->|address_change| Addr[改址服务]
  Classify -->|knowledge| Know[分类 RAG + LLM]
  Classify -->|general| Gen[通用客服 LLM]

  Rec --> End[回复]
  Ref --> End
  Addr --> End
  Know --> End
  Gen --> End
```

**意图分类策略（混合）**

1. **规则层**：`intent_rules.py`（改址关键词、仅引用旧地址、纯地址粘贴、显式退款等）
2. **知识库类目匹配**：命中则走 `knowledge` 节点
3. **LLM 分类器**：DeepSeek 输出 `recommend | refund | address_change | general`
4. **会话状态**：如 `pending_address_order_id` 支持多轮改址续聊

| 节点 | 实现 |
|------|------|
| `recommend` | `agents/recommend/graph.py` 售前推荐 |
| `refund` | `refund_service` + `agents/refund/graph.py` 政策与执行 |
| `address_change` | `address_change_service`（含补运费 `payment_action`） |
| `knowledge` | `category_rag` 检索 + 专题客服 Prompt |
| `general` | `chat_service.complete_chat` |

---

## RAG 架构

```mermaid
flowchart TB
  subgraph sources [文档来源]
    Builtin[backend/app/rag/knowledge/*.md 内置]
    Merchant[商家上传 txt/md]
    Products[商品描述入库]
  end

  subgraph pipeline [入库 pipeline]
    Ingest[ingest.ingest_knowledge]
    Chunk[按段落分块 ~500 字]
    ChromaStore[chroma_store.add_documents]
  end

  subgraph query [检索]
    Search[chroma_store.search]
    Filter[metadata: doc_type / doc_id]
    Ctx[format_category_context]
  end

  Builtin --> Ingest
  Merchant --> Chunk
  Products --> Ingest
  Ingest --> Chunk --> ChromaStore
  Search --> Filter --> Ctx
  Ctx --> Agent[Orchestrator knowledge 节点 / 运费审核等]
```

- **存储**：`ChromaDB` 持久化目录（默认 `backend/data/chroma`，由 `CHROMA_PERSIST_DIR` 配置）
- **元数据**：`doc_type`（如 `logistics`、`warranty`）、`doc_id`、`source`
- **启动时**：`main.py` lifespan 调用 `ingest.ingest_knowledge()` 灌入内置 Markdown
- **商家维护**：知识库 CRUD API 同步增删 Chroma 向量

---

## 本地运行方式

### 前置

- Node.js 20+
- Python 3.12+
- （可选）Docker Desktop — 用于 PostgreSQL / 全栈
- [DeepSeek](https://platform.deepseek.com/) API Key

### 1. 配置环境变量

```powershell
# 根目录（Docker Compose）
copy .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 后端本地开发
copy backend\.env.example backend\.env
# 编辑 backend\.env：DEEPSEEK_API_KEY、JWT_SECRET、MERCHANT_PASSWORD 等
```

**切勿将 `backend/.env` 提交到 Git。**

### 2. 方式 A：Docker 全栈

```powershell
docker compose up -d --build
```

- 前端：http://localhost:3000  
- API 文档：http://localhost:8000/docs  

### 3. 方式 B：本地分别启动

**PostgreSQL（可选）**

```powershell
docker compose up -d postgres
```

**后端**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**前端**

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 http://localhost:3000 。前端通过 `next.config.ts` 将 `/api/*` 代理到后端。

### 4. 默认商家账号

启动后自动创建（密码来自 `backend/.env` 的 `MERCHANT_PASSWORD`）：

- 用户名：`merchant`（可用 `MERCHANT_USERNAME` 修改）
- 登录路径：http://localhost:3000/merchant/login  

### 5. 清空演示数据

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\reset_data.py
```

---

## 开发文档

| 阶段 | 文档 |
|------|------|
| 初始化 ~ 下单 | `docs/PHASE_0_INIT.md` ~ `PHASE_2.md` |
| Agent + RAG | `docs/PHASE_3.md` |
| PostgreSQL + 多 Agent | `docs/PHASE_4.md` |
| 支付与聊天历史 | `docs/PHASE_5.md` |
| Docker 全栈 | `docs/PHASE_6.md` |

---

## License

演示项目；商用请自行补充协议与合规说明。
