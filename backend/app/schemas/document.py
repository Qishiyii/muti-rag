"""Document schemas - 对齐 Backend-Architecture §5.2"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

DocumentStatus = Literal[
    "created", "parsing", "parsed", "extracting", "bridged", "indexed", "failed"
]


class PipelineStageInfo(BaseModel):
    stage: str
    task_id: str
    state: str


class DocumentCreated(BaseModel):
    document_id: str
    status: DocumentStatus
    filename: str
    size_bytes: int
    storage_uri: str
    pipeline: PipelineStageInfo | None = None
    created_at: datetime


class DocumentListItem(BaseModel):
    document_id: str
    filename: str
    status: DocumentStatus
    page_count: int | None = None
    size_bytes: int
    language: str
    tags: list[str] = []
    created_at: datetime
    indexed_at: datetime | None = None


class DocumentList(BaseModel):
    items: list[DocumentListItem]
    total: int
    page: int
    page_size: int


class DocumentArtifacts(BaseModel):
    origin_url: str | None = None
    markdown_url: str | None = None
    layout_url: str | None = None
    extractions_url: str | None = None


class DocumentStats(BaseModel):
    extraction_count: int = 0
    by_class: dict[str, int] = Field(default_factory=dict)


class DocumentDetail(BaseModel):
    document_id: str
    filename: str
    mime_type: str
    size_bytes: int
    page_count: int | None = None
    status: DocumentStatus
    parser_options: dict[str, Any] = Field(default_factory=dict)
    artifacts: DocumentArtifacts
    stats: DocumentStats
    created_at: datetime
    updated_at: datetime
