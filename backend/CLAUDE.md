# 后端项目

## 路径

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/backend
```

## 启动

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

开发服务器默认运行在 `http://localhost:8000`，API 文档在 `http://localhost:8000/api/docs`。

## 虚拟环境

使用 uv 管理：

```bash
uv venv                     # 创建虚拟环境
source .venv/bin/activate   # 激活
uv pip install -r pyproject.toml   # 安装依赖
```
