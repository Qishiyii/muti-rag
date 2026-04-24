"""Celery 配置占位 — 生产部署时启用。

本地同步模式通过 FastAPI BackgroundTasks 直接调度 indexing_service.run_pipeline，
这里保留 Celery 应用实例以便后续迁移。
"""
from __future__ import annotations

try:
    from celery import Celery

    celery_app: "Celery | None" = Celery(
        "muti_rag",
        broker="redis://localhost:6379/1",
        backend="redis://localhost:6379/2",
    )
    celery_app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        task_always_eager=True,  # 本地同步
    )
except Exception:  # noqa: BLE001  # celery 未安装时忽略
    celery_app = None
