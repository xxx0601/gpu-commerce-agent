import json
from pathlib import Path

from sqlalchemy import select

from app.db.session import is_db_enabled, session_scope
from app.db.models import ProductRow
from app.schemas.product import Product

_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "products.json"


def _load_products_json() -> list[Product]:
    with _DATA_FILE.open(encoding="utf-8") as f:
        raw = json.load(f)
    return [Product.model_validate(item) for item in raw]


def list_products() -> list[Product]:
    if is_db_enabled():
        with session_scope() as db:
            rows = db.scalars(select(ProductRow).order_by(ProductRow.price.desc())).all()
            return [Product.model_validate(row) for row in rows]
    return _load_products_json()


def get_product(product_id: str) -> Product | None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ProductRow, product_id)
            return Product.model_validate(row) if row else None
    for product in _load_products_json():
        if product.id == product_id:
            return product
    return None
