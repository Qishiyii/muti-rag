"""FastAPI 应用入口 — 对齐 Backend-Architecture §4.1"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import admin, documents, extractions, pipeline, qa
from app.core.errors import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.middleware import RequestIDMiddleware
from app.db.models import Base
from app.db.session import engine
from app.settings import settings

log = get_logger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    log.info(
        "startup",
        env=settings.app_env,
        mineru_mock=settings.mineru_mock_mode,
        llm_mock=settings.llm_mock_mode,
        db=str(engine.url),
    )
    # 初始化数据库 schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()
    log.info("shutdown")


app = FastAPI(
    title="Multi-Modal RAG Backend",
    version="0.1.0",
    description="GraphRAG backend per Backend-Architecture-v0.1.md",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestIDMiddleware)

register_exception_handlers(app)

# 路由装载
app.include_router(admin.router, prefix=settings.api_prefix, tags=["system"])
app.include_router(
    documents.router,
    prefix=f"{settings.api_prefix}/documents",
    tags=["documents"],
)
app.include_router(pipeline.router, prefix=settings.api_prefix, tags=["pipeline"])
app.include_router(extractions.router, prefix=settings.api_prefix, tags=["extractions"])
app.include_router(qa.router, prefix=f"{settings.api_prefix}/qa", tags=["qa"])


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "service": "muti-rag-backend",
        "version": "0.1.0",
        "docs": "/api/docs",
        "openapi": "/api/openapi.json",
    }
