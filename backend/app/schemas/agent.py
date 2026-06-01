from pydantic import BaseModel, Field

from app.schemas.chat_history import ChatPaymentAction


class RecommendRequest(BaseModel):
    message: str | None = Field(default=None, max_length=4000)
    budget: str | None = Field(default=None, max_length=200)
    purpose: str | None = Field(default=None, max_length=500)
    brand: str | None = Field(default=None, max_length=100)
    motherboard: str | None = Field(default=None, max_length=200)


class RecommendProductItem(BaseModel):
    id: str
    name: str
    price: float
    brand: str


class RecommendResponse(BaseModel):
    message: str
    products: list[RecommendProductItem] = Field(default_factory=list)


class RefundRequest(BaseModel):
    order_id: str = Field(min_length=1)
    customer_username: str = Field(min_length=3, max_length=64)
    reason: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)


class RefundResponse(BaseModel):
    message: str
    escalated_to_human: bool = False
    agent_blocked: bool = False


class RagStatusResponse(BaseModel):
    document_count: int
    collection: str


class OrchestrateRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    order_id: str | None = None
    customer_username: str | None = None
    session_id: str | None = None


class AddressSurchargePayRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)


class AddressSurchargePayResponse(BaseModel):
    message: str
    balance: float
    order_id: str


class OrchestrateResponse(BaseModel):
    message: str
    intent: str
    payment_action: ChatPaymentAction | None = None


class ToolsRegistryResponse(BaseModel):
    agents: list[str]
    tools: dict[str, list[str]]
