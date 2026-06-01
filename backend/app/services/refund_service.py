"""退款请求处理：拉黑检测、转人工、自动审核失败转商家。"""

from app.agents.refund.graph import run_refund_agent
from app.schemas.agent import RefundResponse
from app.services import chat_history_service, user_service

HUMAN_TRANSFER_KEYWORDS = (
    "转人工",
    "人工客服",
    "联系客服",
    "找客服",
    "真人",
    "人工处理",
    "转接人工",
)

REJECT_KEYWORDS = ("拒绝", "不符合", "无法退款", "不予", "不能退", "无法通过", "未通过")


def wants_human_transfer(text: str) -> bool:
    return any(k in text for k in HUMAN_TRANSFER_KEYWORDS)


def _handoff_message(reason: str) -> str:
    return (
        "已为您转接商家人工客服，请稍候。\n"
        f"工单摘要：{reason}\n"
        "商家将在「玩家对话记录」中收到提醒并尽快处理。"
    )


def _blacklisted_message() -> str:
    return (
        "您的账号已被商家限制使用 AI 客服，无法继续自动回复。\n"
        "如有疑问，请通过其他渠道联系平台商家。"
    )


def _refund_approved_in_text(text: str) -> bool:
    return any(
        k in text
        for k in ("已成功退款", "退款成功", "已退款", "approve_order_refund")
    )


def _should_escalate_after_agent(agent_message: str) -> bool:
    if _refund_approved_in_text(agent_message):
        return False
    return any(k in agent_message for k in REJECT_KEYWORDS)


def process_refund_request(
    order_id: str,
    customer_username: str,
    reason: str,
    session_id: str | None = None,
) -> RefundResponse:
    username = customer_username.strip().lower()
    order_id = order_id.strip()
    reason = reason.strip()

    if user_service.is_blacklisted_by_username(username):
        return RefundResponse(
            message=_blacklisted_message(),
            escalated_to_human=False,
            agent_blocked=True,
        )

    if wants_human_transfer(reason):
        chat_history_service.request_human_handoff(
            session_id=session_id or f"handoff-{order_id}",
            reason=reason,
            order_id=order_id,
            customer_username=username,
        )
        return RefundResponse(
            message=_handoff_message(reason),
            escalated_to_human=True,
            agent_blocked=False,
        )

    agent_message, escalated = run_refund_agent(
        order_id,
        username,
        reason,
        session_id=session_id,
    )

    if escalated and session_id:
        chat_history_service.request_human_handoff(
            session_id=session_id,
            reason=reason or agent_message[:200],
            order_id=order_id,
            customer_username=username,
        )
        agent_message = (
            f"{agent_message}\n\n"
            "【系统】未满足自动退款条件，已转接商家人工客服处理，请耐心等待。"
        )

    return RefundResponse(
        message=agent_message,
        escalated_to_human=escalated,
        agent_blocked=False,
    )
