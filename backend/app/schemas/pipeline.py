"""Pipeline schemas - 对齐 Backend-Architecture §5.3"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

Stage = Literal["parse", "extract", "bridge", "index"]
TaskState = Literal["pending", "running", "done", "failed", "cancelled"]
OverallState = Literal["pending", "running", "done", "failed"]


class PipelineStageDetail(BaseModel):
    stage: Stage
    state: TaskState
    external_id: str | None = None
    progress: dict[str, Any] | None = None
    artifacts: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class PipelineStatus(BaseModel):
    document_id: str
    overall_state: OverallState
    current_stage: Stage | None = None
    stages: list[PipelineStageDetail] = Field(default_factory=list)


class PipelineStageInit(BaseModel):
    stage: Stage
    task_id: str
    state: TaskState


class PipelineTriggerResponse(BaseModel):
    pipeline_id: str
    stages: list[PipelineStageInit]


class PipelineTriggerRequest(BaseModel):
    stages: list[Stage] = Field(default_factory=lambda: ["parse", "extract", "bridge", "index"])
    force: bool = False
