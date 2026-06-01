# 阶段 1：商品 API + 首页 + 详情 + AI 聊天 UI

## 已完成

### Backend
- `app/data/products.json` — 6 款 GPU 静态数据
- `app/schemas/product.py` — Pydantic 模型
- `app/services/product_service.py` — 读取 JSON
- `GET /api/v1/products` — 商品列表
- `GET /api/v1/products/{id}` — 商品详情
- `backend/.env` — DeepSeek 密钥（已 gitignore，阶段 2 使用）

### Frontend
- 首页 GPU 卡片网格（图/名/价/显存/查看详情）
- `/products/[id]` 商品详情页
- 右下角 AI Assistant 浮窗（演示回复，未接 API）
- `lib/api.ts` — 调用后端
- `public/products/*.svg` — 商品占位图

## 本地验证

1. 重启后端（若已在跑，保存代码后会自动 reload）：
   ```powershell
   cd D:\cursorproject\backend
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
2. 浏览器：http://localhost:8000/api/v1/products
3. 前端保持 `npm run dev`，刷新 http://localhost:3000

## 阶段 2 预告（待确认）

- 接入 DeepSeek 聊天 API
- shadcn/ui 组件库
- 下单流程
