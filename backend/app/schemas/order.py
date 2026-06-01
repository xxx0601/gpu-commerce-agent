from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OrderStatus(str, Enum):
    pending = "pending"
    paid = "paid"
    shipped = "shipped"
    completed = "completed"
    confirmed = "confirmed"  # 兼容旧数据，等同 paid
    cancelled = "cancelled"
    refunded = "refunded"


def order_status_key(status: OrderStatus | str) -> str:
    """将 OrderStatus 转为数据库/JSON 用的状态字符串。"""
    if isinstance(status, OrderStatus):
        return status.value
    return str(status)


FROZEN_ORDER_STATUSES = frozenset({"paid", "confirmed", "shipped"})


class ShipOrderRequest(BaseModel):
    tracking_number: str = Field(min_length=4, max_length=64)


class UpdateShippingAddressRequest(BaseModel):
    shipping_address: str = Field(min_length=5, max_length=500)


class OrderCreate(BaseModel):
    product_id: str
    quantity: int = Field(ge=1, le=10)
    customer_name: str | None = Field(default=None, max_length=100)
    recipient_phone: str = Field(min_length=11, max_length=20)
    shipping_address: str = Field(min_length=5, max_length=500)


class Order(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="before")
    @classmethod
    def map_legacy_customer_email(cls, data: object) -> object:
        if isinstance(data, dict) and "customer_username" not in data:
            legacy = data.get("customer_email")
            if legacy:
                text = str(legacy)
                data["customer_username"] = (
                    text.split("@", 1)[0].lower() if "@" in text else text.lower()
                )
        return data

    id: str
    user_id: str | None = None
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_price: float
    currency: str
    customer_name: str
    customer_username: str
    recipient_phone: str | None = None
    shipping_address: str | None = None
    status: OrderStatus
    tracking_number: str | None = None
    shipped_at: datetime | None = None
    customer_credit_score: int | None = None
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def normalize_status(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("status") == "confirmed":
            data["status"] = "paid"
        return data


class OrderRefundResponse(BaseModel):
    order: Order
    message: str
