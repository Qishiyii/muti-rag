"""QA schemas - 对齐 Backend-Architecture §5.5 + AgenticRAG §5.1"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    document_ids: list[str] = Field(default_factory=list)
    title: str | None = None


class SessionCreateResponse(BaseModel):
    session_id: str
    title: str
    created_at: datetime


class QueryOptions(BaseModel):
    top_k: int = Field(default=5, ge=1, le=50)
    similarity_threshold: float = Field(default=0.0, ge=0, le=1)
    max_retrieve_attempts: int = Field(default=3, ge=1, le=10)
    return_retrieval_context: bool = True


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    options: QueryOptions = Field(default_factory=QueryOptions)


class QASource(BaseModel):
    extraction_id: str
    extraction_class: str
    extraction_text: str
    document_id: str
    page_idx: int
    pixel_bbox: list[int] | None = None
    score: float = Field(ge=0, le=1)


class QAResponse(BaseModel):
    session_id: str
    message_id: str
    answer: str
    sources: list[QASource]
    retrieved: bool
    last_node: str
    retrieval_context: list[str] | None = None
    usage: dict[str, Any] | None = None
    latency_ms: int


class QAMessageItem(BaseModel):
    message_id: str
    role: str
    content: str
    sources: list[QASource] = Field(default_factory=list)
    created_at: datetime


class QAMessagesList(BaseModel):
    session_id: str
    items: list[QAMessageItem]


class QAFeedbackRequest(BaseModel):
    message_id: str
    rating: str  # up / down
    comment: str | None = None
