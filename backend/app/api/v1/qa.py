"""QA router — 对齐 Backend-Architecture §5.5"""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.schemas.qa import (
    QAFeedbackRequest,
    QAMessagesList,
    QAResponse,
    QueryRequest,
    SessionCreateRequest,
    SessionCreateResponse,
)
from app.services import rag_service

router = APIRouter()


@router.post(
    "/sessions",
    response_model=SessionCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建 QA 会话",
)
async def create_session(
    body: SessionCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> SessionCreateResponse:
    resp = await rag_service.create_session(db, body)
    await db.commit()
    return resp


@router.post(
    "/sessions/{session_id}/query",
    response_model=QAResponse,
    summary="单轮问答（同步）",
)
async def query(
    session_id: str,
    body: QueryRequest,
    db: AsyncSession = Depends(get_db),
) -> QAResponse:
    resp = await rag_service.query(
        db,
        session_id=session_id,
        question=body.question,
        options=body.options,
    )
    await db.commit()
    return resp


@router.get(
    "/sessions/{session_id}/messages",
    response_model=QAMessagesList,
    summary="会话消息历史",
)
async def list_messages(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> QAMessagesList:
    return await rag_service.list_messages(db, session_id)


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除会话",
)
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    await rag_service.delete_session(db, session_id)
    await db.commit()


@router.post("/feedback", summary="答案反馈（占位）")
async def feedback(body: QAFeedbackRequest) -> dict:
    return {"ok": True, "message_id": body.message_id, "rating": body.rating}
