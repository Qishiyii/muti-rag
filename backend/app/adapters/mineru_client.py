"""MinerU 客户端适配

真实模式：通过 HTTP 调用 MinerU Precision API（创建任务 + 轮询 + 下载 zip）
Mock 模式：当 mineru_api_token 为空时，生成合成的 layout.json + full.md，
          便于在无外部密钥时做端到端测试。
"""
from __future__ import annotations

import json
import re
import time
import uuid
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

import requests

from app.core.logging import get_logger
from app.settings import settings

log = get_logger("mineru")


@dataclass
class MinerUResult:
    """MinerU 解析产物"""

    full_md: str
    content_list: list[dict]
    layout_json: dict
    page_count: int
    task_id: str


# --------------------------------------------------------------------------- #
# Mock 生成器：根据本地文件内容生成合成 layout.json（不调用外部 API）
# --------------------------------------------------------------------------- #

def _get_pdf_page_count(filepath: Path) -> int:
    """从 PDF 文件中提取页数。"""
    try:
        data = filepath.read_bytes()
    except Exception:  # noqa: BLE001
        return 1
    if data[:4] != b"%PDF":
        return 1  # 非 PDF

    # 优先使用 pypdf 库（支持压缩对象流等现代 PDF 格式）
    try:
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        return len(reader.pages)
    except Exception:  # noqa: BLE001
        pass

    # 降级方案：文本搜索（仅对未压缩的 PDF 有效）
    text = data.decode("latin-1")
    count = None
    for m in re.finditer(r"/Type\s*/Pages\b", text):
        start = max(0, m.start() - 200)
        end = min(len(text), m.end() + 200)
        context = text[start:end]
        cm = re.search(r"/Count\s+(\d+)", context)
        if cm:
            c = int(cm.group(1))
            if count is None or c > count:
                count = c
    if count and count > 1:
        return count

    pages = list(re.finditer(r"/Type\s*/Page\b(?!s)", text))
    if pages:
        return len(pages)

    return 1


def _fake_layout_from_local_file(local_path: Path) -> MinerUResult:
    """基于本地文件构造最小可用的 layout.json / full.md。

    用于无 MinerU token 时的 mock：
    - 根据文件类型提取内容
    - 对 PDF 文件自动探测实际页数，每页生成 1 个 title + 1 个 paragraph
    - 对非 PDF 文件生成 1 页
    """
    filename = local_path.name
    page_count = _get_pdf_page_count(local_path)

    sample_sentence = (
        "Apple Inc. was founded by Steve Jobs in Cupertino, California in 1976. "
        "Later, Tim Cook became the CEO in 2011. Microsoft Corporation was founded "
        "by Bill Gates in Albuquerque, New Mexico in 1975. Google was founded by "
        "Larry Page and Sergey Brin in Mountain View, California in 1998."
    )

    # 尝试从文件中提取文本
    try:
        raw = local_path.read_bytes()[:4096].decode("utf-8", errors="ignore")
    except Exception:  # noqa: BLE001
        raw = ""
    if len(raw.strip()) < 50:
        raw = sample_sentence
    text_body = raw[:800].strip()
    title_text = filename.rsplit(".", 1)[0].replace("_", " ").title()

    # 为每页分配内容（按字符数平均分配，或每页复用同一段文本）
    full_md_lines = [f"# {title_text}"]
    content_list = []
    pdf_info = []

    chars_per_page = max(1, len(text_body) // max(page_count, 1))

    for page_idx in range(page_count):
        page_start = page_idx * chars_per_page
        page_end = len(text_body) if page_idx == page_count - 1 else (page_idx + 1) * chars_per_page
        page_text = text_body[page_start:page_end].strip()
        if not page_text:
            page_text = f"{sample_sentence[:80]} (Page {page_idx + 1})"

        para_blocks = [
            {
                "type": "title",
                "bbox": [55, 68, 300, 90],
                "index": 0,
                "lines": [
                    {
                        "bbox": [55, 68, 300, 90],
                        "index": 0,
                        "spans": [
                            {
                                "bbox": [55, 68, 300, 90],
                                "score": 0.99,
                                "content": f"{title_text} - Page {page_idx + 1}",
                                "type": "text",
                            }
                        ],
                    }
                ],
            },
            {
                "type": "text",
                "bbox": [55, 110, 540, 600],
                "index": 1,
                "lines": [
                    {
                        "bbox": [55, 110, 540, 600],
                        "index": 1,
                        "spans": [
                            {
                                "bbox": [55, 110, 540, 600],
                                "score": 0.98,
                                "content": page_text,
                                "type": "text",
                            }
                        ],
                    }
                ],
            },
        ]

        pdf_info.append(
            {
                "page_idx": page_idx,
                "page_size": [595, 842],
                "preproc_blocks": [],
                "discarded_blocks": [],
                "para_blocks": para_blocks,
            }
        )

        content_list.extend([
            {
                "type": "title",
                "text": f"{title_text} - Page {page_idx + 1}",
                "text_level": 1,
                "bbox": [92, 80, 505, 107],
                "page_idx": page_idx,
            },
            {
                "type": "text",
                "text": page_text,
                "bbox": [92, 130, 907, 713],
                "page_idx": page_idx,
            },
        ])

        full_md_lines.append(f"\n## Page {page_idx + 1}\n\n{page_text}")

    layout_json = {
        "pdf_info": pdf_info,
        "_backend": "mock",
        "_version_name": "0.0.0-mock",
    }

    full_md = "\n".join(full_md_lines)
    return MinerUResult(
        full_md=full_md,
        content_list=content_list,
        layout_json=layout_json,
        page_count=page_count,
        task_id=f"mock_{uuid.uuid4().hex[:16]}",
    )


# --------------------------------------------------------------------------- #
# 真实 MinerU 调用
# --------------------------------------------------------------------------- #

def _create_task(url: str, opts: dict[str, Any]) -> str:
    headers = {
        "Authorization": f"Bearer {settings.mineru_api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "url": url,
        "model_version": opts.get("model_version", settings.mineru_model_version),
        "language": opts.get("language", settings.mineru_language),
        "enable_table": opts.get("enable_table", True),
        "enable_formula": opts.get("enable_formula", True),
        "is_ocr": opts.get("is_ocr", False),
    }
    r = requests.post(
        f"{settings.mineru_base_url}/extract/task",
        headers=headers,
        json=payload,
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    if body.get("code") != 0:
        raise RuntimeError(f"MinerU API error: {body.get('msg')}")
    return body["data"]["task_id"]


def _poll(task_id: str, on_progress=None) -> dict:
    headers = {"Authorization": f"Bearer {settings.mineru_api_token}"}
    url = f"{settings.mineru_base_url}/extract/task/{task_id}"
    for _ in range(settings.mineru_max_retries):
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        data = r.json().get("data", {})
        state = data.get("state")
        if on_progress and data.get("extract_progress"):
            on_progress(data["extract_progress"])
        if state == "done":
            return data
        if state == "failed":
            raise RuntimeError(f"MinerU failed: {data.get('err_msg')}")
        time.sleep(settings.mineru_poll_interval)
    raise TimeoutError("MinerU polling timed out")


def _download_and_extract(zip_url: str) -> tuple[str, list[dict], dict, int]:
    r = requests.get(zip_url, timeout=300)
    r.raise_for_status()
    full_md = ""
    content_list: list[dict] = []
    layout_json: dict = {}
    with zipfile.ZipFile(BytesIO(r.content)) as z:
        for name in z.namelist():
            data = z.read(name)
            if name.endswith("full.md"):
                full_md = data.decode("utf-8", errors="ignore")
            elif name.endswith("content_list.json"):
                content_list = json.loads(data.decode("utf-8"))
            elif name.endswith("layout.json"):
                layout_json = json.loads(data.decode("utf-8"))
    page_count = len(layout_json.get("pdf_info", []))
    return full_md, content_list, layout_json, page_count


class MinerUClient:
    def __init__(self):
        self.mock = settings.mineru_mock_mode

    def run(
        self,
        *,
        local_path: Path,
        public_url: str | None = None,
        options: dict[str, Any] | None = None,
        on_progress=None,
    ) -> MinerUResult:
        """执行 MinerU 解析。

        Mock 模式：基于 local_path 合成产物。
        真实模式：如果提供 public_url 则走 API；否则降级 mock（本地文件无 URL 无法上传）。
        """
        opts = options or {}
        if self.mock or not public_url:
            log.info("mineru.mock", file=local_path.name)
            return _fake_layout_from_local_file(local_path)

        log.info("mineru.create_task", url=public_url)
        task_id = _create_task(public_url, opts)
        log.info("mineru.polling", task_id=task_id)
        data = _poll(task_id, on_progress=on_progress)
        zip_url = data.get("full_zip_url")
        if not zip_url:
            raise RuntimeError("MinerU returned no full_zip_url")
        full_md, content_list, layout_json, page_count = _download_and_extract(zip_url)
        return MinerUResult(
            full_md=full_md,
            content_list=content_list,
            layout_json=layout_json,
            page_count=page_count,
            task_id=task_id,
        )


mineru_client = MinerUClient()
