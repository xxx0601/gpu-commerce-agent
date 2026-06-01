import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import OrderRow, ProductRow
from app.schemas.order import Order
from app.services import user_service

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def seed_products(db: Session) -> int:
    if db.execute(select(ProductRow.id).limit(1)).first():
        return db.query(ProductRow).count()

    raw = json.loads((_DATA_DIR / "products.json").read_text(encoding="utf-8"))
    for item in raw:
        db.merge(ProductRow(**item))
    db.commit()
    return len(raw)


def seed_orders_from_json(db: Session) -> int:
    orders_file = _DATA_DIR / "orders.json"
    if not orders_file.exists():
        return 0
    raw = json.loads(orders_file.read_text(encoding="utf-8"))
    count = 0
    for item in raw:
        order = Order.model_validate(item)
        if db.get(OrderRow, order.id):
            continue
        db.merge(
            OrderRow(
                id=order.id,
                product_id=order.product_id,
                product_name=order.product_name,
                quantity=order.quantity,
                unit_price=order.unit_price,
                total_price=order.total_price,
                currency=order.currency,
                customer_name=order.customer_name,
                customer_email=order.customer_username,
                status=order.status.value
                if hasattr(order.status, "value")
                else str(order.status),
                created_at=order.created_at,
            )
        )
        count += 1
    db.commit()
    return count


def run_seed(db: Session) -> dict[str, int]:
    products = seed_products(db)
    orders = seed_orders_from_json(db)
    merchant = user_service.ensure_default_merchant()
    result: dict[str, int] = {"products": products, "orders": orders}
    if merchant:
        result["merchant"] = 1
    return result
