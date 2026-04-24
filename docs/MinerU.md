# MinerU 技术规格文档

## 概述

[MinerU](https://mineru.net) 是 OpenDataLab 开发的高精度文档解析工具，基于深度学习模型将 PDF、图片、DOCX、PPTX、HTML 等原始文档转换为结构化的 Markdown 和 JSON 输出。

---

## 1. 支持的原始输入文件格式

### Precision Extract API 支持的格式

| 格式 | MIME Type | 文件扩展名 | 最大限制 |
|------|-----------|-----------|---------|
| PDF | `application/pdf` | `.pdf` | 200MB / 200 页 |
| 图片 | `image/*` | `.png`、`.jpg`、`.jpeg`、`.jp2`、`.webp`、`.gif`、`.bmp` | 200MB |
| Word 文档 | - | `.doc`、`.docx` | 200MB |
| PowerPoint 演示文稿 | - | `.ppt`、`.pptx` | 200MB |
| HTML 网页 | `text/html` | `.html`（需指定 `model_version="MinerU-HTML"`） | 200MB |

**每日免费额度：** 每账号每天 1,000 页（高优先级）

### Agent Lightweight API 支持的格式

| 格式 | 最大限制 |
|------|---------|
| PDF | 10MB / 20 页 |
| 图片 | 10MB |
| DOCX | 10MB |
| PPTX | 10MB |
| XLS / XLSX | 10MB |

> 无需 API Token，但受 IP 限流保护。

---

## 2. Precision Extract API 详解

### 2.1 创建任务

**Endpoint：** `POST https://mineru.net/api/v4/extract/task`

**请求头：**
```
Authorization: Bearer {token}
Content-Type: application/json
```

**必填字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `url` | `string` | 待解析文件的公开 URL（支持 PDF、图片、DOC、DOCX、PPT、PPTX、HTML） |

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

**请求示例：**
```json
{
  "url": "https://example.com/document.pdf",
  "model_version": "vlm",
  "language": "ch",
  "enable_table": true,
  "enable_formula": true,
  "is_ocr": false
}
```

### 2.2 查询任务状态

**Endpoint：** `GET https://mineru.net/api/v4/extract/task/{task_id}`

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | `integer` | 状态码，`0` 表示成功 |
| `msg` | `string` | 状态信息 |
| `data.task_id` | `string` | 任务 ID |
| `data.data_id` | `string` | 业务标识 ID（用户传入） |
| `data.state` | `string` | 任务状态 |
| `data.full_zip_url` | `string` | 结果 ZIP 包的 CDN 下载链接（`state="done"` 时） |
| `data.err_msg` | `string` | 错误信息（`state="failed"` 时） |
| `data.extract_progress.extracted_pages` | `integer` | 已处理页数（`state="running"` 时） |
| `data.extract_progress.total_pages` | `integer` | 总页数（`state="running"` 时） |
| `data.extract_progress.start_time` | `string` | 开始处理时间 |

**`state` 状态值：**

| 值 | 说明 |
|----|------|
| `pending` | 等待处理 |
| `running` | 处理中 |
| `converting` | 转换中 |
| `done` | 完成，可下载结果 |
| `failed` | 失败，查看 `err_msg` |

**响应示例（完成时）：**
```json
{
  "code": 0,
  "msg": "ok",
  "data": {
    "task_id": "47726b6e-46ca-4bb9-******",
    "state": "done",
    "full_zip_url": "https://cdn-mineru.openxlab.org.cn/pdf/018e53ad-...zip",
    "err_msg": ""
  }
}
```

### 2.3 Pipeline 工作流程

```
1. POST /api/v4/extract/task        ← 提交解析任务
2. GET  /api/v4/extract/task/{id}   ← 轮询直到 state="done"
3. 下载 full_zip_url 中的 ZIP 包    ← 包含所有输出文件
```

---

## 3. 输出文件详解

Precision API 返回的 ZIP 包中包含以下文件：

| 文件 | 说明 |
|------|------|
| `full.md` | 完整 Markdown 文档（所有内容合并） |
| `layout.json` | 布局结构（阅读顺序、块坐标） |
| `model.json` | 模型推理结果（含分类标签、bbox、置信度） |
| `content_list.json` | 扁平化内容列表（按阅读顺序） |
| `content_list_v2.json` | 按页分组的内容列表（统一结构） |
| `middle.json` | 中间处理结果（完整层级结构） |
| `layout.pdf` | 视觉调试文件（带阅读顺序编号） |
| `span.pdf` | 视觉调试文件（带 span 类型颜色标注） |

### 3.1 `full.md` — Markdown 输出

纯文本 Markdown 格式，包含所有解析后的文字内容，适合直接用于 RAG 检索或 LangExtract 输入。

---

### 3.2 `content_list.json` — 扁平化内容列表（推荐使用）

这是最常用的可读性格式，按阅读顺序平铺所有内容块。

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型（见下表） |
| `text` | `string` | 文本内容（`type=text/title/equation` 时） |
| `page_idx` | `integer` | 页码（从 0 开始） |
| `bbox` | `list[int]` | 边界框坐标（归一化到 0-1000 范围） |
| `img_path` | `string` | 图片路径（`type=image` 时） |
| `table_body` | `string` | 表格 HTML（`type=table` 时） |
| `image_caption` | `string[]` | 图片标题 |
| `image_footnote` | `string[]` | 图片脚注 |
| `table_caption` | `string[]` | 表格标题 |
| `table_footnote` | `string[]` | 表格脚注 |
| `code_body` | `string` | 代码内容（`type=code` 时） |
| `code_caption` | `string[]` | 代码标题 |
| `list_items` | `string[]` | 列表项（`type=list` 时） |
| `text_level` | `integer` | 文本层级（0=正文，1+=标题级别） |

**`type` 支持的值：**

| type 值 | 说明 | 特殊字段 |
|---------|------|---------|
| `text` | 正文文本 | `text` |
| `title` | 标题 | `text` |
| `equation` | 行间公式 | `text` |
| `image` | 图片 | `img_path`、`image_caption`、`image_footnote` |
| `table` | 表格 | `table_body`、`table_caption`、`table_footnote` |
| `chart` | 图表 | `img_path` |
| `code` | 代码块 | `code_body`、`code_caption` |
| `list` | 列表 | `list_items` |
| `header` | 页眉 | `text` |
| `footer` | 页脚 | `text` |
| `page_number` | 页码 | `text` |
| `aside_text` | 页侧文本 | `text` |
| `page_footnote` | 页脚注 | `text` |

**示例：**
```json
[
  {
    "type": "title",
    "text": "1 Introduction",
    "text_level": 1,
    "bbox": [83, 121, 917, 156],
    "page_idx": 0
  },
  {
    "type": "text",
    "text": "The response of flow duration curves...",
    "text_level": 0,
    "bbox": [62, 200, 946, 350],
    "page_idx": 0
  },
  {
    "type": "table",
    "table_body": "<html><body><table>...</table></body></html>",
    "table_caption": ["Table 2 Significance..."],
    "table_footnote": ["indicates that..."],
    "bbox": [100, 400, 900, 700],
    "page_idx": 5
  },
  {
    "type": "image",
    "img_path": "images/a8ecda1c...jpg",
    "image_caption": ["Fig. 1. Annual flow duration curves..."],
    "image_footnote": [],
    "bbox": [62, 480, 946, 904],
    "page_idx": 1
  }
]
```

---

### 3.3 `content_list_v2.json` — 按页分组的内容列表

按页分组组织，每个元素包含统一的 `type` + `content` 结构，适合程序化处理。

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型 |
| `content` | `object` | 内容结构体（结构因 type 而异） |
| `bbox` | `list[int]` | 边界框（归一化 0-1000） |
| `anchor` | `string` | 元素锚点索引（对应 `model.json` 中的 `index`） |

**`content` 结构体（按 type 不同）：**

```json
// type = "title"
{
  "title_content": [{"type": "text", "content": "1 Introduction"}],
  "level": 1
}

// type = "paragraph"
{
  "paragraph_content": [{"type": "text", "content": "..."}]
}

// type = "equation_interline"
{
  "math_content": "E = mc^2",
  "math_type": "latex"
}

// type = "code"
{
  "code_content": "function example() {...}",
  "code_caption": [...],
  "code_language": "python"
}

// type = "list"
{
  "list_items": ["Item 1", "Item 2"]
}
```

**示例：**
```json
[
  [
    {
      "type": "title",
      "content": {
        "title_content": [{"type": "text", "content": "1 Introduction"}],
        "level": 1
      },
      "bbox": [83, 121, 917, 156]
    },
    {
      "type": "page_footnote",
      "content": {
        "page_footnote_content": [{"type": "text", "content": "* Corresponding author"}]
      },
      "bbox": [71, 815, 915, 841]
    }
  ]
]
```

---

### 3.4 `model.json` — 模型推理结果

包含每个检测到的内容块的详细模型推理信息。

#### Pipeline 后端格式

```json
[
  {
    "cls_id": 12,
    "label": "text",
    "score": 0.93,
    "bbox": [1217, 104, 1516, 134],
    "index": 2
  }
]
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `cls_id` | `integer` | 分类 ID |
| `label` | `string` | 元素类型标签（`text`、`header`、`doc_title`、`table`、`image` 等） |
| `score` | `float` | 置信度分数（0-1） |
| `bbox` | `list[int]` | 边界框坐标 `[x0, y0, x1, y1]`（像素坐标） |
| `index` | `integer` | 检测顺序索引 |

#### VLM 后端格式

```json
[
  [
    {
      "type": "title",
      "bbox": [0.157, 0.228, 0.833, 0.253],
      "angle": 0,
      "score": null,
      "block_tags": null,
      "content": "The response of flow duration curves...",
      "format": null,
      "content_tags": null
    }
  ]
]
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `string` | 内容类型 |
| `bbox` | `list[float]` | 归一化坐标 [0,1] 范围 |
| `angle` | `integer` | 旋转角度（0, 90, 180, 270） |
| `score` | `float/null` | 置信度分数 |
| `content` | `string` | 文本内容 |
| `block_tags` | `null` | 保留字段 |
| `content_tags` | `null` | 保留字段 |

**VLM `type` 支持的值：**

> `text`, `title`, `equation`, `image`, `image_caption`, `image_footnote`, `table`, `table_caption`, `table_footnote`, `phonetic`, `code`, `code_caption`, `ref_text`, `algorithm`, `list`, `header`, `footer`, `page_number`, `aside_text`, `page_footnote`

---

### 3.5 `middle.json` — 中间处理结果（完整层级结构）

最底层的中间输出，包含从 PDF 解析到最终输出的完整层级信息。

**顶层结构：**

```json
{
  "pdf_info": [...],
  "_backend": "pipeline",
  "_version_name": "0.6.1"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `pdf_info` | `list[dict]` | 每页解析结果的数组 |
| `_backend` | `string` | 解析模式：`pipeline` / `vlm` / `office` |
| `_version_name` | `string` | MinerU 版本号 |

**`pdf_info` 每页结构：**

```json
{
  "page_idx": 0,
  "page_size": [612.0, 792.0],
  "preproc_blocks": [...],
  "layout_bboxes": [...],
  "_layout_tree": [...],
  "images": [...],
  "tables": [...],
  "interline_equations": [...],
  "discarded_blocks": [...],
  "para_blocks": [...]
}
```

**层级结构说明（Block 层级）：**

```
Level 1 Block（table | image | chart）
    └── Level 2 Block
            └── Line
                    └── Span
```

**Level 1 Block 字段：**

```json
{
  "type": "table",
  "bbox": [x0, y0, x1, y1],
  "blocks": [...]
}
```

**Level 2 Block 字段：**

```json
{
  "type": "text",
  "bbox": [x0, y0, x1, y1],
  "lines": [...]
}
```

**Line 字段：**

```json
{
  "bbox": [52, 61.96, 294, 72],
  "spans": [...]
}
```

**Span 字段：**

```json
{
  "bbox": [54, 61.96, 296.23, 72],
  "content": "dependent on the service headway...",
  "type": "text",
  "score": 1.0
}
```

---

### 3.6 布局调试文件

| 文件 | 说明 |
|------|------|
| `layout.pdf` | 可视化布局分析，带阅读顺序编号 |
| `span.pdf` | 可视化 span 类型，用颜色区分不同类型 |

---

## 4. 布局信息与数值提取

### 4.1 坐标系统

MinerU 使用两种坐标表示：

| 坐标系 | 范围 | 适用文件 |
|--------|------|---------|
| 像素坐标 | `list[int]` | `model.json`（Pipeline 后端）、`middle.json` |
| 归一化坐标 | `list[float]` [0,1] | `model.json`（VLM 后端）、`content_list.json`、`content_list_v2.json` |

**归一化坐标转换公式：**
```
x_norm = x_pixel / page_width
y_norm = y_pixel / page_height
```

**`content_list.json` 的 bbox 特殊处理：**
- 范围归一化到 **0-1000**（非 0-1）
- 转换公式：`bbox_value = int(bbox_pixel / page_max_dimension * 1000)`

### 4.2 数值提取的关键布局字段

对于精准提取数值（表格数据、图表数据），以下字段至关重要：

| 用途 | 推荐文件 | 关键字段 |
|------|---------|---------|
| 获取原文文本位置 | `content_list.json` | `text` + `bbox` |
| 获取表格结构与内容 | `content_list.json` / `middle.json` | `table_body`（HTML）+ `bbox` |
| 获取图片位置与描述 | `content_list.json` | `img_path` + `image_caption` + `bbox` |
| 获取段落语义结构 | `content_list_v2.json` | `type` + `content` + `anchor` |
| 获取完整层级关系 | `middle.json` | `pdf_info[].para_blocks[].blocks[].lines[].spans[]` |
| 获取阅读顺序 | `model.json` | `index` 字段排序 |
| 获取页码与页内位置 | `content_list.json` | `page_idx` + `bbox` |

### 4.3 表格数值提取

```json
// content_list.json 中的 table 类型
{
  "type": "table",
  "table_body": "<html><body><table>...</table></body></html>",
  "table_caption": ["Table 2 Significance..."],
  "table_footnote": ["indicates that..."],
  "bbox": [100, 400, 900, 700],
  "page_idx": 5
}
```

- `table_body`：完整的 HTML 表格，可直接解析提取数值
- `bbox`：表格在页面中的位置（归一化 0-1000）
- `table_caption`：表格标题（通常包含表名和编号）
- `table_footnote`：表格脚注（通常包含数据来源或注释）

### 4.4 图表与图片数值提取

```json
// content_list.json 中的 image 类型
{
  "type": "image",
  "img_path": "images/a8ecda1c...jpg",
  "image_caption": ["Fig. 1. Annual flow duration curves..."],
  "image_footnote": [],
  "bbox": [62, 480, 946, 904],
  "page_idx": 1
}
```

- `image_caption`：图片标题（图注），通常包含图表编号和描述
- `img_path`：图片存储路径（ZIP 包内路径）
- `bbox`：图片在页面中的位置

### 4.5 数值定位坐标映射示例

假设要从第 5 页的表格中提取某一单元格数值：

```python
# 1. 从 content_list.json 找到目标表格
table_block = {
    "type": "table",
    "table_body": "<html>...</html>",
    "bbox": [100, 400, 900, 700],
    "page_idx": 5
}

# 2. bbox [x0, y0, x1, y1] 归一化到 0-1000
# 实际像素位置需结合页面尺寸换算

# 3. 通过 middle.json 精确定位单元格
# middle.json 中 para_blocks 包含完整 lines 和 spans
# 每个 span 的 bbox 精确定位到字符级别
```

---

## 5. MVP 必填字段清单

### 5.1 创建任务请求（POST /api/v4/extract/task）

| 字段 | 必填 | 说明 |
|------|------|------|
| `url` | ✅ **必填** | 文件的公开 URL |
| `Authorization` Header | ✅ **必填** | `Bearer {token}` |

### 5.2 查询任务（GET /api/v4/extract/task/{task_id}）

| 字段 | 必填 | 说明 |
|------|------|------|
| `task_id` | ✅ **必填** | 创建任务时返回的任务 ID |
| `Authorization` Header | ✅ **必填** | `Bearer {token}` |

### 5.3 推荐的可选参数

| 参数 | 推荐值 | 原因 |
|------|--------|------|
| `model_version` | `"vlm"` | 推荐使用 VLM 模型，精度更高 |
| `language` | `"ch"` 或 `"en"` | 根据实际文档语言设置 |
| `enable_table` | `true` | 保留表格结构，便于数值提取 |
| `enable_formula` | `true` | 保留公式内容 |
| `is_ocr` | `false`（默认） | 仅扫描件或无文字PDF时设为 `true` |

### 5.4 MVP 最简调用示例

```python
import requests
import time

# ========== 1. 创建任务 ==========
token = "你的-API-Token"  # 从 https://mineru.net 申请
url = "https://mineru.net/api/v4/extract/task"
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}
payload = {
    "url": "https://your-document.pdf",
    "model_version": "vlm",
    "language": "ch",
    "enable_table": True,
    "enable_formula": True
}
res = requests.post(url, headers=headers, json=payload)
task_id = res.json()["data"]["task_id"]

# ========== 2. 轮询状态 ==========
status_url = f"https://mineru.net/api/v4/extract/task/{task_id}"
while True:
    res = requests.get(status_url, headers=headers)
    state = res.json()["data"]["state"]
    if state == "done":
        full_zip_url = res.json()["data"]["full_zip_url"]
        print(f"下载链接: {full_zip_url}")
        break
    elif state == "failed":
        print(f"失败: {res.json()['data']['err_msg']}")
        break
    else:
        print(f"当前状态: {state}")
        time.sleep(5)

# ========== 3. 下载并解压 ZIP ==========
# ZIP 包内包含: full.md, content_list.json, model.json, middle.json 等
```

### 5.5 Token 申请

访问 **https://mineru.net/apiManage/docs** 注册账号后申请 API Token。

---

## 6. 与 LangExtract 的集成架构

```
原始文档（PDF / DOCx / 图片 / HTML）
          │
          ▼
   ┌──────────────────┐
   │      MinerU      │  ← 文档解析 + 布局分析 + 内容分块
   │ Precision Extract │
   │      API         │
   └──────────────────┘
          │
          ▼
   输出：ZIP 包
   ├── full.md           ← 完整 Markdown（可直接作为 LangExtract 输入）
   ├── content_list.json ← 扁平化内容列表（按阅读顺序）
   ├── model.json        ← 推理结果（分类 + bbox）
   ├── middle.json       ← 完整层级结构（精准定位）
   └── content_list_v2.json
          │
          ▼
   ┌──────────────────┐
   │   LangExtract    │  ← 实体 / 属性抽取
   │    extract()     │
   └──────────────────┘
          │
          ▼
   输出：AnnotatedDocument
   └── Extraction (extraction_class, extraction_text, char_interval, attributes)
          │
          ▼
   知识图谱构建 / RAG 索引（Neo4j / ChromaDB）
```
