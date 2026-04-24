# 项目协作规范

## 1. 项目结构

- 前端代码：统一放在 `frontend/` 目录
- 后端代码：统一放在 `backend/` 目录

```
muti-rag/
├── frontend/     # 所有前端代码
├── backend/      # 所有后端代码
├── docs/         # 项目文档
└── ...
```

## 2. 配置与密钥管理

- 后端所有外部配置（API Key、数据库连接、Token 等）统一放在 `backend/.env` 文件
- **严禁将 `.env` 提交到 Git**，必须在 `.gitignore` 中忽略
- 提供 `backend/.env.example` 作为模板，只保留变量名、不含真实值

## 3. 后端环境

- 后端服务必须使用 **uv** 创建独立虚拟环境
- 位置：`backend/.venv/`
- 初始化：
  ```bash
  cd backend
  uv venv
  source .venv/bin/activate
  uv pip install -r requirements.txt   # 或 uv sync
  ```
- 运行任何后端代码前，必须先激活虚拟环境
