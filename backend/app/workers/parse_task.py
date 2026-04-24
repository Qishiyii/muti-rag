"""Stage 1: parse — 调用 MinerU 解析，产物写入 parsed/ 目录"""
from __future__ import annotations

import json
from pathlib import Path

from app.adapters.mineru_client import mineru_client
from app.adapters.storage import storage
from app.core.logging import get_logger

log = get_logger("worker.parse")


def run_parse(*, document_id: str, local_path: Path, options: dict) -> dict:
    """
    Returns:
        {
            "task_id": str,
            "page_count": int,
            "full_md_uri": str (local path),
            "layout_uri": str,
            "content_list_uri": str,
        }
    """
    log.info("parse.start", document_id=document_id)
    result = mineru_client.run(local_path=local_path, options=options)

    md_path = storage.parsed_path(document_id, "full.md")
    layout_path = storage.parsed_path(document_id, "layout.json")
    cl_path = storage.parsed_path(document_id, "content_list.json")

    storage.write_text(md_path, result.full_md)
    storage.write_text(layout_path, json.dumps(result.layout_json, ensure_ascii=False))
    storage.write_text(cl_path, json.dumps(result.content_list, ensure_ascii=False))

    log.info(
        "parse.done",
        document_id=document_id,
        pages=result.page_count,
        task_id=result.task_id,
    )

    return {
        "task_id": result.task_id,
        "page_count": result.page_count,
        "full_md_uri": str(md_path),
        "layout_uri": str(layout_path),
        "content_list_uri": str(cl_path),
    }
