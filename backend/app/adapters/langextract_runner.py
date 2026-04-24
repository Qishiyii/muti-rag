"""LangExtract 实体抽取适配

真实模式：调用 DeepSeek / OpenAI 兼容接口做 few-shot 实体抽取
Mock 模式：基于简单规则（正则 / 预设词表）从文本中提取实体，用于 demo
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass

import httpx

from app.core.logging import get_logger
from app.settings import settings

log = get_logger("langextract")


@dataclass
class RawExtraction:
    extraction_class: str
    extraction_text: str
    document_id: str | None = None
    char_interval: dict | None = None
    alignment_status: str = "match_exact"
    attributes: dict | None = None


# --------------------------------------------------------------------------- #
# Mock: 基于规则的简单抽取（用于无 LLM 场景的 demo）
# --------------------------------------------------------------------------- #

_YEAR_RE = re.compile(r"\b(1[89]\d{2}|20\d{2})\b")

# 少量启发式词典，只在 mock 模式使用
_COMPANY_HINTS = {
    "Apple Inc.", "Apple", "Microsoft Corporation", "Microsoft",
    "Google", "Alphabet", "Tesla", "Amazon", "Meta", "OpenAI", "Anthropic",
}
_PERSON_HINTS = {
    "Steve Jobs", "Tim Cook", "Bill Gates", "Larry Page", "Sergey Brin",
    "Elon Musk", "Mark Zuckerberg", "Sam Altman", "Dario Amodei",
}
_LOCATION_HINTS = {
    "Cupertino", "Cupertino, California", "Albuquerque", "Mountain View",
    "Palo Alto", "Austin, Texas", "San Francisco", "Seattle",
    "New York", "Beijing", "Shanghai",
}


def _mock_extract_from_text(text: str, doc_id: str | None) -> list[RawExtraction]:
    out: list[RawExtraction] = []
    seen: set[tuple[str, str]] = set()

    def add(cls: str, txt: str, start: int, end: int, attrs: dict | None = None):
        key = (cls, txt)
        if key in seen:
            return
        seen.add(key)
        out.append(
            RawExtraction(
                extraction_class=cls,
                extraction_text=txt,
                document_id=doc_id,
                char_interval={"start_pos": start, "end_pos": end},
                alignment_status="match_exact",
                attributes=attrs or {},
            )
        )

    for phrase_set, cls in (
        (_COMPANY_HINTS, "COMPANY"),
        (_PERSON_HINTS, "PERSON"),
        (_LOCATION_HINTS, "LOCATION"),
    ):
        for phrase in phrase_set:
            idx = text.find(phrase)
            if idx >= 0:
                add(cls, phrase, idx, idx + len(phrase))

    for m in _YEAR_RE.finditer(text):
        add("YEAR", m.group(), m.start(), m.end())

    return out


# --------------------------------------------------------------------------- #
# 真实 LLM 调用（OpenAI 兼容接口，用于 DeepSeek）
# --------------------------------------------------------------------------- #

_SYSTEM_PROMPT = """You are an entity extraction engine.
Extract the following entity classes from the input text:
- COMPANY (organizations, corporations)
- PERSON (individual names)
- LOCATION (cities, places, addresses)
- YEAR (4-digit years)

Return a JSON array; each element has keys:
  extraction_class, extraction_text, start_pos (char offset), end_pos
Only output JSON, nothing else."""


def _llm_extract_from_text(text: str, doc_id: str | None) -> list[RawExtraction]:
    assert settings.deepseek_api_key, "LLM mode requires deepseek_api_key"
    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.deepseek_model_id,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": text[:6000]},
        ],
        "temperature": 0.0,
        "stream": False,
    }
    with httpx.Client(timeout=60) as client:
        r = client.post(url, headers=headers, json=payload)
        r.raise_for_status()
        body = r.json()
    content = body["choices"][0]["message"]["content"]
    # 可能被包在 ```json ... ```
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-z]*", "", cleaned).rsplit("```", 1)[0].strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        log.warning("langextract.parse_failed", raw=cleaned[:200])
        return []
    out: list[RawExtraction] = []
    for item in data:
        start = item.get("start_pos")
        end = item.get("end_pos")
        out.append(
            RawExtraction(
                extraction_class=item.get("extraction_class", "OTHER"),
                extraction_text=item.get("extraction_text", ""),
                document_id=doc_id,
                char_interval={"start_pos": start, "end_pos": end},
                alignment_status="match_exact",
                attributes=item.get("attributes") or {},
            )
        )
    return out


# --------------------------------------------------------------------------- #
# Runner
# --------------------------------------------------------------------------- #

class LangExtractRunner:
    def __init__(self):
        self.mock = settings.llm_mock_mode

    def extract(self, text: str, *, document_id: str | None = None) -> list[dict]:
        if not text or not text.strip():
            return []
        if self.mock:
            log.info("langextract.mock", chars=len(text))
            items = _mock_extract_from_text(text, document_id)
        else:
            try:
                items = _llm_extract_from_text(text, document_id)
            except Exception as e:  # noqa: BLE001
                log.warning("langextract.llm_failed_fallback_mock", error=str(e))
                items = _mock_extract_from_text(text, document_id)
        return [asdict(x) for x in items]


langextract_runner = LangExtractRunner()


def generate_extraction_id() -> str:
    return f"ext_{uuid.uuid4().hex[:20]}"
