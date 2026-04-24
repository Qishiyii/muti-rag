# MinerU MVP 子模块

## 环境要求

**必须先激活虚拟环境再运行任何代码：**

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/mineru
source .venv/bin/activate
```

## 项目结构

```
mineru/
├── .venv/              # uv 虚拟环境（必须先激活）
├── .env                 # API Token 配置
├── mineru_mvp.py       # MVP 主程序
├── CLAUDE.md           # 本文件
└── ...
```

## 启动 MinerU Pipeline

```bash
# 1. 进入目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/mineru

# 2. 激活虚拟环境
source .venv/bin/activate

# 3. 运行 MVP
python mineru_mvp.py
```

## 依赖

- `python-dotenv`
- `requests`

## 注意事项

- 每次启动 MinerU 相关操作前，必须先运行 `source .venv/bin/activate`
- 不要在虚拟环境外运行本模块的 Python 代码
