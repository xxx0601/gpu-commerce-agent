"""优惠活动检索（兼容旧调用，委托通用分类检索）。"""

from app.rag.category_rag import format_category_context


def format_promotion_context(query: str, n_results: int = 5) -> str:
    return format_category_context(query, "promotion", "优惠活动", n_results=n_results)
