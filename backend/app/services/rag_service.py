"""RAG Service — 会话管理 + Agentic 查询"""
from __future__ import annotations

import time
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.rag_runner import agentic_query
from app.core.errors import SessionNotFound
from app.core.logging import get_logger
from app.db.models import QAMessage, QASession
from app.schemas.qa import (
    QAMessageItem,
    QAMessagesList,
    QAResponse,
    QASource,
    QueryOptions,
    SessionCreateRequest,
    SessionCreateResponse,
)

log = get_logger("rag.service")


async def create_session(
    session: AsyncSession, body: SessionCreateRequest
) -> SessionCreateResponse:
    qs = QASession(
        title=body.title or "New Session",
        document_ids=body.document_ids or [],
    )
    session.add(qs)
    await session.flush()
    log.info("qa.session_created", session_id=qs.id)
    return SessionCreateResponse(
        session_id=qs.id, title=qs.title, created_at=qs.created_at
    )


async def delete_session(session: AsyncSession, session_id: str) -> None:
    qs = await session.get(QASession, session_id)
    if not qs:
        raise SessionNotFound(f"Session {session_id} not found")
    await session.delete(qs)
    await session.flush()


async def list_messages(
    session: AsyncSession, session_id: str
) -> QAMessagesList:
    qs = await session.get(QASession, session_id)
    if not qs:
        raise SessionNotFound(f"Session {session_id} not found")
    stmt = (
        select(QAMessage)
        .where(QAMessage.session_id == session_id)
        .order_by(QAMessage.created_at.asc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    items = [
        QAMessageItem(
            message_id=r.id,
            role=r.role,
            content=r.content,
            sources=[QASource(**s) for s in (r.sources or [])],
            created_at=r.created_at,
        )
        for r in rows
    ]
    return QAMessagesList(session_id=session_id, items=items)


async def query(
    session: AsyncSession,
    *,
    session_id: str,
    question: str,
    options: QueryOptions,
) -> QAResponse:
    qs = await session.get(QASession, session_id)
    if not qs:
        raise SessionNotFound(f"Session {session_id} not found")

    # 记录用户消息
    user_msg = QAMessage(
        session_id=session_id,
        role="user",
        content=question,
    )
    session.add(user_msg)
    await session.flush()

    # 调用 Agentic-RAG
    t0 = time.perf_counter()
    result = agentic_query(
        question,
        document_ids=qs.document_ids or None,
        top_k=options.top_k,
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)

    # 记录助手消息
    assistant_msg = QAMessage(
        session_id=session_id,
        role="assistant",
        content=result.answer,
        sources=result.sources,
        trace={
            "retrieved": result.retrieved,
            "last_node": result.last_node,
            "retrieval_context": result.retrieval_context,
        },
        usage=result.usage,
        latency_ms=latency_ms,
    )
    session.add(assistant_msg)
    await session.flush()

    return QAResponse(
        session_id=session_id,
        message_id=assistant_msg.id,
        answer=result.answer,
        sources=[QASource(**s) for s in result.sources],
        retrieved=result.retrieved,
        last_node=result.last_node,
        retrieval_context=result.retrieval_context if options.return_retrieval_context else None,
        usage=result.usage,
        latency_ms=latency_ms,
    )
