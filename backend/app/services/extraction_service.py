"""Extraction Service — 实体浏览、按页高亮、导出"""
from __future__ import annotations

import csv
import io
import json

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DocumentNotFound
from app.db.models import Document, Extraction
from app.schemas.extraction import (
    CharInterval,
    ExtractionItem,
    ExtractionList,
    PageHighlight,
    PageHighlights,
)


async def list_extractions(
    session: AsyncSession,
    *,
    document_id: str,
    extraction_class: str | None = None,
    page_idx: int | None = None,
    block_type: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> ExtractionList:
    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")

    stmt = select(Extraction).where(Extraction.document_id == document_id)
    if extraction_class:
        stmt = stmt.where(Extraction.extraction_class == extraction_class)
    if page_idx is not None:
        stmt = stmt.where(Extraction.page_idx == page_idx)
    if block_type:
        stmt = stmt.where(Extraction.block_type == block_type)
    if q:
        stmt = stmt.where(Extraction.extraction_text.ilike(f"%{q}%"))
    stmt = stmt.order_by(Extraction.page_idx.asc(), Extraction.created_at.asc())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await session.execute(count_stmt)).scalar_one()

    page = max(1, page)
    page_size = max(1, min(200, page_size))
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    res = await session.execute(stmt)
    rows = res.scalars().all()

    items = [_to_item(r) for r in rows]
    return ExtractionList(items=items, total=total, page=page, page_size=page_size)


def _to_item(row: Extraction) -> ExtractionItem:
    return ExtractionItem(
        extraction_id=row.id,
        extraction_class=row.extraction_class,  # type: ignore[arg-type]
        extraction_text=row.extraction_text,
        document_id=row.document_id,
        page_idx=row.page_idx,
        block_type=row.block_type,
        pixel_bbox=row.pixel_bbox or [0, 0, 0, 0],
        normalized_bbox=row.normalized_bbox or [0, 0, 0, 0],
        char_interval=CharInterval(**(row.char_interval or {})),
        attributes=row.attributes or {},
        alignment_status=row.alignment_status,  # type: ignore[arg-type]
    )


async def page_highlights(
    session: AsyncSession, *, document_id: str, page_idx: int
) -> PageHighlights:
    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")
    stmt = (
        select(Extraction)
        .where(Extraction.document_id == document_id, Extraction.page_idx == page_idx)
        .order_by(Extraction.created_at.asc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    # 取任一 extraction 的 page_size（layout.json 中的原始页尺寸）
    page_size = [595, 842]
    for r in rows:
        if r.normalized_bbox and r.pixel_bbox:
            # 反推 page_size 未必靠谱，这里用默认
            break
    return PageHighlights(
        page_idx=page_idx,
        page_size=page_size,
        highlights=[
            PageHighlight(
                extraction_id=r.id,
                extraction_class=r.extraction_class,  # type: ignore[arg-type]
                pixel_bbox=r.pixel_bbox or [0, 0, 0, 0],
            )
            for r in rows
        ],
    )


async def export_extractions(
    session: AsyncSession, *, document_id: str, fmt: str
) -> tuple[str, str]:
    """返回 (content_string, media_type)"""
    data = await list_extractions(
        session, document_id=document_id, page=1, page_size=10000
    )
    items = [i.model_dump() for i in data.items]
    if fmt == "csv":
        buf = io.StringIO()
        if items:
            writer = csv.DictWriter(
                buf,
                fieldnames=[
                    "extraction_id", "extraction_class", "extraction_text",
                    "document_id", "page_idx", "block_type",
                    "pixel_bbox", "alignment_status",
                ],
            )
            writer.writeheader()
            for it in items:
                writer.writerow(
                    {
                        "extraction_id": it["extraction_id"],
                        "extraction_class": it["extraction_class"],
                        "extraction_text": it["extraction_text"],
                        "document_id": it["document_id"],
                        "page_idx": it["page_idx"],
                        "block_type": it["block_type"],
                        "pixel_bbox": json.dumps(it["pixel_bbox"]),
                        "alignment_status": it["alignment_status"],
                    }
                )
        return buf.getvalue(), "text/csv"
    if fmt == "jsonl":
        return ("\n".join(json.dumps(i, ensure_ascii=False) for i in items), "application/x-ndjson")
    # graphml 最简实现
    if fmt == "graphml":
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
            '<graph edgedefault="undirected">',
        ]
        for i in items:
            lines.append(
                f'<node id="{i["extraction_id"]}">'
                f'<data key="class">{i["extraction_class"]}</data>'
                f'<data key="text">{i["extraction_text"]}</data>'
                f'</node>'
            )
        lines.append("</graph></graphml>")
        return "\n".join(lines), "application/xml"
    return json.dumps(items, ensure_ascii=False), "application/json"
