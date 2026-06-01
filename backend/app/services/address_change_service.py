"""付款后、确认收货前：AI 自动联系快递拦截并更新收货地址。"""

import re
from dataclasses import dataclass

from fastapi import HTTPException
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_llm
from app.services.address_validation import (
    address_change_format_guide,
    addresses_equivalent,
    format_validation_message,
    is_reference_only_message,
    looks_like_physical_address,
    validate_address_change_format,
)
from app.schemas.chat_history import ChatPaymentAction
from app.schemas.order import Order, order_status_key
from app.schemas.user import UserPublic
from app.services import ai_metrics_service, order_service
from app.services.shipping_kb_review import (
    review_address_with_merchant_kb,
    sanitize_customer_text,
)

_ELIGIBLE_STATUSES = frozenset({"paid", "shipped"})

_ORDER_ID_RE = re.compile(r"ord-[a-f0-9]{8,}", re.IGNORECASE)


@dataclass
class AddressChangeResult:
    message: str
    order_id: str | None = None
    success: bool = False
    payment_action: ChatPaymentAction | None = None
    pending_payment: bool = False


def _extract_order_id_from_text(text: str) -> str | None:
    match = _ORDER_ID_RE.search(text)
    return match.group(0).lower() if match else None


def _find_eligible_order(
    user: UserPublic,
    order_id_hint: str | None,
) -> Order | None:
    orders = order_service.list_orders_for_user(user)
    eligible = [
        o for o in orders if order_status_key(o.status) in ("paid", "shipped")
    ]
    if not eligible:
        return None

    if order_id_hint:
        hint = order_id_hint.strip().lower()
        for o in eligible:
            if o.id.lower() == hint:
                return o

    return max(eligible, key=lambda o: o.created_at)


def _extract_new_address(message: str, old_address: str | None) -> str | None:
    if is_reference_only_message(message):
        return None

    llm = get_llm()
    system = SystemMessage(
        content=(
            "你从用户消息中提取「新的完整收货地址」。"
            "只输出新地址文本，不要解释。\n"
            "规则：\n"
            "- 用户只说「该地址/这个地址」等指代语、未写出具体省市区门牌电话时，输出 NONE\n"
            "- 禁止把「原地址」照抄当作新地址输出\n"
            "- 若用户未提供可识别的新地址，只输出 NONE"
        )
    )
    user = HumanMessage(
        content=(
            f"原地址：{old_address or '（无）'}\n"
            f"用户说：{message}"
        )
    )
    result = llm.invoke([system, user])
    text = (result.content or "").strip()
    if not text or text.upper() == "NONE":
        return None
    if len(text) < 5:
        return None
    if addresses_equivalent(text, old_address):
        return None
    return text[:500]


def _prompt_for_new_address(order_id: str) -> str:
    return (
        f"已识别订单 {order_id}。您尚未提供【新的】收货地址，或地址与当前订单相同。\n\n"
        f"{address_change_format_guide()}\n\n"
        "请在本条消息中直接粘贴完整新地址，不要只写「该地址」。"
    )


def _validate_new_address_for_change(
    new_address: str,
    old_address: str | None,
) -> str | None:
    """格式与重复校验（不含知识库）。"""
    if addresses_equivalent(new_address, old_address):
        return (
            "新地址与订单当前收货地址相同，无需重复提交。\n\n"
            + address_change_format_guide()
        )
    ok, detail = validate_address_change_format(new_address)
    if not ok:
        return format_validation_message(detail)
    return None


def _build_success_message(order: Order, new_address: str) -> str:
    status_note = (
        "您的包裹尚未签收，我们已按未收货处理。"
        if order_status_key(order.status) == "paid"
        else "物流在途，我们已按拦截改址处理。"
    )
    return (
        f"{status_note}\n\n"
        f"【AI 客服已自动处理】\n"
        f"1. 已联系合作快递公司，对订单 {order.id} 发起物流拦截。\n"
        f"2. 已将您提供的新收货地址同步给快递公司：\n"
        f"   {new_address}\n"
        f"3. 原地址：{order.shipping_address or '（下单时未记录）'}\n\n"
        "请留意后续短信/站内通知。如有疑问可输入「转人工」联系商家客服。"
    )


def _build_fee_pending_message(
    order: Order,
    new_address: str,
    amount: float,
    reason: str,
) -> str:
    detail = sanitize_customer_text(reason) or "新收货地址需补运费差价"
    return (
        f"已识别订单 {order.id} 的新收货地址。\n"
        f"新地址：{new_address}\n\n"
        f"{detail}\n"
        f"需补运费差价 ¥{amount:.2f} 后，系统将自动完成快递拦截与改址。\n\n"
        "请点击下方【立即补运费】完成转账（从账户余额扣款）。"
        "余额不足可先充值后再支付。"
    )


def _finalize_address_change(
    order_id: str,
    new_address: str,
    session_id: str | None,
) -> Order:
    updated = order_service.update_shipping_address(order_id, new_address)
    if session_id:
        from app.services import chat_history_service

        chat_history_service.mark_address_change_completed(
            session_id, updated.id, new_address
        )
    ai_metrics_service.increment_auto_intercept()
    return updated


def pay_pending_address_surcharge(
    user: UserPublic,
    order_id: str,
    session_id: str,
) -> AddressChangeResult:
    from app.services import chat_history_service, wallet_service

    meta = chat_history_service.get_session_meta(session_id)
    payment = meta.pending_address_payment
    if payment is None or payment.order_id.lower() != order_id.lower():
        raise HTTPException(status_code=400, detail="当前会话没有待支付的改址补运费")

    new_address = chat_history_service.get_pending_address_text(session_id)
    if not new_address:
        raise HTTPException(status_code=400, detail="改址信息已失效，请重新向 AI 提供新地址")

    amount = round(float(payment.amount), 2)
    wallet_service.deduct_customer(user.id, amount)
    wallet_service.credit_merchant_withdrawable(amount)

    order = order_service.get_order(order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status_code=404, detail="订单不存在")
    if order_status_key(order.status) not in _ELIGIBLE_STATUSES:
        raise HTTPException(status_code=400, detail="订单状态已变更，无法完成改址")

    balance = wallet_service.get_customer_balance(user.id)
    chat_history_service.clear_pending_address_order_id(session_id)

    # 付款后补运费（地址未改，仅付差价）
    if addresses_equivalent(new_address, order.shipping_address):
        chat_history_service.clear_address_surcharge_pending(session_id)
        return AddressChangeResult(
            message=(
                f"已支付补运费 ¥{amount:.2f}，当前余额 ¥{balance:.2f}。\n"
                f"订单 {order.id} 将按原收货地址安排发货，请留意物流通知。"
            ),
            order_id=order.id,
            success=True,
        )

    updated = _finalize_address_change(order_id, new_address, session_id)
    return AddressChangeResult(
        message=(
            f"{_build_success_message(updated, new_address)}\n\n"
            f"已扣除补运费 ¥{amount:.2f}，当前余额 ¥{balance:.2f}。"
        ),
        order_id=updated.id,
        success=True,
    )


def process_address_change(
    message: str,
    user: UserPublic | None,
    order_id: str | None = None,
    session_id: str | None = None,
) -> AddressChangeResult:
    from app.services import chat_history_service

    text = message.strip()
    if not user:
        return AddressChangeResult(
            message=(
                "修改收货地址需要登录您的商城账号，以便定位订单。"
                "请登录后说明要改哪笔订单的新地址，或附上订单号。"
            ),
            success=False,
        )

    pending = (
        chat_history_service.get_pending_address_order_id(session_id)
        if session_id
        else None
    )
    hint = (
        order_id
        or _extract_order_id_from_text(text)
        or pending
        or ""
    ).strip() or None
    order = _find_eligible_order(user, hint)
    if order is None:
        if session_id:
            chat_history_service.clear_pending_address_order_id(session_id)
        return AddressChangeResult(
            message=(
                "未找到可改址的订单。仅支持「已付款待发货」或「已发货待收货」、"
                "且您尚未确认收货的订单。\n"
                "请确认已登录正确账号，或在消息中附上订单号（ord- 开头）。"
            ),
            success=False,
        )

    if is_reference_only_message(text):
        if session_id:
            chat_history_service.set_pending_address_order_id(session_id, order.id)
        return AddressChangeResult(
            message=_prompt_for_new_address(order.id),
            order_id=order.id,
            success=False,
        )

    new_address: str | None = None
    if looks_like_physical_address(text):
        new_address = text.strip()[:500]
    if not new_address:
        new_address = _extract_new_address(text, order.shipping_address)
    if not new_address:
        if session_id:
            chat_history_service.set_pending_address_order_id(session_id, order.id)
        return AddressChangeResult(
            message=_prompt_for_new_address(order.id),
            order_id=order.id,
            success=False,
        )

    validation_err = _validate_new_address_for_change(
        new_address, order.shipping_address
    )
    if validation_err:
        if session_id:
            chat_history_service.set_pending_address_order_id(session_id, order.id)
        return AddressChangeResult(
            message=validation_err,
            order_id=order.id,
            success=False,
        )

    kb_verdict = review_address_with_merchant_kb(new_address)
    if not kb_verdict.can_ship:
        reason = sanitize_customer_text(
            kb_verdict.no_ship_reason or "该地区无法配送"
        )
        if session_id:
            chat_history_service.set_pending_address_order_id(session_id, order.id)
        return AddressChangeResult(
            message=(
                f"新地址无法配送：{reason or '该地区无法配送'}\n"
                "建议更换可配送地址，或输入「转人工」申请退款。"
            ),
            order_id=order.id,
            success=False,
        )

    if kb_verdict.requires_surcharge:
        if not session_id:
            return AddressChangeResult(
                message=(
                    "新地址需补运费，请在商城页面右下角"
                    "「AI 助手」聊天窗口内完成改址与补运费支付。"
                ),
                order_id=order.id,
                success=False,
            )
        chat_history_service.set_address_change_pending_fee(
            session_id,
            order.id,
            new_address,
            verdict.surcharge_amount,
            verdict.surcharge_reason,
        )
        action = ChatPaymentAction(
            type="address_surcharge",
            order_id=order.id,
            amount=kb_verdict.surcharge_amount,
            reason=sanitize_customer_text(kb_verdict.surcharge_reason)
            or "偏远地区需补运费",
        )
        return AddressChangeResult(
            message=_build_fee_pending_message(
                order,
                new_address,
                kb_verdict.surcharge_amount,
                kb_verdict.surcharge_reason,
            ),
            order_id=order.id,
            success=False,
            pending_payment=True,
            payment_action=action,
        )

    try:
        updated = _finalize_address_change(order.id, new_address, session_id)
    except HTTPException as exc:
        return AddressChangeResult(
            message=str(exc.detail),
            order_id=order.id,
            success=False,
        )

    return AddressChangeResult(
        message=_build_success_message(updated, new_address),
        order_id=updated.id,
        success=True,
    )
