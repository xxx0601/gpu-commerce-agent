import json
from pathlib import Path

from app.core.config import settings
from app.db.models import UserRow
from app.db.session import is_db_enabled, session_scope

_USERS_FILE = Path(__file__).resolve().parent.parent / "data" / "users.json"


def _load_users_json() -> list[dict]:
    if not _USERS_FILE.exists():
        return []
    return json.loads(_USERS_FILE.read_text(encoding="utf-8"))


def _save_users_json(users: list[dict]) -> None:
    _USERS_FILE.write_text(
        json.dumps(users, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_credit_score(user_id: str) -> int:
    from app.services import user_service

    user = user_service.get_user_by_id(user_id)
    if user is None:
        return 100

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            return int(row.credit_score or 100) if row else 100

    for item in _load_users_json():
        if item["id"] == user_id:
            return int(item.get("credit_score", 100))
    return 100


def get_credit_score_by_username(username: str) -> int:
    from app.services import user_service

    user = user_service.get_user_by_username(username)
    if user is None:
        return 100
    return get_credit_score(user.id)


def apply_refund_penalty(user_id: str) -> int:
    """退款成功后扣减信誉分。"""
    penalty = settings.credit_penalty_per_refund

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is None:
                return 100
            row.refund_count = int(row.refund_count or 0) + 1
            row.credit_score = max(0, int(row.credit_score or 100) - penalty)
            return row.credit_score

    users = _load_users_json()
    for item in users:
        if item["id"] == user_id:
            item["refund_count"] = int(item.get("refund_count", 0)) + 1
            item["credit_score"] = max(0, int(item.get("credit_score", 100)) - penalty)
            _save_users_json(users)
            return int(item["credit_score"])
    return 100


def credit_guidance_for_agent(score: int) -> str:
    if score >= 80:
        return f"信誉分 {score}（良好）：按常规退款政策审核。"
    if score >= 60:
        return f"信誉分 {score}（一般）：需更严格核实退款理由，理由不充分应拒绝。"
    return f"信誉分 {score}（较低）：原则上倾向拒绝，除非有充分证据（如商品严重质量问题）。"
