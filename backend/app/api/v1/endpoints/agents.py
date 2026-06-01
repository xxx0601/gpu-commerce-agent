import asyncio
from functools import partial

from fastapi import APIRouter, Depends, HTTPException

from app.agents.orchestrator.graph import run_orchestrator
from app.agents.recommend.graph import run_recommend_agent
from app.agents.registry import registry
from app.api.deps import get_optional_user
from app.core.config import settings
from app.schemas.user import UserPublic
from app.services import recommend_service, refund_service, user_service
from app.schemas.chat_history import ChatPaymentAction
from app.schemas.agent import (
    OrchestrateRequest,
    OrchestrateResponse,
    RecommendRequest,
    RecommendResponse,
    RefundRequest,
    RefundResponse,
    ToolsRegistryResponse,
)

router = APIRouter()


def _ensure_api_key() -> None:
    if not settings.deepseek_api_key:
        raise HTTPException(
            status_code=503,
            detail="DeepSeek API key not configured",
        )


def _blocked_agent_message() -> str:
    return (
        "您的账号已被商家限制使用 AI 客服，无法继续自动回复。\n"
        "如有疑问，请通过其他渠道联系平台商家。"
    )


def _check_agent_allowed(
    customer_username: str | None, user: UserPublic | None
) -> str | None:
    username = customer_username or (user.username if user else None)
    if username and user_service.is_blacklisted_by_username(username):
        return _blocked_agent_message()
    return None


@router.post("/recommend", response_model=RecommendResponse)
async def recommend_gpu(
    payload: RecommendRequest,
    user: UserPublic | None = Depends(get_optional_user),
) -> RecommendResponse:
    blocked = _check_agent_allowed(None, user)
    if blocked:
        return RecommendResponse(message=blocked)

    if payload.budget and payload.purpose:
        loop = asyncio.get_event_loop()
        try:
            return await loop.run_in_executor(
                None,
                partial(
                    recommend_service.recommend_from_form,
                    payload.budget,
                    payload.purpose,
                    payload.brand or "不限",
                    payload.motherboard or "未填写",
                ),
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not payload.message or not payload.message.strip():
        raise HTTPException(
            status_code=400,
            detail="请填写预算与用途，或提供 message 文本",
        )

    _ensure_api_key()
    loop = asyncio.get_event_loop()
    try:
        message = await loop.run_in_executor(
            None,
            partial(run_recommend_agent, payload.message.strip()),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    products = recommend_service.extract_products_from_text(message)
    return RecommendResponse(
        message=message,
        products=recommend_service.to_product_items(products),
    )


@router.get("/tools", response_model=ToolsRegistryResponse)
def list_agent_tools() -> ToolsRegistryResponse:
    agents = registry.list_agents()
    tools = {name: [t.name for t in registry.get_tools(name)] for name in agents}
    return ToolsRegistryResponse(agents=agents, tools=tools)


@router.post("/orchestrate", response_model=OrchestrateResponse)
async def orchestrate(
    payload: OrchestrateRequest,
    user: UserPublic | None = Depends(get_optional_user),
) -> OrchestrateResponse:
    blocked = _check_agent_allowed(payload.customer_username, user)
    if blocked:
        return OrchestrateResponse(message=blocked, intent="general")

    _ensure_api_key()
    try:
        result = await run_orchestrator(
            payload.message,
            order_id=payload.order_id,
            customer_username=payload.customer_username,
            session_id=payload.session_id,
            user_id=user.id if user else None,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    payment_action = None
    raw_action = result.get("payment_action")
    if raw_action:
        payment_action = ChatPaymentAction.model_validate(raw_action)
    return OrchestrateResponse(
        message=result["message"],
        intent=result["intent"],
        payment_action=payment_action,
    )


@router.post("/refund", response_model=RefundResponse)
async def refund_order(
    payload: RefundRequest,
    user: UserPublic | None = Depends(get_optional_user),
) -> RefundResponse:
    _ensure_api_key()
    loop = asyncio.get_event_loop()
    try:
        return await loop.run_in_executor(
            None,
            partial(
                refund_service.process_refund_request,
                payload.order_id,
                payload.customer_username,
                payload.reason,
                payload.session_id,
            ),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
