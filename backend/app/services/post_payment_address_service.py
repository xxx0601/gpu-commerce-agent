"""买家付款成功后自动审核收货地址：不规范退款、不发货地区退款、偏远补运费。"""

from dataclasses import dataclass
from typing import Literal

from app.schemas.chat_history import ChatHistoryMessage, ChatPaymentAction
from app.schemas.order import Order, order_status_key
from app.schemas.user import UserPublic
from app.services import chat_history_service, order_service
from app.services.address_validation import (
    checkout_location_format_guide,
    validate_checkout_location,
)
from app.services.shipping_kb_review import (
    review_address_with_merchant_kb,
    sanitize_customer_text,
)

ReviewAction = Literal["ok", "invalid_format", "no_ship", "surcharge_required"]


@dataclass
class AddressReviewResult:
    action: ReviewAction
    message: str
    refund_reason: str | None = None
    surcharge_amount: float = 0.0
    surcharge_reason: str | None = None


def review_shipping_address(address: str | None) -> AddressReviewResult:
    if not address or not address.strip():
        return AddressReviewResult(
            action="invalid_format",
            message="",
            refund_reason="下单时未填写有效收货地址，格式不符合配送要求",
        )

    text = address.strip()
    ok, detail = validate_checkout_location(text)
    if not ok:
        return AddressReviewResult(
            action="invalid_format",
            message="",
            refund_reason=f"收货地址不规范：{detail or '信息不完整'}",
        )

    verdict = review_address_with_merchant_kb(text)

    if not verdict.can_ship:
        reason = sanitize_customer_text(
            verdict.no_ship_reason or "该地区不在商户配送范围，无法发货"
        )
        return AddressReviewResult(
            action="no_ship",
            message="",
            refund_reason=reason or "该地区不在商户配送范围，无法发货",
        )

    if verdict.requires_surcharge:
        reason = sanitize_customer_text(
            verdict.surcharge_reason or "收货地址所在地区需补运费差价"
        )
        return AddressReviewResult(
            action="surcharge_required",
            message="",
            surcharge_amount=verdict.surcharge_amount,
            surcharge_reason=reason or "收货地址所在地区需补运费差价",
        )

    return AddressReviewResult(action="ok", message="")


def _refund_message(order: Order, reason: str) -> str:
    return (
        f"【订单 {order.id} 地址审核未通过】\n"
        f"原因：{reason}\n\n"
        "系统已为您办理全额退款，款项已退回钱包余额。"
        "如需购买请重新下单并填写规范收货地址。\n\n"
        f"{checkout_location_format_guide()}"
    )


def _surcharge_message(order: Order, amount: float, reason: str) -> str:
    detail = sanitize_customer_text(reason) or "您的收货地址需补运费差价"
    return (
        f"【订单 {order.id} 付款成功】\n"
        f"您的收货地址：{order.shipping_address}\n\n"
        f"{detail}\n"
        f"需补运费差价 ¥{amount:.2f} 后商家才会安排发货。\n\n"
        "请点击下方【立即补运费】完成支付。支付前订单保持「已付款待发货」状态。"
    )


def apply_post_payment_review(order: Order, user: UserPublic) -> Order:
    """付款后审核地址；必要时自动退款或登记待补运费。"""
    if order_status_key(order.status) != "paid":
        return order

    addr = order.shipping_address
    review = review_shipping_address(addr)
    session_id = chat_history_service.buyer_session_id(user.id)

    chat_history_service.ensure_buyer_session_for_order(
        session_id,
        user_id=user.id,
        username=user.username,
        order_id=order.id,
    )

    if review.action == "invalid_format":
        reason = review.refund_reason or "收货地址格式不规范"
        order_service.process_refund(
            order.id,
            order.customer_username,
            record_auto_refund=True,
        )
        msg = _refund_message(order, reason)
        chat_history_service.append_assistant_message(session_id, msg)
        refreshed = order_service.get_order(order.id)
        return refreshed or order

    if review.action == "no_ship":
        reason = review.refund_reason or "该地区不支持配送"
        order_service.process_refund(
            order.id,
            order.customer_username,
            record_auto_refund=True,
        )
        msg = _refund_message(order, reason)
        chat_history_service.append_assistant_message(session_id, msg)
        refreshed = order_service.get_order(order.id)
        return refreshed or order

    if review.action == "surcharge_required" and addr:
        chat_history_service.set_address_change_pending_fee(
            session_id,
            order.id,
            addr,
            review.surcharge_amount,
            review.surcharge_reason or "偏远地区需补运费",
        )
        msg = _surcharge_message(
            order, review.surcharge_amount, review.surcharge_reason or ""
        )
        action = ChatPaymentAction(
            type="address_surcharge",
            order_id=order.id,
            amount=review.surcharge_amount,
            reason=sanitize_customer_text(review.surcharge_reason)
            or "偏远地区需补运费",
        )
        chat_history_service.append_assistant_message(
            session_id, msg, action=action
        )
        return order

    return order
