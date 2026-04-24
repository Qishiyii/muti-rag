#!/usr/bin/env python3
"""
Agentic-RAG MVP 测试脚本

基于 LangGraph 的 Agentic-RAG 实现，使用 Bridge Pipeline 输出的 extractions。
DeepSeek 配置参考 LangExtract SPECv0.1。

启动方式:
    cd /Users/qishiyi/Desktop/claude_project/muti-rag
    source langextract/.venv/bin/activate
    python mvp/rag/agentic_rag_mvp.py
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 加载 .env 配置
load_dotenv(project_root / ".env")

# 验证依赖
print("=" * 60)
print("Agentic-RAG MVP")
print("=" * 60)

# DeepSeek 配置（复用 LangExtract SPECv0.1）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL_ID = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")

print(f"DeepSeek API configured: {'Yes' if DEEPSEEK_API_KEY else 'No'}")
print(f"Model: {DEEPSEEK_MODEL_ID}")
print(f"Base URL: {DEEPSEEK_BASE_URL}")
print("=" * 60)

# 导入 LangGraph 模块
from mvp.rag import AgenticRAGConfig, create_agentic_rag_graph, agentic_rag_app
from mvp.rag import ExtractionIndexer, FAISSVectorStore, AgentState
from langchain_core.messages import HumanMessage

# 加载配置
config = AgenticRAGConfig()
print(f"Agentic-RAG Config: is_configured={config.is_configured}")

# 演示用模拟 extractions（实际使用时来自 Bridge Pipeline 输出）
sample_extractions = [
    {
        "extraction_class": "COMPANY",
        "extraction_text": "Apple Inc.",
        "document_id": "p0s1",
        "page_idx": 0,
        "block_type": "text",
        "pixel_bbox": [55, 100, 300, 120],
        "normalized_bbox": [65, 118, 356, 142],
        "char_interval": {"start_pos": 1, "end_pos": 11},
        "attributes": {}
    },
    {
        "extraction_class": "PERSON",
        "extraction_text": "Steve Jobs",
        "document_id": "p0s2",
        "page_idx": 0,
        "block_type": "text",
        "pixel_bbox": [55, 150, 200, 170],
        "normalized_bbox": [65, 178, 237, 202],
        "char_interval": {"start_pos": 27, "end_pos": 37},
        "attributes": {"role": "Founder"}
    },
    {
        "extraction_class": "LOCATION",
        "extraction_text": "Cupertino",
        "document_id": "p0s3",
        "page_idx": 0,
        "block_type": "text",
        "pixel_bbox": [55, 200, 150, 220],
        "normalized_bbox": [65, 237, 178, 261],
        "char_interval": {"start_pos": 50, "end_pos": 59},
        "attributes": {}
    },
]

# 索引 extractions
print("\n[1] Indexing sample extractions...")
vectorstore = FAISSVectorStore()
indexer = ExtractionIndexer(vectorstore)
count = indexer.index_extractions(sample_extractions)
print(f"    Indexed {count} extractions")

# 执行查询
print("\n[2] Running Agentic-RAG query...")
question = "Who founded Apple Inc. and where is it located?"

initial_state: AgentState = {
    "messages": [HumanMessage(content=question)],
    "retrieval_context": [],
    "should_retrieve": True,
    "source_documents": [],
    "last_node": ""
}

try:
    result = agentic_rag_app.invoke(initial_state)

    print(f"\n[3] Result:")
    print(f"    Last node: {result.get('last_node', 'unknown')}")
    print(f"    Should retrieve: {result.get('should_retrieve', False)}")

    messages = result.get("messages", [])
    if messages:
        answer = messages[-1].content
        print(f"    Answer: {answer[:200]}...")

    sources = result.get("source_documents", [])
    print(f"    Source documents: {len(sources)}")

except Exception as e:
    print(f"    Error: {e}")
    print("    (This is expected if DeepSeek API is not configured or accessible)")

print("\n" + "=" * 60)
print("MVP test complete.")
print("=" * 60)