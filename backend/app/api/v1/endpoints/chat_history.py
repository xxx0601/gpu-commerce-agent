from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_optional_user
from app.schemas.chat_history import (
    ChatHistoryResponse,
    ChatHistorySave,
    ChatSessionMetaResponse,
)
from app.schemas.user import UserPublic
from app.services import chat_history_service

router = APIRouter()


def _ensure_session_access(session_id: str, user: UserPublic | None) -> None:
    if not session_id.startswith("buyer-"):
        return
    if user is None:
        raise HTTPException(status_code=401, detail="需要登录后查看该会话")
    expected = chat_history_service.buyer_session_id(user.id)
    if session_id != expected:
        raise HTTPException(status_code=403, detail="无权访问该会话")


@router.get("/{session_id}/meta", response_model=ChatSessionMetaResponse)
def read_chat_session_meta(
    session_id: str,
    current_user: UserPublic | None = Depends(get_optional_user),
) -> ChatSessionMetaResponse:
    _ensure_session_access(session_id, current_user)
    return chat_history_service.get_session_meta(session_id)


@router.get("/{session_id}", response_model=ChatHistoryResponse)
def read_chat_history(
    session_id: str,
    current_user: UserPublic | None = Depends(get_optional_user),
) -> ChatHistoryResponse:
    _ensure_session_access(session_id, current_user)
    return chat_history_service.get_history(session_id)


@router.put("/{session_id}", response_model=ChatHistoryResponse)
def save_chat_history(
    session_id: str,
    payload: ChatHistorySave,
    current_user: UserPublic | None = Depends(get_optional_user),
) -> ChatHistoryResponse:
    _ensure_session_access(session_id, current_user)
    user_id = current_user.id if current_user else None
    return chat_history_service.save_history(
        session_id, payload.messages, user_id=user_id
    )
