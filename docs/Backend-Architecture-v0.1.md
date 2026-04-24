# Backend Architecture 技术规格文档 v0.1

> 多模态 RAG 问答系统 · 后端服务架构与 API 接口规范
> 更新日期：2026-04-24
> 状态：🟡 设计阶段（待落地）
> 关联文档：
> - [`MinerU - v0.1.md`](./MinerU%20-%20v0.1.md)
> - [`LangExtract - SPECv0.1.md`](./LangExtract%20-%20SPECv0.1.md)
> - [`BridgePipeline - v1.0.md`](./BridgePipeline%20-%20v1.0.md)
> - [`AgenticRAG - v1.0.md`](./AgenticRAG%20-%20v1.0.md)

---

## 概述

本文档定义多模态 RAG 问答系统的**后端工程化架构**与**HTTP API 接口规范**。系统由四个已验证的核心组件串联：

```
原始文档  →  MinerU 解析  →  Bridge Pipeline  →  LangExtract 抽取  →  Agentic-RAG 问答
 (PDF/...)     (layout.json)    (注入 bbox)      (实体+属性)        (LangGraph)
```

后端服务统一基于 **FastAPI** 构建，对外暴露 RESTful + SSE 接口，对内通过 Celery 异步编排上述 pipeline。

---

## 1. 技术栈与选型

### 1.1 核心选型：为什么是 FastAPI

| 维度 | FastAPI | 选型理由 |
|------|---------|---------|
| **异步原生** | 基于 Starlette / asyncio | MinerU 任务轮询、LLM 流式调用、FAISS 检索都强依赖 async I/O |
| **类型安全** | Pydantic v2 | 现有 `IndexedExtraction` `AgentState` 等数据类可零成本迁移为 Pydantic 模型 |
| **OpenAPI 自动生成** | 内置 Swagger UI / ReDoc | 前端和第三方接入无需手维护文档 |
| **流式响应** | 原生 `StreamingResponse` / SSE | Agentic-RAG 节点级事件流（state → token → done）天然适配 |
| **依赖注入** | `Depends()` | 鉴权、DB session、LLM client、FAISS store 解耦清晰 |
| **生态** | 与 SQLAlchemy 2.0 async / Celery / Redis / OpenTelemetry 全部兼容 | 工程化基础设施齐全 |

> **重要决策**：当前 `web/app.py` 是 Flask 雏形，本架构将其替换为 **FastAPI**。Flask 的同步模型无法支撑 RAG 流式输出与并发的外部 API 调用（MinerU + DeepSeek）。

### 1.2 完整技术栈

| 层 | 选型 | 版本 | 说明 |
|----|------|------|------|
| **Web 框架** | **FastAPI** | `>=0.110` | 后端服务唯一入口 |
| **ASGI Server** | **Uvicorn**（开发）/ **Gunicorn + UvicornWorker**（生产） | latest | 多 worker 进程 |
| **数据校验** | **Pydantic v2** | `>=2.6` | Schema / Settings |
| **配置管理** | **pydantic-settings** | `>=2.0` | 12-factor 环境变量 |
| **ORM** | **SQLAlchemy 2.0 (async)** + **Alembic** | `>=2.0` | 异步 ORM + 迁移 |
| **数据库** | **PostgreSQL** | `>=15` | 元数据/任务/实体/会话 |
| **任务队列** | **Celery + Redis** | Celery 5.x | 异步 pipeline 编排 |
| **缓存/Broker** | **Redis** | `>=7` | Broker + 缓存 + 限流 |
| **对象存储** | **S3 / MinIO / 阿里云 OSS** | - | 原始文件 + 解析产物 |
| **向量库** | **FAISS**（MVP）→ **Qdrant/Milvus**（生产） | latest | 实体向量索引 |
| **Embedding** | `bge-m3`（本地）或 `text-embedding-3-small`（OpenAI） | - | 文本向量化 |
| **LLM** | **DeepSeek**（OpenAI 兼容） | `deepseek-chat` | 与 MVP 一致 |
| **Agent 编排** | **LangGraph + LangChain** | latest | 复用现有 `mvp/rag/graph.py` |
| **日志** | **structlog (JSON)** | - | 带 `request_id` 的结构化日志 |
| **可观测性** | **OpenTelemetry + Prometheus + Grafana** | - | Trace 跨阶段 pipeline |
| **鉴权** | **JWT (PyJWT)** | - | 无状态 token |
| **测试** | **pytest + httpx.AsyncClient** | - | FastAPI 异步测试 |

---

## 2. 系统架构

### 2.1 顶层分层架构

```
┌──────────────────────────────────────────────────────────────────────┐
│                  Client Layer (Web / Mobile / SDK)                    │
└─────────────────────────────────┬────────────────────────────────────┘
                                  │ HTTPS + JWT
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│              FastAPI Application (Uvicorn / Gunicorn)                  │
│  • Middleware: Auth / RateLimit / CORS / RequestID / Logging          │
│  • Routers: documents / pipeline / extractions / qa / admin           │
│  • Dependencies: db_session / current_user / vectorstore / llm_client │
└─────────────────────────────────┬────────────────────────────────────┘
                                  │
   ┌─────────────────┬────────────┼────────────┬────────────────────┐
   ▼                 ▼            ▼            ▼                    ▼
┌────────┐  ┌──────────────┐  ┌────────┐  ┌──────────┐  ┌────────────┐
│Document│  │  Indexing    │  │  RAG   │  │Knowledge │  │   Admin    │
│Service │  │   Service    │  │Service │  │  Graph   │  │  Service   │
│        │  │ (Orchestrate)│  │        │  │ Service  │  │            │
└───┬────┘  └──────┬───────┘  └───┬────┘  └────┬─────┘  └─────┬──────┘
    │              │              │            │              │
    │              ▼              │            │              │
    │     ┌──────────────────┐    │            │              │
    │     │   Celery Queue   │    │            │              │
    │     │      (Redis)     │    │            │              │
    │     └────────┬─────────┘    │            │              │
    │              │              │            │              │
    │   ┌──────────┴──────────┐   │            │              │
    │   ▼                     ▼   │            │              │
    │ ┌──────────┐   ┌──────────┐ │            │              │
    │ │ Parser   │   │Extractor │ │            │              │
    │ │ Worker   │──▶│ Worker   │ │            │              │
    │ │ (MinerU) │   │(LangExt) │ │            │              │
    │ └────┬─────┘   └────┬─────┘ │            │              │
    │      │              │       │            │              │
    │      ▼              ▼       ▼            ▼              ▼
    │  ┌──────────────────────────────────────────────────────────┐
    └─▶│            Domain / Infrastructure Layer                 │
       │                                                          │
       │  Adapters:                                               │
       │   • MinerU Client      • LangExtract Runner              │
       │   • Bridge Pipeline    • Embedding Provider              │
       │   • LangGraph Agent    • LLM Provider (DeepSeek)         │
       │                                                          │
       │  Stores:                                                 │
       │   • PostgreSQL (元数据)     • Redis (cache + queue)       │
       │   • Object Storage (文件)   • FAISS (向量索引)             │
       │   • (可选) Neo4j (KG 图)                                  │
       └──────────────────────────────────────────────────────────┘
```

### 2.2 服务模块职责

| 模块 | 路由前缀 | 职责 | 关键依赖 |
|------|----------|------|---------|
| **Document Service** | `/api/v1/documents` | 文件上传、元数据管理、生命周期、下载/预览/删除 | OSS、PostgreSQL |
| **Indexing Service** | `/api/v1/documents/{id}/pipeline` | 编排 `MinerU → Bridge → LangExtract → Indexer` 异步任务 | Celery、Redis |
| **Parser Worker** | （内部 Celery Task） | 调用 MinerU Precision API，下载并解压产物 | MinerU、OSS |
| **Extractor Worker** | （内部 Celery Task） | 基于 `full.md` 跑 LangExtract + Bridge 合并 | DeepSeek API |
| **Indexer Worker** | （内部 Celery Task） | enhanced extractions → FAISS upsert + DB 持久化 | FAISS、PostgreSQL |
| **Knowledge Graph Service** | `/api/v1/extractions`, `/api/v1/documents/{id}/extractions` | extraction 浏览、按页/类型筛选、bbox 高亮、导出 | PostgreSQL |
| **RAG Service** | `/api/v1/qa` | 暴露 `/query` 与 SSE 流式接口，调度 LangGraph agent | LangGraph、FAISS、LLM |
| **Admin Service** | `/api/v1/admin` | 配额、模型配置、健康检查、索引重建 | PostgreSQL、Redis |

### 2.3 异步 Indexing Pipeline（核心数据流）

文件上传完成后，走一条多阶段、可重试、可观测的 pipeline：

```
upload → CREATED
  ▼
[task: parse]              MinerU Precision API（外部异步 + 轮询/回调）
  ▼
PARSING → PARSED           生成 layout.json / full.md / content_list.json
  ▼
[task: extract]            LangExtract 跑实体抽取
  ▼
EXTRACTING → EXTRACTED     得到 raw extractions（含 char_interval）
  ▼
[task: bridge]             Bridge Pipeline 注入 page_idx / pixel_bbox / block_type
  ▼
BRIDGED                    enhanced extractions（IndexedExtraction 输入格式）
  ▼
[task: index]              ExtractionIndexer → FAISS upsert + DB 物化
  ▼
INDEXED ✅                 文档可被检索
```

**每个阶段的工程约束：**
- 独立 Celery task；独立超时；独立重试策略（指数退避）
- 状态写入 `documents.status` + `processing_tasks` 表
- 通过 Redis pub/sub 推送进度事件到 SSE 端点 `/api/v1/documents/{id}/events`
- 失败时保留中间产物，便于重跑指定 stage（`force=false` 复用，`force=true` 覆盖）

### 2.4 FastAPI 项目骨架（推荐）

```
muti-rag/
├── app/                              ← FastAPI 后端服务（新增）
│   ├── main.py                       ← FastAPI 实例 + 中间件 + 路由挂载
│   ├── settings.py                   ← pydantic-settings 配置
│   ├── deps.py                       ← Depends 依赖（db / user / store）
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── documents.py          ← /documents 路由
│   │       ├── pipeline.py           ← /pipeline 路由
│   │       ├── extractions.py        ← /extractions 路由
│   │       ├── qa.py                 ← /qa 路由（含 SSE 流）
│   │       └── admin.py              ← /admin 路由
│   ├── schemas/                      ← Pydantic v2 模型
│   │   ├── document.py
│   │   ├── pipeline.py
│   │   ├── extraction.py
│   │   └── qa.py
│   ├── services/                     ← 领域服务（与 FastAPI 解耦）
│   │   ├── document_service.py
│   │   ├── indexing_service.py
│   │   ├── extraction_service.py
│   │   └── rag_service.py
│   ├── workers/                      ← Celery tasks
│   │   ├── celery_app.py
│   │   ├── parse_task.py
│   │   ├── extract_task.py
│   │   ├── bridge_task.py
│   │   └── index_task.py
│   ├── adapters/                     ← 外部系统适配（复用 mvp/）
│   │   ├── mineru_client.py          ← 封装 mvp/mineru
│   │   ├── langextract_runner.py     ← 封装 langextract/
│   │   ├── bridge_runner.py          ← 封装 mvp/connector
│   │   ├── rag_runner.py             ← 封装 mvp/rag
│   │   └── storage.py                ← OSS 适配
│   ├── db/
│   │   ├── base.py                   ← SQLAlchemy Base
│   │   ├── session.py                ← async_sessionmaker
│   │   ├── models.py                 ← ORM 模型
│   │   └── migrations/               ← Alembic
│   └── core/
│       ├── security.py               ← JWT 鉴权
│       ├── logging.py                ← structlog 配置
│       └── errors.py                 ← 统一异常 + handler
│
├── mvp/                              ← 已存在的核心组件（保持不变）
│   ├── mineru/
│   ├── connector/
│   └── rag/
├── langextract/                      ← 已存在
├── docs/                             ← 已存在
└── pyproject.toml                    ← uv 项目配置
```

> **复用原则**：`app/adapters/` 是薄壳，把 `mvp/` 现有的核心逻辑封装成可被 FastAPI 路由和 Celery worker 复用的接口，避免重复实现。

---

## 3. 存储设计

### 3.1 PostgreSQL Schema

```sql
-- 文档元数据
CREATE TABLE documents (
  id              UUID PRIMARY KEY,
  user_id         UUID NOT NULL,
  tenant_id       UUID NOT NULL,
  filename        TEXT NOT NULL,
  mime_type       TEXT NOT NULL,
  size_bytes      BIGINT NOT NULL,
  sha256          TEXT NOT NULL,         -- 用于上传去重
  page_count      INT,
  storage_uri     TEXT NOT NULL,         -- s3://muti-rag/raw/{id}/origin.pdf
  status          TEXT NOT NULL,         -- created/parsing/parsed/extracting/bridged/indexed/failed
  language        TEXT DEFAULT 'ch',
  parser_options  JSONB,                 -- {model_version, enable_table, enable_formula, ...}
  tags            TEXT[],
  error           JSONB,                 -- 失败时的错误细节
  created_at      TIMESTAMPTZ DEFAULT NOW(),
  updated_at      TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE (tenant_id, sha256)             -- 同租户文件去重
);
CREATE INDEX idx_documents_user_status ON documents(user_id, status);
CREATE INDEX idx_documents_tenant ON documents(tenant_id);

-- Pipeline 任务（每条对应一个 stage）
CREATE TABLE processing_tasks (
  id              UUID PRIMARY KEY,
  document_id     UUID REFERENCES documents(id) ON DELETE CASCADE,
  stage           TEXT NOT NULL,         -- parse / extract / bridge / index
  external_id     TEXT,                  -- MinerU task_id / Celery task_id
  state           TEXT NOT NULL,         -- pending / running / done / failed / cancelled
  progress        JSONB,                 -- {extracted_pages, total_pages} 等
  artifacts       JSONB,                 -- {full_md_uri, layout_uri, ...}
  error_message   TEXT,
  retry_count     INT DEFAULT 0,
  started_at      TIMESTAMPTZ,
  finished_at     TIMESTAMPTZ
);
CREATE INDEX idx_tasks_document ON processing_tasks(document_id);
CREATE INDEX idx_tasks_state ON processing_tasks(state);

-- 抽取后的实体（物化便于按文档/页查询和高亮）
CREATE TABLE extractions (
  id                 UUID PRIMARY KEY,
  document_id        UUID REFERENCES documents(id) ON DELETE CASCADE,
  extraction_class   TEXT NOT NULL,
  extraction_text    TEXT NOT NULL,
  page_idx           INT NOT NULL,
  block_type         TEXT,
  pixel_bbox         INT[],
  normalized_bbox    INT[],
  char_interval      JSONB,
  attributes         JSONB,
  alignment_status   TEXT,
  faiss_vector_id    BIGINT,             -- FAISS 内部 ID，便于反向删除
  created_at         TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_extractions_doc_page ON extractions(document_id, page_idx);
CREATE INDEX idx_extractions_class ON extractions(extraction_class);
CREATE INDEX idx_extractions_faiss ON extractions(faiss_vector_id);

-- 问答会话
CREATE TABLE qa_sessions (
  id            UUID PRIMARY KEY,
  user_id       UUID NOT NULL,
  tenant_id     UUID NOT NULL,
  title         TEXT,
  document_ids  UUID[],                  -- 限定检索范围（NULL = 全租户）
  created_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE qa_messages (
  id            UUID PRIMARY KEY,
  session_id    UUID REFERENCES qa_sessions(id) ON DELETE CASCADE,
  role          TEXT NOT NULL,           -- user / assistant
  content       TEXT NOT NULL,
  sources       JSONB,                   -- AgenticRAG 返回的 sources[]
  trace         JSONB,                   -- {last_node, retrieved, retrieval_context}
  usage         JSONB,                   -- {prompt_tokens, completion_tokens}
  latency_ms    INT,
  created_at    TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_messages_session ON qa_messages(session_id, created_at);
```

### 3.2 Object Storage 目录约定

```
s3://muti-rag/
├── raw/{document_id}/origin.{ext}              ← 用户上传原文件
├── parsed/{document_id}/
│   ├── full.md                                  ← MinerU Markdown 输出
│   ├── content_list.json                        ← MinerU 内容块
│   ├── layout.json                              ← MinerU 布局结构
│   └── origin.pdf                               ← MinerU 回传副本
├── extractions/{document_id}/
│   ├── raw.jsonl                                ← LangExtract 原输出
│   └── enhanced.jsonl                           ← Bridge 增强后输出
└── faiss/{tenant_id}/
    ├── index.faiss                              ← FAISS 索引文件
    └── index.pkl                                ← metadata 映射
```

### 3.3 Redis 用途

| Key Pattern | 用途 | TTL |
|------------|------|-----|
| `celery:queue:*` | Celery broker | - |
| `task:{document_id}:progress` | 任务最新进度（避免高频查 DB） | 1h |
| `quota:mineru:{tenant_id}:{date}` | MinerU 每日配额（1000 页/账户/天） | 24h |
| `ratelimit:user:{user_id}:{endpoint}` | 用户级限流计数 | 60s |
| `events:document:{id}` | Pub/Sub channel，向 SSE 推送进度 | - |

---

## 4. FastAPI 应用骨架（核心代码示例）

### 4.1 应用入口 `app/main.py`

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import documents, pipeline, extractions, qa, admin
from app.core.logging import setup_logging
from app.core.errors import register_exception_handlers
from app.core.middleware import RequestIDMiddleware, RateLimitMiddleware
from app.adapters.storage import init_storage
from app.db.session import engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await init_storage()
    yield
    await engine.dispose()

app = FastAPI(
    title="Multi-Modal RAG Backend",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)
register_exception_handlers(app)

app.include_router(documents.router,   prefix="/api/v1/documents",    tags=["documents"])
app.include_router(pipeline.router,    prefix="/api/v1",              tags=["pipeline"])
app.include_router(extractions.router, prefix="/api/v1",              tags=["extractions"])
app.include_router(qa.router,          prefix="/api/v1/qa",           tags=["qa"])
app.include_router(admin.router,       prefix="/api/v1/admin",        tags=["admin"])
```

### 4.2 配置 `app/settings.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://user:pass@localhost/mutirag"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # MinerU
    mineru_token: str
    mineru_base_url: str = "https://mineru.net/api/v4"
    mineru_callback_url: str | None = None

    # DeepSeek
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model_id: str = "deepseek-chat"

    # Object Storage
    s3_endpoint: str
    s3_bucket: str = "muti-rag"
    s3_access_key: str
    s3_secret_key: str

    # FAISS
    faiss_index_path: str = "/var/lib/mutirag/faiss"
    embedding_model: str = "BAAI/bge-m3"

    # Auth
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

settings = Settings()
```

### 4.3 依赖注入 `app/deps.py`

```python
from typing import AsyncGenerator
from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session_maker
from app.core.security import decode_jwt
from app.adapters.rag_runner import AgenticRAGRunner

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

async def get_current_user(authorization: str = Header(...)) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Invalid auth scheme")
    return decode_jwt(authorization.removeprefix("Bearer "))

def get_rag_runner() -> AgenticRAGRunner:
    return AgenticRAGRunner.singleton()
```

### 4.4 路由示例 `app/api/v1/documents.py`

```python
from uuid import UUID
from fastapi import APIRouter, UploadFile, File, Form, Depends, status
from app.deps import get_db, get_current_user
from app.schemas.document import DocumentCreated, DocumentDetail, DocumentList
from app.services.document_service import DocumentService

router = APIRouter()

@router.post("", response_model=DocumentCreated, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    language: str = Form("ch"),
    model_version: str = Form("pipeline"),
    enable_table: bool = Form(True),
    enable_formula: bool = Form(True),
    auto_index: bool = Form(True),
    db = Depends(get_db),
    user = Depends(get_current_user),
):
    service = DocumentService(db)
    return await service.upload(
        file=file, user=user,
        options={"language": language, "model_version": model_version,
                 "enable_table": enable_table, "enable_formula": enable_formula},
        auto_index=auto_index,
    )

@router.get("", response_model=DocumentList)
async def list_documents(
    status: str | None = None, page: int = 1, page_size: int = 20,
    db = Depends(get_db), user = Depends(get_current_user),
):
    return await DocumentService(db).list(user, status=status, page=page, page_size=page_size)

@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(document_id: UUID, db = Depends(get_db), user = Depends(get_current_user)):
    return await DocumentService(db).get(user, document_id)

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: UUID, db = Depends(get_db), user = Depends(get_current_user)):
    await DocumentService(db).delete(user, document_id)
```

### 4.5 SSE 流式问答 `app/api/v1/qa.py`

```python
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.qa import QueryRequest, QAResponse
from app.deps import get_db, get_current_user, get_rag_runner

router = APIRouter()

@router.post("/sessions/{session_id}/query", response_model=QAResponse)
async def query(
    session_id: str, body: QueryRequest,
    runner = Depends(get_rag_runner),
    db = Depends(get_db), user = Depends(get_current_user),
):
    return await runner.invoke(session_id, body, db=db, user=user)

@router.post("/sessions/{session_id}/query/stream")
async def query_stream(
    session_id: str, body: QueryRequest,
    runner = Depends(get_rag_runner),
    db = Depends(get_db), user = Depends(get_current_user),
):
    async def event_stream():
        async for event in runner.astream(session_id, body, db=db, user=user):
            yield f"event: {event.type}\ndata: {event.json()}\n\n"
    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

---

## 5. API 接口规范

### 5.1 通用约定

- **Base path**：`/api/v1`
- **鉴权**：`Authorization: Bearer <jwt>`（`/auth/*` 与 `/health` 除外）
- **Content-Type**：默认 `application/json`；文件上传 `multipart/form-data`；流式 `text/event-stream`
- **请求追踪**：每个响应携带 `X-Request-ID` header
- **统一错误格式**：

```json
{
  "error": {
    "code": "DOCUMENT_NOT_FOUND",
    "message": "Document {id} does not exist",
    "details": { "document_id": "..." },
    "request_id": "req_01HXXXX"
  }
}
```

### 5.2 文档管理（Document Service）

#### `POST /api/v1/documents` — 上传文件

**Request**（`multipart/form-data`）：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | file | ✅ | PDF/DOCx/PPTx/HTML/PNG/JPG，最大 200MB |
| `language` | string | 否 | `ch`/`en`/`japan`，默认 `ch` |
| `model_version` | string | 否 | `pipeline`/`vlm`/`MinerU-HTML`，默认 `pipeline` |
| `enable_table` | bool | 否 | 默认 `true` |
| `enable_formula` | bool | 否 | 默认 `true` |
| `is_ocr` | bool | 否 | 默认 `false`（扫描件设 true） |
| `auto_index` | bool | 否 | 默认 `true`，上传后自动触发完整 pipeline |
| `tags` | string[] | 否 | 业务标签 |

**Response 202**：
```json
{
  "document_id": "01HX2K...",
  "status": "created",
  "filename": "report.pdf",
  "size_bytes": 1048576,
  "storage_uri": "s3://muti-rag/raw/01HX2K.../origin.pdf",
  "pipeline": {
    "task_id": "task_01HX...",
    "stage": "parse",
    "state": "pending"
  },
  "created_at": "2026-04-24T10:00:00Z"
}
```

#### `GET /api/v1/documents` — 列出文档

**Query**：`status`、`tag`、`language`、`q`（文件名搜索）、`page=1`、`page_size=20`

**Response 200**：
```json
{
  "items": [
    {
      "document_id": "01HX...",
      "filename": "report.pdf",
      "status": "indexed",
      "page_count": 42,
      "size_bytes": 1048576,
      "language": "en",
      "tags": ["finance"],
      "created_at": "...",
      "indexed_at": "..."
    }
  ],
  "total": 137,
  "page": 1,
  "page_size": 20
}
```

#### `GET /api/v1/documents/{document_id}` — 文档详情

**Response 200**：
```json
{
  "document_id": "01HX...",
  "filename": "report.pdf",
  "mime_type": "application/pdf",
  "size_bytes": 1048576,
  "page_count": 42,
  "status": "indexed",
  "parser_options": { "model_version": "pipeline", "language": "en" },
  "artifacts": {
    "origin_url":      "https://cdn.../raw/.../origin.pdf",
    "markdown_url":    "https://cdn.../parsed/.../full.md",
    "layout_url":      "https://cdn.../parsed/.../layout.json",
    "extractions_url": "https://cdn.../extractions/.../enhanced.jsonl"
  },
  "stats": {
    "extraction_count": 318,
    "by_class": { "PERSON": 42, "COMPANY": 18, "LOCATION": 26, "YEAR": 12 }
  },
  "created_at": "...",
  "updated_at": "..."
}
```

#### `GET /api/v1/documents/{document_id}/markdown`
返回 `text/markdown`，全文 Markdown 内容。

#### `GET /api/v1/documents/{document_id}/layout`
返回 `application/json`，layout.json 原文。

#### `DELETE /api/v1/documents/{document_id}`
级联清理 OSS 对象、PostgreSQL 行、FAISS 中对应向量。**Response 204**。

### 5.3 Indexing Pipeline

#### `POST /api/v1/documents/{document_id}/pipeline` — 手动触发/重跑

**Request**：
```json
{
  "stages": ["parse", "extract", "bridge", "index"],
  "force": false
}
```

**Response 202**：
```json
{
  "pipeline_id": "pipe_01HX...",
  "stages": [
    { "stage": "parse",   "task_id": "task_a", "state": "pending" },
    { "stage": "extract", "task_id": "task_b", "state": "pending" },
    { "stage": "bridge",  "task_id": "task_c", "state": "pending" },
    { "stage": "index",   "task_id": "task_d", "state": "pending" }
  ]
}
```

#### `GET /api/v1/documents/{document_id}/pipeline` — 查询所有阶段状态

**Response 200**：
```json
{
  "document_id": "01HX...",
  "overall_state": "running",
  "current_stage": "extract",
  "stages": [
    {
      "stage": "parse",
      "state": "done",
      "external_id": "mineru_task_xyz",
      "progress": { "extracted_pages": 42, "total_pages": 42 },
      "artifacts": { "layout_uri": "...", "markdown_uri": "..." },
      "started_at": "...",
      "finished_at": "..."
    },
    {
      "stage": "extract",
      "state": "running",
      "progress": { "chunks_done": 12, "chunks_total": 30 },
      "started_at": "..."
    },
    { "stage": "bridge", "state": "pending" },
    { "stage": "index",  "state": "pending" }
  ]
}
```

#### `GET /api/v1/documents/{document_id}/events` — SSE 实时进度

`Content-Type: text/event-stream`，事件示例：

```
event: stage_started
data: {"stage":"extract","started_at":"..."}

event: stage_progress
data: {"stage":"extract","progress":{"chunks_done":15,"chunks_total":30}}

event: stage_completed
data: {"stage":"extract","finished_at":"...","artifacts":{...}}

event: pipeline_done
data: {"document_id":"01HX...","status":"indexed"}
```

#### `GET /api/v1/pipeline/tasks/{task_id}` — 查询单任务

返回单 stage 对象。`parse` 阶段会透传 MinerU 的 `state` / `extract_progress` / `err_msg`。

#### `POST /api/v1/pipeline/tasks/{task_id}/cancel`
**Response 200**：`{ "task_id": "...", "state": "cancelled" }`

#### `POST /api/v1/pipeline/tasks/{task_id}/retry`
重试失败任务（仅当 `state=failed`）。

#### `POST /api/v1/webhooks/mineru/callback` — MinerU 回调
对应创建任务时传入的 `callback`。签名校验后更新本地 task 状态，避免轮询。

### 5.4 知识图谱 / 实体浏览

#### `GET /api/v1/documents/{document_id}/extractions` — 分页列出实体

**Query**：`extraction_class`、`page_idx`、`block_type`、`q`、`page=1`、`page_size=50`

**Response 200**：
```json
{
  "items": [
    {
      "extraction_id": "ext_01HX...",
      "extraction_class": "COMPANY",
      "extraction_text": "Apple Inc.",
      "document_id": "01HX...",
      "page_idx": 0,
      "block_type": "text",
      "pixel_bbox": [55, 100, 300, 120],
      "normalized_bbox": [65, 118, 356, 142],
      "char_interval": { "start_pos": 1, "end_pos": 11 },
      "alignment_status": "match_exact",
      "attributes": { "ticker": "AAPL" }
    }
  ],
  "total": 318,
  "page": 1,
  "page_size": 50
}
```

#### `GET /api/v1/extractions/{extraction_id}` — 实体详情
返回单个实体 + 同页其他实体（便于前端 bbox 联动）。

#### `GET /api/v1/documents/{document_id}/pages/{page_idx}/highlights` — 按页返回 bbox

便于前端在 PDF.js 上叠加高亮：

```json
{
  "page_idx": 0,
  "page_size": [595, 842],
  "highlights": [
    { "extraction_id": "ext_a", "extraction_class": "COMPANY", "pixel_bbox": [55,100,300,120] },
    { "extraction_id": "ext_b", "extraction_class": "PERSON",  "pixel_bbox": [55,140,200,158] }
  ]
}
```

#### `GET /api/v1/documents/{document_id}/extractions/export`
**Query**：`format=jsonl|csv|graphml`（graphml 留作后续 Neo4j 接入）

### 5.5 Agentic-RAG 问答

#### `POST /api/v1/qa/sessions` — 创建会话

**Request**：
```json
{
  "document_ids": ["01HX..."],
  "title": "Apple 报告解读"
}
```

**Response 201**：
```json
{ "session_id": "sess_01HX...", "title": "Apple 报告解读", "created_at": "..." }
```

#### `POST /api/v1/qa/sessions/{session_id}/query` — 单轮问答（同步）

**Request**：
```json
{
  "question": "Who founded Apple Inc. and where is it located?",
  "options": {
    "top_k": 5,
    "similarity_threshold": 0.7,
    "max_retrieve_attempts": 3,
    "return_retrieval_context": true
  }
}
```

**Response 200**（严格对齐 AgenticRAG SPEC §5.1）：
```json
{
  "session_id": "sess_01HX...",
  "message_id": "msg_01HX...",
  "answer": "Apple Inc. was founded by Steve Jobs in Cupertino, California.",
  "sources": [
    {
      "extraction_id": "ext_xxx",
      "extraction_class": "COMPANY",
      "extraction_text": "Apple Inc.",
      "document_id": "01HX...",
      "page_idx": 0,
      "pixel_bbox": [55,100,300,120],
      "score": 0.95
    },
    {
      "extraction_id": "ext_yyy",
      "extraction_class": "PERSON",
      "extraction_text": "Steve Jobs",
      "document_id": "01HX...",
      "page_idx": 0,
      "pixel_bbox": [55,140,200,158],
      "score": 0.88
    }
  ],
  "retrieved": true,
  "last_node": "generate_answer",
  "retrieval_context": [
    "COMPANY: Apple Inc.",
    "PERSON: Steve Jobs",
    "LOCATION: Cupertino"
  ],
  "usage": { "prompt_tokens": 412, "completion_tokens": 86 },
  "latency_ms": 2340
}
```

#### `POST /api/v1/qa/sessions/{session_id}/query/stream` — 流式问答（SSE）

`Content-Type: text/event-stream`，事件序列：

```
event: state
data: {"node":"generate_query_or_respond","should_retrieve":true}

event: state
data: {"node":"retrieve","sources":[{...},{...}]}

event: state
data: {"node":"grade_documents","relevant":true}

event: token
data: {"delta":"Apple"}

event: token
data: {"delta":" Inc."}

event: done
data: {"message_id":"msg_...","sources":[...],"usage":{...}}
```

> **设计要点**：事件流让前端能实时显示「Agent 正在检索 → 找到 N 条 → 正在作答」，比单次 JSON 体验更好；与 LangGraph 的节点模型天然对齐。FastAPI 的 `StreamingResponse` 是首选实现。

#### `GET /api/v1/qa/sessions/{session_id}/messages` — 会话消息历史

#### `DELETE /api/v1/qa/sessions/{session_id}`

#### `POST /api/v1/qa/feedback` — 回答反馈

```json
{ "message_id": "msg_...", "rating": "up|down", "comment": "..." }
```

用于后续 grade_documents 调优 / 数据回流。

### 5.6 Admin / 系统

| Endpoint | 用途 |
|----------|------|
| `GET /api/v1/health` | liveness 探针 |
| `GET /api/v1/ready` | readiness（DB / Redis / OSS / MinerU 连通性） |
| `GET /api/v1/admin/quota/mineru` | 当日剩余配额（1000 页/账户/天） |
| `GET /api/v1/admin/stats` | 文档数 / 实体数 / 索引大小 / 任务积压 |
| `POST /api/v1/admin/index/rebuild` | 全量重建 FAISS（异步） |
| `GET /api/v1/admin/models` | 查看当前 LLM / Embedding 配置 |
| `PUT /api/v1/admin/models` | 切换模型配置（热更新） |

---

## 6. 关键 Pydantic 数据模型

```python
from typing import Literal
from pydantic import BaseModel, Field

class IndexedExtractionDTO(BaseModel):
    extraction_id: str
    extraction_class: Literal["COMPANY","PERSON","LOCATION","YEAR","OTHER"]
    extraction_text: str
    document_id: str
    page_idx: int = Field(ge=0)
    block_type: str
    pixel_bbox: list[int] = Field(min_length=4, max_length=4)        # [x0,y0,x1,y1]
    normalized_bbox: list[int] = Field(min_length=4, max_length=4)   # 0-1000
    char_interval: dict                                              # {"start_pos","end_pos"}
    attributes: dict = {}
    alignment_status: Literal["match_exact","match_fuzzy","match_greater","match_lesser"]

class QASource(BaseModel):
    extraction_id: str
    extraction_class: str
    extraction_text: str
    document_id: str
    page_idx: int
    pixel_bbox: list[int] | None = None
    score: float = Field(ge=0, le=1)

class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    options: "QueryOptions | None" = None

class QueryOptions(BaseModel):
    top_k: int = Field(default=5, ge=1, le=50)
    similarity_threshold: float = Field(default=0.7, ge=0, le=1)
    max_retrieve_attempts: int = Field(default=3, ge=1, le=10)
    return_retrieval_context: bool = True

class QAResponse(BaseModel):
    session_id: str
    message_id: str
    answer: str
    sources: list[QASource]
    retrieved: bool
    last_node: str
    retrieval_context: list[str] | None = None
    usage: dict | None = None
    latency_ms: int

class PipelineStage(BaseModel):
    stage: Literal["parse","extract","bridge","index"]
    state: Literal["pending","running","done","failed","cancelled"]
    external_id: str | None = None
    progress: dict | None = None
    artifacts: dict | None = None
    error_message: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
```

---

## 7. 工程化要点

### 7.1 必须重视的设计决策

1. **MinerU 外部任务双保险**：优先 webhook 回调（`POST /webhooks/mineru/callback`），超时 N 秒未回调则降级轮询，避免任务卡死。
2. **幂等性**：上传按文件 SHA-256 去重（`UNIQUE (tenant_id, sha256)`）；pipeline `force=false` 时复用已有产物；Celery task 支持幂等重试。
3. **配额与限流**：MinerU 1000 页/天硬限，需要 Redis 计数 + 用户级软限。FastAPI 通过中间件统一限流。
4. **错误分级**：
   - `USER_ERROR`（文件超限/格式不支持）→ 4xx，不重试
   - `RETRYABLE`（MinerU 5xx / 网络抖动）→ Celery 自动指数退避重试
   - `FATAL`（DeepSeek 鉴权失败）→ 5xx + 告警，停止重试
5. **FAISS 持久化与热更新**：MVP 是内存索引，生产需 `index.write_index` 落盘 + 启动时加载 + 索引版本号；删除文档时按 `extractions.faiss_vector_id` 反查并删除。
6. **多租户隔离**：`tenant_id` 贯穿 `documents` / `extractions` / FAISS namespace，避免数据串扰。
7. **PII 与安全**：上传文件做病毒扫描；预签名 URL 短期有效（≤15 分钟）；Markdown / extractions 下载需鉴权。
8. **可观测性**：每个 pipeline 阶段写 OpenTelemetry span，串成一条 trace；前端通过 `request_id` 一键查日志。
9. **冷启动检索为空**：query 时如果 FAISS 为空或 top_k 命中为 0，应直接走 `generate_answer` 路径并在响应中标注 `retrieved=false`，避免空检索导致 LLM 编造。
10. **Bridge 阶段的稳定性**：`char_interval → bbox` 映射依赖 `full.md` 与 `layout.json` 的对齐；Bridge 失败时降级为「无 bbox 的纯实体」继续索引，而不是整体失败。

### 7.2 FastAPI 特有的最佳实践

- **Async 全链路**：所有 I/O（DB / Redis / HTTP / OSS）必须用 async 客户端（`asyncpg`、`aioredis`、`httpx.AsyncClient`、`aioboto3`），避免阻塞事件循环
- **Dependency 缓存**：FAISS store / LLM client 等重对象用 `lru_cache` 或单例模式，通过 `Depends` 注入
- **后台任务区分**：短任务用 `BackgroundTasks`（如发邮件），长任务必须走 Celery
- **响应模型显式声明**：所有路由声明 `response_model=...`，让 OpenAPI 自动反映出准确 schema
- **异常 handler 注册**：业务异常继承 `HTTPException` 或自定义基类，统一通过 `@app.exception_handler` 转为标准错误格式
- **测试**：用 `httpx.AsyncClient(app=app)` + `pytest-asyncio`，覆盖路由 + service 层

### 7.3 部署形态

```
┌──────────────────────────────────────────────────────────┐
│                    Nginx / ALB (TLS)                      │
└────────────────────┬─────────────────────────────────────┘
                     │
         ┌───────────┼───────────┐
         ▼           ▼           ▼
   ┌──────────┐┌──────────┐┌──────────┐
   │ FastAPI  ││ FastAPI  ││ FastAPI  │   ← Gunicorn + UvicornWorker × N
   │ (api-1)  ││ (api-2)  ││ (api-3)  │
   └────┬─────┘└────┬─────┘└────┬─────┘
        └───────────┼───────────┘
                    │
        ┌───────────┼─────────────────┐
        ▼           ▼                 ▼
   ┌─────────┐┌─────────┐  ┌────────────────┐
   │PostgreSQL││ Redis  │  │ Celery Workers │  ← parse / extract / bridge / index
   └─────────┘└─────────┘  │  (各 stage 独立  │
                           │   queue + 并发)  │
                           └────────────────┘
                                   │
                          ┌────────┴────────┐
                          ▼                 ▼
                   ┌────────────┐  ┌────────────┐
                   │  MinerU    │  │ DeepSeek   │
                   │  External  │  │ External   │
                   └────────────┘  └────────────┘
```

---

## 8. 落地路线图

| 阶段 | 目标 | 交付 |
|------|------|------|
| **P0：FastAPI 骨架** | 立起 FastAPI + Pydantic schema + 同步版 Indexing | `app/main.py` 可启动，端到端跑通单文档 |
| **P1：异步化** | 引入 Celery + Redis，4 个 stage 拆 task | 状态机完整、回调 + 轮询双保险 |
| **P2：FAISS 持久化** | FAISS 落盘 + 删除路径 + 重建接口 | 增删改查闭环 |
| **P3：SSE 流式** | 实现 `/query/stream` + `/events` | 前端实时反馈 |
| **P4：多租户与监控** | tenant_id 贯穿 + OTel + 配额 | 可对外开放 |

---

## 9. 参考资料

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Pydantic v2](https://docs.pydantic.dev/latest/)
- [Celery 官方](https://docs.celeryq.dev/)
- [SQLAlchemy 2.0 Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [LangGraph](https://langchain-ai.github.io/langgraph/)
- 本仓库已验证组件：
  - `mvp/mineru/` — MinerU 调用链
  - `mvp/connector/` — Bridge Pipeline
  - `mvp/rag/` — Agentic-RAG 完整实现
