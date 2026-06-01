# 阶段 6：Docker 全栈 + 订单详情

## 已完成

### 1. Docker 一键启动（三服务）
```powershell
cd D:\cursorproject
# 配置 .env 中的 DEEPSEEK_API_KEY
docker compose up -d --build
```

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:3000 |
| 后端 API | http://localhost:8000 |
| API 文档 | http://localhost:8000/docs |
| Postgres | localhost:5432 |

### 2. 订单详情页
- `/orders/{id}` — 查看单笔订单
- 订单列表商品名可点击进入详情

### 3. API 地址分离
- `NEXT_PUBLIC_API_URL` — 浏览器访问后端
- `API_INTERNAL_URL` — 前端容器内 SSR 访问 `backend:8000`

## 本地开发（不变）

仍推荐双终端：
- `uvicorn` + `npm run dev`（热更新更快）

Docker 适合演示部署、交付验收。

## 停止服务

```powershell
docker compose down
```

保留数据卷：
```powershell
docker compose down
# 数据在 postgres_data / chroma_data 卷中
```

彻底删除数据：
```powershell
docker compose down -v
```
