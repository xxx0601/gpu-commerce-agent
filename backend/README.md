# Backend — FastAPI

## 结构

```
app/
├── main.py          # 应用入口
├── core/config.py   # 配置
└── api/v1/          # API v1（后续添加 endpoints）
```

## 启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate    # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

健康检查: `GET http://localhost:8000/health`
