from datetime import datetime

from pydantic import BaseModel, Field


class ChatPaymentAction(BaseModel):
    type: str = "address_surcharge"
    order_id: str
    amount: float
    reason: str | None = None


class ChatHistoryMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant|merchant)$")
    content: str
    action: ChatPaymentAction | None = None


class ChatHistorySave(BaseModel):
    messages: list[ChatHistoryMessage]


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: list[ChatHistoryMessage]
    updated_at: datetime | None = None


class MerchantChatSessionSummary(BaseModel):
    session_id: str
    user_id: str | None
    username: str | None
    display_name: str | None
    credit_score: int | None
    message_count: int
    last_message: str | None
    updated_at: datetime | None
    needs_human: bool = False
    handoff_reason: str | None = None
    handoff_order_id: str | None = None
    merchant_unread: bool = False
    is_blacklisted: bool = False
    address_change_status: str | None = None
    address_change_order_id: str | None = None
    address_change_label: str | None = None


class ChatSessionMetaResponse(BaseModel):
    session_id: str
    address_change_status: str | None = None
    address_change_order_id: str | None = None
    pending_address_payment: ChatPaymentAction | None = None


class MerchantMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
