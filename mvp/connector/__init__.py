# Copyright 2025
"""MinerU + LangExtract 连接器模块

提供 MinerU layout.json 到 LangExtract 的转换功能。
"""

from .coordinate import (
    BoundingBox,
    pixel_to_normalized,
    normalized_to_pixel,
    char_interval_to_pixel_coords,
)

from .mineru_parser import (
    MinerULayoutParser,
    SpanData,
)

from .layout_mapper import (
    SKIP_TYPES,
    is_valid_span,
    extract_span_text,
    span_to_document_id,
    span_to_additional_context,
    span_to_document,
    spans_to_documents,
    group_spans_by_page,
)

from .pipeline import (
    MinerULangExtractPipeline,
    load_layout_json,
    extract_spans_from_layout,
    convert_spans_to_documents,
    enhance_extractions_with_layout,
    run_mineru_to_langextract,
)

__all__ = [
    # coordinate
    "BoundingBox",
    "pixel_to_normalized",
    "normalized_to_pixel",
    "char_interval_to_pixel_coords",
    # mineru_parser
    "MinerULayoutParser",
    "SpanData",
    # layout_mapper
    "SKIP_TYPES",
    "is_valid_span",
    "extract_span_text",
    "span_to_document_id",
    "span_to_additional_context",
    "span_to_document",
    "spans_to_documents",
    "group_spans_by_page",
    # pipeline
    "MinerULangExtractPipeline",
    "load_layout_json",
    "extract_spans_from_layout",
    "convert_spans_to_documents",
    "enhance_extractions_with_layout",
    "run_mineru_to_langextract",
]