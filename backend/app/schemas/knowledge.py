from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocStatus(str, Enum):
    parsing = "parsing"
    active = "active"
    failed = "failed"


class KnowledgeCategory(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    doc_type: str
    description: str | None = None
    keywords: str | None = None
    is_builtin: bool = False
    created_at: datetime


class KnowledgeCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    keywords: str | None = Field(
        default=None,
        max_length=500,
        description="触发词，逗号分隔。用户消息包含任一词时优先检索本分类文档",
    )


class KnowledgeDocument(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    category_name: str
    doc_type: str
    filename: str
    status: KnowledgeDocStatus
    chunk_count: int = 0
    error_message: str | None = None
    uploaded_at: datetime
    updated_at: datetime


class KnowledgeUploadResponse(BaseModel):
    document: KnowledgeDocument
    message: str
