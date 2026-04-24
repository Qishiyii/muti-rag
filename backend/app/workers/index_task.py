"""Stage 4: index — enhanced extractions → FAISS + DB 物化"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.rag_runner import index_extractions
from app.core.logging import get_logger
from app.db.models import Extraction

log = get_logger("worker.index")


async def run_index(
    *,
    session: AsyncSession,
    document_id: str,
    enhanced_extractions: list[dict],
) -> dict:
    """
    1. 调用 rag_runner.index_extractions → FAISS 写入 + 生成 extraction_id
    2. 同步写入 Extraction 表（便于按文档/页查询）
    """
    # 为每条实体生成稳定 ID 并注入（rag 层会用同一个 ID 注册）
    import uuid

    for ex in enhanced_extractions:
        ex.setdefault("extraction_id", f"ext_{uuid.uuid4().hex[:20]}")

    pairs = index_extractions(document_id, enhanced_extractions)
    vid_map = {ext_id: vid for ext_id, vid in pairs}

    # 写入 DB
    rows = []
    for ex in enhanced_extractions:
        rows.append(
            Extraction(
                id=ex["extraction_id"],
                document_id=document_id,
                extraction_class=ex["extraction_class"],
                extraction_text=ex["extraction_text"],
                page_idx=int(ex.get("page_idx", 0)),
                block_type=ex.get("block_type", "text"),
                pixel_bbox=list(ex.get("pixel_bbox", [])),
                normalized_bbox=list(ex.get("normalized_bbox", [])),
                char_interval=dict(ex.get("char_interval", {})),
                attributes=dict(ex.get("attributes", {})),
                alignment_status=ex.get("alignment_status", "match_exact"),
                faiss_vector_id=vid_map.get(ex["extraction_id"]),
            )
        )
    session.add_all(rows)
    await session.flush()

    log.info("index.done", document_id=document_id, count=len(rows))
    return {"count": len(rows)}
