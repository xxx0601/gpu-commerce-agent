import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select

from app.core.security import hash_password, verify_password
from app.db.models import UserRow
from app.db.session import is_db_enabled, session_scope
from app.core.config import settings
from app.schemas.user import UserPublic, UserRegister, UserRole

_USERS_FILE = Path(__file__).resolve().parent.parent / "data" / "users.json"


def _ensure_users_file() -> None:
    if not _USERS_FILE.exists():
        _USERS_FILE.write_text("[]", encoding="utf-8")


def _load_users_json() -> list[dict]:
    _ensure_users_file()
    return json.loads(_USERS_FILE.read_text(encoding="utf-8"))


def _save_users_json(users: list[dict]) -> None:
    _ensure_users_file()
    _USERS_FILE.write_text(
        json.dumps(users, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _json_to_user(item: dict) -> UserPublic:
    created = item["created_at"]
    if isinstance(created, str):
        created = datetime.fromisoformat(created.replace("Z", "+00:00"))
    username = item.get("username") or item.get("email", "").split("@")[0].lower()
    role = item.get("role", "customer")
    return UserPublic(
        id=item["id"],
        username=username,
        display_name=item["display_name"],
        role=UserRole(role),
        created_at=created,
    )


def _default_wallet_fields() -> dict:
    return {
        "wallet_balance": 0.0,
        "credit_score": settings.credit_default_score,
        "refund_count": 0,
        "is_blacklisted": False,
    }


def _row_to_user(row: UserRow) -> UserPublic:
    return UserPublic(
        id=row.id,
        username=row.username,
        display_name=row.display_name,
        role=UserRole(row.role or "customer"),
        created_at=row.created_at,
    )


def register_user(payload: UserRegister) -> UserPublic:
    username = payload.username
    if get_user_by_username(username):
        raise HTTPException(status_code=400, detail="该账号已被注册")

    display_name = (payload.display_name or username).strip()
    user = UserPublic(
        id=f"usr-{uuid.uuid4().hex[:12]}",
        username=username,
        display_name=display_name,
        role=UserRole.customer,
        created_at=datetime.now(UTC),
    )
    password_hash = hash_password(payload.password)

    if is_db_enabled():
        with session_scope() as db:
            db.add(
                UserRow(
                    id=user.id,
                    username=user.username,
                    password_hash=password_hash,
                    display_name=user.display_name,
                    role=user.role.value,
                    wallet_balance=0.0,
                    credit_score=settings.credit_default_score,
                    refund_count=0,
                    created_at=user.created_at,
                )
            )
    else:
        users = _load_users_json()
        users.append(
            {
                "id": user.id,
                "username": user.username,
                "password_hash": password_hash,
                "display_name": user.display_name,
                "role": user.role.value,
                "created_at": user.created_at.isoformat(),
                **_default_wallet_fields(),
            }
        )
        _save_users_json(users)
    return user


def ensure_default_merchant() -> UserPublic | None:
    """创建平台默认商家账号（仅一个）；已存在时同步 .env 中的密码。"""
    username = settings.merchant_username.lower()
    existing = get_user_by_username(username)
    if existing:
        if existing.role != UserRole.merchant:
            raise RuntimeError(f"账号 {username} 已存在且非商家角色")
        sync_default_merchant_password()
        return existing

    user = UserPublic(
        id=f"usr-{uuid.uuid4().hex[:12]}",
        username=username,
        display_name=settings.merchant_display_name,
        role=UserRole.merchant,
        created_at=datetime.now(UTC),
    )
    password_hash = hash_password(settings.merchant_password)

    if is_db_enabled():
        with session_scope() as db:
            db.add(
                UserRow(
                    id=user.id,
                    username=user.username,
                    password_hash=password_hash,
                    display_name=user.display_name,
                    role=user.role.value,
                    wallet_balance=0.0,
                    credit_score=settings.credit_default_score,
                    refund_count=0,
                    created_at=user.created_at,
                )
            )
    else:
        users = _load_users_json()
        users.append(
            {
                "id": user.id,
                "username": user.username,
                "password_hash": password_hash,
                "display_name": user.display_name,
                "role": user.role.value,
                "created_at": user.created_at.isoformat(),
                **_default_wallet_fields(),
            }
        )
        _save_users_json(users)
    return user


def sync_default_merchant_password() -> bool:
    """将默认商家账号密码更新为当前 MERCHANT_PASSWORD（.env）。"""
    username = settings.merchant_username.lower()
    password_hash = hash_password(settings.merchant_password)

    if is_db_enabled():
        with session_scope() as db:
            row = db.scalar(select(UserRow).where(UserRow.username == username))
            if row is None or row.role != UserRole.merchant.value:
                return False
            row.password_hash = password_hash
            return True

    users = _load_users_json()
    updated = False
    for item in users:
        if (
            item.get("username") == username
            and item.get("role") == UserRole.merchant.value
        ):
            item["password_hash"] = password_hash
            updated = True
            break
    if updated:
        _save_users_json(users)
    return updated


def authenticate_user(username: str, password: str) -> UserPublic | None:
    username = username.lower()
    if is_db_enabled():
        with session_scope() as db:
            row = db.scalar(select(UserRow).where(UserRow.username == username))
            if row is not None:
                if not verify_password(password, row.password_hash):
                    return None
                return _row_to_user(row)

    for item in _load_users_json():
        item_username = (
            item.get("username") or item.get("email", "").split("@")[0]
        ).lower()
        if item_username == username:
            if verify_password(password, item["password_hash"]):
                return _json_to_user(item)
            return None
    return None


def get_user_by_id(user_id: str) -> UserPublic | None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is not None:
                return _row_to_user(row)
    for item in _load_users_json():
        if item["id"] == user_id:
            return _json_to_user(item)
    return None


def get_user_by_username(username: str) -> UserPublic | None:
    username = username.lower()
    if is_db_enabled():
        with session_scope() as db:
            row = db.scalar(select(UserRow).where(UserRow.username == username))
            if row is not None:
                return _row_to_user(row)
    for item in _load_users_json():
        item_username = (
            item.get("username") or item.get("email", "").split("@")[0]
        ).lower()
        if item_username == username:
            return _json_to_user(item)
    return None


def _set_password_hash(user_id: str, password_hash: str) -> bool:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is None:
                return False
            row.password_hash = password_hash
            return True

    users = _load_users_json()
    for item in users:
        if item["id"] == user_id:
            item["password_hash"] = password_hash
            _save_users_json(users)
            return True
    return False


def update_password(user_id: str, new_password: str) -> None:
    if not _set_password_hash(user_id, hash_password(new_password)):
        raise HTTPException(status_code=404, detail="用户不存在")


def change_password(user_id: str, current_password: str, new_password: str) -> None:
    current_user = get_user_by_id(user_id)
    if current_user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    if authenticate_user(current_user.username, current_password) is None:
        raise HTTPException(status_code=400, detail="当前密码不正确")

    if current_password == new_password:
        raise HTTPException(status_code=400, detail="新密码不能与当前密码相同")

    update_password(user_id, new_password)


def is_blacklisted(user_id: str) -> bool:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            return bool(row.is_blacklisted) if row else False
    for item in _load_users_json():
        if item["id"] == user_id:
            return bool(item.get("is_blacklisted", False))
    return False


def is_blacklisted_by_username(username: str) -> bool:
    user = get_user_by_username(username)
    return is_blacklisted(user.id) if user else False


def set_blacklisted(user_id: str, blacklisted: bool) -> UserPublic:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is None:
                raise HTTPException(status_code=404, detail="用户不存在")
            if row.role == UserRole.merchant.value:
                raise HTTPException(status_code=400, detail="不能拉黑商家账号")
            row.is_blacklisted = blacklisted
            return _row_to_user(row)

    users = _load_users_json()
    for item in users:
        if item["id"] == user_id:
            if item.get("role") == UserRole.merchant.value:
                raise HTTPException(status_code=400, detail="不能拉黑商家账号")
            item["is_blacklisted"] = blacklisted
            _save_users_json(users)
            return _json_to_user(item)
    raise HTTPException(status_code=404, detail="用户不存在")


def create_password_reset_token_for_username(username: str) -> str | None:
    user = get_user_by_username(username)
    if user is None:
        return None
    from app.core.security import create_password_reset_token

    return create_password_reset_token(user.id, user.username)


def reset_password_with_token(
    username: str,
    token: str,
    new_password: str,
) -> None:
    from app.core.security import decode_password_reset_token

    decoded = decode_password_reset_token(token)
    if decoded is None:
        raise HTTPException(status_code=400, detail="重置链接无效或已过期")

    user_id, token_username = decoded
    if token_username != username.lower():
        raise HTTPException(status_code=400, detail="重置链接与账号不匹配")

    user = get_user_by_id(user_id)
    if user is None or user.username.lower() != username.lower():
        raise HTTPException(status_code=400, detail="重置链接无效")

    update_password(user_id, new_password)
