from pathlib import Path

from app.rag import chroma_store
from app.services import product_service

_KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"

_BUILTIN_DOC_TYPES: dict[str, str] = {
    "gpu_buying_guide": "benchmarks",
    "refund_policy": "warranty",
    "product_faq": "tech_support",
}


def _chunk_text(
    text: str,
    source: str,
    extra_meta: dict[str, str] | None = None,
    chunk_size: int = 500,
) -> list[tuple[str, str, dict[str, str]]]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[tuple[str, str, dict[str, str]]] = []
    buf = ""
    idx = 0
    for para in paragraphs:
        if len(buf) + len(para) > chunk_size and buf:
            chunk_id = f"builtin-{source}-{idx}"
            meta = {"source": source, **(extra_meta or {})}
            chunks.append((chunk_id, buf.strip(), meta))
            idx += 1
            buf = para
        else:
            buf = f"{buf}\n\n{para}".strip() if buf else para
    if buf:
        meta = {"source": source, **(extra_meta or {})}
        chunks.append((f"builtin-{source}-{idx}", buf.strip(), meta))
    return chunks


def ingest_knowledge(force: bool = False) -> int:
    if not force and chroma_store.collection_count() > 0:
        return chroma_store.collection_count()

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, str]] = []

    for md_file in sorted(_KNOWLEDGE_DIR.glob("*.md")):
        text = md_file.read_text(encoding="utf-8")
        doc_type = _BUILTIN_DOC_TYPES.get(md_file.stem, "general")
        extra = {
            "doc_type": doc_type,
            "doc_id": f"builtin-{md_file.stem}",
            "category_name": md_file.stem,
        }
        for chunk_id, doc, meta in _chunk_text(text, md_file.stem, extra_meta=extra):
            ids.append(chunk_id)
            documents.append(doc)
            metadatas.append(meta)

    for product in product_service.list_products():
        doc = (
            f"商品ID: {product.id}\n"
            f"名称: {product.name}\n"
            f"品牌: {product.brand}\n"
            f"价格: ¥{product.price}\n"
            f"显存: {product.vram_gb}GB\n"
            f"描述: {product.description}\n"
            f"规格: {product.specs}"
        )
        ids.append(f"product-{product.id}")
        documents.append(doc)
        metadatas.append(
            {
                "source": f"product:{product.id}",
                "doc_type": "product",
                "doc_id": f"product-{product.id}",
                "category_name": "商品目录",
            }
        )

    if ids:
        chroma_store.add_documents(ids=ids, documents=documents, metadatas=metadatas)

    return chroma_store.collection_count()
