from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.user import UserPublic
from app.schemas.wallet import RechargeRequest, RechargeResponse, WalletInfo
from app.services import wallet_service

router = APIRouter()


@router.get("/me", response_model=WalletInfo)
def read_wallet(current_user: UserPublic = Depends(get_current_user)) -> WalletInfo:
    balance = wallet_service.get_customer_balance(current_user.id)
    return WalletInfo(balance=balance)


@router.post("/recharge", response_model=RechargeResponse)
def recharge_wallet(
    payload: RechargeRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> RechargeResponse:
    balance = wallet_service.recharge_customer(current_user.id, payload.amount)
    return RechargeResponse(
        balance=balance,
        message=f"已成功充值 ¥{payload.amount:.2f}，当前余额 ¥{balance:.2f}",
    )
