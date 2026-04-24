# GraphRAG Backend

基于 FastAPI 的多模态 RAG 后端服务，严格按 [`docs/Backend-Architecture-v0.1.md`](../docs/Backend-Architecture-v0.1.md) 实现。

## 快速启动

```bash
cd backend

# 1) 创建虚拟环境（首次）
uv venv --python 3.11
source .venv/bin/activate
uv pip install -e .

# 2) 配置（首次）
cp .env.example .env
# 可选：在 .env 填入 MINERU_API_TOKEN / DEEPSEEK_API_KEY
# 留空则走 mock 模式，可完整跑通端到端流程

# 3) 启动
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 4) 查看 Swagger
# → http://127.0.0.1:8000/api/docs
```

## 运行 Smoke Test

```bash
# 确保服务已在 :8000 运行
source .venv/bin/activate
python tests/smoke_test.py
```

Smoke test 覆盖：
- `/health`, `/ready`
- 上传 → 自动触发 4-stage pipeline → 等待 `indexed`
- 文档详情 / Markdown / layout.json
- Pipeline 状态（4 stages 全 done）
- 实体列表 / 按页高亮 / 导出（jsonl/csv）
- QA 会话创建 / 单轮问答（含 sources 引用）/ 消息历史
- Admin stats / models
- 级联删除

## 目录结构

```
backend/
├── app/
│   ├── main.py                FastAPI 入口 + lifespan + 路由装配
│   ├── settings.py            pydantic-settings 读 .env
│   ├── core/                  errors / logging / middleware
│   ├── db/                    SQLAlchemy 2.0 async (SQLite 默认)
│   ├── schemas/               Pydantic v2 模型
│   ├── adapters/              storage / mineru / langextract / bridge / rag
│   ├── services/              document / indexing / extraction / rag
│   ├── workers/               parse / extract / bridge / index（stage 任务）
│   └── api/v1/                documents / pipeline / extractions / qa / admin
├── tests/
│   └── smoke_test.py
├── data/                      （自动创建）SQLite + 上传文件 + FAISS 索引
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

## Mock 模式说明

当 `.env` 中未提供外部密钥时，系统自动降级：

| 组件 | 无密钥时行为 |
|------|------------|
| MinerU | 基于上传文件内容合成 `layout.json` + `full.md` |
| LangExtract | 使用规则+正则抽取 COMPANY / PERSON / LOCATION / YEAR |
| DeepSeek | 基于检索结果拼接答案 |
| Embedding | 确定性 SHA-256 哈希向量（测试用） |

这使得在无任何外部依赖的情况下仍可端到端验证所有接口。生产接入真实服务只需在 `.env` 填入对应密钥。

## 下一步

- 替换 FAISS 为 Qdrant / Milvus（`app/adapters/rag_runner.py`）
- 接入 OpenTelemetry（`app/core/middleware.py`）
- 启用 Celery（`app/workers/celery_app.py` 已就位）
- 添加 Alembic 迁移（当前 `create_all` 仅开发用）
- 实现 SSE 流式端点（`/events`, `/query/stream`）
