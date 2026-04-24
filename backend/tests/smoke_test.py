"""端到端 Smoke Test — 覆盖 Backend-Architecture §5 所有核心接口

运行方式（服务已起）：
    source .venv/bin/activate
    python tests/smoke_test.py

或使用 pytest：
    pytest tests/smoke_test.py -v
"""
from __future__ import annotations

import io
import os
import sys
import time

import httpx

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
API = f"{BASE}/api/v1"


def _log(msg: str) -> None:
    print(f"[smoke] {msg}", flush=True)


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        _log(f"❌ FAIL: {msg}")
        sys.exit(1)
    _log(f"✅ {msg}")


def _wait_for_server(max_wait: float = 15.0) -> None:
    t0 = time.time()
    while time.time() - t0 < max_wait:
        try:
            r = httpx.get(f"{API}/health", timeout=2)
            if r.status_code == 200:
                return
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.3)
    _log("❌ server not responding after 15s")
    sys.exit(1)


def run() -> None:
    _wait_for_server()

    # 1) health / ready
    r = httpx.get(f"{API}/health")
    _assert(r.status_code == 200, f"GET /health → {r.status_code}")
    _assert(r.json()["status"] == "ok", "health.status == ok")

    r = httpx.get(f"{API}/ready")
    _assert(r.status_code == 200, f"GET /ready → {r.status_code}")

    # 2) 上传文档（mock 模式下 MinerU 会生成合成 layout）
    sample_text = (
        "Apple Inc. was founded by Steve Jobs in Cupertino, California in 1976. "
        "Tim Cook became the CEO in 2011. Microsoft Corporation was founded by "
        "Bill Gates in Albuquerque in 1975. Google was founded by Larry Page and "
        "Sergey Brin in Mountain View in 1998."
    )
    files = {"file": ("sample.txt", io.BytesIO(sample_text.encode("utf-8")), "text/plain")}
    # txt 未在白名单，用 .html 让它通过
    files = {"file": ("sample.html", io.BytesIO(sample_text.encode("utf-8")), "text/html")}
    data = {
        "language": "en",
        "model_version": "pipeline",
        "auto_index": "true",
    }
    r = httpx.post(f"{API}/documents", files=files, data=data)
    _assert(r.status_code == 202, f"POST /documents → {r.status_code} body={r.text[:200]}")
    body = r.json()
    doc_id = body["document_id"]
    _log(f"  document_id = {doc_id}")
    _assert(body["status"] == "created", "initial status == created")
    _assert(bool(body.get("pipeline")), "pipeline stage info present")

    # 3) 等待 pipeline 完成（mock 模式下应 <10s）
    final_status = None
    for _ in range(30):
        time.sleep(0.5)
        r = httpx.get(f"{API}/documents/{doc_id}")
        if r.status_code != 200:
            continue
        st = r.json()["status"]
        if st in ("indexed", "failed"):
            final_status = st
            break
    _assert(final_status == "indexed", f"document indexed (got {final_status})")

    # 4) 文档详情 + 统计
    detail = httpx.get(f"{API}/documents/{doc_id}").json()
    _assert(detail["stats"]["extraction_count"] > 0, "stats.extraction_count > 0")
    _log(f"  extraction_count = {detail['stats']['extraction_count']}")
    _log(f"  by_class = {detail['stats']['by_class']}")

    # 5) 列表
    r = httpx.get(f"{API}/documents")
    _assert(r.status_code == 200, "GET /documents")
    _assert(r.json()["total"] >= 1, "documents.total >= 1")

    # 6) Markdown / Layout
    r = httpx.get(f"{API}/documents/{doc_id}/markdown")
    _assert(r.status_code == 200 and len(r.text) > 0, "GET markdown")
    r = httpx.get(f"{API}/documents/{doc_id}/layout")
    _assert(r.status_code == 200 and "pdf_info" in r.json(), "GET layout.json")

    # 7) Pipeline 状态
    r = httpx.get(f"{API}/documents/{doc_id}/pipeline")
    _assert(r.status_code == 200, "GET pipeline")
    stages = r.json()["stages"]
    _assert(len(stages) == 4, f"4 stages (got {len(stages)})")
    done_count = sum(1 for s in stages if s["state"] == "done")
    _assert(done_count == 4, f"all 4 stages done (got {done_count})")

    # 8) 实体列表
    r = httpx.get(f"{API}/documents/{doc_id}/extractions")
    _assert(r.status_code == 200, "GET extractions")
    ext_total = r.json()["total"]
    _assert(ext_total > 0, f"extractions.total > 0 (got {ext_total})")
    first_ext = r.json()["items"][0]
    _log(f"  sample extraction: {first_ext['extraction_class']} = {first_ext['extraction_text']}")

    # 9) 按页高亮
    r = httpx.get(f"{API}/documents/{doc_id}/pages/0/highlights")
    _assert(r.status_code == 200, "GET highlights")
    _assert(len(r.json()["highlights"]) > 0, "highlights non-empty")

    # 10) 导出
    r = httpx.get(f"{API}/documents/{doc_id}/extractions/export?format=jsonl")
    _assert(r.status_code == 200 and len(r.text) > 0, "export jsonl")
    r = httpx.get(f"{API}/documents/{doc_id}/extractions/export?format=csv")
    _assert(r.status_code == 200, "export csv")

    # 11) QA 流程：创建会话
    r = httpx.post(
        f"{API}/qa/sessions",
        json={"document_ids": [doc_id], "title": "Smoke test"},
    )
    _assert(r.status_code == 201, f"POST /qa/sessions → {r.status_code}")
    sess_id = r.json()["session_id"]
    _log(f"  session_id = {sess_id}")

    # 12) 发起问答
    r = httpx.post(
        f"{API}/qa/sessions/{sess_id}/query",
        json={"question": "Who founded Apple?", "options": {"top_k": 5}},
        timeout=60,
    )
    _assert(r.status_code == 200, f"POST /qa query → {r.status_code} body={r.text[:300]}")
    qa = r.json()
    _assert(bool(qa["answer"]), "qa.answer non-empty")
    _assert(qa["retrieved"] is True, "qa.retrieved == True")
    _assert(len(qa["sources"]) > 0, f"qa.sources non-empty (got {len(qa['sources'])})")
    _log(f"  answer (trimmed): {qa['answer'][:100]}")
    _log(f"  source count: {len(qa['sources'])}")
    _log(f"  last_node: {qa['last_node']}")

    # 13) 消息历史
    r = httpx.get(f"{API}/qa/sessions/{sess_id}/messages")
    _assert(r.status_code == 200, "GET messages")
    _assert(len(r.json()["items"]) == 2, "session has 2 messages (user+assistant)")

    # 14) Admin stats
    r = httpx.get(f"{API}/admin/stats")
    _assert(r.status_code == 200, "GET /admin/stats")
    _log(f"  stats: {r.json()}")

    # 15) Admin models
    r = httpx.get(f"{API}/admin/models")
    _assert(r.status_code == 200, "GET /admin/models")

    # 16) 删除会话 + 删除文档（清理）
    r = httpx.delete(f"{API}/qa/sessions/{sess_id}")
    _assert(r.status_code == 204, "DELETE session")
    r = httpx.delete(f"{API}/documents/{doc_id}")
    _assert(r.status_code == 204, "DELETE document")

    _log("🎉 ALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    run()
