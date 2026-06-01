import json
import logging
from pathlib import Path

from fastapi import HTTPException

logger = logging.getLogger(__name__)

from app.core.config import settings
from app.db.models import UserRow
from app.db.session import is_db_enabled, session_scope
from app.schemas.order import FROZEN_ORDER_STATUSES, order_status_key
from app.schemas.user import UserRole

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


def _json_get_user_item(user_id: str) -> dict:
    for item in _load_users_json():
        if item["id"] == user_id:
            return item
    raise HTTPException(status_code=404, detail="用户不存在")


def _json_update_wallet(user_id: str, balance: float) -> float:
    users = _load_users_json()
    for item in users:
        if item["id"] == user_id:
            item["wallet_balance"] = round(balance, 2)
            _save_users_json(users)
            return float(item["wallet_balance"])
    raise HTTPException(status_code=404, detail="用户不存在")


def _read_customer_wallet_db(user_id: str) -> tuple[float, int, int]:
    """在 session 内读取字段，避免 ORM 对象脱离会话后访问报错 500。"""
    with session_scope() as db:
        row = db.get(UserRow, user_id)
        if row is None:
            raise HTTPException(status_code=404, detail="用户不存在")
        return (
            float(row.wallet_balance or 0),
            int(row.credit_score or 100),
            int(row.refund_count or 0),
        )


def _read_merchant_withdrawable_db(merchant_id: str) -> float:
    with session_scope() as db:
        row = db.get(UserRow, merchant_id)
        if row is None:
            raise HTTPException(status_code=500, detail="商家账号不存在")
        return round(float(row.wallet_balance or 0), 2)


def _get_merchant_user_id() -> str:
    from app.services import user_service

    merchant = user_service.get_user_by_username(settings.merchant_username)
    if merchant is None:
        raise HTTPException(status_code=500, detail="商家账号未初始化")
    return merchant.id


def get_customer_wallet(user_id: str) -> tuple[float, int, int]:
    if is_db_enabled():
        try:
            return _read_customer_wallet_db(user_id)
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
        except Exception as exc:
            logger.warning("DB wallet read failed, try JSON: %s", exc)
    item = _json_get_user_item(user_id)
    return (
        float(item.get("wallet_balance", 0)),
        int(item.get("credit_score", 100)),
        int(item.get("refund_count", 0)),
    )


def get_customer_balance(user_id: str) -> float:
    return get_customer_wallet(user_id)[0]


def get_merchant_frozen_balance() -> float:
    """买家已付款但未确认收货的订单金额合计。"""
    from app.services import order_service

    orders = order_service.list_all_orders()
    total = 0.0
    for order in orders:
        if order_status_key(order.status) in FROZEN_ORDER_STATUSES:
            total += order.total_price
    return round(total, 2)


def get_merchant_wallet() -> dict[str, float]:
    merchant_id = _get_merchant_user_id()
    if is_db_enabled():
        withdrawable = _read_merchant_withdrawable_db(merchant_id)
    else:
        item = _json_get_user_item(merchant_id)
        withdrawable = round(float(item.get("wallet_balance", 0)), 2)
    frozen = get_merchant_frozen_balance()
    total = round(withdrawable + frozen, 2)
    return {
        "total_balance": total,
        "withdrawable_balance": withdrawable,
        "frozen_balance": frozen,
    }


def get_merchant_balance() -> float:
    return get_merchant_wallet()["total_balance"]


def withdraw_merchant(amount: float) -> dict[str, float]:
    amount = round(amount, 2)
    merchant_id = _get_merchant_user_id()
    if is_db_enabled():
        with session_scope() as db:
            db_row = db.get(UserRow, merchant_id)
            if db_row is None:
                raise HTTPException(status_code=500, detail="商家账号不存在")
            withdrawable = round(float(db_row.wallet_balance or 0), 2)
            if amount > withdrawable:
                raise HTTPException(
                    status_code=400,
                    detail=f"可提现金额不足，当前可提现 ¥{withdrawable:.2f}",
                )
            db_row.wallet_balance = round(withdrawable - amount, 2)
    else:
        item = _json_get_user_item(merchant_id)
        withdrawable = round(float(item.get("wallet_balance", 0)), 2)
        if amount > withdrawable:
            raise HTTPException(
                status_code=400,
                detail=f"可提现金额不足，当前可提现 ¥{withdrawable:.2f}",
            )
        _json_update_wallet(merchant_id, withdrawable - amount)
    return get_merchant_wallet()


def recharge_customer(user_id: str, amount: float) -> float:
    if is_db_enabled():
        try:
            with session_scope() as db:
                row = db.get(UserRow, user_id)
                if row is None:
                    raise HTTPException(status_code=404, detail="用户不存在")
                if row.role != UserRole.customer.value:
                    raise HTTPException(status_code=404, detail="用户不存在")
                row.wallet_balance = round(float(row.wallet_balance or 0) + amount, 2)
                return float(row.wallet_balance)
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
        except Exception as exc:
            logger.warning("DB recharge failed, try JSON: %s", exc)
    item = _json_get_user_item(user_id)
    if item.get("role", "customer") != UserRole.customer.value:
        raise HTTPException(status_code=404, detail="用户不存在")
    new_balance = round(float(item.get("wallet_balance", 0)) + amount, 2)
    return _json_update_wallet(user_id, new_balance)


def deduct_customer(user_id: str, amount: float) -> float:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is None:
                raise HTTPException(status_code=404, detail="用户不存在")
            balance = float(row.wallet_balance or 0)
            if balance < amount:
                raise HTTPException(
                    status_code=400,
                    detail=f"余额不足，当前余额 ¥{balance:.2f}，需支付 ¥{amount:.2f}",
                )
            row.wallet_balance = round(balance - amount, 2)
            return float(row.wallet_balance)
    item = _json_get_user_item(user_id)
    balance = float(item.get("wallet_balance", 0))
    if balance < amount:
        raise HTTPException(
            status_code=400,
            detail=f"余额不足，当前余额 ¥{balance:.2f}，需支付 ¥{amount:.2f}",
        )
    return _json_update_wallet(user_id, round(balance - amount, 2))


def credit_customer(user_id: str, amount: float) -> float:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(UserRow, user_id)
            if row is None:
                raise HTTPException(status_code=404, detail="用户不存在")
            row.wallet_balance = round(float(row.wallet_balance or 0) + amount, 2)
            return float(row.wallet_balance)
    item = _json_get_user_item(user_id)
    new_balance = round(float(item.get("wallet_balance", 0)) + amount, 2)
    return _json_update_wallet(user_id, new_balance)


def credit_merchant_withdrawable(amount: float) -> float:
    """确认收货后：冻结款转为可提现余额。"""
    merchant_id = _get_merchant_user_id()
    if is_db_enabled():
        with session_scope() as db:
            db_row = db.get(UserRow, merchant_id)
            if db_row is None:
                raise HTTPException(status_code=500, detail="商家账号不存在")
            db_row.wallet_balance = round(float(db_row.wallet_balance or 0) + amount, 2)
            return float(db_row.wallet_balance)
    item = _json_get_user_item(merchant_id)
    new_balance = round(float(item.get("wallet_balance", 0)) + amount, 2)
    return _json_update_wallet(merchant_id, new_balance)


def deduct_merchant_withdrawable(amount: float) -> float:
    """从可提现余额扣款（如已完成订单退款）。"""
    merchant_id = _get_merchant_user_id()
    if is_db_enabled():
        with session_scope() as db:
            db_row = db.get(UserRow, merchant_id)
            if db_row is None:
                raise HTTPException(status_code=500, detail="商家账号不存在")
            balance = float(db_row.wallet_balance or 0)
            if balance < amount:
                raise HTTPException(
                    status_code=400, detail="商家可提现余额不足，无法完成退款回退"
                )
            db_row.wallet_balance = round(balance - amount, 2)
            return float(db_row.wallet_balance)
    item = _json_get_user_item(merchant_id)
    balance = float(item.get("wallet_balance", 0))
    if balance < amount:
        raise HTTPException(status_code=400, detail="商家可提现余额不足，无法完成退款回退")
    return _json_update_wallet(merchant_id, round(balance - amount, 2))
