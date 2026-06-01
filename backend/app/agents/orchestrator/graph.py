"""Multi-Agent 编排：推荐 / 退款 / 知识库分类 / 通用。"""

from functools import lru_cache
from typing import Literal, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from app.agents.llm import get_llm
from app.agents.orchestrator.intent_rules import (
    is_address_change_request,
    is_explicit_refund_request,
    looks_like_policy_inquiry,
)
from app.services.address_validation import looks_like_physical_address
from app.agents.recommend.graph import run_recommend_agent
from app.rag.category_rag import format_category_context
from app.services.chat_service import complete_chat
from app.schemas.chat import ChatMessage

Intent = Literal["recommend", "refund", "knowledge", "address_change", "general"]


class OrchestratorState(TypedDict):
    message: str
    order_id: str | None
    customer_username: str | None
    user_id: str | None
    session_id: str | None
    intent: Intent
    knowledge_doc_type: str | None
    knowledge_category_name: str | None
    response: str
    payment_action: dict | None


def _classify_intent(
    message: str,
    user_id: str | None = None,
    session_id: str | None = None,
) -> tuple[Intent, str | None, str | None]:
    from app.services import chat_history_service, knowledge_service

    text = message.strip()
    matched = knowledge_service.match_category_for_message(text)
    explicit_refund = is_explicit_refund_request(text)
    policy_inquiry = looks_like_policy_inquiry(text)

    pending_order_id = (
        chat_history_service.get_pending_address_order_id(session_id)
        if session_id
        else None
    )

    wants_address = is_address_change_request(text) or (
        pending_order_id is not None
        and not explicit_refund
        and (
            looks_like_physical_address(text)
            or is_address_change_request(text)
        )
    )

    # 改址优先于退款（含用户仅粘贴新地址的第二轮对话）
    if user_id and wants_address and not explicit_refund:
        return "address_change", None, None

    # 明确办理退款 → 退款流程（需订单号）
    if explicit_refund and not policy_inquiry:
        return "refund", None, None

    # 政策/规则类问题优先走知识库（如「支持七天无理由吗」）
    if matched and (policy_inquiry or not explicit_refund):
        return "knowledge", matched.doc_type, matched.name

    llm = get_llm()
    system = SystemMessage(
        content=(
            "你是意图分类器。根据用户消息，只输出一个标签：recommend、refund、address_change、general。\n"
            "- recommend：选购、推荐、对比显卡、预算、游戏用途\n"
            "- refund：用户明确要办理退款/退货/取消订单\n"
            "- address_change：修改/更正收货地址、地址填错、提供新地址、快递改址拦截\n"
            "- general：政策咨询、规格、物流规则等（不是改地址也不是办退款）\n"
            "用户粘贴省市区+详细地址+电话，或说地址错了，标 address_change，不要标 refund。\n"
            "只输出标签，不要解释。"
        )
    )
    result = llm.invoke([system, HumanMessage(content=text)])
    label = (result.content or "general").strip().lower()

    if "recommend" in label:
        return "recommend", None, None
    if "address_change" in label and user_id:
        return "address_change", None, None
    if "refund" in label:
        if user_id and wants_address:
            return "address_change", None, None
        if policy_inquiry or matched:
            if matched:
                return "knowledge", matched.doc_type, matched.name
            return "general", None, None
        return "refund", None, None

    if matched:
        return "knowledge", matched.doc_type, matched.name

    return "general", None, None


def classify_node(state: OrchestratorState) -> OrchestratorState:
    intent, doc_type, category_name = _classify_intent(
        state["message"],
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
    )
    state["intent"] = intent
    state["knowledge_doc_type"] = doc_type
    state["knowledge_category_name"] = category_name
    return state


def recommend_node(state: OrchestratorState) -> OrchestratorState:
    state["response"] = run_recommend_agent(state["message"])
    return state


def refund_node(state: OrchestratorState) -> OrchestratorState:
    from app.services import refund_service

    order_id = state.get("order_id") or ""
    username = state.get("customer_username") or ""
    if not order_id or not username:
        state["response"] = (
            "退款需要订单号和下单账号。请在输入框上方填写，或前往「我的订单」点击申请退款。"
        )
        return state
    result = refund_service.process_refund_request(
        order_id,
        username,
        state["message"],
        session_id=state.get("session_id"),
    )
    state["response"] = result.message
    return state


def address_change_node(state: OrchestratorState) -> OrchestratorState:
    from app.services import address_change_service, user_service

    user = None
    if state.get("user_id"):
        user = user_service.get_user_by_id(state["user_id"])
    result = address_change_service.process_address_change(
        state["message"],
        user,
        order_id=state.get("order_id"),
        session_id=state.get("session_id"),
    )
    state["response"] = result.message
    if result.payment_action:
        state["payment_action"] = result.payment_action.model_dump()
    return state


def knowledge_node(state: OrchestratorState) -> OrchestratorState:
    query = state["message"]
    doc_type = state.get("knowledge_doc_type") or "general"
    category_name = state.get("knowledge_category_name") or "知识库"
    context = format_category_context(query, doc_type, category_name)
    system = SystemMessage(
        content=(
            f"你是 GPU 商城「{category_name}」专题客服。"
            "必须优先根据下方【知识库】回答，不要编造文档中未出现的信息。\n"
            "若知识库无相关内容，如实说明并建议联系人工客服。\n"
            "回答简洁、条理清晰，使用中文。\n\n"
            f"【知识库】\n{context}"
        )
    )
    result = get_llm().invoke([system, HumanMessage(content=query)])
    state["response"] = (result.content or "").strip() or "暂无相关信息。"
    return state


async def general_node(state: OrchestratorState) -> OrchestratorState:
    state["response"] = await complete_chat(
        [ChatMessage(role="user", content=state["message"])]
    )
    return state


def route_after_classify(state: OrchestratorState) -> str:
    return state["intent"]


@lru_cache
def get_orchestrator_graph():
    graph = StateGraph(OrchestratorState)
    graph.add_node("classify", classify_node)
    graph.add_node("recommend", recommend_node)
    graph.add_node("refund", refund_node)
    graph.add_node("address_change", address_change_node)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("general", general_node)
    graph.set_entry_point("classify")
    graph.add_conditional_edges(
        "classify",
        route_after_classify,
        {
            "recommend": "recommend",
            "refund": "refund",
            "address_change": "address_change",
            "knowledge": "knowledge",
            "general": "general",
        },
    )
    graph.add_edge("recommend", END)
    graph.add_edge("refund", END)
    graph.add_edge("address_change", END)
    graph.add_edge("knowledge", END)
    graph.add_edge("general", END)
    return graph.compile()


async def run_orchestrator(
    message: str,
    order_id: str | None = None,
    customer_username: str | None = None,
    session_id: str | None = None,
    user_id: str | None = None,
) -> dict[str, str]:
    app = get_orchestrator_graph()
    initial: OrchestratorState = {
        "message": message,
        "order_id": order_id,
        "customer_username": customer_username,
        "user_id": user_id,
        "session_id": session_id,
        "intent": "general",
        "knowledge_doc_type": None,
        "knowledge_category_name": None,
        "response": "",
        "payment_action": None,
    }
    result = await app.ainvoke(initial)
    intent = result.get("intent", "general")
    if intent == "knowledge" and result.get("knowledge_doc_type"):
        intent = str(result["knowledge_doc_type"])
    if intent == "address_change":
        intent = "address_change"
    out: dict = {
        "message": result.get("response", ""),
        "intent": intent,
        "payment_action": result.get("payment_action"),
    }
    return out
