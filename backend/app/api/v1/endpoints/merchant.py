from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_merchant, get_optional_user
from app.core.security import create_access_token
from app.schemas.chat_history import (
    ChatHistoryResponse,
    MerchantChatSessionSummary,
    MerchantMessageCreate,
)
from app.schemas.order import (
    FROZEN_ORDER_STATUSES,
    Order,
    OrderRefundResponse,
    ShipOrderRequest,
    UpdateShippingAddressRequest,
    order_status_key,
)
from app.schemas.user import MerchantStats, MessageResponse, TokenResponse, UserLogin, UserPublic, UserRole
from app.schemas.wallet import (
    MerchantWalletInfo,
    MerchantWithdrawRequest,
    MerchantWithdrawResponse,
)
from app.services import (
    ai_metrics_service,
    chat_history_service,
    order_service,
    product_service,
    user_service,
    wallet_service,
)
from app.api.v1.endpoints import merchant_knowledge

router = APIRouter()
router.include_router(merchant_knowledge.router)


@router.post("/login", response_model=TokenResponse)
def merchant_login(payload: UserLogin) -> TokenResponse:
    user = user_service.authenticate_user(payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user.role != UserRole.merchant:
        raise HTTPException(status_code=403, detail="非商家账号，请使用商城用户登录")
    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserPublic)
def merchant_me(
    merchant: UserPublic = Depends(get_current_merchant),
) -> UserPublic:
    return merchant


@router.get("/stats", response_model=MerchantStats)
def merchant_stats(
    merchant: UserPublic = Depends(get_current_merchant),
) -> MerchantStats:
    _ = merchant
    orders = order_service.list_all_orders()
    products = product_service.list_products()
    pending = sum(
        1 for o in orders if order_status_key(o.status) == "pending"
    )
    paid = sum(
        1
        for o in orders
        if order_status_key(o.status) in FROZEN_ORDER_STATUSES
    )
    completed = sum(
        1 for o in orders if order_status_key(o.status) == "completed"
    )
    return MerchantStats(
        total_orders=len(orders),
        pending_orders=pending,
        paid_orders=paid,
        completed_orders=completed,
        total_products=len(products),
        merchant_balance=wallet_service.get_merchant_wallet()["total_balance"],
        pending_handoffs=chat_history_service.count_pending_handoffs(),
        auto_intercept_count=ai_metrics_service.get_metrics()["auto_intercept_count"],
        auto_refund_count=ai_metrics_service.get_metrics()["auto_refund_count"],
    )


@router.get("/wallet", response_model=MerchantWalletInfo)
def merchant_wallet(
    merchant: UserPublic = Depends(get_current_merchant),
) -> MerchantWalletInfo:
    _ = merchant
    data = wallet_service.get_merchant_wallet()
    return MerchantWalletInfo(**data)


@router.post("/wallet/withdraw", response_model=MerchantWithdrawResponse)
def merchant_withdraw(
    payload: MerchantWithdrawRequest,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MerchantWithdrawResponse:
    _ = merchant
    wallet = wallet_service.withdraw_merchant(payload.amount)
    return MerchantWithdrawResponse(
        wallet=MerchantWalletInfo(**wallet),
        message=f"已提现 ¥{payload.amount:.2f}（模拟，已从可提现金额扣除）",
    )


@router.get("/orders", response_model=list[Order])
def merchant_list_orders(
    merchant: UserPublic = Depends(get_current_merchant),
) -> list[Order]:
    _ = merchant
    return order_service.list_all_orders()


@router.get("/orders/{order_id}", response_model=Order)
def merchant_get_order(
    order_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> Order:
    _ = merchant
    order = order_service.get_order(order_id, include_credit=True)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/orders/{order_id}/ship", response_model=Order)
def merchant_ship_order(
    order_id: str,
    payload: ShipOrderRequest,
    merchant: UserPublic = Depends(get_current_merchant),
) -> Order:
    _ = merchant
    return order_service.ship_order(order_id, payload.tracking_number)


@router.patch("/orders/{order_id}/shipping-address", response_model=Order)
def merchant_update_shipping_address(
    order_id: str,
    payload: UpdateShippingAddressRequest,
    merchant: UserPublic = Depends(get_current_merchant),
) -> Order:
    """商家手动批准并更新订单收货地址。"""
    _ = merchant
    return order_service.merchant_approve_shipping_address(
        order_id, payload.shipping_address
    )


@router.post("/orders/{order_id}/refund", response_model=OrderRefundResponse)
def merchant_refund_order(
    order_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> OrderRefundResponse:
    _ = merchant
    order, message = order_service.merchant_refund_order(order_id)
    return OrderRefundResponse(order=order, message=message)


@router.post("/orders/{order_id}/contact", response_model=MerchantChatSessionSummary)
def merchant_contact_buyer(
    order_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MerchantChatSessionSummary:
    _ = merchant
    return chat_history_service.resolve_session_for_order(order_id)


@router.get("/chats", response_model=list[MerchantChatSessionSummary])
def merchant_list_chats(
    merchant: UserPublic = Depends(get_current_merchant),
) -> list[MerchantChatSessionSummary]:
    _ = merchant
    return chat_history_service.list_sessions_for_merchant()


@router.get("/chats/{session_id}", response_model=ChatHistoryResponse)
def merchant_read_chat(
    session_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> ChatHistoryResponse:
    _ = merchant
    chat_history_service.mark_handoff_read(session_id)
    return chat_history_service.get_history(session_id)


@router.post("/chats/{session_id}/messages", response_model=ChatHistoryResponse)
def merchant_send_chat_message(
    session_id: str,
    payload: MerchantMessageCreate,
    merchant: UserPublic = Depends(get_current_merchant),
) -> ChatHistoryResponse:
    _ = merchant
    return chat_history_service.append_merchant_message(session_id, payload.content)


@router.post("/users/{user_id}/blacklist", response_model=MessageResponse)
def merchant_blacklist_user(
    user_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MessageResponse:
    _ = merchant
    user = user_service.set_blacklisted(user_id, True)
    return MessageResponse(message=f"已拉黑用户 {user.display_name}（{user.username}）")


@router.post("/users/{user_id}/unblacklist", response_model=MessageResponse)
def merchant_unblacklist_user(
    user_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MessageResponse:
    _ = merchant
    user = user_service.set_blacklisted(user_id, False)
    return MessageResponse(message=f"已解除拉黑：{user.display_name}（{user.username}）")
