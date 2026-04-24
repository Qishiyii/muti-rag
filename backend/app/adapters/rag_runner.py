"""Agentic-RAG 适配

对齐 `mvp/rag/` 的核心流程（独立实现，不引用 mvp/）：
    1. Extraction → embedding → FAISS upsert
    2. 查询时：question → embedding → top-k 检索 → LLM 生成带引用答案

为保证可在无 LLM 密钥场景下运行端到端 demo，embedding 使用确定性哈希向量，
LLM 调用失败则回退到"基于检索片段的拼接式答案"。
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import faiss  # type: ignore[import-untyped]
import httpx
import numpy as np

from app.core.logging import get_logger
from app.settings import settings

log = get_logger("rag")


# --------------------------------------------------------------------------- #
# Embedding（确定性哈希版）—— 用于测试。生产可换 bge-m3 / openai embedding。
# --------------------------------------------------------------------------- #

def _hash_embed(text: str, dim: int) -> np.ndarray:
    """基于 SHA-256 的确定性伪 embedding：
    将 hash 字节拼接后截断/填充到 dim 维度，再 L2 normalize。"""
    h = hashlib.sha256(text.encode("utf-8")).digest()
    # 重复 hash 直到覆盖 dim 字节
    buf = bytearray()
    while len(buf) < dim * 4:
        buf.extend(hashlib.sha256(bytes(buf) + h).digest())
    arr = np.frombuffer(bytes(buf[: dim * 4]), dtype=np.uint32).astype(np.float32)
    # 中心化 + 归一化
    arr = arr - arr.mean()
    norm = np.linalg.norm(arr) or 1.0
    return (arr / norm).astype(np.float32)


def embed_text(text: str) -> np.ndarray:
    return _hash_embed(text, settings.embedding_dim)


# --------------------------------------------------------------------------- #
# FAISS Store（内存 + 磁盘持久化）
# --------------------------------------------------------------------------- #

@dataclass
class IndexedRecord:
    extraction_id: str
    extraction_class: str
    extraction_text: str
    document_id: str
    page_idx: int
    block_type: str
    pixel_bbox: list[int] = field(default_factory=list)
    attributes: dict = field(default_factory=dict)


class FAISSStore:
    """IndexIDMap(Flat IP) + metadata dict。"""

    def __init__(self, dim: int | None = None):
        self.dim = dim or settings.embedding_dim
        self._index = faiss.IndexIDMap(faiss.IndexFlatIP(self.dim))
        self._meta: dict[int, IndexedRecord] = {}
        self._ext_to_vid: dict[str, int] = {}
        self._next_vid: int = 1
        self._lock = threading.Lock()

    def size(self) -> int:
        return len(self._meta)

    def add(self, record: IndexedRecord, vector: np.ndarray) -> int:
        with self._lock:
            if record.extraction_id in self._ext_to_vid:
                # 若同 ext id 已存在，先删再加
                self.remove_by_extraction_ids([record.extraction_id])
            vid = self._next_vid
            self._next_vid += 1
            vec = vector.astype(np.float32).reshape(1, -1)
            ids = np.array([vid], dtype=np.int64)
            self._index.add_with_ids(vec, ids)
            self._meta[vid] = record
            self._ext_to_vid[record.extraction_id] = vid
            return vid

    def remove_by_extraction_ids(self, ext_ids: list[str]) -> int:
        removed = 0
        with self._lock:
            vids = [self._ext_to_vid[e] for e in ext_ids if e in self._ext_to_vid]
            if not vids:
                return 0
            try:
                self._index.remove_ids(np.array(vids, dtype=np.int64))
            except Exception:  # noqa: BLE001
                log.warning("faiss.remove_failed", vids=vids)
            for vid in vids:
                rec = self._meta.pop(vid, None)
                if rec:
                    self._ext_to_vid.pop(rec.extraction_id, None)
                    removed += 1
        return removed

    def remove_by_document(self, document_id: str) -> int:
        ext_ids = [
            r.extraction_id for r in self._meta.values() if r.document_id == document_id
        ]
        return self.remove_by_extraction_ids(ext_ids)

    def search(
        self,
        vector: np.ndarray,
        top_k: int,
        document_ids: list[str] | None = None,
    ) -> list[tuple[IndexedRecord, float]]:
        if self.size() == 0:
            return []
        with self._lock:
            vec = vector.astype(np.float32).reshape(1, -1)
            k = min(top_k * 4 if document_ids else top_k, self.size())
            scores, ids = self._index.search(vec, k)
        out: list[tuple[IndexedRecord, float]] = []
        for score, vid in zip(scores[0], ids[0]):
            if vid == -1:
                continue
            rec = self._meta.get(int(vid))
            if rec is None:
                continue
            if document_ids and rec.document_id not in document_ids:
                continue
            # 将 IP 分数 clamp 到 [0,1]（哈希 embedding 已 L2 norm，分数本在 [-1,1]）
            normalized = max(0.0, min(1.0, (float(score) + 1) / 2))
            out.append((rec, normalized))
            if len(out) >= top_k:
                break
        return out


faiss_store = FAISSStore()


# --------------------------------------------------------------------------- #
# Indexer：批量 upsert + 生成 extraction_id
# --------------------------------------------------------------------------- #

def _embed_extraction(class_: str, text: str) -> np.ndarray:
    return embed_text(f"{class_}: {text}")


def index_extractions(
    document_id: str, extractions: list[dict]
) -> list[tuple[str, int]]:
    """返回 (extraction_id, faiss_vid) 列表。"""
    results: list[tuple[str, int]] = []
    for ex in extractions:
        ext_id = ex.get("extraction_id") or f"ext_{uuid.uuid4().hex[:20]}"
        rec = IndexedRecord(
            extraction_id=ext_id,
            extraction_class=ex["extraction_class"],
            extraction_text=ex["extraction_text"],
            document_id=document_id,
            page_idx=int(ex.get("page_idx", 0)),
            block_type=ex.get("block_type", "text"),
            pixel_bbox=list(ex.get("pixel_bbox", [])),
            attributes=dict(ex.get("attributes", {})),
        )
        vec = _embed_extraction(rec.extraction_class, rec.extraction_text)
        vid = faiss_store.add(rec, vec)
        results.append((ext_id, vid))
    log.info("rag.indexed", document_id=document_id, count=len(results))
    return results


# --------------------------------------------------------------------------- #
# Agentic-RAG 查询（简化 LangGraph 逻辑，对齐节点命名）
# --------------------------------------------------------------------------- #

@dataclass
class AgentOutput:
    answer: str
    sources: list[dict]
    retrieved: bool
    last_node: str
    retrieval_context: list[str]
    usage: dict[str, Any] | None = None


def _call_llm(question: str, context_lines: list[str]) -> tuple[str, dict]:
    """调用 LLM 生成答案；失败时抛异常，由上层 fallback。"""
    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }
    system = (
        "You are a helpful assistant. Answer the user's question using the "
        "provided context. If the context is insufficient, say so honestly. "
        "Cite facts plainly without inventing information."
    )
    context_block = "\n".join(f"- {c}" for c in context_lines) or "(no context)"
    user = f"Context:\n{context_block}\n\nQuestion: {question}"
    payload = {
        "model": settings.deepseek_model_id,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "stream": False,
    }
    with httpx.Client(timeout=60) as client:
        r = client.post(url, headers=headers, json=payload)
        r.raise_for_status()
        body = r.json()
    answer = body["choices"][0]["message"]["content"].strip()
    usage = body.get("usage") or {}
    return answer, {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
    }


def _compose_mock_answer(question: str, hits: list[tuple[IndexedRecord, float]]) -> str:
    if not hits:
        return (
            f"I could not find relevant information in the indexed documents "
            f"to answer: \"{question}\"."
        )
    groups: dict[str, list[str]] = {}
    for rec, _ in hits:
        groups.setdefault(rec.extraction_class, []).append(rec.extraction_text)
    parts = [
        f"Based on the indexed knowledge, here is what I found for: \"{question}\""
    ]
    for cls in ("COMPANY", "PERSON", "LOCATION", "YEAR", "OTHER"):
        if cls in groups:
            uniq = sorted(set(groups[cls]))
            parts.append(f"- {cls}: {', '.join(uniq)}")
    return "\n".join(parts)


def _should_retrieve(question: str) -> bool:
    """最小启发式：非空 + 不是纯问候语就检索。"""
    q = question.strip().lower()
    if not q:
        return False
    greetings = {"hi", "hello", "hey", "你好", "嗨"}
    return q not in greetings


def agentic_query(
    question: str,
    *,
    document_ids: list[str] | None = None,
    top_k: int = 5,
) -> AgentOutput:
    """模拟 LangGraph 节点流程：generate_query_or_respond → retrieve → grade → generate_answer"""
    last_node = "generate_query_or_respond"
    retrieved = False
    hits: list[tuple[IndexedRecord, float]] = []
    retrieval_context: list[str] = []
    sources: list[dict] = []

    if _should_retrieve(question):
        last_node = "retrieve"
        q_vec = embed_text(question)
        hits = faiss_store.search(q_vec, top_k=top_k, document_ids=document_ids)
        retrieved = True
        last_node = "grade_documents"
        retrieval_context = [f"{r.extraction_class}: {r.extraction_text}" for r, _ in hits]
        sources = [
            {
                "extraction_id": r.extraction_id,
                "extraction_class": r.extraction_class,
                "extraction_text": r.extraction_text,
                "document_id": r.document_id,
                "page_idx": r.page_idx,
                "pixel_bbox": r.pixel_bbox or None,
                "score": round(score, 4),
            }
            for r, score in hits
        ]

    # 生成答案
    last_node = "generate_answer"
    usage: dict[str, Any] | None = None
    if settings.llm_mock_mode:
        answer = _compose_mock_answer(question, hits)
    else:
        try:
            answer, usage = _call_llm(question, retrieval_context)
        except Exception as e:  # noqa: BLE001
            log.warning("rag.llm_failed_fallback_mock", error=str(e))
            answer = _compose_mock_answer(question, hits)

    return AgentOutput(
        answer=answer,
        sources=sources,
        retrieved=retrieved,
        last_node=last_node,
        retrieval_context=retrieval_context,
        usage=usage,
    )
