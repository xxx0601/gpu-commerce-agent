import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import or_, select

from app.db.models import OrderRow, UserRow
from app.db.session import is_db_enabled, session_scope
from app.schemas.order import Order, OrderCreate, OrderStatus
from app.schemas.user import UserPublic
from app.services import credit_service, wallet_service

_ORDERS_FILE = Path(__file__).resolve().parent.parent / "data" / "orders.json"


def _ensure_file() -> None:
    if not _ORDERS_FILE.exists():
        _ORDERS_FILE.write_text("[]", encoding="utf-8")


def _load_orders_json() -> list[Order]:
    _ensure_file()
    with _ORDERS_FILE.open(encoding="utf-8") as f:
        raw = json.load(f)
    return [Order.model_validate(item) for item in raw]


def _save_orders_json(orders: list[Order]) -> None:
    _ensure_file()
    data = [o.model_dump(mode="json") for o in orders]
    with _ORDERS_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _normalize_status_value(status: str) -> str:
    return "paid" if status == "confirmed" else status


def _credit_for_order(order: Order) -> int | None:
    if not order.user_id:
        return credit_service.get_credit_score_by_username(order.customer_username)
    return credit_service.get_credit_score(order.user_id)


def _row_to_order(row: OrderRow, include_credit: bool = False) -> Order:
    status = OrderStatus(_normalize_status_value(row.status))
    order = Order(
        id=row.id,
        user_id=row.user_id,
        product_id=row.product_id,
        product_name=row.product_name,
        quantity=row.quantity,
        unit_price=row.unit_price,
        total_price=row.total_price,
        currency=row.currency,
        customer_name=row.customer_name,
        customer_username=row.customer_email,
        recipient_phone=row.recipient_phone,
        shipping_address=row.shipping_address,
        status=status,
        tracking_number=row.tracking_number,
        shipped_at=row.shipped_at,
        created_at=row.created_at,
    )
    if include_credit:
        order.customer_credit_score = _credit_for_order(order)
    return order


def _user_owns_order(order: Order, user: UserPublic) -> bool:
    if order.user_id:
        return order.user_id == user.id
    stored = order.customer_username.lower()
    return stored == user.username.lower()


def ensure_order_access(order: Order, user: UserPublic) -> None:
    if not _user_owns_order(order, user):
        raise HTTPException(status_code=403, detail="无权访问该订单")


def create_order(payload: OrderCreate, user: UserPublic) -> Order:
    from app.services import product_service

    product = product_service.get_product(payload.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    customer_name = (payload.customer_name or user.display_name).strip()
    recipient_phone = payload.recipient_phone.strip()
    shipping_address = payload.shipping_address.strip()
    customer_username = user.username.lower()
    total = round(product.price * payload.quantity, 2)
    order = Order(
        id=f"ord-{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        product_id=product.id,
        product_name=product.name,
        quantity=payload.quantity,
        unit_price=product.price,
        total_price=total,
        currency=product.currency,
        customer_name=customer_name,
        customer_username=customer_username,
        recipient_phone=recipient_phone,
        shipping_address=shipping_address,
        status=OrderStatus.pending,
        created_at=datetime.now(UTC),
    )

    if is_db_enabled():
        with session_scope() as db:
            db.add(
                OrderRow(
                    id=order.id,
                    user_id=order.user_id,
                    product_id=order.product_id,
                    product_name=order.product_name,
                    quantity=order.quantity,
                    unit_price=order.unit_price,
                    total_price=order.total_price,
                    currency=order.currency,
                    customer_name=order.customer_name,
                    customer_email=order.customer_username,
                    recipient_phone=order.recipient_phone,
                    shipping_address=order.shipping_address,
                    status=order.status.value,
                    created_at=order.created_at,
                )
            )
    else:
        orders = _load_orders_json()
        orders.append(order)
        _save_orders_json(orders)
    return order


def list_all_orders() -> list[Order]:
    if is_db_enabled():
        with session_scope() as db:
            rows = db.scalars(
                select(OrderRow).order_by(OrderRow.created_at.desc())
            ).all()
            return [_row_to_order(row, include_credit=True) for row in rows]
    return sorted(_load_orders_json(), key=lambda o: o.created_at, reverse=True)


def list_orders_for_user(user: UserPublic) -> list[Order]:
    username = user.username.lower()
    if is_db_enabled():
        with session_scope() as db:
            rows = db.scalars(
                select(OrderRow)
                .where(
                    or_(
                        OrderRow.user_id == user.id,
                        (OrderRow.user_id.is_(None))
                        & (OrderRow.customer_email == username),
                    )
                )
                .order_by(OrderRow.created_at.desc())
            ).all()
            return [_row_to_order(row) for row in rows]
    orders = _load_orders_json()
    filtered = [o for o in orders if _user_owns_order(o, user)]
    return sorted(filtered, key=lambda o: o.created_at, reverse=True)


def get_order(order_id: str, include_credit: bool = False) -> Order | None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            return _row_to_order(row, include_credit=include_credit) if row else None
    for order in _load_orders_json():
        if order.id == order_id:
            return order
    return None


def get_order_for_user(order_id: str, user: UserPublic) -> Order:
    order = get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    ensure_order_access(order, user)
    return order


def _resolve_user_id_for_order(order: Order) -> str | None:
    if order.user_id:
        return order.user_id
    from app.services import user_service

    user = user_service.get_user_by_username(order.customer_username)
    return user.id if user else None


def process_refund(order_id: str, customer_username: str, *, record_auto_refund: bool = False) -> str:
    order = get_order(order_id)
    if order is None:
        return f"订单 {order_id} 不存在"
    if order.customer_username.lower() != customer_username.lower():
        return "账号与订单不匹配，拒绝退款"
    if order.status == OrderStatus.refunded:
        return f"订单 {order_id} 已退款，无需重复处理"
    if order.status == OrderStatus.cancelled:
        return f"订单 {order_id} 已取消"
    if order.status == OrderStatus.pending:
        return f"订单 {order_id} 尚未支付，无法退款"

    user_id = _resolve_user_id_for_order(order)
    amount = order.total_price

    if user_id:
        if order.status == OrderStatus.completed:
            wallet_service.deduct_merchant_withdrawable(amount)
        if order.status in (OrderStatus.paid, OrderStatus.shipped, OrderStatus.completed):
            wallet_service.credit_customer(user_id, amount)
        credit_service.apply_refund_penalty(user_id)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            if row is None:
                return f"订单 {order_id} 不存在"
            row.status = OrderStatus.refunded.value
    else:
        orders = _load_orders_json()
        for i, o in enumerate(orders):
            if o.id == order_id:
                orders[i] = o.model_copy(update={"status": OrderStatus.refunded})
                _save_orders_json(orders)
                break

    if record_auto_refund:
        from app.services import ai_metrics_service

        ai_metrics_service.increment_auto_refund()

    return f"订单 {order_id} 已成功退款，金额 ¥{amount:.2f} 已退回买家钱包。"


def merchant_refund_order(order_id: str) -> tuple[Order, str]:
    """商家代为退款：退回买家钱包并更新订单状态。"""
    order = get_order(order_id, include_credit=True)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    msg = process_refund(order_id, order.customer_username)
    if "已成功退款" not in msg:
        raise HTTPException(status_code=400, detail=msg)

    updated = get_order(order_id, include_credit=True)
    if updated is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return updated, msg


def confirm_payment(order_id: str, user: UserPublic) -> Order:
    """余额支付：待支付 → 已支付（待发货）"""
    order = get_order_for_user(order_id, user)
    if order.status in (OrderStatus.paid, OrderStatus.completed):
        return order
    if order.status != OrderStatus.pending:
        raise HTTPException(
            status_code=400,
            detail=f"当前状态无法支付: {order.status.value}",
        )

    wallet_service.deduct_customer(user.id, order.total_price)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            if row is None:
                raise HTTPException(status_code=404, detail="Order not found")
            row.status = OrderStatus.paid.value
    else:
        orders = _load_orders_json()
        for i, o in enumerate(orders):
            if o.id == order_id:
                orders[i] = o.model_copy(update={"status": OrderStatus.paid})
                _save_orders_json(orders)
                break

    updated = get_order(order_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Order not found")

    if updated.user_id:
        from app.services import post_payment_address_service, user_service

        buyer = user_service.get_user_by_id(updated.user_id)
        if buyer is not None:
            updated = post_payment_address_service.apply_post_payment_review(
                updated, buyer
            )

    return updated


def ship_order(order_id: str, tracking_number: str) -> Order:
    """商家发货：已支付 → 已发货"""
    tracking_number = tracking_number.strip()
    if not tracking_number:
        raise HTTPException(status_code=400, detail="请填写快递单号")

    order = get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != OrderStatus.paid:
        raise HTTPException(status_code=400, detail="仅「已支付待发货」订单可发货")

    shipped_at = datetime.now(UTC)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            if row is None:
                raise HTTPException(status_code=404, detail="Order not found")
            row.status = OrderStatus.shipped.value
            row.tracking_number = tracking_number
            row.shipped_at = shipped_at
    else:
        orders = _load_orders_json()
        for i, o in enumerate(orders):
            if o.id == order_id:
                orders[i] = o.model_copy(
                    update={
                        "status": OrderStatus.shipped,
                        "tracking_number": tracking_number,
                        "shipped_at": shipped_at,
                    }
                )
                _save_orders_json(orders)
                break

    updated = get_order(order_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return updated


def update_shipping_address(order_id: str, new_address: str) -> Order:
    """更新订单收货地址（改址 / 快递拦截场景）。"""
    from app.schemas.order import order_status_key

    new_address = new_address.strip()
    if len(new_address) < 5:
        raise HTTPException(status_code=400, detail="新地址过短，请填写完整收货地址")

    order = get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    status_key = order_status_key(order.status)
    if status_key not in ("paid", "shipped"):
        raise HTTPException(
            status_code=400,
            detail="仅「已付款待发货」或「已发货待收货」且未确认收货的订单可改址",
        )

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            if row is None:
                raise HTTPException(status_code=404, detail="Order not found")
            row.shipping_address = new_address
    else:
        orders = _load_orders_json()
        found = False
        for i, o in enumerate(orders):
            if o.id == order_id:
                orders[i] = o.model_copy(update={"shipping_address": new_address})
                found = True
                break
        if not found:
            raise HTTPException(status_code=404, detail="Order not found")
        _save_orders_json(orders)

    updated = get_order(order_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return updated


def merchant_approve_shipping_address(order_id: str, new_address: str) -> Order:
    """商家手动确认/更新订单收货地址（运输中改址，需含姓名与电话）。"""
    from app.services.address_validation import validate_address_change_format

    text = new_address.strip()
    ok, detail = validate_address_change_format(text)
    if not ok:
        raise HTTPException(
            status_code=400,
            detail=f"地址格式不规范：{detail or '请填写完整收货地址（含姓名与电话）'}",
        )

    updated = update_shipping_address(order_id, text)
    if updated.user_id:
        from app.services import chat_history_service

        session_id = chat_history_service.buyer_session_id(updated.user_id)
        chat_history_service.mark_address_change_completed(
            session_id, updated.id, text
        )
    return updated


def confirm_receipt(order_id: str, user: UserPublic) -> Order:
    """确认收货：已发货 → 已完成，款项打入商家钱包"""
    order = get_order_for_user(order_id, user)
    if order.status == OrderStatus.completed:
        return order
    if order.status != OrderStatus.shipped:
        raise HTTPException(
            status_code=400,
            detail="仅「已发货待收货」订单可确认收货",
        )

    wallet_service.credit_merchant_withdrawable(order.total_price)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(OrderRow, order_id)
            if row is None:
                raise HTTPException(status_code=404, detail="Order not found")
            row.status = OrderStatus.completed.value
    else:
        orders = _load_orders_json()
        for i, o in enumerate(orders):
            if o.id == order_id:
                orders[i] = o.model_copy(update={"status": OrderStatus.completed})
                _save_orders_json(orders)
                break

    updated = get_order(order_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return updated
