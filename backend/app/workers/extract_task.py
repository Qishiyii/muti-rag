"""Stage 2: extract — LangExtract 从 full.md 抽取实体"""
from __future__ import annotations

import json
from pathlib import Path

from app.adapters.langextract_runner import langextract_runner
from app.adapters.storage import storage
from app.core.logging import get_logger

log = get_logger("worker.extract")


def run_extract(*, document_id: str, full_md_uri: str) -> dict:
    """返回 raw extractions（未合并 layout 前）+ 产物路径"""
    md_path = Path(full_md_uri)
    text = md_path.read_text(encoding="utf-8")
    raw = langextract_runner.extract(text, document_id=document_id)

    raw_path = storage.extractions_dir(document_id) / "raw.jsonl"
    with raw_path.open("w", encoding="utf-8") as f:
        for item in raw:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    log.info("extract.done", document_id=document_id, count=len(raw))
    return {"count": len(raw), "raw_uri": str(raw_path), "raw_extractions": raw}
