# Bridge Pipeline Web 模块

## 环境要求

**必须先激活虚拟环境再运行任何代码：**

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag
source .venv/bin/activate
```

## 项目结构

```
web/
├── .venv/                      # uv 虚拟环境（需要先创建）
├── CLAUDE.md                   # 本文件
├── app.py                      # Flask 后端服务器
├── templates/
│   └── index.html              # 单页面应用主入口
└── static/                     # 静态资源目录
```

## 启动 Web 服务

```bash
# 1. 进入项目根目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag

# 2. 激活虚拟环境（必须）
source .venv/bin/activate

# 3. 启动 Flask 服务器
python web/app.py

# 4. 打开浏览器访问
# http://localhost:5000
```

## 依赖

- Flask
- python-dotenv
- requests

**如需安装依赖：**
```bash
source .venv/bin/activate
uv pip install flask python-dotenv requests
```

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 返回 index.html |
| `/api/mineru/parse` | POST | 创建 MinerU 解析任务 |
| `/api/mineru/status/<task_id>` | GET | 查询任务状态 |
| `/api/mineru/result` | POST | 获取解析结果 |
| `/api/langextract/extract` | POST | 执行实体抽取 |
| `/api/health` | GET | 健康检查 |

## 配置

需要设置以下环境变量（在项目根目录 `.env` 文件中）：

```bash
MINERU_API_TOKEN=your_token_here
DEEPSEEK_API_KEY=your_key_here
```

## 功能

1. **PDF 上传与预览** - 支持拖拽或点击上传 PDF 文件
2. **MinerU 解析** - 通过后端 API 调用 MinerU 进行文档解析
3. **实体抽取** - 通过 LangExtract 进行实体抽取
4. **知识图谱可视化** - D3.js 力导向图展示实体关系

## 注意事项

- 每次启动 Web 服务前，必须先运行 `source .venv/bin/activate`
- 不要在虚拟环境外运行本模块的 Python 代码
- 前端依赖 CDN 加载 PDF.js 和 D3.js，需要网络连接