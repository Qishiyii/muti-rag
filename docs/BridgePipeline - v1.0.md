# Bridge Pipeline 技术规格文档 v1.0

> MinerU + LangExtract 集成方案
> 更新日期：2026-04-23
> 测试状态：✅ 已通过实际运行验证
> 验证脚本：mvp/integration_mvp.py

---

## 概述

Bridge Pipeline 是 MinerU 与 LangExtract 之间的数据桥接模块，负责将 MinerU 解析的 layout.json 转换为 LangExtract 可处理的 Document 格式，并增强抽取结果中的布局位置信息。

```
┌─────────────────────────────────────────────────────────────────┐
│                        Bridge Pipeline                            │
└─────────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│  MinerU Parser  │  │  Layout Mapper  │  │  Coordinate     │
│  layout.json    │→ │  spans→docs     │  │  pixel↔norm     │
└─────────────────┘  └─────────────────┘  └─────────────────┘
         │                    │                    │
         └────────────────────┴────────────────────┘
                              │
                              ▼
                   ┌─────────────────────┐
                   │  LangExtract         │
                   │  Entity Extraction  │
                   └─────────────────────┘
                              │
                              ▼
                   ┌─────────────────────┐
                   │  Enhanced Output    │
                   │  (with positions)   │
                   └─────────────────────┘
```

---

## 1. Bridge Pipeline 执行思路

### 1.1 完整执行流程

```
PDF/Document
     │
     ▼
┌──────────────────────┐
│     MinerU           │  ← Precision Extract API
│  layout.json 输出    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐     ┌──────────────────────┐
│  MinerULayoutParser │     │  SpanData (内部结构)  │
│  extract_spans()    │────▶│  - content           │
└──────────┬─────────┘     │  - bbox (像素)        │
           │                │  - page_idx          │
           ▼                │  - page_size         │
┌──────────────────────┐     │  - block_type        │
│  spans_to_documents  │     └──────────────────────┘
└──────────┬─────────┘
           │
           ▼
┌──────────────────────┐
│  Document (LangExtract) │
│  - text              │
│  - document_id       │
│  - additional_context │
└──────────┬─────────┘
           │
           ▼
┌──────────────────────┐
│  LangExtract         │
│  extract()           │
└──────────┬─────────┘
           │
           ▼
┌──────────────────────┐
│  enhance_extractions │
│  _with_layout()     │
└──────────┬─────────┘
           │
           ▼
┌──────────────────────┐
│  Enhanced Result    │
│  (带完整位置信息)     │
└──────────────────────┘
```

### 1.2 测试脚本存放位置

```
muti-rag/
├── mvp/
│   ├── mineru/                    # MinerU 组件
│   │   ├── mineru_mvp.py          # MinerU API 调用测试
│   │   ├── .venv/
│   │   └── output/
│   │       └── w3c_dummy_pdf/
│   │           └── extracted/
│   │               ├── layout.json          ← MinerU 层级输出
│   │               └── full.md
│   │
│   ├── langextract/               # LangExtract 组件
│   │   ├── deepseek_mvp.py        # LangExtract API 测试
│   │   ├── .venv/
│   │   └── output/
│   │       └── deepseek_extractions.jsonl
│   │
│   ├── connector/                # Bridge Pipeline 核心
│   │   ├── __init__.py
│   │   ├── coordinate.py          # 坐标转换工具
│   │   ├── mineru_parser.py       # layout.json 解析器
│   │   ├── layout_mapper.py       # spans → documents 转换
│   │   └── pipeline.py            # 完整 Pipeline 类
│   │
│   └── integration_mvp.py          # 集成测试脚本（核心验证）
│
└── docs/
    ├── BridgePipeline - v1.0.md   # 本文件
    ├── LangExtract - SPECv0.1.md
    └── MinerU - v0.1.md
```

### 1.3 启动顺序

> **重要**：每个组件有独立的虚拟环境，启动前必须先激活对应虚拟环境。

```bash
# 顺序 1: MinerU 解析 PDF
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/mineru
source .venv/bin/activate
python mineru_mvp.py

# 顺序 2: Bridge Pipeline 转换
cd /Users/qishiyi/Desktop/claude_project/muti-rag
# 使用 integration_mvp.py 或直接调用 connector

# 顺序 3: LangExtract 抽取（Bridge 内部已集成）
# connector/pipeline.py 内部会调用
```

---

## 2. 实际输出文档结构

### 2.1 MinerU layout.json 实际输出

实测路径：`mvp/mineru/output/w3c_dummy_pdf/extracted/layout.json`

```json
{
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
                  "score": 0.998,
                  "content": "Dummy PDF file",
                  "type": "text",
                  "index": 0
                }
              ]
            }
          ]
        }
      ],
      "para_blocks": [
        {
          "type": "title",
          "bbox": [55, 68, 180, 87],
          "index": 0,
          "lines": [...]
        }
      ]
    }
  ],
  "_backend": "pipeline",
  "_version_name": "2.7.6"
}
```

### 2.2 LangExtract 输出（实际测试）

实测路径：`mvp/langextract/output/deepseek_extractions.jsonl`

```json
{
  "extractions": [
    {
      "extraction_class": "COMPANY",
      "extraction_text": "Apple Inc.",
      "char_interval": {"start_pos": 1, "end_pos": 11},
      "alignment_status": "match_exact",
      "extraction_index": 1,
      "group_index": 0,
      "description": null,
      "attributes": {}
    },
    {
      "extraction_class": "PERSON",
      "extraction_text": "Steve Jobs",
      "char_interval": {"start_pos": 27, "end_pos": 37},
      "alignment_status": "match_exact",
      "extraction_index": 2,
      "group_index": 1,
      "attributes": {"role": "CEO", "start_year": "2011"}
    }
  ],
  "text": "Apple Inc. was founded by Steve Jobs...",
  "document_id": "doc_d920f5e6"
}
```

---

## 3. MinerU 关键参数规范

### 3.1 Precision Extract API 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `url` | `str` | - | PDF 公开访问 URL |
| `model_version` | `str` | `"vlm"` | 模型版本：`vlm` 或 `pipeline` |
| `language` | `str` | `"ch"` | 语言：`ch`（中文）、`en`（英文）|
| `enable_table` | `bool` | `true` | 启用表格解析 |
| `enable_formula` | `bool` | `true` | 启用公式解析 |
| `is_ocr` | `bool` | `false` | 启用 OCR |

### 3.2 layout.json 结构参数

| 层级 | 字段 | 类型 | 说明 |
|------|------|------|------|
| `pdf_info[].page_idx` | 页码 | `int` | 0-based 页索引 |
| `pdf_info[].page_size` | 页面尺寸 | `[w, h]` | 像素尺寸 |
| `pdf_info[].preproc_blocks` | 预处理块 | `[]` | 标题、文本等前置块 |
| `pdf_info[].para_blocks` | 段落块 | `[]` | 正文段落 |
| `block.type` | 块类型 | `str` | `title`, `text`, `table`, `image`, `equation` |
| `block.bbox` | 块边界 | `[x0,y0,x1,y1]` | 像素坐标 |
| `block.index` | 块索引 | `int` | 块序号 |
| `line.bbox` | 行边界 | `[x0,y0,x1,y1]` | 像素坐标 |
| `span.bbox` | Span边界 | `[x0,y0,x1,y1]` | 像素坐标 |
| `span.content` | 文本内容 | `str` | 实际文本 |
| `span.index` | Span索引 | `int` | Span序号 |
| `span.score` | 置信度 | `float` | 0-1 之间 |

---

## 4. LangExtract 关键参数规范

### 4.1 extract() 主要参数

| 参数 | 类型 | 默认值 | 必填 | 说明 |
|------|------|--------|------|------|
| `text_or_documents` | `str \| Iterable[Document]` | - | ✅ | 输入文本或 Document 列表 |
| `prompt_description` | `str` | - | ✅ | 抽取指令描述 |
| `examples` | `Sequence[ExampleData]` | - | ✅ | 少样本示例 |
| `model` | `BaseLanguageModel` | - | 否 | 预配置模型（优先级最高）|
| `model_id` | `str` | `"gemini-2.5-flash"` | 否 | 模型标识符 |
| `api_key` | `str \| None` | `None` | 否 | API Key |
| `max_char_buffer` | `int` | `1000` | 否 | 每块最大字符数 |
| `batch_length` | `int` | `10` | 否 | 每批块数 |
| `max_workers` | `int` | `10` | 否 | 最大并行 worker |
| `temperature` | `float \| None` | `None` | 否 | 采样温度 |
| `use_schema_constraints` | `bool` | `True` | 否 | 启用 JSON Schema |
| `extraction_passes` | `int` | `1` | 否 | 抽取轮次 |

### 4.2 DeepSeek via OpenAI Provider 配置

```python
model_config = ModelConfig(
    model_id="deepseek-chat",
    provider="openai",
    provider_kwargs={
        "api_key": "sk-xxxxxxxxxxxx",
        "base_url": "https://api.deepseek.com",
        "temperature": 0.0,
    }
)
```

---

## 5. Bridge Pipeline 接口对接规范

### 5.1 输入：MinerU → Bridge

| MinerU layout.json | Bridge 输入 | 说明 |
|-------------------|-------------|------|
| `spans[].content` | `SpanData.content` | 文本内容 |
| `spans[].bbox` | `SpanData.bbox` | 像素坐标 `[x0,y0,x1,y1]` |
| `spans[].index` | `SpanData.span_index` | 唯一标识 |
| `blocks[].type` | `SpanData.block_type` | 类型标注 |
| `pdf_info[].page_idx` | `SpanData.page_idx` | 页码 |
| `pdf_info[].page_size` | `SpanData.page_size` | 页面尺寸 |

### 5.2 转换：Bridge → LangExtract

| Bridge Document | LangExtract Document | 说明 |
|----------------|---------------------|------|
| `text` | `Document.text` | 文本内容 |
| `document_id` | `Document.document_id` | 格式：`p{pidx}s{span_idx}` |
| `additional_context` | `Document.additional_context` | 格式：`type:{block_type}` |
| `_span_data` | - | 保留用于后续增强 |

### 5.3 输出：Bridge 增强结果

| 增强字段 | 类型 | 说明 |
|---------|------|------|
| `extraction_class` | `str` | 实体类型（COMPANY, PERSON 等）|
| `extraction_text` | `str` | 实体文本 |
| `char_interval` | `{start_pos, end_pos}` | 字符位置 |
| `document_id` | `str` | 来源文档 ID |
| `pixel_bbox` | `[x0,y0,x1,y1]` | 像素坐标（新增）|
| `normalized_bbox` | `[x0,y0,x1,y1]` | 归一化坐标 0-1000（新增）|
| `page_idx` | `int` | 页码（新增）|
| `page_size` | `[w,h]` | 页面尺寸（新增）|
| `block_type` | `str` | 块类型（新增）|

---

## 6. Bridge Pipeline 输出规范

### 6.1 完整输出结构

```json
{
  "extractions": [
    {
      "extraction_class": "COMPANY",
      "extraction_text": "Apple Inc.",
      "char_interval": {"start_pos": 1, "end_pos": 11},
      "alignment_status": "match_exact",
      "document_id": "p0s1",
      "page_idx": 0,
      "page_size": [595, 842],
      "block_type": "text",
      "pixel_bbox": [55, 100, 300, 120],
      "normalized_bbox": [65, 118, 356, 142],
      "attributes": {}
    }
  ],
  "text": "Apple Inc. was founded by Steve Jobs...",
  "document_id": "p0s1"
}
```

### 6.2 关键输出参数说明

| 参数 | 来源 | 说明 |
|------|------|------|
| `extraction_class` | LangExtract | 实体类型 |
| `extraction_text` | LangExtract | 实体文本 |
| `char_interval` | LangExtract | 原文字符位置 |
| `document_id` | Bridge生成 | 格式 `p{pidx}s{span_idx}`，用于追溯 |
| `pixel_bbox` | MinerU | 实体在 PDF 中的像素位置 |
| `normalized_bbox` | Bridge转换 | 归一化坐标 0-1000，便于跨页面比较 |
| `page_idx` | MinerU | 实体所在页面 |
| `block_type` | MinerU | 实体所在块类型 |
| `page_size` | MinerU | 页面尺寸，用于坐标转换基准 |

### 6.3 坐标转换公式

```python
# 像素 → 归一化 (0-1000)
normalized_bbox = [
    int(pixel_bbox[0] / max_dim * 1000),
    int(pixel_bbox[1] / max_dim * 1000),
    int(pixel_bbox[2] / max_dim * 1000),
    int(pixel_bbox[3] / max_dim * 1000),
]
# 其中 max_dim = max(page_width, page_height)

# 归一化 → 像素
pixel_bbox = [
    int(normalized_bbox[0] / 1000 * max_dim),
    int(normalized_bbox[1] / 1000 * max_dim),
    int(normalized_bbox[2] / 1000 * max_dim),
    int(normalized_bbox[3] / 1000 * max_dim),
]
```

---

## 7. 项目结构汇总

```
muti-rag/
├── mvp/
│   ├── mineru/
│   │   ├── .venv/                      # 虚拟环境
│   │   ├── .env                        # API Token
│   │   ├── mineru_mvp.py               # MinerU 测试脚本
│   │   ├── CLAUDE.md
│   │   └── output/
│   │       └── w3c_dummy_pdf/
│   │           └── extracted/
│   │               ├── layout.json      # 层级结构输出
│   │               └── full.md         # 完整文本
│   │
│   ├── langextract/
│   │   ├── .venv/                      # 虚拟环境
│   │   ├── .env                        # DeepSeek API Key
│   │   ├── deepseek_mvp.py             # LangExtract 测试脚本
│   │   ├── CLAUDE.md
│   │   └── output/
│   │       └── deepseek_extractions.jsonl
│   │
│   ├── connector/                      # Bridge Pipeline
│   │   ├── .venv/                      # 虚拟环境
│   │   ├── __init__.py
│   │   ├── coordinate.py               # 坐标转换
│   │   ├── mineru_parser.py           # layout.json 解析
│   │   ├── layout_mapper.py           # spans → docs
│   │   ├── pipeline.py                # 完整 Pipeline
│   │   ├── CLAUDE.md                  # ← 需新建
│   │   └── test_output/               # 测试输出
│   │
│   └── integration_mvp.py             # 集成测试脚本
│
└── docs/
    ├── BridgePipeline - v1.0.md        # 本文件
    ├── LangExtract - SPECv0.1.md
    └── MinerU - v0.1.md
```

---

## 8. 使用示例

### 8.1 完整流程代码

```python
from pathlib import Path
from mvp.connector import (
    MinerULayoutParser,
    spans_to_documents,
    MinerULangExtractPipeline,
    enhance_extractions_with_layout,
)

# Step 1: 解析 MinerU layout.json
layout_path = Path("mvp/mineru/output/xxx/extracted/layout.json")
parser = MinerULayoutParser(layout_path)
spans = parser.extract_spans()

# Step 2: 转换为 Document 格式
documents = spans_to_documents(spans)

# Step 3: 准备 LangExtract 输入
docs_for_extraction = [
    {k: v for k, v in doc.items() if k != "_span_data"}
    for doc in documents
]

# Step 4: 执行 LangExtract 抽取（外部调用或通过 Pipeline）
result = langextract.extract(
    text_or_documents=docs_for_extraction,
    prompt_description="Extract companies, persons, locations...",
    examples=examples,
    model=model,
)

# Step 5: 增强抽取结果（添加布局信息）
enhanced = enhance_extractions_with_layout(result.extractions, documents)

# 访问结果
for ext in enhanced:
    print(f"{ext['extraction_class']}: {ext['extraction_text']}")
    print(f"  page: {ext['page_idx']}, bbox: {ext['pixel_bbox']}")
```

### 8.2 使用 Pipeline 类

```python
from mvp.connector import MinerULangExtractPipeline

# 创建 Pipeline
pipeline = MinerULangExtractPipeline(layout_path)

# 直接运行抽取
result = pipeline.run_extraction(
    langextract_func=langextract.extract,
    text_or_documents=[...],
    prompt_description="...",
    examples=[...],
    model=model,
)

# result.extractions 已包含增强的布局信息
```

---

## 9. 限制与注意事项

1. **虚拟环境隔离**：每个组件（MinerU、LangExtract、Connector）都有独立虚拟环境
2. **PDF 公开访问**：MinerU Precision API 需要 PDF 可通过 URL 公开访问
3. **坐标转换基准**：使用 `max(page_width, page_height)` 作为归一化基准
4. **Document ID 格式**：`p{pidx}s{span_idx}`，确保跨文档唯一性
5. **类型过滤**：自动跳过 header、footer、page_number 等无效块