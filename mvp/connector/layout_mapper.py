# Copyright 2025
"""Layout 到 LangExtract Document 转换器

将 MinerU SpanData 转换为 LangExtract Document 对象，
处理类型过滤、文本提取等。
"""

from typing import Any
from .mineru_parser import SpanData


# 需要跳过的 block 类型（页眉、页脚、页码等）
SKIP_TYPES = {
    "header",
    "footer",
    "page_number",
    "footnote",
    "endnote",
    "annotation",
}


def is_valid_span(span: SpanData) -> bool:
    """
    判断 span 是否有效（可提取文本）

    Args:
        span: SpanData 实例

    Returns:
        True if span should be processed
    """
    if span.block_type in SKIP_TYPES:
        return False
    if not span.content or not span.content.strip():
        return False
    return True


def extract_span_text(span: SpanData) -> str:
    """
    从 span 提取可处理文本

    对于表格等特殊类型，可能需要特殊处理。

    Args:
        span: SpanData 实例

    Returns:
        提取的文本内容
    """
    text = span.content.strip()

    # 表格块：提取 table_body 字段（如果有）
    # 这里简化处理，实际可能需要更复杂的逻辑
    if span.block_type == "table" and isinstance(text, str):
        # 如果 text 是 JSON 字符串，尝试解析
        import json
        try:
            table_data = json.loads(text)
            if isinstance(table_data, dict) and "table_body" in table_data:
                return table_data["table_body"]
        except (json.JSONDecodeError, TypeError):
            pass

    return text


def span_to_document_id(span: SpanData) -> str:
    """
    生成 Document ID

    格式：p{pidx}s{span_idx}

    Args:
        span: SpanData 实例

    Returns:
        唯一文档 ID
    """
    return f"p{span.page_idx}s{span.span_index}"


def span_to_additional_context(span: SpanData) -> str:
    """
    生成 additional_context 字符串

    格式：type:{block_type}

    Args:
        span: SpanData 实例

    Returns:
        上下文字符串
    """
    return f"type:{span.block_type}"


def span_to_document(span: SpanData) -> dict[str, Any] | None:
    """
    将单个 SpanData 转换为 LangExtract Document 兼容字典

    Args:
        span: SpanData 实例

    Returns:
        包含 text, document_id, additional_context 的字典，如果 span 无效则返回 None
    """
    if not is_valid_span(span):
        return None

    text = extract_span_text(span)
    if not text:
        return None

    return {
        "text": text,
        "document_id": span_to_document_id(span),
        "additional_context": span_to_additional_context(span),
        "_span_data": span,  # 保留原始数据用于后续映射
    }


def spans_to_documents(spans: list[SpanData]) -> list[dict[str, Any]]:
    """
    将 SpanData 列表转换为 LangExtract Document 列表

    Args:
        spans: SpanData 列表

    Returns:
        Document 兼容字典列表
    """
    documents = []
    for span in spans:
        doc = span_to_document(span)
        if doc is not None:
            documents.append(doc)
    return documents


def group_spans_by_page(spans: list[SpanData]) -> dict[int, list[SpanData]]:
    """
    将 spans 按页面分组

    Args:
        spans: SpanData 列表

    Returns:
        {page_idx: [spans]} 字典
    """
    by_page: dict[int, list[SpanData]] = {}
    for span in spans:
        if span.page_idx not in by_page:
            by_page[span.page_idx] = []
        by_page[span.page_idx].append(span)
    return by_page