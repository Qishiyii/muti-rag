"""Indexing Service — 编排 4-stage pipeline: parse → extract → bridge → index

本版本使用同步方式在同一个 async 上下文中依次运行各 stage，配合 FastAPI
BackgroundTasks 在后台线程异步执行；生产可替换为 Celery（workers/ 结构就位）。
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import PipelineStageFailed
from app.core.logging import get_logger
from app.db.models import Document, ProcessingTask
from app.workers.bridge_task import run_bridge
from app.workers.extract_task import run_extract
from app.workers.index_task import run_index
from app.workers.parse_task import run_parse

log = get_logger("indexing")


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _update_doc_status(
    session: AsyncSession, doc: Document, status: str, error: dict | None = None
) -> None:
    doc.status = status
    doc.updated_at = _now()
    if error is not None:
        doc.error = error
    await session.flush()


async def _start_task(session: AsyncSession, task: ProcessingTask) -> None:
    task.state = "running"
    task.started_at = _now()
    await session.flush()


async def _finish_task(
    session: AsyncSession,
    task: ProcessingTask,
    *,
    state: str,
    progress: dict | None = None,
    artifacts: dict | None = None,
    error: str | None = None,
) -> None:
    task.state = state
    task.finished_at = _now()
    if progress is not None:
        task.progress = progress
    if artifacts is not None:
        task.artifacts = artifacts
    if error is not None:
        task.error_message = error
    await session.flush()


async def _get_stage_task(
    session: AsyncSession, document_id: str, stage: str
) -> ProcessingTask:
    res = await session.execute(
        select(ProcessingTask).where(
            ProcessingTask.document_id == document_id,
            ProcessingTask.stage == stage,
        )
    )
    existing = res.scalar_one_or_none()
    if existing:
        return existing
    task = ProcessingTask(document_id=document_id, stage=stage, state="pending")
    session.add(task)
    await session.flush()
    return task


async def ensure_all_tasks(session: AsyncSession, document_id: str) -> dict[str, ProcessingTask]:
    """为文档创建/补齐 4 个 stage 的 task 行（若已存在则沿用）。"""
    out: dict[str, ProcessingTask] = {}
    for stage in ("parse", "extract", "bridge", "index"):
        out[stage] = await _get_stage_task(session, document_id, stage)
    return out


async def run_pipeline(
    *,
    sessionmaker: async_sessionmaker[AsyncSession],
    document_id: str,
    local_path: Path,
    parser_options: dict,
) -> None:
    """完整 4 stage 流水线；异常时把对应 stage 置 failed 并终止。"""
    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        if not doc:
            log.error("pipeline.doc_missing", document_id=document_id)
            return
        tasks = await ensure_all_tasks(session, document_id)
        await session.commit()

    # ---------- 1. parse ----------
    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        await _update_doc_status(session, doc, "parsing")
        await _start_task(session, tasks["parse"])
        await session.commit()

    try:
        parse_out = run_parse(
            document_id=document_id,
            local_path=local_path,
            options=parser_options,
        )
    except Exception as e:  # noqa: BLE001
        log.exception("pipeline.parse_failed", document_id=document_id)
        async with sessionmaker() as session:
            doc = await session.get(Document, document_id)
            tasks = await ensure_all_tasks(session, document_id)
            await _finish_task(session, tasks["parse"], state="failed", error=str(e))
            await _update_doc_status(session, doc, "failed", error={"stage": "parse", "message": str(e)})
            await session.commit()
        return

    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        doc.page_count = parse_out["page_count"]
        doc.artifacts = {
            **(doc.artifacts or {}),
            "markdown_uri": parse_out["full_md_uri"],
            "layout_uri": parse_out["layout_uri"],
            "content_list_uri": parse_out["content_list_uri"],
        }
        await _finish_task(
            session,
            tasks["parse"],
            state="done",
            progress={
                "extracted_pages": parse_out["page_count"],
                "total_pages": parse_out["page_count"],
            },
            artifacts={
                "full_md_uri": parse_out["full_md_uri"],
                "layout_uri": parse_out["layout_uri"],
            },
        )
        await _update_doc_status(session, doc, "parsed")
        await session.commit()

    full_md_uri = parse_out["full_md_uri"]
    layout_uri = parse_out["layout_uri"]

    # ---------- 2. extract ----------
    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        await _update_doc_status(session, doc, "extracting")
        await _start_task(session, tasks["extract"])
        await session.commit()

    try:
        extract_out = run_extract(document_id=document_id, full_md_uri=full_md_uri)
    except Exception as e:  # noqa: BLE001
        log.exception("pipeline.extract_failed", document_id=document_id)
        async with sessionmaker() as session:
            doc = await session.get(Document, document_id)
            tasks = await ensure_all_tasks(session, document_id)
            await _finish_task(session, tasks["extract"], state="failed", error=str(e))
            await _update_doc_status(session, doc, "failed", error={"stage": "extract", "message": str(e)})
            await session.commit()
        return

    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        doc.artifacts = {**(doc.artifacts or {}), "raw_extractions_uri": extract_out["raw_uri"]}
        await _finish_task(
            session,
            tasks["extract"],
            state="done",
            progress={"count": extract_out["count"]},
            artifacts={"raw_uri": extract_out["raw_uri"]},
        )
        await session.commit()

    raw_extractions = extract_out["raw_extractions"]

    # ---------- 3. bridge ----------
    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        await _start_task(session, tasks["bridge"])
        await session.commit()

    try:
        bridge_out = run_bridge(
            document_id=document_id,
            layout_uri=layout_uri,
            raw_extractions=raw_extractions,
        )
    except Exception as e:  # noqa: BLE001
        log.exception("pipeline.bridge_failed", document_id=document_id)
        async with sessionmaker() as session:
            doc = await session.get(Document, document_id)
            tasks = await ensure_all_tasks(session, document_id)
            await _finish_task(session, tasks["bridge"], state="failed", error=str(e))
            await _update_doc_status(session, doc, "failed", error={"stage": "bridge", "message": str(e)})
            await session.commit()
        return

    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        doc.artifacts = {**(doc.artifacts or {}), "enhanced_extractions_uri": bridge_out["enhanced_uri"]}
        await _finish_task(
            session,
            tasks["bridge"],
            state="done",
            progress={"count": bridge_out["count"]},
            artifacts={"enhanced_uri": bridge_out["enhanced_uri"]},
        )
        await _update_doc_status(session, doc, "bridged")
        await session.commit()

    enhanced_extractions = bridge_out["enhanced_extractions"]

    # ---------- 4. index ----------
    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        await _start_task(session, tasks["index"])
        await session.commit()

    try:
        async with sessionmaker() as session:
            index_out = await run_index(
                session=session,
                document_id=document_id,
                enhanced_extractions=enhanced_extractions,
            )
            await session.commit()
    except Exception as e:  # noqa: BLE001
        log.exception("pipeline.index_failed", document_id=document_id)
        async with sessionmaker() as session:
            doc = await session.get(Document, document_id)
            tasks = await ensure_all_tasks(session, document_id)
            await _finish_task(session, tasks["index"], state="failed", error=str(e))
            await _update_doc_status(session, doc, "failed", error={"stage": "index", "message": str(e)})
            await session.commit()
        return

    # 统计
    classes = Counter(ex["extraction_class"] for ex in enhanced_extractions)

    async with sessionmaker() as session:
        doc = await session.get(Document, document_id)
        tasks = await ensure_all_tasks(session, document_id)
        await _finish_task(
            session,
            tasks["index"],
            state="done",
            progress={"count": index_out["count"]},
        )
        doc.stats = {
            "extraction_count": index_out["count"],
            "by_class": dict(classes),
        }
        await _update_doc_status(session, doc, "indexed")
        await session.commit()

    log.info(
        "pipeline.complete",
        document_id=document_id,
        extraction_count=index_out["count"],
    )
