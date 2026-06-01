from contextvars import ContextVar

from langchain_core.tools import tool

from app.agents.registry import registry
from app.rag.chroma_store import format_search_results
from app.services import order_service, product_service

refund_session_id: ContextVar[str | None] = ContextVar("refund_session_id", default=None)


@tool
def list_gpu_products() -> str:
    """列出商城所有在售显卡及价格、显存，用于推荐对比。"""
    lines = []
    for p in product_service.list_products():
        lines.append(
            f"id={p.id} | {p.name} | ¥{p.price:.0f} | {p.vram_gb}GB | {p.description}"
        )
    return "\n".join(lines) if lines else "暂无商品"


@tool
def get_gpu_product(product_id: str) -> str:
    """根据商品 id 获取显卡详细信息。"""
    product = product_service.get_product(product_id)
    if product is None:
        return f"未找到商品: {product_id}"
    return (
        f"ID: {product.id}\n名称: {product.name}\n品牌: {product.brand}\n"
        f"价格: ¥{product.price}\n显存: {product.vram_gb}GB\n"
        f"描述: {product.description}\n规格: {product.specs}"
    )


@tool
def search_gpu_knowledge(query: str) -> str:
    """从 RAG 知识库检索显卡选购、FAQ、政策等相关内容。输入检索关键词。"""
    return format_search_results(query, n_results=4)


@tool
def search_benchmark_knowledge(query: str) -> str:
    """检索售前推荐、跑分、游戏帧数、电源搭配等知识。用于预算推荐与性能咨询。"""
    return format_search_results(query, n_results=4, doc_type="benchmarks")


@tool
def search_warranty_knowledge(query: str) -> str:
    """检索保修政策、退换货、正品保障等售后条例知识。"""
    return format_search_results(query, n_results=4, doc_type="warranty")


@tool
def search_logistics_knowledge(query: str) -> str:
    """检索发货快递、截单时间、物流时效等知识。"""
    return format_search_results(query, n_results=4, doc_type="logistics")


@tool
def search_troubleshooting_knowledge(query: str) -> str:
    """检索装机故障、黑屏、驱动、风扇等技术支持知识。"""
    return format_search_results(query, n_results=4, doc_type="tech_support")


@tool
def search_promotion_knowledge(query: str) -> str:
    """检索优惠活动、满减、折扣、促销政策等知识。"""
    from app.rag.promotion_search import format_promotion_context

    return format_promotion_context(query, n_results=5)


@tool
def lookup_order(order_id: str, customer_username: str) -> str:
    """根据订单号和客户账号查询订单，用于退款审核。"""
    from app.services import credit_service

    order = order_service.get_order(order_id)
    if order is None:
        return f"订单 {order_id} 不存在"
    if order.customer_username.lower() != customer_username.lower():
        return "账号与订单不匹配，无法查询"
    score = credit_service.get_credit_score_by_username(customer_username)
    guidance = credit_service.credit_guidance_for_agent(score)
    return (
        f"订单号: {order.id}\n商品: {order.product_name}\n"
        f"数量: {order.quantity}\n总额: ¥{order.total_price}\n"
        f"状态: {order.status.value}\n下单时间: {order.created_at.isoformat()}\n"
        f"客户: {order.customer_name}\n买家信誉: {guidance}"
    )


@tool
def approve_order_refund(order_id: str, customer_username: str) -> str:
    """审核通过后执行退款，将订单标记为 refunded。仅在确认符合退款政策后调用。"""
    return order_service.process_refund(
        order_id, customer_username, record_auto_refund=True
    )


@tool
def escalate_to_human(order_id: str, customer_username: str, reason: str) -> str:
    """不符合自动退款条件或用户要求人工时，转接商家人工客服处理。"""
    from app.services import chat_history_service

    session_id = refund_session_id.get()
    sid = session_id or f"handoff-{order_id}"
    chat_history_service.request_human_handoff(
        session_id=sid,
        reason=reason,
        order_id=order_id,
        customer_username=customer_username,
    )
    return "已登记人工工单，商家客服将尽快处理。"


RECOMMEND_TOOLS = [
    list_gpu_products,
    get_gpu_product,
    search_benchmark_knowledge,
    search_gpu_knowledge,
]
REFUND_TOOLS = [
    lookup_order,
    search_warranty_knowledge,
    search_logistics_knowledge,
    search_gpu_knowledge,
    approve_order_refund,
    escalate_to_human,
]
GENERAL_TOOLS = [
    list_gpu_products,
    search_gpu_knowledge,
    search_troubleshooting_knowledge,
]

registry.register("recommend", RECOMMEND_TOOLS)
registry.register("refund", REFUND_TOOLS)
registry.register("general", GENERAL_TOOLS)
