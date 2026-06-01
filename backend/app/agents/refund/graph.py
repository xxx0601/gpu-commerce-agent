from functools import lru_cache

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from app.agents.llm import get_llm
from app.agents.registry import registry
from app.agents.tools import refund_session_id

REFUND_SYSTEM = """你是 GPU 商城的「退款审核」Agent。
流程：
1. 使用 lookup_order 核实订单与账号（会返回买家信誉分及审核建议）
2. 使用 search_gpu_knowledge 查询退款政策（关键词如「退款」）
3. 结合信誉分：高分常规处理；中等分需更严理由；低分原则上拒绝除非证据充分
4. 若符合政策，调用 approve_order_refund 执行退款
5. 若不符合自动退款条件，必须调用 escalate_to_human 转接商家人工客服，并说明原因
回复须包含：审核结论（通过/拒绝/转人工）、依据、订单号。勿向用户透露具体信誉分数。使用中文，简洁专业。"""


@lru_cache
def get_refund_agent():
    return create_react_agent(
        get_llm(),
        registry.get_tools("refund"),
        prompt=REFUND_SYSTEM,
    )


def _extract_ai_message(messages: list) -> str:
    for msg in reversed(messages):
        if getattr(msg, "type", None) == "ai" or msg.__class__.__name__ == "AIMessage":
            content = getattr(msg, "content", "")
            if isinstance(content, str) and content.strip():
                return content
            if isinstance(content, list):
                texts = [b.get("text", "") for b in content if isinstance(b, dict)]
                joined = "\n".join(t for t in texts if t)
                if joined.strip():
                    return joined
    return "退款申请已收到，但未能完成自动审核，将转接人工客服。"


def _tool_was_called(messages: list, tool_name: str) -> bool:
    for msg in messages:
        if getattr(msg, "name", None) == tool_name:
            return True
        for tc in getattr(msg, "tool_calls", None) or []:
            name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
            if name == tool_name:
                return True
    return False


def run_refund_agent(
    order_id: str,
    customer_username: str,
    reason: str,
    session_id: str | None = None,
) -> tuple[str, bool]:
    from app.services import credit_service

    token = refund_session_id.set(session_id)
    try:
        score = credit_service.get_credit_score_by_username(customer_username)
        user_message = (
            f"请处理退款申请：\n"
            f"- 订单号: {order_id}\n"
            f"- 账号: {customer_username}\n"
            f"- 买家信誉分: {score}\n"
            f"- 信誉审核提示: {credit_service.credit_guidance_for_agent(score)}\n"
            f"- 原因: {reason}"
        )
        agent = get_refund_agent()
        result = agent.invoke({"messages": [HumanMessage(content=user_message)]})
        messages = result.get("messages", [])
        text = _extract_ai_message(messages)

        escalated = _tool_was_called(messages, "escalate_to_human")
        if not escalated and not _tool_was_called(messages, "approve_order_refund"):
            reject_keys = ("拒绝", "不符合", "无法退款", "不予", "不能退", "无法通过", "未通过")
            approved_keys = ("已成功退款", "退款成功", "已退款")
            if not any(k in text for k in approved_keys) and any(
                k in text for k in reject_keys
            ):
                escalated = True
        return text, escalated
    finally:
        refund_session_id.reset(token)
