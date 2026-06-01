from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.agent import AddressSurchargePayRequest, AddressSurchargePayResponse
from app.schemas.order import Order, OrderCreate
from app.schemas.user import UserPublic
from app.services import address_change_service, order_service

router = APIRouter()


@router.post("", response_model=Order, status_code=201)
def create_order(
    payload: OrderCreate,
    current_user: UserPublic = Depends(get_current_user),
) -> Order:
    return order_service.create_order(payload, current_user)


@router.get("", response_model=list[Order])
def read_orders(
    current_user: UserPublic = Depends(get_current_user),
) -> list[Order]:
    return order_service.list_orders_for_user(current_user)


@router.get("/{order_id}", response_model=Order)
def read_order(
    order_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> Order:
    return order_service.get_order_for_user(order_id, current_user)


@router.post("/{order_id}/pay", response_model=Order)
def pay_order(
    order_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> Order:
    """余额支付：待支付 → 已支付（待收货）"""
    return order_service.confirm_payment(order_id, current_user)


@router.post("/{order_id}/confirm-receipt", response_model=Order)
def confirm_receipt(
    order_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> Order:
    """确认收货：款项结算给商家"""
    return order_service.confirm_receipt(order_id, current_user)


@router.post("/{order_id}/address-surcharge/pay", response_model=AddressSurchargePayResponse)
def pay_address_surcharge(
    order_id: str,
    payload: AddressSurchargePayRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> AddressSurchargePayResponse:
    """改址偏远补运费：余额扣款后完成地址更新。"""
    from app.services import wallet_service

    result = address_change_service.pay_pending_address_surcharge(
        current_user,
        order_id,
        payload.session_id,
    )
    balance = wallet_service.get_customer_balance(current_user.id)
    return AddressSurchargePayResponse(
        message=result.message,
        balance=balance,
        order_id=result.order_id or order_id,
    )
