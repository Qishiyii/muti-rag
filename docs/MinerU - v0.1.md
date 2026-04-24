# MinerU 技术规格文档 v0.1

> 基于 MVP 实际测试 + 官方文档交叉验证
> 更新日期：2026-04-23
> 测试状态：✅ 已通过实际运行验证

---

## 概述

[MinerU](https://mineru.net) 是 OpenDataLab 开发的高精度文档解析工具，基于深度学习模型将 PDF、图片、DOCX、PPTX、HTML 等原始文档转换为结构化的 Markdown 和 JSON 输出。

---

## 1. MinerU Pipeline 执行思路

### 1.1 完整执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                    MinerU Precision API                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  1. 准备文件 URL  │
                    │  (本地文件需上传) │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  2. 创建解析任务  │
                    │ POST /api/v4/   │
                    │    extract/task │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  3. 轮询状态     │
                    │ GET /api/v4/    │
                    │ extract/task/    │
                    │    {task_id}    │
                    └────────┬────────┘
                              │
              ┌───────────────┴───────────────┐
              │   state = done?               │
              └───────────────┬───────────────┘
                       Yes    │    No (failed)
                              ▼
                    ┌─────────────────┐
                    │  4. 下载 ZIP 包  │
                    │ full_zip_url    │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  5. 解压文件     │
                    │  读取输出结果    │
                    └─────────────────┘
```

### 1.2 本地文件 vs 公开 URL

| 模式 | 方式 | 说明 |
|------|------|------|
| **公开 URL** | 直接传 URL | ✅ 已验证可用，最简方式 |
| **本地文件** | 先上传到 OSS 获取签名 URL | ⚠️ OSS 签名存在兼容性问题 |
| **本地文件** | 先上传到 GitHub/S3 等公开存储 | ✅ 替代方案 |

### 1.3 脚本存放位置

```
muti-rag/mvp/mineru/
├── .venv/                ← uv 虚拟环境（必须先激活）
├── CLAUDE.md             ← 环境启动说明
├── .env                  ← 配置文件（API Token）
├── mineru_mvp.py        ← MVP 主程序（可直接运行）
├── pyproject.toml        ← uv 项目配置
├── input/                ← 输入文件目录
│   └── test_document.pdf
└── output/               ← 输出结果目录
    └── w3c_dummy_pdf/
        └── extracted/
```

### 1.4 虚拟环境启动

> **重要**：每次启动 MinerU Pipeline 前，必须先激活虚拟环境。

```bash
# 1. 进入目录
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/mineru

# 2. 激活虚拟环境（必须）
source .venv/bin/activate

# 3. 运行 MVP
python mineru_mvp.py
```

**依赖安装（如需添加新包）：**
```bash
source .venv/bin/activate
uv pip install <package-name>
```

**退出虚拟环境：**
```bash
deactivate
```

---

## 2. 支持的原始输入文件格式

### Precision Extract API 支持的格式

| 格式 | 文件扩展名 | 最大限制 |
|------|-----------|---------|
| PDF | `.pdf` | 200MB / 200 页 |
| 图片 | `.png`、`.jpg`、`.jpeg`、`.jp2`、`.webp`、`.gif`、`.bmp` | 200MB |
| Word 文档 | `.doc`、`.docx` | 200MB |
| PowerPoint | `.ppt`、`.pptx` | 200MB |
| HTML 网页 | `.html`（需 `model_version="MinerU-HTML"`） | 200MB |

**每日免费额度：** 每账号每天 1,000 页（高优先级）

### Agent Lightweight API 支持的格式

| 格式 | 最大限制 |
|------|---------|
| PDF | 10MB / 20 页 |
| 图片 | 10MB |
| DOCX / PPTX / XLS / XLSX | 10MB |

> 无需 API Token，受 IP 限流保护。

---

## 3. Precision Extract API 详解

### 3.1 创建任务

**Endpoint：** `POST https://mineru.net/api/v4/extract/task`

**请求头：**
```
Authorization: Bearer {token}
Content-Type: application/json
```

**必填字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `url` | `string` | 待解析文件的**公开 URL** |

**可选字段：**

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `model_version` | `string` | `"pipeline"` | 解析模型：`pipeline` / `vlm` / `MinerU-HTML` |
| `language` | `string` | `"ch"` | 文档语言：`ch` / `en` / `japan` 等 |
| `enable_table` | `boolean` | `true` | 是否启用表格识别 |
| `enable_formula` | `boolean` | `true` | 是否启用公式识别 |
| `is_ocr` | `boolean` | `false` | 是否强制 OCR（用于扫描件） |
| `data_id` | `string` | - | 业务标识 ID（最长 128 字符） |
| `extra_formats` | `string[]` | - | 额外导出格式：`docx` / `html` / `latex` |
| `page_ranges` | `string` | - | 页码范围，如 `"2,4-6"` 或 `"2--2"` |
| `no_cache` | `boolean` | `false` | 是否跳过缓存 |
| `cache_tolerance` | `integer` | `900` | 缓存容差（秒） |
| `callback` | `string` | - | 结果回调通知 URL |

### 3.2 查询任务状态

**Endpoint：** `GET https://mineru.net/api/v4/extract/task/{task_id}`

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | `integer` | 状态码，`0` 表示成功 |
| `msg` | `string` | 状态信息 |
| `data.task_id` | `string` | 任务 ID |
| `data.state` | `string` | 任务状态 |
| `data.full_zip_url` | `string` | 结果 ZIP 包的 CDN 下载链接（`state="done"` 时） |
| `data.err_msg` | `string` | 错误信息（`state="failed"` 时） |
| `data.extract_progress.extracted_pages` | `integer` | 已处理页数（`state="running"` 时） |
| `data.extract_progress.total_pages` | `integer` | 总页数 |
| `data.extract_progress.start_time` | `string` | 开始处理时间 |

**`state` 状态值：**

| 值 | 说明 |
|----|------|
| `pending` | 等待处理 |
| `running` | 处理中 |
| `converting` | 转换中 |
| `done` | ✅ 完成 |
| `failed` | ❌ 失败 |

---

## 4. 关键参数规范

### 4.1 `model_version` 参数

| 值 | 说明 | 适用场景 |
|----|------|---------|
| `pipeline` | 默认模型，解析速度快 | 一般文档处理 |
| `vlm` | Vision Language Model，精度更高 | 复杂布局、学术论文 |
| `MinerU-HTML` | 专用于 HTML 文件解析 | HTML 页面解析 |

### 4.2 `language` 参数

| 值 | 说明 |
|----|------|
| `ch` | 中文（默认） |
| `en` | 英文 |
| `japan` | 日文 |
| 其他 | 根据实际文档语言设置 |

### 4.3 `enable_table` / `enable_formula`

- `true`（默认）：启用表格/公式识别，输出包含 `table_body`、`table_caption` 等字段
- `false`：禁用，不返回表格/公式结构

---

## 5. 实际输出的文件清单

### 5.1 实际测试生成的 ZIP 包内容

> ⚠️ **重要发现**：官方文档描述的 `model.json`、`middle.json`、`content_list_v2.json` 在实际测试中**并未生成**。
>
> 实际生成的文件与官方文档存在差异，以本地实际输出为准。

**实际生成的文件：**

| 文件名模式 | 说明 | 大小 |
|-----------|------|------|
| `full.md` | 完整 Markdown 文档 | ~16 bytes |
| `{uuid}_content_list.json` | 内容块列表（带 UUID 前缀） | ~215 bytes |
| `layout.json` | 布局结构（实际是 middle.json 的内容） | ~2,729 bytes |
| `{uuid}_origin.pdf` | 原始 PDF 文件副本 | ~13,264 bytes |

**实际输出目录结构：**
```
extracted/
├── full.md
├── 10a5ac64-9db7-4084-b913-fff2bf209642_content_list.json
├── layout.json
└── 10a5ac64-9db7-4084-b913-fff2bf209642_origin.pdf
```

### 5.2 官方文档 vs 实际输出对比

| 官方文档描述 | 实际是否生成 | 说明 |
|-------------|-------------|------|
| `full.md` | ✅ 生成 | 正常 |
| `layout.json` | ✅ 生成 | 内容实际是 middle.json 结构 |
| `model.json` | ❌ 未生成 | 可能仅在特定参数下生成 |
| `content_list.json` | ✅ 生成 | 带 UUID 前缀 |
| `content_list_v2.json` | ❌ 未生成 | 可能仅 VLM 模式生成 |
| `middle.json` | ❌ 未生成 | 被 layout.json 替代 |
| `layout.pdf` | ❌ 未生成 | 视觉调试文件 |
| `span.pdf` | ❌ 未生成 | 视觉调试文件 |

---

## 6. 实际输出文件详解

### 6.1 `full.md` — Markdown 输出

```markdown
# Dummy PDF file
```

**说明：** 包含文档的完整 Markdown 文本内容，适合直接作为 RAG 检索或 LangExtract 输入。

---

### 6.2 `{uuid}_content_list.json` — 内容块列表（实际输出）

**实际字段：**

```json
[
  {
    "type": "text",
    "text": "Dummy PDF file ",
    "text_level": 1,
    "bbox": [92, 80, 302, 103],
    "page_idx": 0
  }
]
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型：`text`、`title`、`table`、`image` 等 |
| `text` | `string` | 文本内容 |
| `page_idx` | `integer` | 页码（从 0 开始） |
| `bbox` | `list[int]` | 边界框坐标（归一化到 0-1000 范围） |
| `text_level` | `integer` | 文本层级（0=正文，1+=标题级别） |

**其他可能的字段（复杂文档时）：**

| 字段 | 说明 |
|------|------|
| `img_path` | 图片路径（`type=image` 时） |
| `table_body` | HTML 表格（`type=table` 时） |
| `image_caption` / `table_caption` | 标题 |
| `image_footnote` / `table_footnote` | 脚注 |

**`type` 支持的值：**

| type 值 | 说明 |
|---------|------|
| `text` | 正文文本 |
| `title` | 标题 |
| `table` | 表格 |
| `image` | 图片 |
| `chart` | 图表 |
| `equation` | 公式 |
| `code` | 代码块 |
| `list` | 列表 |
| `header` / `footer` | 页眉/页脚 |
| `page_number` | 页码 |
| `page_footnote` | 页脚注 |

---

### 6.3 `layout.json` — 布局结构（实际输出）

> ⚠️ **实际测试发现**：`layout.json` 的内容结构与官方文档中描述的 `middle.json` 完全一致。

**顶层结构：**

```json
{
  "pdf_info": [...],
  "_backend": "pipeline",
  "_version_name": "2.7.6"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `pdf_info` | `list[dict]` | 每页解析结果的数组 |
| `_backend` | `string` | 解析模式：`pipeline` / `vlm` / `office` |
| `_version_name` | `string` | MinerU 版本号（实测：2.7.6） |

**`pdf_info` 每页结构：**

```json
{
  "page_idx": 0,
  "page_size": [595, 842],
  "preproc_blocks": [...],
  "discarded_blocks": [],
  "para_blocks": [...]
}
```

**`preproc_blocks` / `para_blocks` 层级结构：**

```
Block (title | text | table | image)
    └── lines[]
            └── spans[]
```

**完整示例（实测）：**

```json
{
  "pdf_info": [
    {
      "preproc_blocks": [
        {
          "type": "title",
          "bbox": [55, 68, 180, 87],
          "lines": [
            {
              "bbox": [54, 68, 183, 88],
              "spans": [
                {
                  "bbox": [54, 68, 183, 88],
                  "score": 0.998,
                  "content": "Dummy PDF file",
                  "type": "text"
                }
              ],
              "index": 0
            }
          ],
          "index": 0
        }
      ],
      "page_idx": 0,
      "page_size": [595, 842],
      "discarded_blocks": [],
      "para_blocks": [
        {
          "type": "title",
          "bbox": [55, 68, 180, 87],
          "lines": [...],
          "index": 0
        }
      ]
    }
  ],
  "_backend": "pipeline",
  "_version_name": "2.7.6"
}
```

**Span 字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `bbox` | `list[int]` | 边界框 `[x0, y0, x1, y1]`（像素坐标） |
| `score` | `float` | 置信度（0-1） |
| `content` | `string` | 文本内容 |
| `type` | `string` | span 类型（`text` / `image` / `table` 等） |

---

### 6.4 `{uuid}_origin.pdf` — 原始文件副本

MinerU 将原始上传的 PDF 文件副本包含在 ZIP 输出中，文件名格式为 `{uuid}_origin.pdf`。

---

## 7. 坐标系统

### 7.1 不同文件的坐标范围

| 文件 | 坐标范围 | 格式 |
|------|---------|------|
| `content_list.json` | 0-1000 | `list[int]` |
| `layout.json` (bbox) | 像素坐标 | `list[int]` |

### 7.2 坐标转换

**归一化到 0-1000（content_list.json）：**
```
bbox_norm = int(bbox_pixel / max(page_width, page_height) * 1000)
```

**像素坐标（layout.json）：**
```
x_pixel = bbox_norm * page_width / 1000
y_pixel = bbox_norm * page_height / 1000
```

---

## 8. MVP 调用示例

### 8.1 环境准备

```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/mvp/mineru
source .venv/bin/activate
```

### 8.2 完整流程代码

```python
import requests
import time
import zipfile
import os

# ========== 配置 ==========
TOKEN = "your-api-token"
INPUT_URL = "https://example.com/document.pdf"
OUTPUT_DIR = "./output"

# ========== 1. 创建任务 ==========
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}
payload = {
    "url": INPUT_URL,
    "model_version": "pipeline",
    "language": "en",
    "enable_table": True,
    "enable_formula": True
}

res = requests.post(
    "https://mineru.net/api/v4/extract/task",
    headers=headers,
    json=payload,
    timeout=30
)
task_id = res.json()["data"]["task_id"]
print(f"Task ID: {task_id}")

# ========== 2. 轮询状态 ==========
while True:
    res = requests.get(
        f"https://mineru.net/api/v4/extract/task/{task_id}",
        headers=headers,
        timeout=30
    )
    state = res.json()["data"]["state"]
    print(f"State: {state}")

    if state == "done":
        zip_url = res.json()["data"]["full_zip_url"]
        break
    elif state == "failed":
        raise Exception(f"Failed: {res.json()['data']['err_msg']}")

    time.sleep(5)

# ========== 3. 下载并解压 ==========
res = requests.get(zip_url, timeout=300, stream=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

with zipfile.ZipFile(res.raw) as z:
    z.extractall(OUTPUT_DIR)

print(f"Output: {os.listdir(OUTPUT_DIR)}")
```

---

## 9. 与 LangExtract 的集成

```
原始文档（PDF / DOCx / 图片 / HTML）
          │
          ▼
   ┌──────────────────┐
   │      MinerU      │  ← 文档解析 + 布局分析
   │ Precision Extract │
   └──────────────────┘
          │
          ▼
   输出：ZIP 包
   ├── full.md           ← 完整 Markdown
   ├── {uuid}_content_list.json  ← 内容块列表
   ├── layout.json       ← 布局层级结构
   └── {uuid}_origin.pdf ← 原始文件副本
          │
          ▼
   ┌──────────────────┐
   │   LangExtract    │  ← 实体 / 属性抽取
   │    extract()     │
   └──────────────────┘
          │
          ▼
   知识图谱构建 / RAG 索引
```

---

## 10. 已知问题与限制

### 10.1 本地文件上传

**问题：** OSS 签名 URL 上传返回 403 签名不匹配。

**解决方案：**
1. 使用公开 URL 方式调用（推荐）
2. 先将文件上传到 GitHub/S3 等公开存储
3. 使用 OSS 签名 URL 时，不设置 `Content-Type` header

### 10.2 输出文件差异

**问题：** 实际输出文件与官方文档描述不完全一致。

**说明：**
- `model.json`、`content_list_v2.json`、`middle.pdf` 等在实测中未生成
- 实际 `layout.json` 包含官方描述中 `middle.json` 的内容结构
- 文件名带 UUID 前缀

### 10.3 Agent API 限制

**问题：** Agent API `file_name` 字段要求严格。

**说明：** Agent API 对 `file_name` 字段有特殊要求，建议使用 Precision API + 公开 URL 方式。
