"""Documents router — 对齐 Backend-Architecture §5.2"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import async_session_maker, get_db
from app.schemas.document import DocumentCreated, DocumentDetail, DocumentList
from app.services import document_service, indexing_service

router = APIRouter()


@router.post(
    "",
    response_model=DocumentCreated,
    status_code=status.HTTP_202_ACCEPTED,
    summary="上传文档",
)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File()],
    language: Annotated[str, Form()] = "ch",
    model_version: Annotated[str, Form()] = "pipeline",
    enable_table: Annotated[bool, Form()] = True,
    enable_formula: Annotated[bool, Form()] = True,
    is_ocr: Annotated[bool, Form()] = False,
    auto_index: Annotated[bool, Form()] = True,
    tags: Annotated[str, Form()] = "",
    db: AsyncSession = Depends(get_db),
) -> DocumentCreated:
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    doc, local_path = await document_service.upload_document(
        session=db,
        file=file,
        language=language,
        model_version=model_version,
        enable_table=enable_table,
        enable_formula=enable_formula,
        is_ocr=is_ocr,
        tags=tag_list,
    )
    await db.commit()

    pipeline_task_id = None
    if auto_index and doc.status == "created":
        # 初始化 pipeline tasks（parse/extract/bridge/index）行
        tasks = await indexing_service.ensure_all_tasks(db, doc.id)
        pipeline_task_id = tasks["parse"].id
        await db.commit()

        parser_options = doc.parser_options or {}
        background_tasks.add_task(
            indexing_service.run_pipeline,
            sessionmaker=async_session_maker,
            document_id=doc.id,
            local_path=local_path,
            parser_options=parser_options,
        )

    return document_service.to_created(doc, pipeline_task_id=pipeline_task_id)


@router.get("", response_model=DocumentList, summary="列出文档")
async def list_documents(
    status_filter: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
) -> DocumentList:
    return await document_service.list_documents(
        db, status=status_filter, page=page, page_size=page_size
    )


@router.get("/{document_id}", response_model=DocumentDetail, summary="文档详情")
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> DocumentDetail:
    return await document_service.get_document(db, document_id)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除文档",
)
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    await document_service.delete_document(db, document_id)
    await db.commit()


@router.get(
    "/{document_id}/markdown",
    response_class=PlainTextResponse,
    summary="下载 Markdown",
)
async def get_markdown(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> PlainTextResponse:
    content = await document_service.get_markdown(db, document_id)
    return PlainTextResponse(content, media_type="text/markdown")


@router.get("/{document_id}/layout", summary="下载 layout.json")
async def get_layout(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    data = await document_service.get_layout_json(db, document_id)
    return JSONResponse(data)
