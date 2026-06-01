import logging
from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.base import Base

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None
_db_available = False


def is_db_enabled() -> bool:
    return settings.use_database and _db_available


def _get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            # PostgreSQL 未启动时快速失败，避免启动卡死在 "Waiting for application startup"
            connect_args={"connect_timeout": 3},
        )
    return _engine


def _run_migrations(engine: Engine) -> None:
    """轻量迁移：为已有库补充新列。"""
    with engine.connect() as conn:
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS user_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS username VARCHAR(64)"
            )
        )
        conn.execute(
            text(
                """
                UPDATE users
                SET username = LOWER(SPLIT_PART(email, '@', 1))
                WHERE username IS NULL AND email IS NOT NULL
                """
            )
        )
        # 旧库 email 为 NOT NULL，新注册只写 username，需允许 email 为空
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'users' AND column_name = 'email'
                    ) THEN
                        ALTER TABLE users ALTER COLUMN email DROP NOT NULL;
                    END IF;
                END $$
                """
            )
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username ON users (username)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(16) DEFAULT 'customer'"
            )
        )
        conn.execute(
            text("UPDATE users SET role = 'customer' WHERE role IS NULL")
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS wallet_balance DOUBLE PRECISION DEFAULT 0"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS credit_score INTEGER DEFAULT 100"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS refund_count INTEGER DEFAULT 0"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS user_id VARCHAR(32)"
            )
        )
        conn.execute(
            text("UPDATE users SET credit_score = 100 WHERE credit_score IS NULL")
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blacklisted BOOLEAN DEFAULT FALSE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS needs_human BOOLEAN DEFAULT FALSE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS handoff_reason TEXT"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS handoff_order_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS handoff_username VARCHAR(64)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS merchant_unread BOOLEAN DEFAULT FALSE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS tracking_number VARCHAR(64)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS shipped_at TIMESTAMPTZ"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE knowledge_categories ADD COLUMN IF NOT EXISTS keywords TEXT"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS recipient_phone VARCHAR(20)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS shipping_address TEXT"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "pending_address_order_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "address_change_status VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "address_change_order_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "address_change_new_address TEXT"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "address_surcharge_amount DOUBLE PRECISION"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "address_surcharge_reason TEXT"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS "
                "pending_address_text TEXT"
            )
        )
        conn.commit()


def init_db() -> bool:
    """创建表并尝试连接。成功返回 True，失败则使用 JSON 回退。"""
    global _SessionLocal, _db_available
    if not settings.use_database:
        logger.info("Database disabled by config (use_database=false)")
        return False
    try:
        engine = _get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        Base.metadata.create_all(bind=engine)
        _run_migrations(engine)
        _SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        _db_available = True
        logger.info("PostgreSQL connected and tables ready")
        return True
    except Exception as exc:
        _db_available = False
        logger.warning("PostgreSQL unavailable, using JSON fallback: %s", exc)
        return False


@contextmanager
def session_scope() -> Generator[Session]:
    if not is_db_enabled() or _SessionLocal is None:
        raise RuntimeError("Database session not available")
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session]:
    if not is_db_enabled() or _SessionLocal is None:
        raise RuntimeError("Database not available")
    session = _SessionLocal()
    try:
        yield session
    finally:
        session.close()
