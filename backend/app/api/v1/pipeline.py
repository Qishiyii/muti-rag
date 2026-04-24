"""Pipeline router — 对齐 Backend-Architecture §5.3"""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DocumentNotFound, PipelineStageFailed
from app.db.models import Document, ProcessingTask
from app.deps import async_session_maker, get_db
from app.schemas.pipeline import (
    PipelineStageDetail,
    PipelineStageInit,
    PipelineStatus,
    PipelineTriggerRequest,
    PipelineTriggerResponse,
)
from app.services import indexing_service

router = APIRouter()


async def _load_tasks(
    session: AsyncSession, document_id: str
) -> list[ProcessingTask]:
    stmt = (
        select(ProcessingTask)
        .where(ProcessingTask.document_id == document_id)
        .order_by(ProcessingTask.stage.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


def _overall_state(doc_status: str) -> str:
    return {
        "created": "pending",
        "parsing": "running",
        "parsed": "running",
        "extracting": "running",
        "bridged": "running",
        "indexed": "done",
        "failed": "failed",
    }.get(doc_status, "pending")


@router.get(
    "/documents/{document_id}/pipeline",
    response_model=PipelineStatus,
    summary="查询 Pipeline 状态",
)
async def get_pipeline(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> PipelineStatus:
    doc = await db.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")
    tasks = await _load_tasks(db, document_id)
    # 按固定顺序返回
    order = {"parse": 0, "extract": 1, "bridge": 2, "index": 3}
    tasks.sort(key=lambda t: order.get(t.stage, 99))
    stages = [
        PipelineStageDetail(
            stage=t.stage,  # type: ignore[arg-type]
            state=t.state,  # type: ignore[arg-type]
            external_id=t.external_id,
            progress=t.progress or None,
            artifacts=t.artifacts or None,
            error_message=t.error_message,
            started_at=t.started_at,
            finished_at=t.finished_at,
        )
        for t in tasks
    ]
    current_stage = None
    for s in stages:
        if s.state == "running":
            current_stage = s.stage
            break
    return PipelineStatus(
        document_id=document_id,
        overall_state=_overall_state(doc.status),  # type: ignore[arg-type]
        current_stage=current_stage,
        stages=stages,
    )


@router.post(
    "/documents/{document_id}/pipeline",
    response_model=PipelineTriggerResponse,
    status_code=202,
    summary="手动触发 Pipeline",
)
async def trigger_pipeline(
    document_id: str,
    body: PipelineTriggerRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> PipelineTriggerResponse:
    from pathlib import Path

    doc = await db.get(Document, document_id)
    if not doc:
        raise DocumentNotFound(f"Document {document_id} not found")

    artifacts = doc.artifacts or {}
    origin_uri = artifacts.get("origin_uri")
    if not origin_uri:
        raise PipelineStageFailed("Document has no origin file; cannot re-run pipeline")

    tasks = await indexing_service.ensure_all_tasks(db, document_id)
    # 重置状态
    for stage_name, t in tasks.items():
        t.state = "pending"
        t.started_at = None
        t.finished_at = None
        t.error_message = None
    doc.status = "created"
    await db.commit()

    background_tasks.add_task(
        indexing_service.run_pipeline,
        sessionmaker=async_session_maker,
        document_id=document_id,
        local_path=Path(origin_uri),
        parser_options=doc.parser_options or {},
    )

    return PipelineTriggerResponse(
        pipeline_id=f"pipe_{document_id[:12]}",
        stages=[
            PipelineStageInit(stage=s, task_id=tasks[s].id, state="pending")  # type: ignore[arg-type]
            for s in ("parse", "extract", "bridge", "index")
        ],
    )


@router.get(
    "/pipeline/tasks/{task_id}",
    response_model=PipelineStageDetail,
    summary="查询单个 stage 任务",
)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)) -> PipelineStageDetail:
    t = await db.get(ProcessingTask, task_id)
    if not t:
        raise DocumentNotFound(f"Task {task_id} not found", details={"task_id": task_id})
    return PipelineStageDetail(
        stage=t.stage,  # type: ignore[arg-type]
        state=t.state,  # type: ignore[arg-type]
        external_id=t.external_id,
        progress=t.progress or None,
        artifacts=t.artifacts or None,
        error_message=t.error_message,
        started_at=t.started_at,
        finished_at=t.finished_at,
    )


@router.post("/pipeline/tasks/{task_id}/cancel", summary="取消任务（占位）")
async def cancel_task(task_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    t = await db.get(ProcessingTask, task_id)
    if not t:
        raise DocumentNotFound(f"Task {task_id} not found")
    if t.state in ("pending", "running"):
        t.state = "cancelled"
        await db.commit()
    return {"task_id": task_id, "state": t.state}


@router.post("/pipeline/tasks/{task_id}/retry", summary="重试任务（占位）")
async def retry_task(task_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    t = await db.get(ProcessingTask, task_id)
    if not t:
        raise DocumentNotFound(f"Task {task_id} not found")
    if t.state != "failed":
        return {"task_id": task_id, "state": t.state, "message": "not in failed state"}
    t.state = "pending"
    t.error_message = None
    await db.commit()
    return {"task_id": task_id, "state": t.state}
