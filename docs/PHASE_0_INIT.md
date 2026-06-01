# 阶段 0：初始化 Frontend & Backend

## 本阶段已完成内容

- [x] 仓库根目录 `.gitignore`、`README.md`
- [x] `docs/PROJECT_STRUCTURE.md` 全项目目录设计
- [x] `frontend/` — Next.js (App Router) + TypeScript + Tailwind + ESLint
- [x] `backend/` — FastAPI 模块化骨架 + `/health`

## 本阶段未做（等你确认后进入阶段 1）

- Products API、`products.json`
- 首页 GPU 卡片、详情页
- shadcn/ui、AI 聊天浮窗

---

## 终端命令（Windows PowerShell）

### 0. 进入项目根目录

```powershell
cd d:\cursorproject
```

### 1. 创建 npm 全局目录（若 `npx` 报 ENOENT）

```powershell
New-Item -ItemType Directory -Force -Path "$env:APPDATA\npm"
```

### 2. 初始化 Frontend

将 Node 加入当前会话 PATH（若 `npm` 找不到）：

```powershell
$env:Path = "C:\Program Files\nodejs;" + $env:Path
```

创建 Next.js 项目：

```powershell
npx create-next-app@latest frontend `
  --typescript `
  --tailwind `
  --eslint `
  --app `
  --no-src-dir `
  --import-alias "@/*" `
  --use-npm `
  --yes
```

若 `create-next-app` 在 `npm install` 失败，进入目录手动安装：

```powershell
cd frontend
npm install
```

启动开发服务器：

```powershell
npm run dev
```

访问：http://localhost:3000

### 3. 初始化 Backend

```powershell
cd d:\cursorproject\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

启动 API：

```powershell
uvicorn app.main:app --reload --port 8000
```

- 健康检查：http://localhost:8000/health  
- Swagger：http://localhost:8000/docs  

---

## 阶段 0 实际创建的后端文件

| 路径 | 作用 |
|------|------|
| `backend/requirements.txt` | Python 依赖 |
| `backend/app/main.py` | FastAPI 入口、CORS、`/health` |
| `backend/app/core/config.py` | 应用配置（CORS、API 前缀） |
| `backend/app/api/v1/router.py` | v1 路由聚合（待挂载 endpoints） |
| `backend/app/api/v1/endpoints/` | 各资源路由（空，阶段 1 加 products） |
| `backend/app/schemas/` | Pydantic 模型（阶段 1） |
| `backend/app/services/` | 业务逻辑（阶段 1） |
| `backend/app/data/` | 静态 JSON（阶段 1） |

## Frontend 由 create-next-app 生成

主要目录：`frontend/app/`（页面）、`frontend/public/`（静态资源）。

阶段 1 将新增：`components/`、`lib/`、`types/`、`app/products/[id]/`。
