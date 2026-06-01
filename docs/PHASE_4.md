# 阶段 4：PostgreSQL + Tool Registry + Multi-Agent 编排

## 已完成

### PostgreSQL
- `docker-compose.yml` 启动 Postgres 16
- SQLAlchemy 模型：`products`、`orders`
- 启动时自动建表 + 从 JSON 种子数据迁移
- 连接失败时 **自动回退** 到 `data/*.json`

环境变量（`backend/.env`）：
```
DATABASE_URL=postgresql+psycopg://gpu:gpu@localhost:5432/gpu_commerce
USE_DATABASE=true
```

### Tool Calling 注册中心
- `app/agents/registry.py` — 按 Agent 分组注册工具
- `GET /api/v1/agents/tools` — 查看已注册工具列表

### Multi-Agent 编排
- `app/agents/orchestrator/graph.py` — LangGraph 工作流：
  1. **classify** — LLM 意图分类
  2. **recommend** / **refund** / **general** — 分发到对应 Agent
- `POST /api/v1/agents/orchestrate`

### 前端
- 聊天窗新增 **「智能」** 模式（默认），自动路由到合适 Agent

## 启动 PostgreSQL

```powershell
cd d:\cursorproject
docker compose up -d
```

确认健康后重启后端，访问 http://localhost:8000/health 应显示：
```json
{"status":"ok","database":"postgresql"}
```

若未安装 Docker，后端仍可用 JSON 模式：
```json
{"status":"ok","database":"json_fallback"}
```

## 验证

1. `GET /api/v1/agents/tools` — 查看 recommend/refund/general 工具
2. 聊天窗 **智能** → 「帮我推荐 6000 元以内的显卡」
3. 聊天窗 **智能** → 填订单号+邮箱 → 「申请退款，买错了」
4. 下单后刷新订单列表，数据来自 PostgreSQL（可用 pgAdmin 查看）
