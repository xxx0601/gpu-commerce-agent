from pydantic import BaseModel, Field


class WalletInfo(BaseModel):
    balance: float


class RechargeRequest(BaseModel):
    amount: float = Field(gt=0, le=100000)


class RechargeResponse(BaseModel):
    balance: float
    message: str


class MerchantWalletInfo(BaseModel):
    total_balance: float
    withdrawable_balance: float
    frozen_balance: float


class MerchantWithdrawRequest(BaseModel):
    amount: float = Field(gt=0, le=1_000_000)


class MerchantWithdrawResponse(BaseModel):
    wallet: MerchantWalletInfo
    message: str
