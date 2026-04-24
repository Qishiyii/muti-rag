"""Bridge Pipeline：将 LangExtract 原始输出 + MinerU layout.json 合并。

输入：
    - raw_extractions：LangExtract 产物（含 extraction_class / extraction_text / char_interval）
    - layout_json：MinerU 布局信息（含每页 pdf_info → para_blocks → spans）
    - full_md_text：已拼接的 Markdown 文本（用于 char_interval 对齐）

输出：
    enhanced_extractions：每条补齐 page_idx / block_type / pixel_bbox / normalized_bbox

策略：
    遍历 layout_json 的 spans，得到每个 span 在 full_md 中的文本位置（按出现顺序累加）；
    然后根据 extraction.char_interval 或 extraction.extraction_text 命中的 span，继承该 span 的
    page_idx / block_type / pixel_bbox / page_size。
"""
from __future__ import annotations

from dataclasses import dataclass

from app.core.logging import get_logger

log = get_logger("bridge")


@dataclass
class _Span:
    text: str
    start: int  # 在拼接 full_text 中的起始字符位置
    end: int
    page_idx: int
    page_size: tuple[int, int]
    block_type: str
    pixel_bbox: tuple[int, int, int, int]


def _enumerate_spans(layout_json: dict) -> list[_Span]:
    """遍历 layout_json 所有 spans，并用拼接后的顺序记录位置。

    采用保守策略：每个 span 独立成段，拼接时使用 "\n" 连接，
    char 位置只用作 page/bbox 查找的参考，不要求与 full.md 完全一致。
    """
    spans: list[_Span] = []
    cursor = 0
    for page in layout_json.get("pdf_info", []):
        page_idx = page.get("page_idx", 0)
        size = page.get("page_size") or [595, 842]
        page_size = (int(size[0]), int(size[1]))
        blocks = page.get("para_blocks") or page.get("preproc_blocks") or []
        for block in blocks:
            btype = block.get("type", "text")
            for line in block.get("lines", []):
                for sp in line.get("spans", []):
                    content = (sp.get("content") or "").strip()
                    if not content:
                        continue
                    bbox = sp.get("bbox") or [0, 0, 0, 0]
                    pb = (int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))
                    spans.append(
                        _Span(
                            text=content,
                            start=cursor,
                            end=cursor + len(content),
                            page_idx=page_idx,
                            page_size=page_size,
                            block_type=btype,
                            pixel_bbox=pb,
                        )
                    )
                    cursor += len(content) + 1  # +1 换行符
    return spans


def _find_span_for_extraction(
    extraction_text: str, spans: list[_Span]
) -> _Span | None:
    if not extraction_text:
        return None
    # 精确子串优先
    for sp in spans:
        if extraction_text in sp.text:
            return sp
    # 退化：不区分大小写
    low = extraction_text.lower()
    for sp in spans:
        if low in sp.text.lower():
            return sp
    return None


def _pixel_to_normalized(
    bbox: tuple[int, int, int, int], page_size: tuple[int, int]
) -> list[int]:
    max_dim = max(page_size[0], page_size[1]) or 1
    return [
        int(bbox[0] / max_dim * 1000),
        int(bbox[1] / max_dim * 1000),
        int(bbox[2] / max_dim * 1000),
        int(bbox[3] / max_dim * 1000),
    ]


def enhance_extractions(
    raw_extractions: list[dict],
    layout_json: dict,
) -> list[dict]:
    """合并 layout 信息，返回增强后的 extractions（字典列表）。"""
    spans = _enumerate_spans(layout_json)
    enhanced: list[dict] = []
    for raw in raw_extractions:
        text = raw.get("extraction_text", "")
        sp = _find_span_for_extraction(text, spans)
        if sp is None:
            page_idx = 0
            page_size = [595, 842]
            block_type = "text"
            pixel_bbox = [0, 0, 0, 0]
            alignment = raw.get("alignment_status") or "match_lesser"
        else:
            page_idx = sp.page_idx
            page_size = list(sp.page_size)
            block_type = sp.block_type
            pixel_bbox = list(sp.pixel_bbox)
            alignment = raw.get("alignment_status") or "match_exact"

        enhanced.append(
            {
                "extraction_class": raw.get("extraction_class", "OTHER"),
                "extraction_text": text,
                "page_idx": page_idx,
                "page_size": page_size,
                "block_type": block_type,
                "pixel_bbox": pixel_bbox,
                "normalized_bbox": _pixel_to_normalized(
                    tuple(pixel_bbox), tuple(page_size)
                ),
                "char_interval": raw.get("char_interval") or {},
                "attributes": raw.get("attributes") or {},
                "alignment_status": alignment,
            }
        )
    log.info("bridge.enhance", total=len(enhanced))
    return enhanced
