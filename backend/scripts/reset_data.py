"""清空业务数据并保留商品种子；重建默认商家账号（使用 .env 中 MERCHANT_PASSWORD）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

_DATA = _BACKEND_ROOT / "app" / "data"


def _reset_json_files() -> None:
    (_DATA / "orders.json").write_text("[]\n", encoding="utf-8")
    (_DATA / "users.json").write_text("[]\n", encoding="utf-8")
    (_DATA / "chat_sessions.json").write_text("{}\n", encoding="utf-8")
    (_DATA / "ai_metrics.json").write_text(
        json.dumps(
            {"auto_intercept_count": 0, "auto_refund_count": 0},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("JSON: orders, users, chat_sessions, ai_metrics cleared")


def _reset_postgres() -> None:
    from sqlalchemy import text

    from app.db.session import init_db, session_scope

    if not init_db():
        print("PostgreSQL unavailable, skipped DB truncate")
        return

    tables = [
        "chat_sessions",
        "orders",
        "knowledge_documents",
        "knowledge_categories",
        "users",
        "products",
    ]
    with session_scope() as db:
        for table in tables:
            db.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    print("PostgreSQL: truncated", ", ".join(tables))


def _reseed() -> None:
    from app.db.seed import run_seed
    from app.db.session import init_db, session_scope
    from app.services import user_service

    if init_db():
        with session_scope() as db:
            stats = run_seed(db)
            print("Reseed:", stats)
    else:
        user_service.ensure_default_merchant()
        print("JSON mode: default merchant ensured")

    user_service.sync_default_merchant_password()
    print("Merchant password synced from MERCHANT_PASSWORD")


def main() -> None:
    _reset_json_files()
    _reset_postgres()
    _reseed()
    print("Done. Restart backend to reload RAG / knowledge categories if needed.")


if __name__ == "__main__":
    main()
