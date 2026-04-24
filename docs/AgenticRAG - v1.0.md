# Agentic-RAG 技术规格文档 v1.0

> 基于 MinerU + Bridge Pipeline + LangExtract + LangChain Agentic-RAG 完整架构
> 更新日期：2026-04-23
> 测试状态：🔄 开发中
> 验证脚本：mvp/rag/agentic_rag_mvp.py

---

## 概述

Agentic-RAG 是基于知识图谱的问答系统，使用 LangGraph 构建 Agent 编排流程。输入为 Bridge Pipeline 输出的结构化 extractions（含位置元数据），通过 LangChain Agent 实现智能检索与问答。

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         Agentic-RAG Architecture                           │
└──────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────┐
  │ MinerU      │───▶│ Bridge      │───▶│ LangExtract          │
  │ layout.json │    │ Pipeline    │    │ Entity Extraction    │
  └─────────────┘    └─────────────┘    └──────────┬──────────┘
                                                    │
                                                    ▼
                                    ┌─────────────────────────────┐
                                    │  Enhanced Extractions       │
                                    │  (COMPANY, PERSON, etc.)    │
                                    │  + pixel_bbox               │
                                    │  + normalized_bbox          │
                                    │  + page_idx, block_type     │
                                    └──────────┬──────────────────┘
                                                │
                                                ▼
                              ┌─────────────────────────────────┐
                              │         ExtractionIndexer        │
                              │  (IndexedExtraction → FAISS)   │
                              └──────────┬──────────────────────┘
                                         │
                                         ▼
                              ┌─────────────────────────────────┐
                              │        FAISS Vector Store        │
                              │   (extraction_class + text)    │
                              └──────────┬──────────────────────┘
                                         │
  ┌──────────────────────────────────────┼──────────────────────────────┐
  │                    LangGraph Agent   │                              │
  │                                    │                              │
  │  ┌───────────────────┐    ┌──────┴───────┐    ┌─────────────────┐  │
  │  │ generate_query    │───▶│ tools_condition │    │ retrieve       │  │
  │  │ _or_respond       │    │ (RETRIEVE vs     │───▶│ (FAISS search) │  │
  │  └───────────────────┘    │  RESPOND)       │    └────────┬────────┘  │
  │          │                └─────────────────┘             │         │
  │          ▼                                               ▼         │
  │  ┌───────────────────┐                        ┌─────────────────┐  │  │
  │  │ generate_answer   │◀───────────────────────│ grade_documents │  │  │
  │  │ (final response)  │                        │ (relevant → A)  │  │  │
  │  └───────────────────┘                        │ (irrelevant → R)│  │  │
  │          │                                   └─────────────────┘  │  │
  │          ▼                                               │         │  │
  │       [END]                                               ▼         │  │
  │                                             ┌─────────────────┐  │  │
  │                                             │ rewrite_question│  │  │
  │                                             │ → loop back     │  │  │
  └─────────────────────────────────────────────┴─────────────────┴──┘  │
                                                                  │
                                                                  ▼
                                                      ┌─────────────────┐
                                                      │  Answer +       │
                                                      │  Sources        │
                                                      └─────────────────┘
```

---

## 1. Agentic-RAG MVP 执行思路

### 1.1 完整执行流程

```
用户问题
     │
     ▼
┌─────────────────────────────────┐
│  LangGraph Agent (AgentState)  │
│  - messages: [HumanMessage]   │
│  - retrieval_context: []      │
│  - should_retrieve: bool      │
│  - source_documents: []       │
└────────────┬──────────────────┘
             │
             ▼
┌─────────────────────────────────┐
│  generate_query_or_respond    │  ← LLM 决策：检索还是直接回答
│  Decision: RETRIEVE / RESPOND  │
└────────────┬──────────────────┘
             │
    ┌────────┴────────┐
    ▼                 ▼
[RETRIEVE]          [RESPOND]
    │                 │
    ▼                 ▼
┌───────────┐   ┌────────────┐
│  retrieve │   │ generate_  │
│  (FAISS)  │   │ answer()   │
└─────┬─────┘   └──────┬─────┘
      │                │
      ▼                ▼
┌───────────┐   ┌────────────┐
│   grade   │   │    END     │
│ documents │   └────────────┘
└─────┬─────┘
      │
      ├──────────────────┐
      ▼                  ▼
  [RELEVANT]      [NOT_RELEVANT]
      │                  │
      ▼                  ▼
┌───────────┐   ┌────────────────┐
│ generate  │   │ rewrite_question│
│ _answer   │   │ → loop back     │
└─────┬─────┘   └────────────────┘
      │
      ▼
   [END]
```

### 1.2 脚本存放位置

```
muti-rag/
├── mvp/
│   ├── rag/                        # Agentic-RAG 核心模块
│   │   ├── __init__.py
│   │   ├── config.py               # AgenticRAGConfig（DeepSeek 配置）
│   │   ├── state.py                # AgentState 定义
│   │   ├── nodes.py                # LangGraph 节点实现
│   │   ├── graph.py                # 图组装 + agentic_rag_app
│   │   ├── tools.py                # retriever_tool
│   │   ├── indexer.py              # ExtractionIndexer → IndexedExtraction
│   │   ├── vectorstore.py          # FAISSVectorStore 封装
│   │   └── agentic_rag_mvp.py      # MVP 测试脚本 ← 核心验证入口
│   │
│   ├── connector/                   # Bridge Pipeline
│   │   └── pipeline.py             # enhance_extractions_with_layout()
│   │
│   └── integration_mvp.py          # Bridge Pipeline 集成测试
│
└── docs/
    ├── AgenticRAG - v1.0.md         # 本文件
    ├── BridgePipeline - v1.0.md
    └── LangExtract - SPECv0.1.md
```

### 1.3 虚拟环境启动

> **重要**：每次启动 Agentic-RAG 前，必须先激活虚拟环境。

```bash
# 1. 进入项目根目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag

# 2. 激活虚拟环境（必须）
source langextract/.venv/bin/activate

# 3. 运行 MVP
python mvp/rag/agentic_rag_mvp.py
```

---

## 2. 输入规范：Bridge Pipeline → Agentic-RAG

### 2.1 Bridge Pipeline 输出结构

Bridge Pipeline 将 MinerU layout.json 转换为 LangExtract Document 格式，并增强布局信息：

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
  ]
}
```

### 2.2 关键字段映射

| Bridge Pipeline 字段 | Agentic-RAG 输入 | 说明 |
|---------------------|------------------|------|
| `extraction_class` | `IndexedExtraction.extraction_class` | 实体类型（COMPANY, PERSON, LOCATION, YEAR） |
| `extraction_text` | `IndexedExtraction.extraction_text` | 实体文本内容 |
| `document_id` | `IndexedExtraction.document_id` | 格式 `p{pidx}s{span_idx}` |
| `page_idx` | `IndexedExtraction.page_idx` | 页码（0-based） |
| `pixel_bbox` | `IndexedExtraction.pixel_bbox` | 像素坐标 `[x0, y0, x1, y1]` |
| `normalized_bbox` | `IndexedExtraction.normalized_bbox` | 归一化坐标 0-1000 |
| `block_type` | `IndexedExtraction.block_type` | 块类型（text, title, table 等） |

### 2.3 IndexedExtraction 数据模型

```python
@dataclass
class IndexedExtraction:
    extraction_id: str          # UUID，唯一标识
    extraction_class: str      # COMPANY, PERSON, LOCATION, YEAR
    extraction_text: str        # "Apple Inc."
    document_id: str           # "p0s1"
    page_idx: int              # 0
    block_type: str            # "text"
    pixel_bbox: list[int]      # [x0, y0, x1, y1]
    normalized_bbox: list[int] # [0-1000]
    char_interval: dict        # {start_pos, end_pos}
    attributes: dict           # {role: "CEO"}
```

---

## 3. LangChain Agentic-RAG 核心架构

### 3.1 AgentState 定义

```python
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    retrieval_context: list[str]
    should_retrieve: bool
    source_documents: list[dict]
    last_node: str
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `messages` | `Sequence[BaseMessage]` | 对话历史，含 HumanMessage 和 AIMessage |
| `retrieval_context` | `list[str]` | 从 FAISS 检索到的上下文 |
| `should_retrieve` | `bool` | LLM 决策：是否需要检索 |
| `source_documents` | `list[dict]` | 检索来源文档的 metadata |
| `last_node` | `str` | 上一个执行的节点名称 |

### 3.2 LangGraph 节点

| 节点 | 功能 | 输入 | 输出 |
|------|------|------|------|
| `generate_query_or_respond` | LLM 决定是否检索 | `AgentState` | `{should_retrieve, last_node}` |
| `retrieve` | FAISS 向量检索 | `AgentState` | `{retrieval_context, source_documents, last_node}` |
| `grade_documents` | 评估检索相关性 | `AgentState` | `{last_node}` |
| `rewrite_question` | 重写查询改善检索 | `AgentState` | `{messages, last_node}` |
| `generate_answer` | 基于检索内容生成答案 | `AgentState` | `{messages, last_node}` |

### 3.3 条件边路由

```python
def tools_condition(state: dict) -> Literal["retrieve", "generate_answer"]:
    should_retrieve = state.get("should_retrieve", True)
    return "retrieve" if should_retrieve else "generate_answer"

def relevance_condition(state: dict) -> Literal["generate_answer", "rewrite_question"]:
    return "generate_answer"  # 简化版，实际可检查 relevance score
```

### 3.4 DeepSeek via LangChain 配置

```python
from langchain_openai import ChatOpenAI
from mvp.rag import AgenticRAGConfig

config = AgenticRAGConfig()

llm = ChatOpenAI(
    model=config.deepseek_model_id,        # "deepseek-chat"
    api_key=config.deepseek_api_key,
    base_url=config.deepseek_base_url,      # "https://api.deepseek.com"
    temperature=0.0,
)
```

---

## 4. 关键参数规范

### 4.1 AgenticRAGConfig 配置

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `deepseek_api_key` | `str` | `os.getenv("DEEPSEEK_API_KEY")` | DeepSeek API Key |
| `deepseek_base_url` | `str` | `"https://api.deepseek.com"` | API Base URL |
| `deepseek_model_id` | `str` | `"deepseek-chat"` | 模型标识符 |
| `faiss_index_path` | `str` | `"mvp/rag/index.faiss"` | FAISS 索引路径 |
| `top_k` | `int` | `5` | 检索返回数量 |
| `similarity_threshold` | `float` | `0.7` | 相似度阈值 |
| `max_retrieve_attempts` | `int` | `3` | 最大检索尝试次数 |

### 4.2 与 MinerU 的关系

MinerU 解析输出的 extractions 是 Agentic-RAG 的数据来源：

| MinerU layout.json | Bridge Pipeline | Agentic-RAG |
|-------------------|-----------------|-------------|
| `pdf_info[].page_idx` | `page_idx` | 检索时过滤 |
| `pdf_info[].page_size` | 坐标转换基准 | 显示用 |
| `block.type` | `block_type` | 过滤/分类用 |
| `spans[].content` | `text` | 嵌入向量用 |
| `spans[].bbox` | `pixel_bbox` → `normalized_bbox` | 可视化用 |

### 4.3 向量检索参数

```python
# 嵌入文本格式
def to_embedding_text(self) -> str:
    return f"{self.extraction_class}: {self.extraction_text}"
# 示例: "COMPANY: Apple Inc."

# 检索元数据
def to_metadata_dict(self) -> dict:
    return {
        "extraction_id": self.extraction_id,
        "extraction_class": self.extraction_class,
        "extraction_text": self.extraction_text,
        "document_id": self.document_id,
        "page_idx": self.page_idx,
        "block_type": self.block_type,
    }
```

---

## 5. 输出规范：问答流程数据返回格式

### 5.1 最终返回格式

```json
{
  "answer": "Apple Inc. was founded by Steve Jobs in Cupertino, California.",
  "sources": [
    {
      "extraction_id": "uuid-xxx",
      "extraction_class": "COMPANY",
      "extraction_text": "Apple Inc.",
      "document_id": "p0s1",
      "page_idx": 0,
      "score": 0.95
    },
    {
      "extraction_id": "uuid-yyy",
      "extraction_class": "PERSON",
      "extraction_text": "Steve Jobs",
      "document_id": "p0s2",
      "page_idx": 0,
      "score": 0.88
    },
    {
      "extraction_id": "uuid-zzz",
      "extraction_class": "LOCATION",
      "extraction_text": "Cupertino",
      "document_id": "p0s3",
      "page_idx": 0,
      "score": 0.82
    }
  ],
  "retrieved": true,
  "last_node": "generate_answer",
  "retrieval_context": [
    "COMPANY: Apple Inc.",
    "PERSON: Steve Jobs",
    "LOCATION: Cupertino"
  ]
}
```

### 5.2 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `answer` | `str` | LLM 生成的回答内容 |
| `sources` | `list[dict]` | 检索来源文档列表 |
| `sources[].extraction_id` | `str` | 实体唯一标识 |
| `sources[].extraction_class` | `str` | 实体类型 |
| `sources[].extraction_text` | `str` | 实体文本 |
| `sources[].document_id` | `str` | 来源文档 ID |
| `sources[].page_idx` | `int` | 来源页码 |
| `sources[].score` | `float` | 相似度得分（0-1） |
| `retrieved` | `bool` | 是否经过检索 |
| `last_node` | `str` | 最后执行的节点 |
| `retrieval_context` | `list[str]` | 检索到的上下文文本 |

### 5.3 错误返回格式

```json
{
  "error": "Error description",
  "code": 500
}
```

---

## 6. API 端点

### 6.1 索引 Extraction

**Endpoint:** `POST /api/rag/index`

**Request:**
```json
{
  "extractions": [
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
    }
  ]
}
```

**Response:**
```json
{
  "status": "indexed",
  "count": 1
}
```

### 6.2 查询问答

**Endpoint:** `POST /api/rag/query`

**Request:**
```json
{
  "question": "Who founded Apple Inc.?"
}
```

**Response:**
```json
{
  "answer": "Apple Inc. was founded by Steve Jobs.",
  "sources": [...],
  "retrieved": true
}
```

---

## 7. 执行顺序与依赖关系

### 7.1 完整数据流

```
1. MinerU Precision API
   PDF → layout.json (ZIP 包)

2. Bridge Pipeline
   layout.json → enhanced extractions

3. Agentic-RAG 索引
   extractions → FAISS vector store

4. Agentic-RAG 查询
   question → [retrieve] → grade → answer
```

### 7.2 组件启动顺序

| 顺序 | 组件 | 命令 |
|------|------|------|
| 1 | MinerU | `cd mvp/mineru && source .venv/bin/activate && python mineru_mvp.py` |
| 2 | Bridge Pipeline | （集成在 MinerU 解析后） |
| 3 | LangExtract | `cd langextract && source .venv/bin/activate && python deepseek_mvp.py` |
| 4 | Agentic-RAG | `cd /Users/qishiyi/Desktop/claude_project/muti-rag && source langextract/.venv/bin/activate && python mvp/rag/agentic_rag_mvp.py` |

---

## 8. MVP 测试脚本详解

### 8.1 agentic_rag_mvp.py 结构

```python
#!/usr/bin/env python3
"""
Agentic-RAG MVP 测试脚本
"""

# 1. 环境准备
import os, sys
from pathlib import Path
from dotenv import load_dotenv

# 2. DeepSeek 配置（复用 LangExtract SPECv0.1）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL_ID = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")

# 3. 导入 Agentic-RAG 模块
from mvp.rag import (
    AgenticRAGConfig,
    create_agentic_rag_graph,
    agentic_rag_app,
    ExtractionIndexer,
    FAISSVectorStore,
    AgentState,
)
from langchain_core.messages import HumanMessage

# 4. 加载配置
config = AgenticRAGConfig()

# 5. 模拟 Bridge Pipeline 输出（实际使用时来自真实 extractions）
sample_extractions = [...]

# 6. 索引 extractions
vectorstore = FAISSVectorStore()
indexer = ExtractionIndexer(vectorstore)
count = indexer.index_extractions(sample_extractions)

# 7. 执行查询
question = "Who founded Apple Inc. and where is it located?"
initial_state: AgentState = {
    "messages": [HumanMessage(content=question)],
    "retrieval_context": [],
    "should_retrieve": True,
    "source_documents": [],
    "last_node": ""
}

result = agentic_rag_app.invoke(initial_state)

# 8. 输出结果
print(f"Answer: {result['messages'][-1].content}")
print(f"Sources: {result['source_documents']}")
```

### 8.2 运行输出示例

```
============================================================
Agentic-RAG MVP
============================================================
DeepSeek API configured: Yes
Model: deepseek-chat
Base URL: https://api.deepseek.com
============================================================

[1] Indexing sample extractions...
    Indexed 3 extractions

[2] Running Agentic-RAG query...

[3] Result:
    Last node: generate_answer
    Should retrieve: True
    Answer: Apple Inc. was founded by Steve Jobs in Cupertino...
    Source documents: 3

============================================================
MVP test complete.
============================================================
```

---

## 9. 限制与注意事项

1. **虚拟环境**：必须先 `source langextract/.venv/bin/activate`
2. **DeepSeek API**：需正确配置 DEEPSEEK_API_KEY
3. **检索逻辑**：当前 grade_documents 为简化版本，实际生产应使用 LLM 判断相关性
4. **FAISS 索引**：当前为内存实现，重启后需重新索引
5. **循环检索**：rewrite_question 后会循环回到 generate_query_or_respond，需设置 max_retrieve_attempts 防死循环

---

## 10. 未来扩展方向

1. **MCP 集成**：接入 LangChain MCP Server 提供文档搜索工具
2. **持久化存储**：使用 FAISS 文件持久化向量索引
3. **相关性阈值**：基于 LLM 的文档相关性评分
4. **多跳推理**：支持复杂的多跳问答场景
5. **知识图谱构建**：基于 extractions 构建 Neo4j 图数据库