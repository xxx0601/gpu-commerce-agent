from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    auth,
    chat,
    chat_history,
    merchant,
    orders,
    products,
    rag,
    wallet,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(merchant.router, prefix="/merchant", tags=["merchant"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(
    chat_history.router, prefix="/chat/history", tags=["chat-history"]
)
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])
api_router.include_router(wallet.router, prefix="/wallet", tags=["wallet"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(rag.router, prefix="/rag", tags=["rag"])
