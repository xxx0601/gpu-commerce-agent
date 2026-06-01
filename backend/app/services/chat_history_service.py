import json
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

from app.db.models import ChatSessionRow, UserRow
from app.db.session import is_db_enabled, session_scope
from app.schemas.chat_history import (
    ChatHistoryMessage,
    ChatHistoryResponse,
    ChatPaymentAction,
    ChatSessionMetaResponse,
    MerchantChatSessionSummary,
)

_HISTORY_FILE = Path(__file__).resolve().parent.parent / "data" / "chat_sessions.json"


def buyer_session_id(user_id: str) -> str:
    return f"buyer-{user_id}"


def _load_json_store() -> dict[str, dict]:
    if not _HISTORY_FILE.exists():
        return {}
    return json.loads(_HISTORY_FILE.read_text(encoding="utf-8"))


def _save_json_store(data: dict[str, dict]) -> None:
    _HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    _HISTORY_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _default_json_entry() -> dict:
    return {
        "messages": [],
        "user_id": None,
        "needs_human": False,
        "handoff_reason": None,
        "handoff_order_id": None,
        "handoff_username": None,
        "merchant_unread": False,
        "pending_address_order_id": None,
        "address_change_status": None,
        "address_change_order_id": None,
        "address_change_new_address": None,
        "address_surcharge_amount": None,
        "address_surcharge_reason": None,
        "pending_address_text": None,
    }


def request_human_handoff(
    session_id: str,
    reason: str,
    order_id: str | None = None,
    customer_username: str | None = None,
    user_id: str | None = None,
) -> None:
    """登记人工客服工单，商家端会话列表会高亮提示。"""
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                row = ChatSessionRow(
                    id=session_id,
                    user_id=user_id,
                    messages=[],
                    needs_human=True,
                    handoff_reason=reason[:2000],
                    handoff_order_id=order_id,
                    handoff_username=customer_username,
                    merchant_unread=True,
                    updated_at=now,
                )
                db.add(row)
            else:
                row.needs_human = True
                row.handoff_reason = reason[:2000]
                row.handoff_order_id = order_id
                row.handoff_username = customer_username
                row.merchant_unread = True
                row.updated_at = now
                if user_id and not row.user_id:
                    row.user_id = user_id
    else:
        store = _load_json_store()
        entry = {**_default_json_entry(), **store.get(session_id, {})}
        entry.update(
            {
                "needs_human": True,
                "handoff_reason": reason[:2000],
                "handoff_order_id": order_id,
                "handoff_username": customer_username,
                "merchant_unread": True,
                "updated_at": now.isoformat(),
                "user_id": user_id or entry.get("user_id"),
            }
        )
        store[session_id] = entry
        _save_json_store(store)


def mark_handoff_read(session_id: str) -> None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is not None:
                row.merchant_unread = False
    else:
        store = _load_json_store()
        if session_id in store:
            store[session_id]["merchant_unread"] = False
            _save_json_store(store)


def get_pending_address_order_id(session_id: str | None) -> str | None:
    if not session_id:
        return None
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return None
            pending = row.pending_address_order_id
            return str(pending).strip() if pending else None
    store = _load_json_store()
    entry = store.get(session_id)
    if not entry:
        return None
    pending = entry.get("pending_address_order_id")
    return str(pending).strip() if pending else None


def set_pending_address_order_id(session_id: str, order_id: str) -> None:
    oid = order_id.strip()
    if not oid:
        return
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                row = ChatSessionRow(
                    id=session_id,
                    messages=[],
                    needs_human=False,
                    merchant_unread=False,
                    updated_at=now,
                )
                db.add(row)
            row.pending_address_order_id = oid
            row.updated_at = now
    else:
        store = _load_json_store()
        entry = {**_default_json_entry(), **store.get(session_id, {})}
        entry["pending_address_order_id"] = oid
        entry["updated_at"] = now.isoformat()
        store[session_id] = entry
        _save_json_store(store)


def clear_pending_address_order_id(session_id: str | None) -> None:
    if not session_id:
        return
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return
            row.pending_address_order_id = None
            row.updated_at = now
    else:
        store = _load_json_store()
        if session_id not in store:
            return
        entry = {**_default_json_entry(), **store[session_id]}
        entry["pending_address_order_id"] = None
        entry["updated_at"] = now.isoformat()
        store[session_id] = entry
        _save_json_store(store)


def clear_address_surcharge_pending(session_id: str) -> None:
    """清除待补运费状态（付款后补运费完成时）。"""
    _write_address_fields(
        session_id,
        address_change_status=None,
        address_change_order_id=None,
        address_change_new_address=None,
        address_surcharge_amount=None,
        address_surcharge_reason=None,
        pending_address_text=None,
        clear_pending_order=True,
    )


def ensure_buyer_session_for_order(
    session_id: str,
    *,
    user_id: str,
    username: str,
    order_id: str,
) -> None:
    _ensure_buyer_session(
        session_id,
        user_id=user_id,
        username=username,
        order_id=order_id,
    )


def append_assistant_message(
    session_id: str,
    content: str,
    action: ChatPaymentAction | None = None,
) -> None:
    text = content.strip()
    if not text:
        return
    history = get_history(session_id)
    user_id: str | None = None
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is not None:
                user_id = row.user_id
    else:
        entry = _load_json_store().get(session_id)
        if entry:
            user_id = entry.get("user_id")
    messages = [
        *history.messages,
        ChatHistoryMessage(role="assistant", content=text, action=action),
    ]
    save_history(session_id, messages, user_id=user_id)


def _address_change_label(status: str | None) -> str | None:
    if status == "completed":
        return "地址更改：已完成"
    if status == "pending_fee":
        return "地址更改：待买家补运费"
    return None


def _read_address_fields(entry: dict | ChatSessionRow) -> dict:
    if isinstance(entry, ChatSessionRow):
        return {
            "address_change_status": entry.address_change_status,
            "address_change_order_id": entry.address_change_order_id,
            "address_change_new_address": entry.address_change_new_address,
            "address_surcharge_amount": entry.address_surcharge_amount,
            "address_surcharge_reason": entry.address_surcharge_reason,
            "pending_address_text": entry.pending_address_text,
            "pending_address_order_id": entry.pending_address_order_id,
        }
    return {
        "address_change_status": entry.get("address_change_status"),
        "address_change_order_id": entry.get("address_change_order_id"),
        "address_change_new_address": entry.get("address_change_new_address"),
        "address_surcharge_amount": entry.get("address_surcharge_amount"),
        "address_surcharge_reason": entry.get("address_surcharge_reason"),
        "pending_address_text": entry.get("pending_address_text"),
        "pending_address_order_id": entry.get("pending_address_order_id"),
    }


def _write_address_fields(
    session_id: str,
    *,
    address_change_status: str | None = None,
    address_change_order_id: str | None = None,
    address_change_new_address: str | None = None,
    address_surcharge_amount: float | None = None,
    address_surcharge_reason: str | None = None,
    pending_address_text: str | None = None,
    pending_address_order_id: str | None = None,
    clear_pending_order: bool = False,
) -> None:
    now = datetime.now(UTC)
    updates = {
        "address_change_status": address_change_status,
        "address_change_order_id": address_change_order_id,
        "address_change_new_address": address_change_new_address,
        "address_surcharge_amount": address_surcharge_amount,
        "address_surcharge_reason": address_surcharge_reason,
        "pending_address_text": pending_address_text,
    }
    if pending_address_order_id is not None:
        updates["pending_address_order_id"] = pending_address_order_id
    if clear_pending_order:
        updates["pending_address_order_id"] = None

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                row = ChatSessionRow(
                    id=session_id,
                    messages=[],
                    needs_human=False,
                    merchant_unread=False,
                    updated_at=now,
                )
                db.add(row)
            for key, val in updates.items():
                if val is not None or key in (
                    "address_change_status",
                    "address_change_order_id",
                    "address_change_new_address",
                    "address_surcharge_amount",
                    "address_surcharge_reason",
                    "pending_address_text",
                    "pending_address_order_id",
                ):
                    setattr(row, key, val)
            row.updated_at = now
    else:
        store = _load_json_store()
        entry = {**_default_json_entry(), **store.get(session_id, {})}
        for key, val in updates.items():
            entry[key] = val
        if clear_pending_order:
            entry["pending_address_order_id"] = None
        entry["updated_at"] = now.isoformat()
        store[session_id] = entry
        _save_json_store(store)


def set_address_change_pending_fee(
    session_id: str,
    order_id: str,
    new_address: str,
    amount: float,
    reason: str,
) -> None:
    _write_address_fields(
        session_id,
        address_change_status="pending_fee",
        address_change_order_id=order_id,
        address_change_new_address=new_address[:200],
        address_surcharge_amount=round(amount, 2),
        address_surcharge_reason=reason[:500],
        pending_address_text=new_address[:500],
        pending_address_order_id=order_id,
    )


def mark_address_change_completed(
    session_id: str,
    order_id: str,
    new_address: str,
) -> None:
    _write_address_fields(
        session_id,
        address_change_status="completed",
        address_change_order_id=order_id,
        address_change_new_address=new_address[:200],
        address_surcharge_amount=None,
        address_surcharge_reason=None,
        pending_address_text=None,
        clear_pending_order=True,
    )


def get_session_meta(session_id: str) -> ChatSessionMetaResponse:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return ChatSessionMetaResponse(session_id=session_id)
            fields = _read_address_fields(row)
    else:
        store = _load_json_store()
        entry = store.get(session_id)
        if not entry:
            return ChatSessionMetaResponse(session_id=session_id)
        fields = _read_address_fields(entry)

    payment: ChatPaymentAction | None = None
    if fields.get("address_change_status") == "pending_fee":
        amount = fields.get("address_surcharge_amount")
        order_id = fields.get("address_change_order_id")
        if amount and order_id:
            payment = ChatPaymentAction(
                type="address_surcharge",
                order_id=str(order_id),
                amount=float(amount),
                reason=fields.get("address_surcharge_reason"),
            )
    return ChatSessionMetaResponse(
        session_id=session_id,
        address_change_status=fields.get("address_change_status"),
        address_change_order_id=fields.get("address_change_order_id"),
        pending_address_payment=payment,
    )


def get_pending_address_text(session_id: str) -> str | None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return None
            return (row.pending_address_text or row.address_change_new_address or "")[
                :500
            ] or None
    store = _load_json_store()
    entry = store.get(session_id)
    if not entry:
        return None
    text = entry.get("pending_address_text") or entry.get("address_change_new_address")
    return str(text)[:500] if text else None


def count_pending_handoffs() -> int:
    if is_db_enabled():
        with session_scope() as db:
            rows = db.scalars(
                select(ChatSessionRow).where(
                    ChatSessionRow.needs_human.is_(True),
                    ChatSessionRow.merchant_unread.is_(True),
                )
            ).all()
            return len(rows)
    store = _load_json_store()
    return sum(
        1
        for e in store.values()
        if e.get("needs_human") and e.get("merchant_unread")
    )


def save_history(
    session_id: str,
    messages: list[ChatHistoryMessage],
    user_id: str | None = None,
) -> ChatHistoryResponse:
    payload = [m.model_dump() for m in messages]
    now = datetime.now(UTC)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                row = ChatSessionRow(
                    id=session_id,
                    user_id=user_id,
                    messages=payload,
                    needs_human=False,
                    merchant_unread=False,
                    updated_at=now,
                )
                db.add(row)
            else:
                row.messages = payload
                row.updated_at = now
                if user_id and not row.user_id:
                    row.user_id = user_id
    else:
        store = _load_json_store()
        entry = {**_default_json_entry(), **store.get(session_id, {})}
        entry["messages"] = payload
        entry["updated_at"] = now.isoformat()
        entry["user_id"] = user_id or entry.get("user_id")
        store[session_id] = entry
        _save_json_store(store)

    return ChatHistoryResponse(session_id=session_id, messages=messages, updated_at=now)


def get_history(session_id: str) -> ChatHistoryResponse:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return ChatHistoryResponse(session_id=session_id, messages=[])
            messages = [ChatHistoryMessage.model_validate(m) for m in row.messages]
            return ChatHistoryResponse(
                session_id=session_id,
                messages=messages,
                updated_at=row.updated_at,
            )

    store = _load_json_store()
    entry = store.get(session_id)
    if not entry:
        return ChatHistoryResponse(session_id=session_id, messages=[])
    messages = [ChatHistoryMessage.model_validate(m) for m in entry.get("messages", [])]
    updated = entry.get("updated_at")
    updated_at = datetime.fromisoformat(updated) if updated else None
    return ChatHistoryResponse(
        session_id=session_id,
        messages=messages,
        updated_at=updated_at,
    )


def _find_latest_session_id(
    user_id: str | None, username: str | None
) -> str | None:
    """查找买家最近使用过的会话（兼容旧版随机 session_id）。"""
    username_key = (username or "").strip().lower()
    best_id: str | None = None
    best_updated: datetime | None = None

    def consider(sid: str, entry: dict | ChatSessionRow) -> None:
        nonlocal best_id, best_updated
        if isinstance(entry, ChatSessionRow):
            updated = entry.updated_at
            uid = entry.user_id
            uname = (entry.handoff_username or "").lower()
            msg_count = len(entry.messages or [])
        else:
            updated_raw = entry.get("updated_at")
            updated = (
                datetime.fromisoformat(updated_raw)
                if isinstance(updated_raw, str)
                else updated_raw
            )
            uid = entry.get("user_id")
            uname = (entry.get("handoff_username") or "").lower()
            msg_count = len(entry.get("messages") or [])

        if msg_count == 0 and sid.startswith("sess-"):
            return
        matched = (user_id and uid == user_id) or (
            username_key and uname == username_key
        )
        if not matched:
            return
        if best_updated is None or (updated and updated > best_updated):
            best_id = sid
            best_updated = updated

    if is_db_enabled():
        with session_scope() as db:
            rows = db.scalars(select(ChatSessionRow)).all()
            for row in rows:
                consider(row.id, row)
    else:
        for sid, entry in _load_json_store().items():
            consider(sid, entry)
    return best_id


def _ensure_buyer_session(
    session_id: str,
    *,
    user_id: str | None,
    username: str | None,
    order_id: str | None = None,
) -> None:
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                db.add(
                    ChatSessionRow(
                        id=session_id,
                        user_id=user_id,
                        messages=[],
                        needs_human=False,
                        handoff_order_id=order_id,
                        handoff_username=username,
                        merchant_unread=False,
                        updated_at=now,
                    )
                )
            else:
                if user_id and not row.user_id:
                    row.user_id = user_id
                if username and not row.handoff_username:
                    row.handoff_username = username
                if order_id:
                    row.handoff_order_id = order_id
                row.updated_at = now
    else:
        store = _load_json_store()
        entry = {**_default_json_entry(), **store.get(session_id, {})}
        entry["user_id"] = user_id or entry.get("user_id")
        entry["handoff_username"] = username or entry.get("handoff_username")
        if order_id:
            entry["handoff_order_id"] = order_id
        entry["updated_at"] = now.isoformat()
        store[session_id] = entry
        _save_json_store(store)


def get_session_summary(session_id: str) -> MerchantChatSessionSummary | None:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                return None
            return _summary_from_row(row, db)
    store = _load_json_store()
    entry = store.get(session_id)
    if not entry:
        return None
    return _summary_from_json(session_id, entry)


def resolve_session_for_order(order_id: str) -> MerchantChatSessionSummary:
    from app.services import order_service

    order = order_service.get_order(order_id, include_credit=True)
    if order is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Order not found")

    user_id = order.user_id
    username = order.customer_username
    session_id: str

    if user_id:
        session_id = buyer_session_id(user_id)
        legacy = _find_latest_session_id(user_id, username)
        if legacy and legacy != session_id:
            legacy_hist = get_history(legacy)
            if legacy_hist.messages and not get_history(session_id).messages:
                save_history(
                    session_id,
                    legacy_hist.messages,
                    user_id=user_id,
                )
        _ensure_buyer_session(
            session_id,
            user_id=user_id,
            username=username,
            order_id=order_id,
        )
    else:
        legacy = _find_latest_session_id(None, username)
        session_id = legacy or f"buyer-name-{username.lower()}"
        _ensure_buyer_session(
            session_id,
            user_id=None,
            username=username,
            order_id=order_id,
        )

    summary = get_session_summary(session_id)
    if summary is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=500, detail="Failed to resolve chat session")
    return summary


def append_merchant_message(session_id: str, content: str) -> ChatHistoryResponse:
    text = content.strip()
    if not text:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="消息不能为空")

    history = get_history(session_id)
    messages = [
        *history.messages,
        ChatHistoryMessage(role="merchant", content=text),
    ]
    now = datetime.now(UTC)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(ChatSessionRow, session_id)
            if row is None:
                from fastapi import HTTPException

                raise HTTPException(status_code=404, detail="Session not found")
            row.messages = [m.model_dump() for m in messages]
            row.updated_at = now
            row.merchant_unread = False
    else:
        store = _load_json_store()
        if session_id not in store:
            from fastapi import HTTPException

            raise HTTPException(status_code=404, detail="Session not found")
        entry = {**_default_json_entry(), **store[session_id]}
        entry["messages"] = [m.model_dump() for m in messages]
        entry["updated_at"] = now.isoformat()
        entry["merchant_unread"] = False
        store[session_id] = entry
        _save_json_store(store)

    return ChatHistoryResponse(session_id=session_id, messages=messages, updated_at=now)


def _summary_from_row(row: ChatSessionRow, db) -> MerchantChatSessionSummary:
    from app.services import credit_service, user_service

    user_row = db.get(UserRow, row.user_id) if row.user_id else None
    messages = row.messages or []
    last_content = None
    if messages:
        last_content = str(messages[-1].get("content", ""))[:120]
    return MerchantChatSessionSummary(
        session_id=row.id,
        user_id=row.user_id,
        username=user_row.username if user_row else row.handoff_username,
        display_name=user_row.display_name if user_row else None,
        credit_score=credit_service.get_credit_score(row.user_id)
        if row.user_id
        else None,
        message_count=len(messages),
        last_message=last_content,
        updated_at=row.updated_at,
        needs_human=bool(row.needs_human),
        handoff_reason=row.handoff_reason,
        handoff_order_id=row.handoff_order_id,
        merchant_unread=bool(row.merchant_unread),
        is_blacklisted=user_service.is_blacklisted(row.user_id)
        if row.user_id
        else False,
        address_change_status=row.address_change_status,
        address_change_order_id=row.address_change_order_id,
        address_change_label=_address_change_label(row.address_change_status),
    )


def _summary_from_json(sid: str, entry: dict) -> MerchantChatSessionSummary:
    from app.services import credit_service, user_service

    messages = entry.get("messages", [])
    last = messages[-1]["content"] if messages else None
    updated = entry.get("updated_at")
    user_id = entry.get("user_id")
    user = user_service.get_user_by_id(user_id) if user_id else None
    credit = credit_service.get_credit_score(user_id) if user_id else None
    return MerchantChatSessionSummary(
        session_id=sid,
        user_id=user_id,
        username=user.username if user else entry.get("handoff_username"),
        display_name=user.display_name if user else None,
        credit_score=credit,
        message_count=len(messages),
        last_message=last[:120] if last else None,
        updated_at=datetime.fromisoformat(updated) if updated else None,
        needs_human=bool(entry.get("needs_human")),
        handoff_reason=entry.get("handoff_reason"),
        handoff_order_id=entry.get("handoff_order_id"),
        merchant_unread=bool(entry.get("merchant_unread")),
        is_blacklisted=user_service.is_blacklisted(user_id) if user_id else False,
        address_change_status=entry.get("address_change_status"),
        address_change_order_id=entry.get("address_change_order_id"),
        address_change_label=_address_change_label(entry.get("address_change_status")),
    )


def list_sessions_for_merchant() -> list[MerchantChatSessionSummary]:
    if not is_db_enabled():
        store = _load_json_store()
        result = [_summary_from_json(sid, entry) for sid, entry in store.items()]
        return sorted(
            result,
            key=lambda x: (
                x.merchant_unread and x.needs_human,
                x.updated_at or datetime.min.replace(tzinfo=UTC),
            ),
            reverse=True,
        )

    with session_scope() as db:
        rows = db.scalars(
            select(ChatSessionRow).order_by(ChatSessionRow.updated_at.desc())
        ).all()
        summaries: list[MerchantChatSessionSummary] = []
        for row in rows:
            summaries.append(_summary_from_row(row, db))
        return sorted(
            summaries,
            key=lambda x: (
                x.merchant_unread and x.needs_human,
                x.updated_at or datetime.min.replace(tzinfo=UTC),
            ),
            reverse=True,
        )
