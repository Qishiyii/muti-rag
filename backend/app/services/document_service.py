"""Document Service — 文档上传、列表、详情、删除"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.rag_runner import faiss_store
from app.adapters.storage import storage
from app.core.errors import DocumentNotFound, InvalidUpload
from app.core.logging import get_logger
from app.db.models import Document, ProcessingTask
from app.schemas.document import (
    DocumentArtifacts,
    DocumentCreated,
    DocumentDetail,
    DocumentList,
    DocumentListItem,
    DocumentStats,
    PipelineStageInfo,
)
from app.settings import settings

log = get_logger("document.service")


_ALLOWED_EXTS = {".pdf", ".docx", ".pptx", ".html", ".htm", ".png", ".jpg", ".jpeg", ".webp"}


def _mime_from_filename(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".html": "text/html",
        ".htm": "text/html",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(ext, "application/octet-stream")


async def upload_document(
    *,
    session: AsyncSession,
    file: UploadFile,
    language: str,
    model_version: str,
    enable_table: bool,
    enable_formula: bool,
    is_ocr: bool,
    tags: list[str],
) -> tuple[Document, Path]:
    """上传文件，返回 (document, 本地存储路径)。"""
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    if ext not in _ALLOWED_EXTS:
        raise InvalidUpload(
            f"Unsupported file extension: {ext}",
            details={"allowed": sorted(_ALLOWED_EXTS)},
        )

    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise InvalidUpload(
            f"File too large ({len(data)} bytes > {settings.max_upload_bytes})"
        )

    sha = hashlib.sha256(data).hexdigest()

    # 查重：同 SHA 已存在直接返回（幂等）
    res = await session.execute(select(Document).where(Document.sha256 == sha))
    existing = res.scalar_one_or_none()
    if existing is not None:
        log.info("document.dedup_hit", document_id=existing.id, sha=sha[:10])
        # 仍然写一次文件（若已被清理），但不重建 DB
        local_path = storage.raw_path(existing.id, filename)
        if not local_path.exists():
            storage.write_bytes(local_path, data)
        return existing, local_path

    doc = Document(
        filename=filename,
        mime_type=_mime_from_filename(filename),
        size_bytes=len(data),
        sha256=sha,
        language=language,
        parser_options={
            "model_version": model_version,
            "enable_table": enable_table,
            "enable_formula": enable_formula,
            "is_ocr": is_ocr,
        },
        tags=tags,
        status="created",
        storage_uri="",  # 下面填
    )
    session.add(doc)
    await session.flush()

    local_path = storage.raw_path(doc.id, filename)
    storage.write_bytes(local_path, data)
    doc.storage_uri = storage.raw_uri(doc.id, filename)
    doc.artifacts = {"origin_uri": str(local_path)}

    log.info("document.created", document_id=doc.id, filename=filename)
    return doc, local_path


def to_created(doc: Document, pipeline_task_id: str | None = None) -> DocumentCreated:
    return DocumentCreated(
        document_id=doc.id,
        status=doc.status,
        filename=doc.filename,
        size_bytes=doc.size_bytes,
        storage_uri=doc.storage_uri,
        pipeline=(
            PipelineStageInfo(stage="parse", task_id=pipeline_task_id, state="pending")
            if pipeline_task_id
            else None
        ),
        created_at=doc.created_at,
    )


async def list_documents(
    session: AsyncSession,
    *,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> DocumentList:
    stmt = select(Document)
    if status:
        stmt = stmt.where(Document.status == status)
    stmt = stmt.order_by(Document.created_at.desc())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await session.execute(count_stmt)).scalar_one()

    page = max(1, page)
    page_size = max(1, min(100, page_size))
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)

    res = await session.execute(stmt)
    docs = res.scalars().all()
    items = [
        DocumentListItem(
            document_id=d.id,
            filename=d.filename,
            status=d.status,
            page_count=d.page_count,
            size_bytes=d.size_bytes,
            language=d.language,
            tags=d.tags or [],
            created_at=d.created_at,
            indexed_at=d.updated_at if d.status == "indexed" else None,
        )
        for d in docs
    ]
    return DocumentList(items=items, total=total, page=page, page_size=page_size)


async def get_document(session: AsyncSession, document_id: str) -> DocumentDetail:
    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(
            f"Document {document_id} not found",
            details={"document_id": document_id},
        )
    artifacts = doc.artifacts or {}
    return DocumentDetail(
        document_id=doc.id,
        filename=doc.filename,
        mime_type=doc.mime_type,
        size_bytes=doc.size_bytes,
        page_count=doc.page_count,
        status=doc.status,
        parser_options=doc.parser_options or {},
        artifacts=DocumentArtifacts(
            origin_url=artifacts.get("origin_uri"),
            markdown_url=artifacts.get("markdown_uri"),
            layout_url=artifacts.get("layout_uri"),
            extractions_url=artifacts.get("enhanced_extractions_uri"),
        ),
        stats=DocumentStats(
            extraction_count=(doc.stats or {}).get("extraction_count", 0),
            by_class=(doc.stats or {}).get("by_class", {}),
        ),
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


async def delete_document(session: AsyncSession, document_id: str) -> None:
    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(
            f"Document {document_id} not found",
            details={"document_id": document_id},
        )
    # FAISS 删除
    faiss_store.remove_by_document(document_id)
    # OSS / 本地文件删除
    storage.delete_document(document_id)
    # DB 级联删除
    await session.delete(doc)
    await session.flush()
    log.info("document.deleted", document_id=document_id)


async def get_markdown(session: AsyncSession, document_id: str) -> str:
    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")
    uri = (doc.artifacts or {}).get("markdown_uri")
    if not uri:
        raise DocumentNotFound("Markdown artifact not yet available")
    return Path(uri).read_text(encoding="utf-8")


async def get_layout_json(session: AsyncSession, document_id: str) -> dict:
    import json

    doc = await session.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")
    uri = (doc.artifacts or {}).get("layout_uri")
    if not uri:
        raise DocumentNotFound("Layout artifact not yet available")
    return json.loads(Path(uri).read_text(encoding="utf-8"))
