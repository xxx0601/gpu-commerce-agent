# AI GPU Commerce Agent Platform — 项目目录结构

> 单体仓库（Monorepo）布局：`frontend` + `backend` 并列，便于独立部署与协作。

```
gpu-commerce-platform/          # 仓库根目录 (d:\cursorproject)
├── docs/                       # 文档（架构、阶段说明）
│   └── PROJECT_STRUCTURE.md
├── frontend/                   # Next.js 前端
│   ├── app/                    # App Router 页面与布局
│   │   ├── layout.tsx
│   │   ├── page.tsx            # 首页（GPU 列表）
│   │   ├── globals.css
│   │   └── products/
│   │       └── [id]/
│   │           └── page.tsx    # 商品详情页
│   ├── components/             # UI 组件
│   │   ├── ui/                 # shadcn/ui 生成组件
│   │   ├── products/           # 商品卡片、列表等
│   │   └── chat/               # AI Assistant 浮窗
│   ├── lib/                    # 工具函数、API 客户端
│   │   └── api.ts              # 调用 backend 的 fetch 封装
│   ├── types/                  # 前端 TypeScript 类型
│   │   └── product.ts
│   ├── public/                 # 静态资源（商品图等）
│   ├── package.json
│   └── ...
│
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── main.py             # FastAPI 入口、CORS、路由挂载
│   │   ├── core/
│   │   │   └── config.py       # 环境变量与配置
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── router.py   # v1 路由聚合
│   │   │       └── endpoints/
│   │   │           └── products.py
│   │   ├── schemas/            # Pydantic 模型（请求/响应）
│   │   │   └── product.py
│   │   ├── services/           # 业务逻辑（后期接 DB）
│   │   │   └── product_service.py
│   │   └── data/               # 阶段一：静态 JSON 数据
│   │       └── products.json
│   ├── requirements.txt
│   └── README.md
│
├── .gitignore                  # 根级忽略（node_modules、.venv 等）
└── README.md                   # 项目总览与启动说明
```

## 设计原因（简要）

| 目录 | 原因 |
|------|------|
| `frontend/app` | Next.js App Router 约定，路由即文件系统 |
| `frontend/components/{ui,products,chat}` | 按领域拆分，避免 `components` 臃肿 |
| `frontend/lib/api.ts` | 统一后端 base URL，后期改环境变量一处即可 |
| `backend/app/api/v1` | API 版本化，后续 v2 不破坏现有客户端 |
| `backend/schemas` vs `services` | 接口契约与业务逻辑分离，便于测试与接 PostgreSQL |
| `backend/data` | 第一阶段用 JSON；后期 `services` 改读 DB，API 层不变 |

## 后续阶段预留（本步不创建）

- `backend/app/agents/` — LangGraph 推荐/退款 Agent
- `backend/app/rag/` — ChromaDB RAG
- `backend/app/db/` — PostgreSQL 连接与 ORM
- `docker-compose.yml` — Postgres + Chroma（后期）
