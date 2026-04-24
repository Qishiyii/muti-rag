"""Admin / 系统路由 — 对齐 Backend-Architecture §5.6"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.rag_runner import faiss_store
from app.db.models import Document, Extraction, ProcessingTask
from app.deps import get_db
from app.settings import settings

router = APIRouter()


@router.get("/health", summary="liveness")
async def health() -> dict:
    return {
        "status": "ok",
        "app_env": settings.app_env,
        "mineru_mock": settings.mineru_mock_mode,
        "llm_mock": settings.llm_mock_mode,
    }


@router.get("/ready", summary="readiness")
async def ready(db: AsyncSession = Depends(get_db)) -> dict:
    # 简单地验证 DB 可访问
    try:
        await db.execute(select(func.count()).select_from(Document))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "db": db_ok,
        "faiss_size": faiss_store.size(),
        "storage_root": str(settings.storage_root_path),
    }


@router.get("/admin/stats", summary="系统统计")
async def admin_stats(db: AsyncSession = Depends(get_db)) -> dict:
    doc_count = (await db.execute(select(func.count()).select_from(Document))).scalar_one()
    ext_count = (
        await db.execute(select(func.count()).select_from(Extraction))
    ).scalar_one()
    running_tasks = (
        await db.execute(
            select(func.count())
            .select_from(ProcessingTask)
            .where(ProcessingTask.state.in_(("pending", "running")))
        )
    ).scalar_one()
    return {
        "documents": doc_count,
        "extractions": ext_count,
        "pending_or_running_tasks": running_tasks,
        "faiss_size": faiss_store.size(),
    }


@router.get("/admin/quota/mineru", summary="MinerU 配额（占位）")
async def mineru_quota() -> dict:
    # 实际生产需要通过 Redis 计数；原型给占位
    return {
        "daily_limit": 1000,
        "used_today": 0,
        "remaining": 1000,
        "mock_mode": settings.mineru_mock_mode,
    }


@router.get("/admin/models", summary="当前模型配置")
async def admin_models() -> dict:
    return {
        "llm": {
            "provider": "deepseek",
            "model_id": settings.deepseek_model_id,
            "base_url": settings.deepseek_base_url,
            "configured": not settings.llm_mock_mode,
        },
        "mineru": {
            "model_version": settings.mineru_model_version,
            "language": settings.mineru_language,
            "configured": not settings.mineru_mock_mode,
        },
        "embedding": {
            "provider": "hash",
            "dim": settings.embedding_dim,
            "note": "deterministic hash-based embedding (test only)",
        },
    }
