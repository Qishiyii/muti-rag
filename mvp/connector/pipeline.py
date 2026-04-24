# Copyright 2025
"""MinerU + LangExtract 完整 Pipeline

整合 MinerU 文档解析与 LangExtract 实体抽取的完整流程。
"""

import os
import json
from pathlib import Path
from typing import Any, Iterator, Sequence

from .mineru_parser import MinerULayoutParser, SpanData
from .layout_mapper import spans_to_documents, span_to_document_id
from .coordinate import pixel_to_normalized


def load_layout_json(layout_path: Path) -> MinerULayoutParser:
    """
    加载 layout.json 文件

    Args:
        layout_path: layout.json 路径

    Returns:
        MinerULayoutParser 实例
    """
    return MinerULayoutParser(layout_path)


def extract_spans_from_layout(layout_path: Path) -> list[SpanData]:
    """
    从 layout.json 提取所有 spans

    Args:
        layout_path: layout.json 路径

    Returns:
        SpanData 列表
    """
    parser = MinerULayoutParser(layout_path)
    return parser.extract_spans()


def convert_spans_to_documents(spans: list[SpanData]) -> list[dict[str, Any]]:
    """
    将 spans 转换为 LangExtract Document 格式

    Args:
        spans: SpanData 列表

    Returns:
        Document 字典列表
    """
    return spans_to_documents(spans)


def enhance_extractions_with_layout(
    extractions: list[dict],
    documents: list[dict[str, Any]]
) -> list[dict]:
    """
    为 LangExtract 抽取结果增强 MinerU 布局信息

    Args:
        extractions: LangExtract 抽取结果列表
        documents: 转换后的 Document 列表

    Returns:
        增强后的抽取结果
    """
    # 构建 document_id -> span_data 映射
    doc_to_span = {}
    for doc in documents:
        if "_span_data" in doc:
            doc_to_span[doc["document_id"]] = doc["_span_data"]

    enhanced = []
    for ext in extractions:
        enhanced_ext = ext.copy()

        # 查找对应的 span
        doc_id = ext.get("document_id", "")
        if doc_id in doc_to_span:
            span = doc_to_span[doc_id]

            # 添加像素坐标
            enhanced_ext["pixel_bbox"] = span.bbox

            # 添加归一化坐标
            normalized_bbox = pixel_to_normalized(span.bbox, span.page_size)
            enhanced_ext["normalized_bbox"] = normalized_bbox

            # 添加页面信息
            enhanced_ext["page_idx"] = span.page_idx
            enhanced_ext["page_size"] = span.page_size

            # 添加块类型
            enhanced_ext["block_type"] = span.block_type

        enhanced.append(enhanced_ext)

    return enhanced


def run_mineru_to_langextract(
    layout_path: Path,
    langextract_func,
    langextract_args: dict,
) -> dict[str, Any]:
    """
    完整流程：MinerU layout.json → LangExtract 抽取

    Args:
        layout_path: MinerU layout.json 路径
        langextract_func: LangExtract extract 函数
        langextract_args: 传递给 langextract_func 的参数

    Returns:
        包含抽取结果的字典，包含增强的布局信息
    """
    # Step 1: 解析 layout.json
    parser = MinerULayoutParser(layout_path)
    spans = parser.extract_spans()

    # Step 2: 转换为 Document 格式
    documents = spans_to_documents(spans)

    # Step 3: 准备 LangExtract 输入
    docs_for_extraction = [
        {k: v for k, v in doc.items() if k != "_span_data"}
        for doc in documents
    ]

    # Step 4: 执行 LangExtract 抽取
    result = langextract_func(text_or_documents=docs_for_extraction, **langextract_args)

    # Step 5: 增强结果（添加布局信息）
    if hasattr(result, 'extractions'):
        enhanced = enhance_extractions_with_layout(
            result.extractions if hasattr(result.extractions, '__iter__') else [],
            documents
        )
        result.extractions = enhanced

    return result


class MinerULangExtractPipeline:
    """MinerU + LangExtract 集成 Pipeline 类"""

    def __init__(self, layout_path: Path):
        """
        Args:
            layout_path: MinerU layout.json 路径
        """
        self.layout_path = layout_path
        self.parser = MinerULayoutParser(layout_path)
        self._spans: list[SpanData] | None = None
        self._documents: list[dict[str, Any]] | None = None

    @property
    def spans(self) -> list[SpanData]:
        """懒加载 spans"""
        if self._spans is None:
            self._spans = self.parser.extract_spans()
        return self._spans

    @property
    def documents(self) -> list[dict[str, Any]]:
        """懒加载 documents"""
        if self._documents is None:
            self._documents = spans_to_documents(self.spans)
        return self._documents

    def get_document(self, document_id: str) -> dict[str, Any] | None:
        """根据 document_id 获取 Document"""
        for doc in self.documents:
            if doc.get("document_id") == document_id:
                return doc
        return None

    def get_span_by_document_id(self, document_id: str) -> SpanData | None:
        """根据 document_id 获取原始 SpanData"""
        for doc in self.documents:
            if doc.get("document_id") == document_id:
                return doc.get("_span_data")
        return None

    def run_extraction(self, langextract_func, **kwargs) -> Any:
        """
        运行 LangExtract 抽取

        Args:
            langextract_func: LangExtract extract 函数
            **kwargs: 传递给 extract 的参数

        Returns:
            抽取结果
        """
        docs = [
            {k: v for k, v in doc.items() if k != "_span_data"}
            for doc in self.documents
        ]

        result = langextract_func(text_or_documents=docs, **kwargs)

        if hasattr(result, 'extractions'):
            result.extractions = enhance_extractions_with_layout(
                result.extractions if hasattr(result.extractions, '__iter__') else [],
                self.documents
            )

        return result

    def get_extraction_with_position(
        self,
        extraction: dict,
    ) -> dict:
        """
        为单个抽取结果添加位置信息

        Args:
            extraction: 单个 extraction 字典

        Returns:
            增强后的 extraction
        """
        doc_id = extraction.get("document_id", "")
        span = self.get_span_by_document_id(doc_id)

        if span:
            return {
                **extraction,
                "pixel_bbox": span.bbox,
                "normalized_bbox": pixel_to_normalized(span.bbox, span.page_size),
                "page_idx": span.page_idx,
                "page_size": span.page_size,
                "block_type": span.block_type,
            }
        return extraction