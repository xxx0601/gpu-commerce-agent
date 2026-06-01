from fastapi import APIRouter, Depends

from app.api.deps import get_optional_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.user import UserPublic
from app.services import chat_service, user_service

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: UserPublic | None = Depends(get_optional_user),
) -> ChatResponse:
    if user and user_service.is_blacklisted(user.id):
        return ChatResponse(
            message=(
                "您的账号已被商家限制使用 AI 客服，无法继续自动回复。\n"
                "如有疑问，请通过其他渠道联系平台商家。"
            )
        )
    reply = await chat_service.complete_chat(request.messages)
    return ChatResponse(message=reply)
