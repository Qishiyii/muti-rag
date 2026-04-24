"""Stage 3: bridge — 合并 layout.json + raw extractions → enhanced extractions"""
from __future__ import annotations

import json
from pathlib import Path

from app.adapters.bridge_runner import enhance_extractions
from app.adapters.storage import storage
from app.core.logging import get_logger

log = get_logger("worker.bridge")


def run_bridge(
    *,
    document_id: str,
    layout_uri: str,
    raw_extractions: list[dict],
) -> dict:
    layout_json = json.loads(Path(layout_uri).read_text(encoding="utf-8"))
    enhanced = enhance_extractions(raw_extractions, layout_json)

    enhanced_path = storage.extractions_dir(document_id) / "enhanced.jsonl"
    with enhanced_path.open("w", encoding="utf-8") as f:
        for item in enhanced:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    log.info("bridge.done", document_id=document_id, count=len(enhanced))
    return {
        "count": len(enhanced),
        "enhanced_uri": str(enhanced_path),
        "enhanced_extractions": enhanced,
    }
