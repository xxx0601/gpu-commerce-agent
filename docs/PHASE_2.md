# 阶段 2：DeepSeek 聊天 + shadcn/ui + 下单

## 已完成

### Backend
| 接口 | 说明 |
|------|------|
| `POST /api/v1/chat` | 调用 DeepSeek，带商品目录 system prompt |
| `POST /api/v1/orders` | 创建订单（写入 `data/orders.json`） |
| `GET /api/v1/orders` | 订单列表 |
| `GET /api/v1/orders/{id}` | 订单详情 |

依赖新增：`httpx`、`email-validator`

### Frontend
- **shadcn/ui**：Button、Input、Card、Textarea、Label、Badge、ScrollArea
- **AI 聊天**：右下角浮窗 → `POST /api/v1/chat`（DeepSeek）
- **下单**：详情页「立即购买」→ `/checkout` → 成功页 `/orders/success`
- **我的订单**：`/orders`

## 验证步骤

1. 确认 `backend/.env` 含 `DEEPSEEK_API_KEY`
2. 重启后端与前端
3. 聊天：右下角 💬，问「推荐 2K 游戏显卡」
4. 下单：进详情 → 立即购买 → 填表 → 成功页
5. 订单：顶部「我的订单」

## 阶段 3 预告

- LangGraph 推荐 Agent
- RAG + ChromaDB
- 退款 Agent
