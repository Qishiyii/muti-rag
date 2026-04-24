"""Extraction schemas - 对齐 Backend-Architecture §6 + BridgePipeline spec"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ExtractionClass = Literal["COMPANY", "PERSON", "LOCATION", "YEAR", "OTHER"]
AlignmentStatus = Literal[
    "match_exact", "match_fuzzy", "match_greater", "match_lesser"
]


class CharInterval(BaseModel):
    start_pos: int | None = None
    end_pos: int | None = None


class ExtractionItem(BaseModel):
    extraction_id: str
    extraction_class: ExtractionClass
    extraction_text: str
    document_id: str
    page_idx: int = Field(ge=0)
    block_type: str = "text"
    pixel_bbox: list[int] = Field(default_factory=lambda: [0, 0, 0, 0])
    normalized_bbox: list[int] = Field(default_factory=lambda: [0, 0, 0, 0])
    char_interval: CharInterval = Field(default_factory=CharInterval)
    attributes: dict = Field(default_factory=dict)
    alignment_status: AlignmentStatus = "match_exact"


class ExtractionList(BaseModel):
    items: list[ExtractionItem]
    total: int
    page: int
    page_size: int


class PageHighlight(BaseModel):
    extraction_id: str
    extraction_class: ExtractionClass
    pixel_bbox: list[int]


class PageHighlights(BaseModel):
    page_idx: int
    page_size: list[int] = Field(default_factory=lambda: [595, 842])
    highlights: list[PageHighlight] = Field(default_factory=list)
