import json
import logging
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.db.models import KnowledgeCategoryRow, KnowledgeDocumentRow
from app.db.session import is_db_enabled, session_scope
from app.rag import chroma_store
from app.rag.text_extract import extract_text_from_bytes
from app.schemas.knowledge import (
    KnowledgeCategory,
    KnowledgeCategoryCreate,
    KnowledgeDocStatus,
    KnowledgeDocument,
)

logger = logging.getLogger(__name__)

_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json"
_UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "knowledge_uploads"
_ALLOWED_SUFFIXES = {".txt", ".docx", ".pdf"}

_BUILTIN_CATEGORIES: list[dict[str, str]] = [
    {
        "id": "cat-benchmarks",
        "name": "售前推荐与性能跑分",
        "doc_type": "benchmarks",
        "description": "跑分、游戏帧数、电源搭配等售前咨询资料",
        "keywords": "跑分,3dmark,鲁大师,帧数,fps,游戏帧数,电源瓦数",
    },
    {
        "id": "cat-warranty",
        "name": "保修政策与售后条例",
        "doc_type": "warranty",
        "description": "质保年限、送保方式、退换货规则",
        "keywords": "保修,质保,正品,七天无理由,无理由,退换货,退货,送保,防拆",
    },
    {
        "id": "cat-logistics",
        "name": "发货与物流说明",
        "doc_type": "logistics",
        "description": "快递公司、截单时间、偏远地区运费",
        "keywords": "发货,快递,物流,几天到,顺丰,截单,运费,包邮,改地址,收货地址,拦截",
    },
    {
        "id": "cat-tech-support",
        "name": "常见装机故障排查",
        "doc_type": "tech_support",
        "description": "黑屏、驱动、风扇启停等售后技术支持",
        "keywords": "黑屏,点不亮,驱动,风扇,装机,故障,花屏,啸叫,不转",
    },
    {
        "id": "cat-promotion",
        "name": "优惠活动",
        "doc_type": "promotion",
        "description": "满减、折扣、限时促销、优惠券等活动说明",
        "keywords": "优惠,促销,活动,打折,折扣,满减,降价,特价,便宜,优惠券,立减,秒杀,618,双十一",
    },
]


def _ensure_upload_dir() -> None:
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _ensure_data_file() -> None:
    if not _DATA_FILE.exists():
        _DATA_FILE.write_text(
            json.dumps({"categories": [], "documents": []}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def _load_json() -> dict:
    _ensure_data_file()
    return json.loads(_DATA_FILE.read_text(encoding="utf-8"))


def _save_json(data: dict) -> None:
    _ensure_data_file()
    _DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _slug_doc_type(name: str, category_id: str | None = None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if slug:
        return slug[:32]
    if category_id:
        return category_id.replace("-", "_")[:32]
    return f"custom_{uuid.uuid4().hex[:8]}"


def _chunk_merchant_text(
    text: str,
    doc_id: str,
    filename: str,
    doc_type: str,
    category_id: str,
    category_name: str,
    chunk_size: int = 500,
) -> list[tuple[str, str, dict[str, str]]]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = [text.strip()] if text.strip() else []

    chunks: list[tuple[str, str, dict[str, str]]] = []
    buf = ""
    idx = 0
    for para in paragraphs:
        if len(buf) + len(para) > chunk_size and buf:
            chunk_id = f"kb-{doc_id}-{idx}"
            chunks.append(
                (
                    chunk_id,
                    buf.strip(),
                    {
                        "source": filename,
                        "doc_id": doc_id,
                        "doc_type": doc_type,
                        "category_id": category_id,
                        "category_name": category_name,
                    },
                )
            )
            idx += 1
            buf = para
        else:
            buf = f"{buf}\n\n{para}".strip() if buf else para
    if buf:
        chunks.append(
            (
                f"kb-{doc_id}-{idx}",
                buf.strip(),
                {
                    "source": filename,
                    "doc_id": doc_id,
                    "doc_type": doc_type,
                    "category_id": category_id,
                    "category_name": category_name,
                },
            )
        )
    return chunks


def _parse_keywords(raw: str | None) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[,，、;；\n]+", raw)
    return [p.strip() for p in parts if p.strip()]


def _keywords_for_category(category: KnowledgeCategory) -> list[str]:
    words = _parse_keywords(category.keywords)
    if words:
        return words
    if category.name.strip():
        words.append(category.name.strip())
    if category.description:
        words.extend(_parse_keywords(category.description))
    return list(dict.fromkeys(words))


def _active_doc_types() -> set[str]:
    return {
        doc.doc_type
        for doc in list_documents()
        if doc.status == KnowledgeDocStatus.active
    }


def match_category_for_message(message: str) -> KnowledgeCategory | None:
    """根据触发词匹配已有文档的分类（内置 + 商家自定义）。"""
    text = message.strip()
    if not text:
        return None

    active_types = _active_doc_types()
    if not active_types:
        return None

    best_score = 0
    best_cat: KnowledgeCategory | None = None
    for cat in list_categories():
        if cat.doc_type not in active_types:
            continue
        score = 0
        for kw in _keywords_for_category(cat):
            if kw in text:
                score += max(len(kw), 1)
        if score > best_score:
            best_score = score
            best_cat = cat
    return best_cat if best_score > 0 else None


def _row_to_category(row: KnowledgeCategoryRow) -> KnowledgeCategory:
    return KnowledgeCategory(
        id=row.id,
        name=row.name,
        doc_type=row.doc_type,
        description=row.description,
        keywords=row.keywords,
        is_builtin=row.is_builtin,
        created_at=row.created_at,
    )


def _row_to_document(row: KnowledgeDocumentRow) -> KnowledgeDocument:
    return KnowledgeDocument(
        id=row.id,
        category_id=row.category_id,
        category_name=row.category_name,
        doc_type=row.doc_type,
        filename=row.filename,
        status=KnowledgeDocStatus(row.status),
        chunk_count=row.chunk_count,
        error_message=row.error_message,
        uploaded_at=row.uploaded_at,
        updated_at=row.updated_at,
    )


def _doc_from_dict(item: dict) -> KnowledgeDocument:
    return KnowledgeDocument.model_validate(item)


def _category_from_dict(item: dict) -> KnowledgeCategory:
    return KnowledgeCategory.model_validate(item)


def ensure_builtin_categories() -> None:
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            for cat in _BUILTIN_CATEGORIES:
                existing = db.get(KnowledgeCategoryRow, cat["id"])
                if existing is None:
                    db.add(
                        KnowledgeCategoryRow(
                            id=cat["id"],
                            name=cat["name"],
                            doc_type=cat["doc_type"],
                            description=cat["description"],
                            keywords=cat.get("keywords"),
                            is_builtin=True,
                            created_at=now,
                        )
                    )
                elif not existing.keywords and cat.get("keywords"):
                    existing.keywords = cat["keywords"]
        return

    data = _load_json()
    existing_ids = {c["id"] for c in data.get("categories", [])}
    for cat in _BUILTIN_CATEGORIES:
        if cat["id"] not in existing_ids:
            data.setdefault("categories", []).append(
                {
                    **cat,
                    "is_builtin": True,
                    "created_at": now.isoformat(),
                }
            )
        else:
            for item in data.get("categories", []):
                if item["id"] == cat["id"] and not item.get("keywords") and cat.get("keywords"):
                    item["keywords"] = cat["keywords"]
                    break
    _save_json(data)


def list_categories() -> list[KnowledgeCategory]:
    ensure_builtin_categories()
    if is_db_enabled():
        with session_scope() as db:
            from sqlalchemy import select

            rows = db.scalars(
                select(KnowledgeCategoryRow).order_by(
                    KnowledgeCategoryRow.is_builtin.desc(),
                    KnowledgeCategoryRow.created_at,
                )
            ).all()
            return [_row_to_category(row) for row in rows]

    data = _load_json()
    cats = [_category_from_dict(c) for c in data.get("categories", [])]
    return sorted(cats, key=lambda c: (not c.is_builtin, c.created_at))


def create_category(payload: KnowledgeCategoryCreate) -> KnowledgeCategory:
    ensure_builtin_categories()
    now = datetime.now(UTC)
    category_id = f"cat-{uuid.uuid4().hex[:10]}"
    doc_type = _slug_doc_type(payload.name, category_id=category_id)
    category = KnowledgeCategory(
        id=category_id,
        name=payload.name.strip(),
        doc_type=doc_type,
        description=payload.description,
        keywords=payload.keywords,
        is_builtin=False,
        created_at=now,
    )

    if is_db_enabled():
        with session_scope() as db:
            db.add(
                KnowledgeCategoryRow(
                    id=category.id,
                    name=category.name,
                    doc_type=category.doc_type,
                    description=category.description,
                    keywords=category.keywords,
                    is_builtin=False,
                    created_at=now,
                )
            )
    else:
        data = _load_json()
        data.setdefault("categories", []).append(
            category.model_dump(mode="json")
        )
        _save_json(data)
    return category


def delete_category(category_id: str) -> None:
    category = _get_category(category_id)
    if category.is_builtin:
        raise HTTPException(status_code=400, detail="内置分类不可删除")

    docs_in_category = [
        doc for doc in list_documents() if doc.category_id == category_id
    ]
    for doc in docs_in_category:
        delete_document(doc.id)

    if is_db_enabled():
        with session_scope() as db:
            row = db.get(KnowledgeCategoryRow, category_id)
            if row is None:
                raise HTTPException(status_code=404, detail="分类不存在")
            db.delete(row)
    else:
        data = _load_json()
        data["categories"] = [
            c for c in data.get("categories", []) if c["id"] != category_id
        ]
        _save_json(data)


def _get_category(category_id: str) -> KnowledgeCategory:
    for cat in list_categories():
        if cat.id == category_id:
            return cat
    raise HTTPException(status_code=404, detail="分类不存在")


def list_documents() -> list[KnowledgeDocument]:
    ensure_builtin_categories()
    if is_db_enabled():
        with session_scope() as db:
            from sqlalchemy import select

            rows = db.scalars(
                select(KnowledgeDocumentRow).order_by(
                    KnowledgeDocumentRow.uploaded_at.desc()
                )
            ).all()
            return [_row_to_document(row) for row in rows]

    data = _load_json()
    docs = [_doc_from_dict(d) for d in data.get("documents", [])]
    return sorted(docs, key=lambda d: d.uploaded_at, reverse=True)


def _get_document(doc_id: str) -> KnowledgeDocument | None:
    for doc in list_documents():
        if doc.id == doc_id:
            return doc
    return None


def _validate_upload_file(file: UploadFile) -> str:
    if not file.filename:
        raise HTTPException(status_code=400, detail="请选择文件")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in _ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail="仅支持 .txt、.docx、.pdf 格式",
        )
    return suffix


def _index_document_text(
    doc_id: str,
    filename: str,
    doc_type: str,
    category_id: str,
    category_name: str,
    text: str,
) -> int:
    chroma_store.delete_by_doc_id(doc_id)
    chunks = _chunk_merchant_text(
        text, doc_id, filename, doc_type, category_id, category_name
    )
    if not chunks:
        raise ValueError("文档内容为空，无法入库")
    ids = [c[0] for c in chunks]
    documents = [c[1] for c in chunks]
    metadatas = [c[2] for c in chunks]
    chroma_store.add_documents(ids=ids, documents=documents, metadatas=metadatas)
    return len(chunks)


def _update_document_status(
    doc_id: str,
    status: KnowledgeDocStatus,
    chunk_count: int = 0,
    error_message: str | None = None,
) -> KnowledgeDocument:
    now = datetime.now(UTC)
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(KnowledgeDocumentRow, doc_id)
            if row is None:
                raise HTTPException(status_code=404, detail="文档不存在")
            row.status = status.value
            row.chunk_count = chunk_count
            row.error_message = error_message
            row.updated_at = now
            return _row_to_document(row)

    data = _load_json()
    for item in data.get("documents", []):
        if item["id"] == doc_id:
            item["status"] = status.value
            item["chunk_count"] = chunk_count
            item["error_message"] = error_message
            item["updated_at"] = now.isoformat()
            _save_json(data)
            return _doc_from_dict(item)
    raise HTTPException(status_code=404, detail="文档不存在")


def _get_file_path(doc_id: str) -> Path:
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(KnowledgeDocumentRow, doc_id)
            if row is None:
                raise HTTPException(status_code=404, detail="文档不存在")
            return Path(row.file_path)
    data = _load_json()
    for item in data.get("documents", []):
        if item["id"] == doc_id:
            return Path(item["file_path"])
    raise HTTPException(status_code=404, detail="文档不存在")


def index_document(doc_id: str) -> None:
    """后台解析文件并写入向量库。"""
    doc = _get_document(doc_id)
    if doc is None:
        return
    file_path = _get_file_path(doc_id)
    try:
        content = file_path.read_bytes()
        text = extract_text_from_bytes(content, doc.filename)
        chunk_count = _index_document_text(
            doc_id,
            doc.filename,
            doc.doc_type,
            doc.category_id,
            doc.category_name,
            text,
        )
        _update_document_status(
            doc_id, KnowledgeDocStatus.active, chunk_count=chunk_count
        )
    except Exception as exc:
        logger.exception("Knowledge document indexing failed: %s", exc)
        _update_document_status(
            doc_id,
            KnowledgeDocStatus.failed,
            error_message=str(exc),
        )


async def stage_upload(
    file: UploadFile,
    category_id: str,
    replace_doc_id: str | None = None,
) -> KnowledgeDocument:
    ensure_builtin_categories()
    category = _get_category(category_id)
    suffix = _validate_upload_file(file)
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="文件为空")

    _ensure_upload_dir()
    now = datetime.now(UTC)
    filename = Path(file.filename or "document").name

    if replace_doc_id:
        existing = _get_document(replace_doc_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="要替换的文档不存在")
        doc_id = replace_doc_id
        old_path = None
        if is_db_enabled():
            with session_scope() as db:
                row = db.get(KnowledgeDocumentRow, doc_id)
                if row:
                    old_path = Path(row.file_path)
        else:
            data = _load_json()
            for item in data.get("documents", []):
                if item["id"] == doc_id:
                    old_path = Path(item.get("file_path", ""))
                    break
    else:
        doc_id = f"doc-{uuid.uuid4().hex[:12]}"
        old_path = None

    file_path = _UPLOAD_DIR / f"{doc_id}{suffix}"
    file_path.write_bytes(content)

    document = KnowledgeDocument(
        id=doc_id,
        category_id=category.id,
        category_name=category.name,
        doc_type=category.doc_type,
        filename=filename,
        status=KnowledgeDocStatus.parsing,
        chunk_count=0,
        error_message=None,
        uploaded_at=now,
        updated_at=now,
    )

    if replace_doc_id:
        if is_db_enabled():
            with session_scope() as db:
                row = db.get(KnowledgeDocumentRow, doc_id)
                if row is None:
                    raise HTTPException(status_code=404, detail="文档不存在")
                row.category_id = category.id
                row.category_name = category.name
                row.doc_type = category.doc_type
                row.filename = filename
                row.status = KnowledgeDocStatus.parsing.value
                row.file_path = str(file_path)
                row.chunk_count = 0
                row.error_message = None
                row.updated_at = now
        else:
            data = _load_json()
            for item in data.get("documents", []):
                if item["id"] == doc_id:
                    item.update(
                        {
                            "category_id": category.id,
                            "category_name": category.name,
                            "doc_type": category.doc_type,
                            "filename": filename,
                            "status": KnowledgeDocStatus.parsing.value,
                            "file_path": str(file_path),
                            "chunk_count": 0,
                            "error_message": None,
                            "updated_at": now.isoformat(),
                        }
                    )
                    _save_json(data)
                    break
        if old_path and old_path.exists() and old_path != file_path:
            old_path.unlink(missing_ok=True)
    else:
        if is_db_enabled():
            with session_scope() as db:
                db.add(
                    KnowledgeDocumentRow(
                        id=document.id,
                        category_id=document.category_id,
                        category_name=document.category_name,
                        doc_type=document.doc_type,
                        filename=document.filename,
                        status=document.status.value,
                        file_path=str(file_path),
                        chunk_count=0,
                        error_message=None,
                        uploaded_at=now,
                        updated_at=now,
                    )
                )
        else:
            data = _load_json()
            data.setdefault("documents", []).append(
                {
                    **document.model_dump(mode="json"),
                    "file_path": str(file_path),
                }
            )
            _save_json(data)

    return document


async def upload_document(
    file: UploadFile,
    category_id: str,
    replace_doc_id: str | None = None,
) -> KnowledgeDocument:
    """兼容旧调用：同步完成索引（测试用）。"""
    document = await stage_upload(file, category_id, replace_doc_id)
    index_document(document.id)
    updated = _get_document(document.id)
    return updated or document


def delete_document(doc_id: str) -> None:
    doc = _get_document(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")

    chroma_store.delete_by_doc_id(doc_id)

    file_path: Path | None = None
    if is_db_enabled():
        with session_scope() as db:
            row = db.get(KnowledgeDocumentRow, doc_id)
            if row:
                file_path = Path(row.file_path)
                db.delete(row)
    else:
        data = _load_json()
        docs = data.get("documents", [])
        data["documents"] = [d for d in docs if d["id"] != doc_id]
        for item in docs:
            if item["id"] == doc_id:
                file_path = Path(item.get("file_path", ""))
                break
        _save_json(data)

    if file_path and file_path.exists():
        file_path.unlink(missing_ok=True)
