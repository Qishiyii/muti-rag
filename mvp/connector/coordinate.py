# Copyright 2025
"""坐标转换工具模块

MinerU layout.json 使用像素坐标，而 LangExtract 使用归一化坐标。
此模块提供两种坐标系统之间的转换功能。
"""

from typing import NamedTuple


class BoundingBox(NamedTuple):
    """边界框坐标"""
    x0: int
    y0: int
    x1: int
    y1: int


def pixel_to_normalized(
    bbox: list[int],
    page_size: list[int]
) -> list[int]:
    """
    将像素坐标转换为归一化坐标 (0-1000)

    MinerU layout.json 中的 bbox 是像素坐标，范围取决于 PDF 页面大小。
    LangExtract 的 char_interval 使用归一化坐标 (0-1000)。

    转换公式：
        normalized = int(pixel / max(page_width, page_height) * 1000)

    Args:
        bbox: 像素坐标 [x0, y0, x1, y1]
        page_size: 页面尺寸 [width, height]

    Returns:
        归一化坐标 [x0, y0, x1, y1]，范围 0-1000
    """
    if not bbox or len(bbox) != 4:
        raise ValueError(f"Invalid bbox format: {bbox}")

    if not page_size or len(page_size) != 2:
        raise ValueError(f"Invalid page_size format: {page_size}")

    x0, y0, x1, y1 = bbox
    width, height = page_size
    max_dim = max(width, height)

    if max_dim == 0:
        raise ValueError("Page size has zero dimension")

    return [
        int(x0 / max_dim * 1000),
        int(y0 / max_dim * 1000),
        int(x1 / max_dim * 1000),
        int(y1 / max_dim * 1000),
    ]


def normalized_to_pixel(
    normalized_bbox: list[int],
    page_size: list[int]
) -> list[int]:
    """
    将归一化坐标 (0-1000) 转换为像素坐标

    Args:
        normalized_bbox: 归一化坐标 [x0, y0, x1, y1]
        page_size: 页面尺寸 [width, height]

    Returns:
        像素坐标 [x0, y0, x1, y1]
    """
    if not normalized_bbox or len(normalized_bbox) != 4:
        raise ValueError(f"Invalid normalized_bbox format: {normalized_bbox}")

    if not page_size or len(page_size) != 2:
        raise ValueError(f"Invalid page_size format: {page_size}")

    x0, y0, x1, y1 = normalized_bbox
    width, height = page_size
    max_dim = max(width, height)

    return [
        int(x0 / 1000 * max_dim),
        int(y0 / 1000 * max_dim),
        int(x1 / 1000 * max_dim),
        int(y1 / 1000 * max_dim),
    ]


def char_interval_to_pixel_coords(
    char_interval: dict,
    page_size: list[int]
) -> list[int]:
    """
    将 LangExtract char_interval 转换为像素边界框

    注意：char_interval 是字符级位置，不是像素级位置。
    此函数假设字符宽度大致等于像素宽度（仅用于粗略估算）。

    Args:
        char_interval: {'start_pos': int, 'end_pos': int}
        page_size: 页面尺寸 [width, height]

    Returns:
        估算的像素边界框
    """
    if not char_interval:
        return [0, 0, 0, 0]

    start = char_interval.get('start_pos', 0)
    end = char_interval.get('end_pos', start)

    # 估算：假设平均字符宽度为 page_width / 60 (约)
    width, height = page_size
    avg_char_width = width / 60

    x0 = int(start * avg_char_width)
    x1 = int(end * avg_char_width)

    return [x0, 0, x1, height]
