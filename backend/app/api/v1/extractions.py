"""Extractions router — 对齐 Backend-Architecture §5.4"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DocumentNotFound
from app.db.models import Extraction
from app.deps import get_db
from app.schemas.extraction import ExtractionItem, ExtractionList, PageHighlights
from app.services import extraction_service

router = APIRouter()


@router.get(
    "/documents/{document_id}/extractions",
    response_model=ExtractionList,
    summary="按文档分页列出实体",
)
async def list_document_extractions(
    document_id: str,
    extraction_class: str | None = Query(default=None),
    page_idx: int | None = Query(default=None),
    block_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
) -> ExtractionList:
    return await extraction_service.list_extractions(
        db,
        document_id=document_id,
        extraction_class=extraction_class,
        page_idx=page_idx,
        block_type=block_type,
        q=q,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/documents/{document_id}/pages/{page_idx}/highlights",
    response_model=PageHighlights,
    summary="按页返回实体 bbox",
)
async def get_page_highlights(
    document_id: str,
    page_idx: int,
    db: AsyncSession = Depends(get_db),
) -> PageHighlights:
    return await extraction_service.page_highlights(
        db, document_id=document_id, page_idx=page_idx
    )


@router.get(
    "/extractions/{extraction_id}",
    response_model=ExtractionItem,
    summary="实体详情",
)
async def get_extraction(
    extraction_id: str,
    db: AsyncSession = Depends(get_db),
) -> ExtractionItem:
    row = await db.get(Extraction, extraction_id)
    if not row:
        raise DocumentNotFound(
            f"Extraction {extraction_id} not found",
            details={"extraction_id": extraction_id},
        )
    return extraction_service._to_item(row)


@router.get(
    "/documents/{document_id}/extractions/export",
    summary="导出实体",
)
async def export_document_extractions(
    document_id: str,
    format: str = Query(default="jsonl", pattern="^(csv|jsonl|graphml|json)$"),
    db: AsyncSession = Depends(get_db),
) -> Response:
    content, media_type = await extraction_service.export_extractions(
        db, document_id=document_id, fmt=format
    )
    return Response(content=content, media_type=media_type)
