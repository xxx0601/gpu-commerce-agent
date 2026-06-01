"""按分类 doc_type 检索知识库并格式化为 Agent 上下文。"""

from app.rag import chroma_store


def format_category_context(
    query: str,
    doc_type: str,
    category_name: str,
    n_results: int = 5,
) -> str:
    hits = chroma_store.search(query, n_results=n_results, doc_type=doc_type)
    if not hits:
        return (
            f"（知识库「{category_name}」暂无相关内容，"
            "请如实说明并建议用户联系人工客服）"
        )
    parts = []
    for i, hit in enumerate(hits, 1):
        parts.append(
            f"[{i}] 分类: {category_name} | 来源: {hit['source']}\n{hit['content']}"
        )
    return "\n\n".join(parts)
