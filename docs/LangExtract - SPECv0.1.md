# LangExtract 技术规格文档 v0.1

> 基于 MVP 实际测试 + 官方文档交叉验证
> 更新日期：2026-04-23
> 测试状态：✅ 已通过实际运行验证
> 测试 Provider：DeepSeek (OpenAI Compatible)

---

## 概述

LangExtract 是 Google 开发的一个结构化信息抽取库，基于 LLM（大型语言模型）从纯文本中抽取结构化实体与属性。**它不是完整的 GraphRAG 方案**，核心功能仅限于：文本分块 → LLM 抽取 → 输出结构化结果。

---

## 1. LangExtract Pipeline 执行思路

### 1.1 完整执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                   LangExtract Pipeline                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  1. 输入文本     │
                    │  str / Document  │
                    │  / CSV / URL    │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  2. 分块处理     │
                    │ ChunkIterator    │
                    │ max_char_buffer │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  3. Prompt 构建 │
                    │ prompt_desc +   │
                    │ examples        │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  4. LLM 推理    │
                    │ Gemini / OpenAI │
                    │ / Ollama /     │
                    │ DeepSeek       │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  5. Resolver    │
                    │ 解析 + 对齐     │
                    │ SequenceMatcher  │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  6. 输出        │
                    │ AnnotatedDoc /  │
                    │ JSONL 文件     │
                    └─────────────────┘
```

### 1.2 脚本存放位置

```
muti-rag/langextract/
├── .venv/                  ← uv 虚拟环境（必须先激活）
├── CLAUDE.md               ← 环境启动说明
├── .env                    ← API 配置
├── deepseek_mvp.py        ← MVP 测试脚本
├── langextract/            ← 源代码
├── pyproject.toml         ← 项目配置
└── output/
    └── deepseek_extractions.jsonl  ← 输出结果
```

### 1.3 虚拟环境启动

> **重要**：每次启动 LangExtract Pipeline 前，必须先激活虚拟环境。

```bash
# 1. 进入目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag/langextract

# 2. 激活虚拟环境（必须）
source .venv/bin/activate

# 3. 运行 MVP
python deepseek_mvp.py
```

---

## 2. 支持的输入文件格式

### 2.1 输入类型

| 类型 | 支持 | 说明 |
|------|------|------|
| 纯文本 `str` | ✅ | 最基本输入形式 |
| `Document` 对象 | ✅ | 可指定 document_id 和 additional_context |
| CSV 文件 | ✅ | 通过 `io.Dataset.load()` 读取 |
| HTTP/HTTPS URL | ✅ | 仅当 `fetch_urls=True` 时生效 |

### 2.2 不支持的格式（需前置处理）

| 类型 | 说明 |
|------|------|
| PDF | ❌ 不支持，需要 MinerU 等工具解析 |
| DOCx / Word | ❌ 不支持 |
| 图片 | ❌ 不支持，无多模态处理能力 |
| JSONL | ❌ 仅作为输出 |

---

## 3. 模型接入规范（实测 DeepSeek）

### 3.1 支持的模型类型

| 提供商 | Provider 类 | 模型 ID 模式 |
|--------|------------|-------------|
| **Gemini** | `GeminiLanguageModel` | `^gemini.*` |
| **OpenAI** | `OpenAILanguageModel` | `^gpt-4.*`, `^gpt-5.*` |
| **Ollama** | `OllamaLanguageModel` | `^gemma.*`, `^llama.*`, `^mistral.*` 等 |
| **DeepSeek** | `OpenAILanguageModel` | 通过 `base_url` 适配 |

### 3.2 DeepSeek API 配置（实测）

```bash
# .env 配置
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL_ID=deepseek-chat
```

```python
from langextract.factory import ModelConfig, create_model

model_config = ModelConfig(
    model_id="deepseek-chat",
    provider="openai",
    provider_kwargs={
        "api_key": "sk-xxxxxxxxxxxx",
        "base_url": "https://api.deepseek.com",
        "temperature": 0.0,
    }
)
model = create_model(model_config)
```

### 3.3 API Key 环境变量

| 模型 | 环境变量 |
|------|---------|
| Gemini | `GEMINI_API_KEY` / `LANGEXTRACT_API_KEY` |
| OpenAI | `OPENAI_API_KEY` / `LANGEXTRACT_API_KEY` |
| DeepSeek | 通过 `base_url` 传入，无需特殊环境变量 |
| Ollama | `OLLAMA_BASE_URL`（默认 `http://localhost:11434`） |

---

## 4. 核心参数规范

### 4.1 `extract()` 主要参数

| 参数 | 类型 | 默认值 | 必填 | 说明 |
|------|------|--------|------|------|
| `text_or_documents` | `str \| Iterable[Document]` | - | ✅ | 输入 |
| `prompt_description` | `str` | - | ✅ | 抽取指令 |
| `examples` | `Sequence[ExampleData]` | - | ✅ | 少样本示例 |
| `model` | `BaseLanguageModel` | - | 否 | 预配置模型（优先级最高） |
| `model_id` | `str` | `"gemini-2.5-flash"` | 否 | 模型标识符 |
| `api_key` | `str \| None` | `None` | 否 | API Key |
| `max_char_buffer` | `int` | `1000` | 否 | 每块最大字符数 |
| `batch_length` | `int` | `10` | 否 | 每批块数 |
| `max_workers` | `int` | `10` | 否 | 最大并行 worker |
| `temperature` | `float \| None` | `None` | 否 | 采样温度 |
| `use_schema_constraints` | `bool` | `True` | 否 | 启用 JSON Schema |
| `extraction_passes` | `int` | `1` | 否 | 抽取轮次 |
| `context_window_chars` | `int \| None` | `None` | 否 | 跨 chunk 上下文 |
| `resolver_params` | `dict \| None` | `None` | 否 | 对齐参数 |
| `tokenizer` | `Tokenizer \| None` | `None` | 否 | 分词器 |
| `show_progress` | `bool` | `True` | 否 | 显示进度条 |

### 4.2 分块策略

- **算法**：`ChunkIterator` 基于句子感知分块
- **单位**：句子为基本单位，多个句子可合并
- **约束**：每块不超过 `max_char_buffer` 字符
- **边界处理**：
  - 优先按换行符分割
  - 单 token 超出 buffer 时独立成块
  - 部分句子超出时截断

---

## 5. 实际输出文件详解

### 5.1 实际输出格式

实测输出为 **JSONL 文件**（每行一个 JSON 对象）：

```jsonl
{"extractions": [...], "text": "...原始文本...", "document_id": "doc_xxx"}
```

### 5.2 AnnotatedDocument 结构

```json
{
  "document_id": "doc_d920f5e6",
  "text": "Apple Inc. was founded by...",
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
    }
  ]
}
```

### 5.3 Extraction 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `extraction_class` | `str` | 实体类别（如 COMPANY、PERSON、LOCATION） |
| `extraction_text` | `str` | 实体文本内容 |
| `char_interval` | `dict` | 字符区间 `{start_pos, end_pos}` |
| `alignment_status` | `str` | 对齐状态（见下表） |
| `extraction_index` | `int` | 在原文中的出现顺序 |
| `group_index` | `int \| null` | 分组索引 |
| `description` | `str \| null` | 实体描述 |
| `attributes` | `dict` | 属性键值对 |

### 5.4 AlignmentStatus 对齐状态

| 值 | 说明 |
|----|------|
| `match_exact` | 精确匹配 ✅ |
| `match_fuzzy` | 模糊匹配 |
| `match_greater` | LLM 输出大于原文 |
| `match_lesser` | LLM 输出小于原文 |

---

## 6. MVP 实测结果

### 6.1 测试配置

| 配置项 | 值 |
|--------|-----|
| Provider | OpenAI (DeepSeek Compatible) |
| Model ID | `deepseek-chat` |
| Base URL | `https://api.deepseek.com` |
| Temperature | 0.0 |
| 输入文本长度 | 688 字符 |

### 6.2 抽取结果

**总计：18 个实体**

| 实体类型 | 数量 | 示例 |
|---------|------|------|
| COMPANY | 3 | Apple Inc., Microsoft Corporation, Google |
| PERSON | 9 | Steve Jobs, Tim Cook, Bill Gates, Larry Page... |
| LOCATION | 3 | Cupertino, Albuquerque, Mountain View |
| YEAR | 3 | 1976, 1975, 1998 |

### 6.3 亮点特性

- **属性提取**：自动提取实体属性
  ```json
  {
    "extraction_class": "PERSON",
    "extraction_text": "Tim Cook",
    "attributes": {"role": "CEO", "start_year": "2011"}
  }
  ```
- **精确对齐**：几乎所有实体为 `match_exact`
- **字符位置**：`char_interval` 提供原文精确定位

---

## 7. MVP 调用示例

### 7.1 环境准备

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/langextract
source .venv/bin/activate
```

### 7.2 完整代码

```python
import os
from dotenv import load_dotenv
from langextract import extract
from langextract.core.data import ExampleData, Extraction
from langextract.factory import ModelConfig, create_model

# 加载配置
load_dotenv()

# 准备少样本示例
examples = [
    ExampleData(
        text="Tesla was founded by Elon Musk in Austin, Texas in 2003.",
        extractions=[
            Extraction(extraction_class="COMPANY", extraction_text="Tesla"),
            Extraction(extraction_class="PERSON", extraction_text="Elon Musk"),
            Extraction(extraction_class="LOCATION", extraction_text="Austin, Texas"),
            Extraction(extraction_class="YEAR", extraction_text="2003"),
        ]
    )
]

# 配置模型
model_config = ModelConfig(
    model_id="deepseek-chat",
    provider="openai",
    provider_kwargs={
        "api_key": os.getenv("DEEPSEEK_API_KEY"),
        "base_url": "https://api.deepseek.com",
        "temperature": 0.0,
    }
)
model = create_model(model_config)

# 执行抽取
result = extract(
    text_or_documents="Apple was founded by Steve Jobs...",
    prompt_description="Extract companies, founders, locations, and years.",
    examples=examples,
    model=model,
    max_char_buffer=500,
)

# 访问结果
for ext in result.extractions:
    print(f"{ext.extraction_class}: {ext.extraction_text}")
```

---

## 8. 与 MinerU 的集成架构

```
原始文档（PDF / DOCx / 图片）
          │
          ▼
   ┌──────────────────┐
   │      MinerU       │  ← 文档解析 + 布局分析
   └────────┬─────────┘
          │
          ▼
   输出：ZIP 包
   ├── full.md           ← 完整 Markdown
   ├── *_content_list.json  ← 内容块列表
   └── layout.json       ← 布局层级结构
          │
          ▼
   ┌──────────────────┐
   │  LangExtract     │  ← 实体 / 属性抽取
   └────────┬─────────┘
          │
          ▼
   输出：AnnotatedDocument / JSONL
   └── Extraction (class, text, char_interval, attributes)
          │
          ▼
   知识图谱构建 / RAG 索引（Neo4j / ChromaDB）
```

---

## 9. 限制与注意事项

1. **不支持文档解析**：PDF、DOCx 需要 MinerU 等前置工具
2. **不支持多模态**：无法处理图片、音频、视频
3. **不支持知识图谱构建**：仅输出实体/属性对，不输出图关系
4. **不依赖 Embedding**：对齐基于字符串匹配
5. **API 成本**：`extraction_passes > 1` 会显著增加 token 消耗
