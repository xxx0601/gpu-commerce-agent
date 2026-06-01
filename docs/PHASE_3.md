# 阶段 3：LangGraph Agent + RAG + 退款 Agent

## 已完成

### RAG（ChromaDB）
- 知识库文件：`backend/app/rag/knowledge/*.md`
- 启动时自动 ingest（商品数据 + 文档分块）
- 持久化目录：`backend/data/chroma/`
- API：
  - `GET /api/v1/rag/status` — 文档数量
  - `POST /api/v1/rag/ingest?force=true` — 强制重建
  - `GET /api/v1/rag/search?q=退款` — 检索测试

### LangGraph Agents
| Agent | 端点 | 工具 |
|-------|------|------|
| 推荐 | `POST /api/v1/agents/recommend` | 商品列表、商品详情、RAG 检索 |
| 退款 | `POST /api/v1/agents/refund` | 查单、RAG 政策、执行退款 |

### 前端
- 聊天窗三模式：**通用** / **推荐** / **退款**
- 订单页「申请退款」→ 预填聊天窗退款模式

### 订单状态
- 新增 `refunded`，退款 Agent 审核通过后可更新

## 验证

1. 重启后端（首次会下载 embedding 模型，稍慢）
2. http://localhost:8000/api/v1/rag/status — `document_count` > 0
3. 聊天窗 → **推荐** → 「预算 5000，2K 游戏」
4. 先下一单 → **我的订单** → **申请退款** → 填原因

## 阶段 4 预告

- Multi-Agent 编排（推荐 + 下单 + 售后）
- PostgreSQL 替换 JSON 存储
- Tool Calling 统一注册中心
