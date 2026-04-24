# Copyright 2025
"""MinerU layout.json 解析器

解析 MinerU 输出的 layout.json，提取所有 spans 及关联的层级信息。
"""

from dataclasses import dataclass
from pathlib import Path
import json
from typing import Iterator


@dataclass
class SpanData:
    """单个 span 的完整数据"""
    content: str
    bbox: list[int]  # 像素坐标 [x0, y0, x1, y1]
    span_index: int
    block_type: str  # text, title, table, image, equation 等
    page_idx: int
    page_size: list[int]  # [width, height]
    block_index: int = 0
    line_index: int = 0


class MinerULayoutParser:
    """解析 MinerU layout.json"""

    def __init__(self, layout_path: Path):
        """
        Args:
            layout_path: layout.json 文件路径
        """
        self.layout_path = layout_path
        self._layout: dict | None = None

    def _load(self) -> dict:
        """懒加载 layout.json"""
        if self._layout is None:
            with open(self.layout_path, 'r', encoding='utf-8') as f:
                self._layout = json.load(f)
        return self._layout

    def extract_spans(self) -> list[SpanData]:
        """
        提取所有 spans 并返回 SpanData 列表

        Returns:
            SpanData 列表，按页面和位置顺序排列
        """
        layout = self._load()
        spans = []

        for page_info in layout.get("pdf_info", []):
            page_idx = page_info["page_idx"]
            page_size = page_info["page_size"]

            # 处理 preproc_blocks（标题、文本等）
            for block_idx, block in enumerate(page_info.get("preproc_blocks", [])):
                block_type = block.get("type", "text")
                block_index = block.get("index", block_idx)

                for line_idx, line in enumerate(block.get("lines", [])):
                    line_index = line.get("index", line_idx)

                    for span in line.get("spans", []):
                        spans.append(SpanData(
                            content=span.get("content", ""),
                            bbox=span.get("bbox", [0, 0, 0, 0]),
                            span_index=span.get("index", 0),
                            block_type=block_type,
                            page_idx=page_idx,
                            page_size=page_size,
                            block_index=block_index,
                            line_index=line_index,
                        ))

            # 处理 para_blocks（段落块）
            for block_idx, block in enumerate(page_info.get("para_blocks", [])):
                block_type = block.get("type", "text")
                block_index = block.get("index", block_idx)

                for line_idx, line in enumerate(block.get("lines", [])):
                    line_index = line.get("index", line_idx)

                    for span in line.get("spans", []):
                        spans.append(SpanData(
                            content=span.get("content", ""),
                            bbox=span.get("bbox", [0, 0, 0, 0]),
                            span_index=span.get("index", 0),
                            block_type=block_type,
                            page_idx=page_idx,
                            page_size=page_size,
                            block_index=block_index,
                            line_index=line_index,
                        ))

        return spans

    def extract_spans_iterator(self) -> Iterator[SpanData]:
        """迭代提取 spans（适合大文件）"""
        layout = self._load()

        for page_info in layout.get("pdf_info", []):
            page_idx = page_info["page_idx"]
            page_size = page_info["page_size"]

            for block in page_info.get("preproc_blocks", []) + page_info.get("para_blocks", []):
                block_type = block.get("type", "text")
                block_index = block.get("index", 0)

                for line_idx, line in enumerate(block.get("lines", [])):
                    line_index = line.get("index", line_idx)

                    for span in line.get("spans", []):
                        yield SpanData(
                            content=span.get("content", ""),
                            bbox=span.get("bbox", [0, 0, 0, 0]),
                            span_index=span.get("index", 0),
                            block_type=block_type,
                            page_idx=page_idx,
                            page_size=page_size,
                            block_index=block_index,
                            line_index=line_index,
                        )

    def get_page_count(self) -> int:
        """获取页面数量"""
        layout = self._load()
        return len(layout.get("pdf_info", []))

    def get_page_size(self, page_idx: int) -> list[int] | None:
        """获取指定页面的尺寸"""
        layout = self._load()
        for page_info in layout.get("pdf_info", []):
            if page_info["page_idx"] == page_idx:
                return page_info["page_size"]
        return None