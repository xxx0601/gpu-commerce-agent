# 阶段 5：模拟支付 + 对话历史 + Docker 全栈

## 已完成

### 1. 模拟支付流程
| 步骤 | 说明 |
|------|------|
| 下单 | 订单状态 `pending`（待支付） |
| 支付页 | `/orders/{id}/pay` |
| 确认支付 | `POST /api/v1/orders/{id}/pay` → `confirmed` |
| 成功页 | `/orders/success?orderId=...` |

「我的订单」中待支付订单显示 **去支付** 按钮。

### 2. AI 对话历史
- 浏览器 `localStorage` 保存 `session_id`
- `PUT /api/v1/chat/history/{session_id}` 保存记录
- `GET /api/v1/chat/history/{session_id}` 加载记录
- 关闭再打开聊天窗可恢复对话（同一浏览器）

### 3. Docker 全栈（可选）
`docker-compose.yml` 现包含：
- `postgres` — 数据库
- `backend` — FastAPI 镜像

```powershell
cd D:\cursorproject
# 在 .env 或环境变量中设置 DEEPSEEK_API_KEY
docker compose up -d --build
```

前端仍建议本地 `npm run dev`（端口 3000）。

## 验证

1. 下单 → 进入支付页 → **确认支付** → 成功页
2. 打开 AI 聊天发几条消息 → 关闭浮窗 → 再打开，记录仍在
3. http://localhost:8000/docs 查看 `orders/{id}/pay` 与 `chat/history`

## 项目里程碑

阶段 0–5 已完成单体 MVP：
- 商品商城、下单、支付
- DeepSeek 聊天 + LangGraph 多 Agent
- RAG 知识库、PostgreSQL
- 对话历史持久化
