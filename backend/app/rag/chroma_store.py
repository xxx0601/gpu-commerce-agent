from pathlib import Path

import chromadb

from app.core.config import settings

_BASE_DIR = Path(__file__).resolve().parent.parent.parent
_collection: chromadb.Collection | None = None


def _persist_path() -> Path:
    path = Path(settings.chroma_persist_dir)
    if not path.is_absolute():
        path = _BASE_DIR / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_collection() -> chromadb.Collection:
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(_persist_path()))
        _collection = client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def collection_count() -> int:
    return get_collection().count()


def add_documents(
    ids: list[str],
    documents: list[str],
    metadatas: list[dict[str, str]] | None = None,
) -> None:
    col = get_collection()
    col.upsert(ids=ids, documents=documents, metadatas=metadatas)


def delete_by_doc_id(doc_id: str) -> None:
    col = get_collection()
    if col.count() == 0:
        return
    try:
        col.delete(where={"doc_id": doc_id})
    except Exception:
        pass
    # 按 chunk id 前缀清理（兼容旧数据）
    try:
        existing = col.get(where={"doc_id": doc_id})
        ids = existing.get("ids") or []
        if ids:
            col.delete(ids=ids)
    except Exception:
        pass


def delete_ids(ids: list[str]) -> None:
    if not ids:
        return
    col = get_collection()
    if col.count() == 0:
        return
    col.delete(ids=ids)


def search(
    query: str,
    n_results: int = 4,
    doc_type: str | None = None,
) -> list[dict[str, str]]:
    col = get_collection()
    if col.count() == 0:
        return []

    kwargs: dict = {
        "query_texts": [query],
        "n_results": min(n_results, col.count()),
    }
    if doc_type:
        kwargs["where"] = {"doc_type": doc_type}

    result = col.query(**kwargs)
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    out: list[dict[str, str]] = []
    for doc, meta in zip(docs, metas, strict=False):
        meta = meta or {}
        out.append(
            {
                "content": doc,
                "source": meta.get("source", "unknown"),
                "doc_type": meta.get("doc_type", ""),
                "category_name": meta.get("category_name", ""),
            }
        )
    return out


def format_search_results(
    query: str,
    n_results: int = 4,
    doc_type: str | None = None,
) -> str:
    hits = search(query, n_results=n_results, doc_type=doc_type)
    if not hits:
        label = doc_type or "全部"
        return f"（知识库暂无「{label}」相关内容）"
    parts = []
    for i, hit in enumerate(hits, 1):
        category = hit.get("category_name") or hit.get("doc_type") or "未分类"
        parts.append(
            f"[{i}] 分类: {category} | 来源: {hit['source']}\n{hit['content']}"
        )
    return "\n\n".join(parts)
