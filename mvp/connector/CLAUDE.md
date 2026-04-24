# Bridge Pipeline 连接器模块

## 环境要求

**必须先激活虚拟环境再运行任何代码：**

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/connector
source .venv/bin/activate
```

## 项目结构

```
connector/
├── .venv/                      # uv 虚拟环境（必须先激活）
├── CLAUDE.md                   # 本文件
├── __init__.py                 # 模块导出
├── coordinate.py               # 坐标转换工具
├── mineru_parser.py           # MinerU layout.json 解析器
├── layout_mapper.py           # spans → documents 转换
├── pipeline.py                 # 完整 Pipeline 类
├── test_output/               # 测试输出目录
└── ...
```

## 启动 Bridge Pipeline

```bash
# 1. 进入目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/connector

# 2. 激活虚拟环境（必须）
source .venv/bin/activate

# 3. 运行测试
python ../../integration_mvp.py

# 或在 Python 中直接使用
python -c "from mvp.connector import MinerULayoutParser; ..."
```

## 依赖

Bridge Pipeline 依赖以下组件的虚拟环境：

| 组件 | 依赖说明 |
|------|---------|
| `mvp/mineru/.venv` | MinerU layout.json 输出 |
| `mvp/langextract/.venv` | LangExtract 实体抽取 |

## 注意事项

- 每次启动 Bridge Pipeline 相关操作前，必须先运行 `source .venv/bin/activate`
- 不要在虚拟环境外运行本模块的 Python 代码
- 如果需要同时使用 MinerU 或 LangExtract，需要分别激活它们的虚拟环境