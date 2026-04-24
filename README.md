# Mutli-RAG — 多模态 RAG 智能问答系统

多模态 RAG（Retrieval-Augmented Generation）智能问答系统，支持 PDF/图片等多格式文档的上传、解析、实体抽取和智能问答。

## 系统架构

```
用户上传文档 → MinerU 解析 → Bridge Pipeline → LangExtract 抽取 → Agentic-RAG 问答
  (PDF/图片等)    (layout.json)    (注入 bbox)      (实体+属性)        (LangGraph)
```

### 核心流程

1. **文档上传** — 支持 PDF、DOCx、PPTx、HTML、PNG、JPG 等格式
2. **MinerU 解析** — 调用 MinerU API 解析文档布局，生成 Markdown 和 layout.json
3. **Bridge Pipeline** — 将实体抽取结果与布局 bbox 坐标对齐
4. **LangExtract 抽取** — 利用 DeepSeek LLM 抽取文档中的实体（公司、人物、地点等）
5. **Agentic-RAG 问答** — 基于 LangGraph 的多轮检索增强生成问答

## 项目结构

```
muti-rag/
├── frontend/          # 前端（Vite + React + TailwindCSS）
│   ├── src/
│   │   ├── api/       # 后端 API 客户端
│   │   ├── app/
│   │   │   ├── pages/        # 页面组件（文档库、详情、问答、图谱、管理）
│   │   │   └── components/   # UI 组件（shadcn/ui）
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts
├── backend/           # 后端（FastAPI + SQLAlchemy + LangGraph）
│   ├── app/
│   │   ├── api/v1/     # RESTful API 路由
│   │   ├── adapters/   # 外部系统适配器（MinerU、DeepSeek、存储）
│   │   ├── services/   # 领域服务层
│   │   ├── workers/    # Pipeline 任务（parse/extract/bridge/index）
│   │   ├── db/         # 数据库模型与会话
│   │   └── core/       # 日志、错误处理、中间件
│   ├── data/           # 本地存储（SQLite、FAISS、上传文件）
│   ├── .env.example    # 环境变量模板
│   └── pyproject.toml
└── docs/              # 项目文档
```

## 快速开始

### 前置要求

- Node.js >= 18
- pnpm >= 8
- Python >= 3.11
- uv

### 后端

```bash
cd backend

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入 MINERU_API_TOKEN 和 DEEPSEEK_API_KEY

# 创建虚拟环境并安装依赖
uv venv
source .venv/bin/activate
uv pip install -r pyproject.toml

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端 API 文档：http://localhost:8000/api/docs

### 前端

```bash
cd frontend

# 安装依赖
pnpm install

# 启动开发服务器
pnpm dev
```

前端页面：http://localhost:5173

## 功能页面

| 页面 | 路由 | 说明 |
|------|------|------|
| 文档库 | `/documents` | 文档上传、列表、搜索、删除、重新索引 |
| 文档详情 | `/documents/:id` | 文档概览、Pipeline 状态、实体列表、Markdown 查看 |
| QA 问答 | `/qa` | 基于文档的智能问答（DeepSeek + RAG） |
| 知识图谱 | `/graph` | 实体类型统计（D3 图谱可视化待开发） |
| 系统管理 | `/admin` | 健康检查、配额监控、系统统计、模型配置 |

## API 概览

| 端点 | 说明 |
|------|------|
| `GET /api/v1/health` | 健康检查 |
| `POST /api/v1/documents` | 上传文档 |
| `GET /api/v1/documents` | 文档列表 |
| `GET /api/v1/documents/{id}` | 文档详情 |
| `DELETE /api/v1/documents/{id}` | 删除文档 |
| `GET /api/v1/documents/{id}/pipeline` | Pipeline 状态 |
| `POST /api/v1/documents/{id}/pipeline` | 触发 Pipeline |
| `GET /api/v1/documents/{id}/extractions` | 实体列表 |
| `POST /api/v1/qa/sessions` | 创建问答会话 |
| `POST /api/v1/qa/sessions/{id}/query` | 同步问答 |

完整 API 文档请访问 `/api/docs`。

## 技术栈

### 前端
- **框架**: React 18 + TypeScript
- **构建**: Vite 6
- **UI**: TailwindCSS 4 + shadcn/ui + Radix UI
- **图表**: Recharts
- **路由**: React Router 7

### 后端
- **框架**: FastAPI + Python 3.11
- **ORM**: SQLAlchemy 2.0 (async)
- **数据库**: SQLite（开发）/ PostgreSQL（生产）
- **向量检索**: FAISS
- **LLM**: DeepSeek Chat / OpenAI 兼容
- **Agent 编排**: LangGraph + LangChain
- **文档解析**: MinerU API
