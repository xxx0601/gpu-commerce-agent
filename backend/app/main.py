from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.agents.tools  # noqa: F401 — 注册 Tool Registry

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.seed import run_seed
from app.db.session import init_db, is_db_enabled, session_scope
from app.rag import ingest

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application…")
    if init_db():
        try:
            with session_scope() as db:
                stats = run_seed(db)
                logger.info("Database seeded: %s", stats)
        except Exception as exc:
            logger.warning("Database seed skipped: %s", exc)
    else:
        try:
            from app.services import user_service

            user_service.ensure_default_merchant()
            logger.info("JSON fallback ready (default merchant ensured)")
        except Exception as exc:
            logger.warning("Default merchant seed skipped: %s", exc)
    try:
        from app.services import knowledge_service

        knowledge_service.ensure_builtin_categories()
    except Exception as exc:
        logger.warning("Knowledge categories init skipped: %s", exc)
    try:
        count = ingest.ingest_knowledge(force=False)
        logger.info("RAG knowledge base ready: %s documents", count)
    except Exception as exc:
        logger.warning("RAG ingest skipped: %s", exc)
    logger.info("Application startup complete")
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    # 开发环境：允许用局域网 IP 打开前端（如 http://192.168.x.x:3000）
    allow_origin_regex=(
        r"https?://(localhost|127\.0\.0\.1|\[::1\]|192\.168\.\d{1,3}\.\d{1,3})(:\d+)?"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "database": "postgresql" if is_db_enabled() else "json_fallback",
    }


app.include_router(api_router, prefix=settings.api_v1_prefix)
