#!/usr/bin/env python3
"""
MinerU + LangExtract 集成 MVP 测试

完整流程：
1. MinerU 解析 PDF → layout.json
2. Connector 解析 layout.json → spans → documents
3. LangExtract 抽取实体
4. 增强抽取结果（添加布局信息）
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from mvp.connector import (
    MinerULayoutParser,
    spans_to_documents,
    MinerULangExtractPipeline,
    pixel_to_normalized,
)


# =============================================================================
# 配置
# =============================================================================

def load_langextract_config():
    """加载 LangExtract 配置"""
    langextract_dir = project_root / "langextract"
    env_file = langextract_dir / ".env"

    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    key, _, value = line.partition("=")
                    os.environ[key] = value

    return {
        "api_key": os.getenv("DEEPSEEK_API_KEY"),
        "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        "model_id": os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat"),
    }


# =============================================================================
# 模拟 MinerU layout.json 数据（用于测试）
# =============================================================================

SAMPLE_LAYOUT_JSON = {
    "pdf_info": [
        {
            "page_idx": 0,
            "page_size": [595, 842],
            "preproc_blocks": [
                {
                    "type": "title",
                    "bbox": [55, 68, 180, 87],
                    "index": 0,
                    "lines": [
                        {
                            "bbox": [54, 68, 183, 88],
                            "index": 0,
                            "spans": [
                                {
                                    "bbox": [54, 68, 183, 88],
                                    "content": "Dummy PDF file",
                                    "index": 0,
                                    "type": "text",
                                    "score": 0.998
                                }
                            ]
                        }
                    ]
                },
                {
                    "type": "text",
                    "bbox": [55, 100, 540, 200],
                    "index": 1,
                    "lines": [
                        {
                            "bbox": [55, 100, 540, 120],
                            "index": 0,
                            "spans": [
                                {
                                    "bbox": [55, 100, 300, 120],
                                    "content": "Apple Inc. was founded by Steve Jobs, Steve Wozniak, and Ronald Wayne in Cupertino, California in 1976.",
                                    "index": 1,
                                    "type": "text",
                                    "score": 0.99
                                }
                            ]
                        },
                        {
                            "bbox": [55, 125, 540, 145],
                            "index": 1,
                            "spans": [
                                {
                                    "bbox": [55, 125, 400, 145],
                                    "content": "Microsoft Corporation was founded by Bill Gates and Paul Allen in Albuquerque, New Mexico in 1975.",
                                    "index": 2,
                                    "type": "text",
                                    "score": 0.98
                                }
                            ]
                        }
                    ]
                }
            ],
            "para_blocks": []
        },
        {
            "page_idx": 1,
            "page_size": [595, 842],
            "preproc_blocks": [
                {
                    "type": "text",
                    "bbox": [55, 68, 540, 200],
                    "index": 0,
                    "lines": [
                        {
                            "bbox": [55, 68, 540, 88],
                            "index": 0,
                            "spans": [
                                {
                                    "bbox": [55, 68, 350, 88],
                                    "content": "Google was founded by Larry Page and Sergey Brin while they were PhD students at Stanford University in 1998.",
                                    "index": 0,
                                    "type": "text",
                                    "score": 0.99
                                }
                            ]
                        }
                    ]
                }
            ],
            "para_blocks": []
        }
    ],
    "_backend": "pipeline",
    "_version_name": "2.7.6"
}


# =============================================================================
# Step 1: 测试 MinerULayoutParser
# =============================================================================

def test_mineru_parser():
    """测试 layout.json 解析"""
    print("\n[Step 1] 测试 MinerULayoutParser")

    # 创建临时 layout.json
    temp_dir = project_root / "mvp" / "connector" / "test_output"
    temp_dir.mkdir(parents=True, exist_ok=True)
    layout_path = temp_dir / "test_layout.json"

    with open(layout_path, 'w') as f:
        json.dump(SAMPLE_LAYOUT_JSON, f)

    # 解析
    parser = MinerULayoutParser(layout_path)
    spans = parser.extract_spans()

    print(f"  ✅ 解析成功!")
    print(f"  - 页面数量: {parser.get_page_count()}")
    print(f"  - Span 数量: {len(spans)}")

    for i, span in enumerate(spans):
        print(f"\n  Span {i + 1}:")
        print(f"    - content: {span.content[:60]}...")
        print(f"    - bbox: {span.bbox}")
        print(f"    - page_idx: {span.page_idx}")
        print(f"    - block_type: {span.block_type}")
        print(f"    - page_size: {span.page_size}")

    return spans


# =============================================================================
# Step 2: 测试 layout_mapper（spans → documents）
# =============================================================================

def test_layout_mapper(spans):
    """测试 spans → documents 转换"""
    print("\n[Step 2] 测试 layout_mapper")

    documents = spans_to_documents(spans)

    print(f"  ✅ 转换成功!")
    print(f"  - 输入 spans: {len(spans)}")
    print(f"  - 输出 documents: {len(documents)}")

    for i, doc in enumerate(documents):
        print(f"\n  Document {i + 1}:")
        print(f"    - document_id: {doc['document_id']}")
        print(f"    - additional_context: {doc['additional_context']}")
        print(f"    - text: {doc['text'][:60]}...")
        print(f"    - _span_data: 已保留")

    return documents


# =============================================================================
# Step 3: 测试坐标转换
# =============================================================================

def test_coordinate_conversion(spans):
    """测试像素坐标 → 归一化坐标转换"""
    print("\n[Step 3] 测试坐标转换")

    for span in spans[:3]:
        bbox = span.bbox
        page_size = span.page_size
        normalized = pixel_to_normalized(bbox, page_size)

        print(f"\n  Span: {span.content[:40]}...")
        print(f"    - 像素 bbox: {bbox}")
        print(f"    - 页面尺寸: {page_size}")
        print(f"    - 归一化 bbox: {normalized}")


# =============================================================================
# Step 4: 测试 Pipeline 类
# =============================================================================

def test_pipeline_class():
    """测试 MinerULangExtractPipeline 类"""
    print("\n[Step 4] 测试 MinerULangExtractPipeline")

    temp_dir = project_root / "mvp" / "connector" / "test_output"
    layout_path = temp_dir / "test_layout.json"

    pipeline = MinerULangExtractPipeline(layout_path)

    print(f"  ✅ Pipeline 创建成功!")
    print(f"  - 总 span 数: {len(pipeline.spans)}")
    print(f"  - 总 document 数: {len(pipeline.documents)}")

    # 测试 get_span_by_document_id
    doc_id = pipeline.documents[0]["document_id"]
    span = pipeline.get_span_by_document_id(doc_id)
    print(f"\n  - 查询 document_id='{doc_id}':")
    print(f"    - 找到 span: {span is not None}")
    if span:
        print(f"    - span.content: {span.content[:40]}...")


# =============================================================================
# Step 5: 集成测试（模拟 LangExtract 抽取结果）
# =============================================================================

def test_enhanced_extraction():
    """测试增强抽取结果"""
    print("\n[Step 5] 测试增强抽取结果")

    temp_dir = project_root / "mvp" / "connector" / "test_output"
    layout_path = temp_dir / "test_layout.json"

    pipeline = MinerULangExtractPipeline(layout_path)

    # 模拟 LangExtract 抽取结果
    mock_extractions = [
        {
            "extraction_class": "COMPANY",
            "extraction_text": "Apple Inc.",
            "char_interval": {"start_pos": 1, "end_pos": 11},
            "document_id": "p0s1",
            "alignment_status": "match_exact",
        },
        {
            "extraction_class": "PERSON",
            "extraction_text": "Steve Jobs",
            "char_interval": {"start_pos": 27, "end_pos": 37},
            "document_id": "p0s1",
            "alignment_status": "match_exact",
        },
        {
            "extraction_class": "COMPANY",
            "extraction_text": "Microsoft Corporation",
            "char_interval": {"start_pos": 297, "end_pos": 318},
            "document_id": "p0s2",
            "alignment_status": "match_exact",
        },
        {
            "extraction_class": "COMPANY",
            "extraction_text": "Google",
            "char_interval": {"start_pos": 495, "end_pos": 501},
            "document_id": "p1s0",
            "alignment_status": "match_exact",
        },
    ]

    # 增强
    from mvp.connector import enhance_extractions_with_layout

    enhanced = enhance_extractions_with_layout(mock_extractions, pipeline.documents)

    print(f"  ✅ 增强成功!")
    print(f"  - 原始抽取数: {len(mock_extractions)}")
    print(f"  - 增强后: {len(enhanced)}")

    for i, ext in enumerate(enhanced):
        print(f"\n  增强抽取 {i + 1}:")
        print(f"    - class: {ext['extraction_class']}")
        print(f"    - text: {ext['extraction_text']}")
        print(f"    - page_idx: {ext.get('page_idx', 'N/A')}")
        print(f"    - pixel_bbox: {ext.get('pixel_bbox', 'N/A')}")
        print(f"    - normalized_bbox: {ext.get('normalized_bbox', 'N/A')}")
        print(f"    - block_type: {ext.get('block_type', 'N/A')}")


# =============================================================================
# 主流程
# =============================================================================

def main():
    """集成测试主流程"""
    print("=" * 60)
    print("MinerU + LangExtract 集成 MVP 测试")
    print("=" * 60)

    try:
        # Step 1: 解析 layout.json
        spans = test_mineru_parser()

        # Step 2: 转换为 documents
        documents = test_layout_mapper(spans)

        # Step 3: 坐标转换
        test_coordinate_conversion(spans)

        # Step 4: Pipeline 类
        test_pipeline_class()

        # Step 5: 增强抽取结果
        test_enhanced_extraction()

        print("\n" + "=" * 60)
        print("✅ 集成测试完成!")
        print("=" * 60)

        print("""
下一步：
1. 运行 MinerU 解析真实 PDF → 获取 layout.json
2. 使用 integration_mvp.py 处理 layout.json
3. 集成 LangExtract 进行实体抽取
4. 输出带位置信息的知识图谱数据
        """)

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
