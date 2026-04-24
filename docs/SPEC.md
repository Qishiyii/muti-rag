# LangExtract 技术规格文档

## 概述

LangExtract 是 Google 开发的一个结构化信息抽取库，基于 LLM（大型语言模型）从纯文本中抽取结构化实体与属性。**它不是完整的 GraphRAG 方案**，核心功能仅限于：文本分块 → LLM 抽取 → 输出结构化结果。

---

## 1. 输入规范

### 1.1 支持的输入类型

LangExtract Pipeline 接收两类输入：

#### A. 纯文本字符串 (`str`)

```python
from langextract import extract

result = extract(
    text_or_documents="Apple Inc. was founded by Steve Jobs in California.",
    prompt_description="Extract companies and founders",
    examples=[...],
)
```

- 直接传入字符串，Pipeline 将其封装为单个 `Document`
- 内部通过 `io.download_text_from_url()` 支持 URL 输入（需设置 `fetch_urls=True`）

#### B. `Document` 对象序列 (`Iterable[Document]`)

```python
from langextract.core.data import Document

docs = [
    Document(text="First document text.", document_id="doc_1"),
    Document(text="Second document text.", document_id="doc_2"),
]
result = extract(text_or_documents=docs, ...)
```

#### C. CSV 文件路径（通过 `io.Dataset`）

```python
from langextract.io import Dataset

dataset = Dataset(
    input_path="data.csv",
    id_key="id",
    text_key="text",
)
for doc in dataset.load():
    # doc 是 Document 对象
    ...
```

### 1.2 支持的原始输入格式

| 格式 | 支持 | 说明 |
|------|------|------|
| 纯文本 (`str`) | ✅ | 最基本输入形式 |
| CSV 文件 | ✅ | 通过 `io.Dataset.load()` 读取 |
| HTTP/HTTPS URL | ✅ | 仅当 `fetch_urls=True` 时生效，自动下载文本内容 |
| PDF | ❌ | 不支持，需要前置解析工具 |
| DOCx / Word | ❌ | 不支持，需要前置解析工具 |
| 图片 | ❌ | 不支持，无多模态处理能力 |
| JSONL | ❌ | 仅作为**输出**格式，输入不支持 |

### 1.3 `Document` 数据结构定义

源码位置：`langextract/core/data.py`

```python
@dataclasses.dataclass
class Document:
    text: str                              # 必填：原始文本内容
    document_id: str | None = None         # 可选：文档唯一ID，不提供则自动生成
    additional_context: str | None = None  # 可选：额外上下文，注入到 prompt 中
    tokenized_text: TokenizedText | None   # 内部字段，由 tokenizer 自动填充
```

### 1.4 URL 获取规范

- **安全警告**：启用 `fetch_urls=True` 时，传入的字符串若为 URL 会自动下载，存在 SSRF 风险
- 仅支持 `http://` 和 `https://` 协议
- 支持的 Content-Type：`text/*`、`application/json`、`application/xml`
- 超时时间：默认 30 秒（`DEFAULT_TIMEOUT_SECONDS = 30`）
- 自动尝试多种编码解码：`utf-8`、`latin-1`、`ascii`、`utf-16`

---

## 2. 模型接入规范

### 2.1 支持的模型类型

LangExtract **仅支持纯文本 LLM，不支持多模态模型（Vision）**。

| 提供商 | Provider 类 | 模型 ID 匹配模式 | 优先级 |
|--------|-------------|-----------------|--------|
| **Gemini** | `GeminiLanguageModel` | `^gemini.*` | 10 |
| **OpenAI** | `OpenAILanguageModel` | `^gpt-4.*`, `^gpt4\..*`, `^gpt-5.*`, `^gpt5\..*` | 10 |
| **Ollama** | `OllamaLanguageModel` | `^gemma.*`, `^llama.*`, `^mistral.*`, `^mixtral.*`, `^phi.*`, `^qwen.*`, `^deepseek.*`, `^command-r.*`, `^starcoder.*`, `^codellama.*`, 以及 HuggingFace 格式 | 10 |

**Ollama 本地模型示例**：
- `llama3.2:1b`, `llama3.1:8b`
- `gemma2:2b`, `gemma2:9b`
- `mistral:7b`, `mixtral:8x7b`
- `phi3:3.8b`, `qwen2.5:0.5b`
- `deepseek-coder-v2`

### 2.2 API Key 环境变量配置

| 模型 | 环境变量 |
|------|---------|
| Gemini | `GEMINI_API_KEY` 或 `LANGEXTRACT_API_KEY` |
| OpenAI GPT | `OPENAI_API_KEY` 或 `LANGEXTRACT_API_KEY` |
| Ollama | `OLLAMA_BASE_URL`（默认 `http://localhost:11434`） |

### 2.3 模型创建方式

#### 方式一：通过 `model_id` 自动路由

```python
from langextract import extract

result = extract(
    text_or_documents=docs,
    model_id="gemini-2.5-flash",      # 自动匹配到 Gemini provider
    api_key="your-api-key",             # 或通过环境变量
    examples=[...],
)
```

#### 方式二：通过 `config` 显式指定 Provider

```python
from langextract.factory import ModelConfig, create_model

config = ModelConfig(
    model_id="gemini-2.5-flash",
    provider="gemini",                  # 显式指定 provider
    provider_kwargs={"temperature": 0.0},
)
model = create_model(config, examples=...)
```

#### 方式三：直接传入预配置的 Model 实例

```python
from langextract.providers.gemini import GeminiLanguageModel

model = GeminiLanguageModel(
    model_id="gemini-2.5-flash",
    api_key="your-api-key",
)
result = extract(text_or_documents=docs, model=model, examples=[...])
```

### 2.4 Embedding 模型依赖

**LangExtract 不依赖任何 Embedding 模型**。

对齐（Alignment）机制使用 `difflib.SequenceMatcher` 进行字符串匹配，源码位于 `langextract/resolver.py`。无需向量检索、无需嵌入向量计算。

### 2.5 Schema 约束与结构化输出

- `use_schema_constraints=True`（默认）：根据 `examples` 自动生成 JSON Schema，启用结构化输出
- `use_schema_constraints=False`：关闭 Schema 约束，自由格式输出

---

## 3. Pipeline 输出数据格式规范

### 3.1 输出类型

| 输入类型 | 输出类型 |
|---------|---------|
| `str`（单文本） | `AnnotatedDocument`（单个对象） |
| `Iterable[Document]` | `list[AnnotatedDocument]` |

### 3.2 `AnnotatedDocument` 数据结构

源码位置：`langextract/core/data.py`

```python
@dataclasses.dataclass
class AnnotatedDocument:
    document_id: str | None          # 文档唯一ID
    extractions: list[Extraction]    # 抽取结果列表
    text: str | None                 # 原始文本（可能为 None）
    tokenized_text: TokenizedText    # 内部字段
```

### 3.3 `Extraction` 数据结构

源码位置：`langextract/core/data.py`

```python
@dataclasses.dataclass
class Extraction:
    extraction_class: str                       # 必填：实体类别（如 "PERSON", "ORGANIZATION"）
    extraction_text: str                        # 必填：实体文本内容
    char_interval: CharInterval | None = None  # 实体在原文中的字符区间 [start_pos, end_pos)
    alignment_status: AlignmentStatus | None   # 对齐状态（见 3.4）
    extraction_index: int | None = None         # 在原文中的出现顺序
    group_index: int | None = None              # 分组索引
    description: str | None = None               # 实体描述
    attributes: dict[str, str | list[str]] | None = None  # 属性键值对
    token_interval: TokenInterval | None        # Token 区间（内部使用）
```

### 3.4 `AlignmentStatus` 对齐状态枚举

```python
class AlignmentStatus(enum.Enum):
    MATCH_EXACT   = "match_exact"    # 精确匹配
    MATCH_GREATER = "match_greater"  # LLM 输出文本大于原文（可能有多余内容）
    MATCH_LESSER  = "match_lesser"   # LLM 输出文本小于原文（可能有遗漏）
    MATCH_FUZZY   = "match_fuzzy"    # 模糊匹配
```

### 3.5 `CharInterval` 字符区间

```python
@dataclasses.dataclass
class CharInterval:
    start_pos: int | None  # 起始字符位置（包含）
    end_pos: int | None    # 结束字符位置（不包含）
```

### 3.6 输出示例（JSON 结构）

```json
{
  "document_id": "doc_abc123",
  "text": "Apple Inc. was founded by Steve Jobs in California.",
  "extractions": [
    {
      "extraction_class": "ORGANIZATION",
      "extraction_text": "Apple Inc.",
      "char_interval": {
        "start_pos": 0,
        "end_pos": 10
      },
      "alignment_status": "match_exact",
      "extraction_index": 0,
      "group_index": null,
      "description": null,
      "attributes": {
        "founded_by": "Steve Jobs",
        "location": "California"
      }
    },
    {
      "extraction_class": "PERSON",
      "extraction_text": "Steve Jobs",
      "char_interval": {
        "start_pos": 26,
        "end_pos": 36
      },
      "alignment_status": "match_exact",
      "extraction_index": 1,
      "group_index": null,
      "description": null,
      "attributes": {
        "role": "founder"
      }
    }
  ]
}
```

### 3.7 输出到 JSONL 文件

```python
from langextract.io import save_annotated_documents

save_annotated_documents(
    annotated_documents=results,   # Iterator of AnnotatedDocument
    output_dir="output/",
    output_name="extractions.jsonl",
)
```

每行一个 JSON 对象，字段结构同 3.6。

---

## 4. 核心参数规范

### 4.1 `extract()` 主要参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `text_or_documents` | `str \| Iterable[Document]` | 必填 | 输入文本或文档序列 |
| `prompt_description` | `str \| None` | 必填 | 抽取指令（如 "Extract companies and founders"） |
| `examples` | `Sequence[ExampleData]` | 必填 | 少样本示例，引导 LLM 输出格式 |
| `model_id` | `str` | `"gemini-2.5-flash"` | 模型标识符 |
| `api_key` | `str \| None` | `None` | API Key（支持环境变量） |
| `max_char_buffer` | `int` | `1000` | 每个 LLM 调用最大字符数 |
| `batch_length` | `int` | `10` | 每批处理的文本块数量 |
| `max_workers` | `int` | `10` | 最大并行 worker 数 |
| `temperature` | `float \| None` | `None` | 采样温度，`None` 使用模型默认值 |
| `use_schema_constraints` | `bool` | `True` | 是否启用 JSON Schema 结构化输出 |
| `extraction_passes` | `int` | `1` | 顺序抽取轮次，用于提升召回率 |
| `context_window_chars` | `int \| None` | `None` | 跨 chunk 的上下文窗口字符数 |
| `resolver_params` | `dict \| None` | `None` | 对齐解析器参数（如 `fuzzy_alignment_threshold`） |
| `tokenizer` | `Tokenizer \| None` | `None` | 分词器，默认 `RegexTokenizer` |

### 4.2 分块策略（Chunking）

- **算法**：`ChunkIterator` 基于句子的感知分块
- **单位**：句子为基本单位，多个句子可合并为一个 chunk
- **约束**：每个 chunk 不超过 `max_char_buffer` 字符
- **边界处理**：
  - 优先按换行符（`\n`）分割
  - 单个 token 超出 buffer 时独立成 chunk
  - 部分句子超出时截断并标记 `broken_sentence=True`

---

## 5. 外部依赖与服务

LangExtract **不依赖任何外部数据库或向量服务**。

### 5.1 Python 依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| `absl-py` | >=1.0.0 | 日志 |
| `aiohttp` | >=3.8.0 | 异步 HTTP |
| `google-genai` | >=1.39.0 | Gemini API |
| `google-cloud-storage` | >=2.14.0 | GCS 支持（非必需） |
| `openai` | >=1.50.0 | OpenAI API（可选） |
| `ml-collections` | >=0.1.0 | 配置管理 |
| `more-itertools` | >=8.0.0 | 迭代工具 |
| `numpy` | >=1.20.0 | 数值计算 |
| `pandas` | >=1.3.0 | CSV 读取 |
| `pydantic` | >=1.8.0 | 数据验证 |
| `requests` | >=2.25.0 | HTTP 请求 |

### 5.2 不依赖的服务

- ❌ 向量数据库（ChromaDB / Pinecone / Milvus）
- ❌ 图数据库（Neo4j / Neo4j Graph）
- ❌ 关系型数据库（PostgreSQL / MySQL）
- ❌ Redis / 消息队列
- ❌ Embedding 服务

### 5.3 处理模式

- **所有处理在内存中完成**
- 输出持久化为 **JSONL 文件**（每行一个 JSON）
- 无状态服务，可水平扩展

---

## 6. 完整 Pipeline 流程

```
输入 (str / Document / CSV / URL)
    │
    ▼
[文本解析]
    │
    ▼
[ChunkIterator 分块]
    │  - max_char_buffer 控制每块字符数
    │  - 句子边界感知
    │
    ▼
[Prompt 构建]
    │  - prompt_description 指令
    │  - examples 少样本示例
    │  - additional_context 额外上下文
    │
    ▼
[LLM 推理]
    │  - Gemini / OpenAI / Ollama
    │  - 支持 Schema 约束
    │
    ▼
[Resolver 解析]
    │  - 解析 LLM 原始输出（JSON/YAML）
    │  - difflib.SequenceMatcher 字符串对齐
    │
    ▼
[Extraction 输出]
    │  - char_interval 原文位置
    │  - alignment_status 对齐状态
    │  - attributes 属性
    │
    ▼
AnnotatedDocument / JSONL 文件
```

---

## 7. 限制与注意事项

1. **不支持文档解析**：PDF、DOCx 等二进制格式需要前置处理为纯文本
2. **不支持多模态**：无法处理图片、音频、视频输入
3. **不支持知识图谱构建**：仅输出实体/属性对，不输出图关系（triples）
4. **不支持索引与检索**：输出不含向量索引，需自行构建
5. **不依赖 Embedding**：对齐基于字符串匹配，非向量相似度
6. **API 成本**：每个 `extraction_pass` 都会完整处理全文，`extraction_passes > 1` 会显著增加 token 消耗
