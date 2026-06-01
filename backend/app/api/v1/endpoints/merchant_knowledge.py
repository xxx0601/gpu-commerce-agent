from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile

from app.api.deps import get_current_merchant
from app.schemas.knowledge import (
    KnowledgeCategory,
    KnowledgeCategoryCreate,
    KnowledgeDocument,
    KnowledgeUploadResponse,
)
from app.schemas.user import MessageResponse, UserPublic
from app.services import knowledge_service

router = APIRouter()


@router.get("/knowledge/categories", response_model=list[KnowledgeCategory])
def merchant_list_knowledge_categories(
    merchant: UserPublic = Depends(get_current_merchant),
) -> list[KnowledgeCategory]:
    _ = merchant
    return knowledge_service.list_categories()


@router.post("/knowledge/categories", response_model=KnowledgeCategory)
def merchant_create_knowledge_category(
    payload: KnowledgeCategoryCreate,
    merchant: UserPublic = Depends(get_current_merchant),
) -> KnowledgeCategory:
    _ = merchant
    return knowledge_service.create_category(payload)


@router.delete("/knowledge/categories/{category_id}", response_model=MessageResponse)
def merchant_delete_knowledge_category(
    category_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MessageResponse:
    _ = merchant
    knowledge_service.delete_category(category_id)
    return MessageResponse(message="分类已删除，其下文档与索引已一并移除")


@router.get("/knowledge/documents", response_model=list[KnowledgeDocument])
def merchant_list_knowledge_documents(
    merchant: UserPublic = Depends(get_current_merchant),
) -> list[KnowledgeDocument]:
    _ = merchant
    return knowledge_service.list_documents()


@router.post("/knowledge/documents", response_model=KnowledgeUploadResponse)
async def merchant_upload_knowledge_document(
    background_tasks: BackgroundTasks,
    category_id: str = Form(...),
    file: UploadFile = File(...),
    replace_doc_id: str | None = Form(default=None),
    merchant: UserPublic = Depends(get_current_merchant),
) -> KnowledgeUploadResponse:
    _ = merchant
    document = await knowledge_service.stage_upload(
        file=file,
        category_id=category_id,
        replace_doc_id=replace_doc_id or None,
    )
    background_tasks.add_task(knowledge_service.index_document, document.id)
    return KnowledgeUploadResponse(
        document=document,
        message="文档已上传，正在后台解析（通常几秒到一分钟）",
    )


@router.delete("/knowledge/documents/{doc_id}", response_model=MessageResponse)
def merchant_delete_knowledge_document(
    doc_id: str,
    merchant: UserPublic = Depends(get_current_merchant),
) -> MessageResponse:
    _ = merchant
    knowledge_service.delete_document(doc_id)
    return MessageResponse(message="文档已删除，知识库索引已同步移除")
