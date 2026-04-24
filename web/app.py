#!/usr/bin/env python3
"""
Bridge Pipeline Web Server

Flask backend for PDF entity extraction and knowledge graph visualization.
Provides API endpoints for MinerU parsing and LangExtract entity extraction.

启动方式:
    cd /Users/qishiyi/Desktop/claude_project/muti-rag
    source .venv/bin/activate
    python web/app.py
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from mvp.connector import (
    MinerULayoutParser,
    spans_to_documents,
    enhance_extractions_with_layout,
)

# =============================================================================
# Flask App 配置
# =============================================================================

app = Flask(__name__, static_folder='static', template_folder='templates')

# 加载 .env 配置
load_dotenv(Path(__file__).parent.parent / ".env")

# MinerU API 配置
MINERU_API_TOKEN = os.getenv("MINERU_API_TOKEN", "")
MINERU_CREATE_TASK_URL = "https://mineru.net/api/v4/extract/task"
MINERU_QUERY_TASK_URL = "https://mineru.net/api/v4/extract/task"

# LangExtract 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL_ID = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")

# 轮询配置
POLL_INTERVAL = 3  # 秒
MAX_RETRIES = 100


# =============================================================================
# 辅助函数
# =============================================================================

def load_mineru_config():
    """加载 MinerU 配置"""
    return {
        "api_token": MINERU_API_TOKEN,
        "create_task_url": MINERU_CREATE_TASK_URL,
        "query_task_url": MINERU_QUERY_TASK_URL,
        "model_version": os.getenv("MINERU_MODEL_VERSION", "vlm"),
        "language": os.getenv("MINERU_LANGUAGE", "ch"),
        "enable_table": os.getenv("MINERU_ENABLE_TABLE", "true").lower() == "true",
        "enable_formula": os.getenv("MINERU_ENABLE_FORMULA", "true").lower() == "true",
        "is_ocr": os.getenv("MINERU_IS_OCR", "false").lower() == "true",
    }


def create_mineru_task(config: dict, file_url: str) -> str:
    """创建 MinerU 解析任务"""
    headers = {
        "Authorization": f"Bearer {config['api_token']}",
        "Content-Type": "application/json"
    }

    payload = {
        "url": file_url,
        "model_version": config["model_version"],
        "language": config["language"],
        "enable_table": config["enable_table"],
        "enable_formula": config["enable_formula"],
        "is_ocr": config["is_ocr"]
    }

    response = requests.post(
        config["create_task_url"],
        headers=headers,
        json=payload,
        timeout=30
    )
    response.raise_for_status()
    result = response.json()

    if result.get("code") != 0:
        raise Exception(f"MinerU API Error: {result.get('msg')}")

    return result["data"]["task_id"]


def poll_mineru_task(config: dict, task_id: str) -> dict:
    """轮询 MinerU 任务状态"""
    headers = {"Authorization": f"Bearer {config['api_token']}"}
    query_url = f"{config['query_task_url']}/{task_id}"

    for _ in range(MAX_RETRIES):
        response = requests.get(query_url, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()

        data = result.get("data", {})
        state = data.get("state", "unknown")

        if state == "done":
            return data
        elif state == "failed":
            raise Exception(f"任务失败: {data.get('err_msg', 'Unknown error')}")

        time.sleep(POLL_INTERVAL)

    raise Exception("轮询超时")


def parse_layout_json(layout_json: dict) -> list[dict]:
    """将 layout.json 解析为 document 列表"""
    documents = []

    for page in layout_json.get("pdf_info", []):
        page_idx = page["page_idx"]
        page_size = page["page_size"]

        for block in page.get("preproc_blocks", []) + page.get("para_blocks", []):
            block_type = block.get("type", "text")

            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    content = span.get("content", "").strip()
                    if content:
                        documents.append({
                            "text": content,
                            "document_id": f"p{page_idx}s{span.get('index', 0)}",
                            "additional_context": f"type:{block_type}",
                            "_page_idx": page_idx,
                            "_page_size": page_size,
                            "_bbox": span.get("bbox", [0, 0, 0, 0]),
                            "_block_type": block_type,
                        })

    return documents


def run_langextract_extraction(documents: list[dict], prompt: str, examples: list[dict]) -> list[dict]:
    """调用 LangExtract 进行实体抽取（使用 DeepSeek）"""
    try:
        from langextract import extract
        from langextract.factory import ModelConfig, create_model
        from langextract.core.data import ExampleData as LxExampleData, Extraction, Document

        # 配置模型
        model_config = ModelConfig(
            model_id=DEEPSEEK_MODEL_ID,
            provider="openai",
            provider_kwargs={
                "api_key": DEEPSEEK_API_KEY,
                "base_url": DEEPSEEK_BASE_URL,
                "temperature": 0.0,
            }
        )
        model = create_model(model_config)

        # 准备示例
        lx_examples = [LxExampleData(
            text=ex["text"],
            extractions=[Extraction(
                extraction_class=e["extraction_class"],
                extraction_text=e["extraction_text"]
            ) for e in ex["extractions"]]
        ) for ex in examples]

        # 准备 documents（移除内部字段，转换为 Document 对象）
        docs_for_extraction = []
        for doc in documents:
            clean_doc = {k: v for k, v in doc.items() if not k.startswith("_")}
            docs_for_extraction.append(Document(
                text=clean_doc["text"],
                document_id=clean_doc.get("document_id"),
                additional_context=clean_doc.get("additional_context"),
            ))

        # 执行抽取
        result = extract(
            text_or_documents=docs_for_extraction,
            prompt_description=prompt,
            examples=lx_examples,
            model=model,
            max_char_buffer=500,
            temperature=0.0,
            show_progress=False,
        )

        # 转换为字典列表
        extractions = []
        if hasattr(result, 'extractions'):
            for ext in result.extractions:
                extractions.append({
                    "extraction_class": ext.extraction_class,
                    "extraction_text": ext.extraction_text,
                    "char_interval": {
                        "start_pos": ext.char_interval.start_pos if ext.char_interval else None,
                        "end_pos": ext.char_interval.end_pos if ext.char_interval else None,
                    },
                    "document_id": ext.document_id if hasattr(ext, 'document_id') else None,
                    "alignment_status": ext.alignment_status.value if hasattr(ext, 'alignment_status') else None,
                    "attributes": ext.attributes or {},
                })

        return extractions

    except Exception as e:
        raise Exception(f"LangExtract extraction failed: {e}")


def enhance_extractions(extractions: list[dict], documents: list[dict]) -> list[dict]:
    """增强抽取结果，添加布局信息"""
    # 构建 document_id -> 文档信息 映射
    doc_map = {}
    for doc in documents:
        doc_id = doc.get("document_id")
        if doc_id:
            doc_map[doc_id] = doc

    # 像素坐标转归一化坐标
    from mvp.connector import pixel_to_normalized

    enhanced = []
    for ext in extractions:
        doc_id = ext.get("document_id")
        doc_info = doc_map.get(doc_id, {})

        page_size = doc_info.get("_page_size", [0, 0])
        bbox = doc_info.get("_bbox", [0, 0, 0, 0])

        # 计算归一化坐标
        max_dim = max(page_size[0], page_size[1]) if page_size[0] and page_size[1] else 1
        normalized_bbox = [
            int(bbox[0] / max_dim * 1000),
            int(bbox[1] / max_dim * 1000),
            int(bbox[2] / max_dim * 1000),
            int(bbox[3] / max_dim * 1000),
        ] if max_dim > 0 else [0, 0, 0, 0]

        enhanced.append({
            "extraction_class": ext.get("extraction_class"),
            "extraction_text": ext.get("extraction_text"),
            "char_interval": ext.get("char_interval"),
            "document_id": doc_id,
            "alignment_status": ext.get("alignment_status"),
            "attributes": ext.get("attributes", {}),
            # 增强字段
            "page_idx": doc_info.get("_page_idx"),
            "page_size": page_size,
            "block_type": doc_info.get("_block_type"),
            "pixel_bbox": bbox,
            "normalized_bbox": normalized_bbox,
        })

    return enhanced


# =============================================================================
# API 路由
# =============================================================================

@app.route('/')
def index():
    """主页 - 返回 index.html"""
    return send_from_directory('templates', 'index.html')


@app.route('/api/mineru/parse', methods=['POST'])
def mineru_parse():
    """
    创建 MinerU 解析任务

    请求体: {"url": "https://example.com/file.pdf"}

    返回: {"task_id": "xxx"}
    """
    try:
        data = request.get_json()
        file_url = data.get("url")

        if not file_url:
            return jsonify({"error": "url is required"}), 400

        config = load_mineru_config()
        task_id = create_mineru_task(config, file_url)

        return jsonify({"task_id": task_id})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/mineru/status/<task_id>', methods=['GET'])
def mineru_status(task_id):
    """
    查询 MinerU 任务状态

    返回: {"state": "running", "progress": 0.5}
    或: {"state": "done", "result": {...}}
    """
    try:
        config = load_mineru_config()
        headers = {"Authorization": f"Bearer {config['api_token']}"}
        query_url = f"{config['query_task_url']}/{task_id}"

        response = requests.get(query_url, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()

        data = result.get("data", {})

        return jsonify({
            "state": data.get("state", "unknown"),
            "progress": data.get("extract_progress", {}),
            "full_zip_url": data.get("full_zip_url"),
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/mineru/result', methods=['POST'])
def mineru_result():
    """
    获取 MinerU 解析结果（从 full_zip_url 下载并解析）

    请求体: {"full_zip_url": "https://..."}

    返回: {"layout_json": {...}}
    """
    try:
        import zipfile
        import io

        data = request.get_json()
        full_zip_url = data.get("full_zip_url")

        if not full_zip_url:
            return jsonify({"error": "full_zip_url is required"}), 400

        # 下载 ZIP
        response = requests.get(full_zip_url, timeout=60)
        response.raise_for_status()

        # 解压并读取 layout.json
        with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
            # 查找 layout.json
            layout_content = None
            for name in zf.namelist():
                if name.endswith('layout.json'):
                    layout_content = zf.read(name)
                    break

            if not layout_content:
                return jsonify({"error": "layout.json not found in zip"}), 404

            layout_json = json.loads(layout_content.decode('utf-8'))

        return jsonify({"layout_json": layout_json})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/langextract/extract', methods=['POST'])
def langextract_extract():
    """
    执行实体抽取

    请求体:
    {
        "layout_json": {...},
        "prompt": "Extract companies, persons, locations, and years.",
        "examples": [{"text": "...", "extractions": [...]}]
    }

    返回: {"extractions": [...]}  # 增强后的抽取结果
    """
    try:
        data = request.get_json()
        layout_json = data.get("layout_json")
        prompt = data.get("prompt", "Extract companies, persons, locations, and years.")
        examples = data.get("examples", [])

        if not layout_json:
            return jsonify({"error": "layout_json is required"}), 400

        # 解析 layout.json 为 documents
        documents = parse_layout_json(layout_json)

        if not documents:
            return jsonify({"error": "No documents found in layout_json"}), 400

        # 执行抽取
        extractions = run_langextract_extraction(documents, prompt, examples)

        # 增强结果（添加布局信息）
        enhanced = enhance_extractions(extractions, documents)

        return jsonify({
            "extractions": enhanced,
            "stats": {
                "total_documents": len(documents),
                "total_extractions": len(enhanced),
            }
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "mineru_configured": bool(MINERU_API_TOKEN),
        "langextract_configured": bool(DEEPSEEK_API_KEY),
    })


# =============================================================================
# Agentic-RAG API 端点
# =============================================================================

@app.route('/api/rag/index', methods=['POST'])
def rag_index():
    """
    将 Bridge Pipeline 输出的 extractions 索引到向量存储

    请求体: {"extractions": [...]}

    返回: {"status": "indexed", "count": 42}
    """
    try:
        data = request.get_json()
        extractions = data.get("extractions", [])

        if not extractions:
            return jsonify({"error": "extractions is required"}), 400

        from mvp.rag import AgenticRAGConfig, ExtractionIndexer, FAISSVectorStore

        config = AgenticRAGConfig()
        vectorstore = FAISSVectorStore()
        indexer = ExtractionIndexer(vectorstore)

        count = indexer.index_extractions(extractions)

        return jsonify({
            "status": "indexed",
            "count": count,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/rag/query', methods=['POST'])
def rag_query():
    """
    执行 Agentic-RAG 查询

    请求体: {"question": "Apple Inc. 的创始人是谁？"}

    返回: {"answer": "...", "sources": [...], "retrieved": true}
    """
    try:
        data = request.get_json()
        question = data.get("question", "")

        if not question:
            return jsonify({"error": "question is required"}), 400

        from mvp.rag import AgenticRAGConfig
        from mvp.rag.graph import agentic_rag_app
        from mvp.rag.state import AgentState
        from langchain_core.messages import HumanMessage

        config = AgenticRAGConfig()

        # Invoke the agent graph
        initial_state: AgentState = {
            "messages": [HumanMessage(content=question)],
            "retrieval_context": [],
            "should_retrieve": True,
            "source_documents": [],
            "last_node": ""
        }

        result = agentic_rag_app.invoke(initial_state)

        messages = result.get("messages", [])
        answer = messages[-1].content if messages else ""
        sources = result.get("source_documents", [])

        return jsonify({
            "answer": answer,
            "sources": sources,
            "retrieved": result.get("should_retrieve", False),
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =============================================================================
# 启动
# =============================================================================

if __name__ == "__main__":
    import sys

    # 检查配置
    print("=" * 60)
    print("Bridge Pipeline Web Server")
    print("=" * 60)
    print(f"MinerU configured: {'Yes' if MINERU_API_TOKEN else 'No (set MINERU_API_TOKEN)'}")
    print(f"LangExtract (DeepSeek) configured: {'Yes' if DEEPSEEK_API_KEY else 'No (set DEEPSEEK_API_KEY)'}")
    print("=" * 60)

    # 创建 templates 目录（如果不存在）
    templates_dir = Path(__file__).parent / "templates"
    templates_dir.mkdir(exist_ok=True)

    # 获取端口参数
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000

    # 运行服务器
    app.run(host="0.0.0.0", port=port, debug=True)