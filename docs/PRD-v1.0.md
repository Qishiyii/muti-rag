# 多模态 RAG 智能问答系统 · 产品需求文档（PRD）v1.0

> **文档定位**：面向产品、设计、研发、测试团队的完整产品需求说明
> **更新日期**：2026-04-24
> **状态**：🟢 v1.0 发布版
> **负责人**：产品团队
>
> **关联文档**：
> - [`Backend-Architecture-v0.1.md`](./Backend-Architecture-v0.1.md) — 后端服务架构 + API 规范
> - [`Frontend-Prototype-v0.1.md`](./Frontend-Prototype-v0.1.md) — 前端原型 + 设计系统
> - [`AgenticRAG - v1.0.md`](./AgenticRAG%20-%20v1.0.md) — Agentic-RAG 问答规范
> - [`BridgePipeline - v1.0.md`](./BridgePipeline%20-%20v1.0.md) — 实体抽取数据规范
> - [`MinerU - v0.1.md`](./MinerU%20-%20v0.1.md) — 文档解析规范
> - [`LangExtract - SPECv0.1.md`](./LangExtract%20-%20SPECv0.1.md) — 实体抽取引擎规范

---

## 修订历史

| 版本 | 日期 | 修订内容 | 作者 |
|------|------|---------|------|
| v1.0 | 2026-04-24 | 首版发布，覆盖 5 大模块需求 | 产品团队 |

---

## 目录

- [1. 项目概述](#1-项目概述)
- [2. 产品流程](#2-产品流程)
- [3. 关键页面与模块清单](#3-关键页面与模块清单)
- [4. 核心功能交互逻辑](#4-核心功能交互逻辑)
- [5. UI 设计规范](#5-ui-设计规范)
- [6. 非功能性需求](#6-非功能性需求)
- [7. 发布计划与里程碑](#7-发布计划与里程碑)
- [8. 成功度量指标](#8-成功度量指标)
- [9. 附录](#9-附录)

---

## 1. 项目概述

### 1.1 产品背景

企业和研究机构每天产生、接收和归档大量非结构化文档：PDF 报告、DOCx 合同、PPT 演示、扫描图片、HTML 网页。这些文档包含关键业务知识，但获取其中信息的主要方式仍然是**人工阅读 + 关键词搜索**，效率低、易遗漏、难以跨文档关联。

传统搜索引擎只能命中关键词；传统 RAG 系统缺乏对**文档布局（表格、图片、位置）**和**实体关系**的理解，回答质量不稳定、源证溯困难。

本项目基于已验证的组件链路（**MinerU + Bridge Pipeline + LangExtract + Agentic-RAG**）构建一个**多模态 RAG 智能问答系统**，通过高精度文档解析 + 知识图谱抽取 + Agent 编排问答，为企业和个人提供"**上传即可问、问必带证据**"的知识管理能力。

### 1.2 核心目标

| 目标类型 | 具体目标 | 可衡量指标 |
|---------|---------|-----------|
| **业务目标** | 让用户从上传文档到获得有依据的回答 ≤ 3 分钟 | 端到端 TTI（Time to Insight）P50 ≤ 180s |
| **产品目标** | 每个回答都可溯源到原文档的**具体页、具体段、具体 bbox** | 源引用覆盖率 ≥ 95% |
| **体验目标** | 等待不焦虑——每一步都有具象进度反馈 | 用户主观"等待体验"评分 ≥ 4.2/5 |
| **工程目标** | 前后端解耦、异步 Pipeline、流式 SSE、可观测 | P99 查询延迟 ≤ 4s；SSE 断线重连 ≤ 3s |

### 1.3 业务痛点

| # | 痛点 | 现状 | 本产品解法 |
|---|------|------|-----------|
| P1 | 文档格式异构，提取困难 | 不同工具处理不同格式，表格/公式/扫描件丢失严重 | MinerU 统一解析 PDF/DOCx/PPT/HTML/图片，保留 bbox + 层级 |
| P2 | 知识散落，无法结构化 | 同一实体（公司/人物/地点）在不同文档中无法关联 | LangExtract 抽取 + Bridge Pipeline 合并布局 → 可索引的实体网络 |
| P3 | 问答无据可查 | LLM 直接回答易幻觉，用户不敢信任 | 答案必须绑定源 `document_id + page_idx + pixel_bbox + score` |
| P4 | 等待体验黑盒 | 传统批处理"点了之后没反馈"，用户焦虑 | SSE 流式：4 stage 状态 + Agent 节点切换 + token 流 |
| P5 | 跨文档推理能力弱 | 只能按文档独立问答，无法"在所有财报中找 CEO 变动" | 全库 FAISS 向量索引 + 多文档范围 QA |
| P6 | 可视化能力缺失 | 只能看文本结果，无法看到实体间关系 | 知识图谱（D3 力导向）+ PDF bbox 高亮联动 |

### 1.4 目标用户群体

#### 1.4.1 用户画像

| 用户类型 | 画像 | 核心场景 | 优先级 |
|---------|------|---------|--------|
| **知识工作者**（咨询顾问、分析师、律师） | 每天阅读 20+ 份行业报告 / 合同 / 论文，需要快速抽取关键信息 | 上传报告库 → 快速问答 + 引用证据 | P0 |
| **研究人员**（学术、技术研究） | 需要在大量论文中建立知识关联，追踪人物、机构、年代、概念 | 上传论文集 → 知识图谱浏览 + 跨文档问答 | P0 |
| **企业合规/风控** | 处理合同、法规、审计报告，需要精确引用条款 | 上传法规库 → 问答 + bbox 精确定位条款 | P1 |
| **技术文档维护者** | 维护产品手册、API 文档、运维 SOP | 上传文档库 → 内部问答系统 | P1 |
| **学生/自学者** | 阅读教材、论文、课件 | 上传教材 → 概念问答 + 知识地图 | P2 |

#### 1.4.2 用户能力假设

- 熟悉桌面 Web 应用（浏览器、拖拽、快捷键）
- 基本英文阅读能力（界面支持中英双语，但部分技术术语保留英文）
- **不**要求用户懂 RAG / 向量检索 / 知识图谱等技术概念
- **不**要求用户具备编程能力

### 1.5 核心场景

#### 场景一：研究报告智能解读（知识工作者）

> **Amy**，某咨询公司高级分析师。周一早上收到 5 份某行业年度报告共 300 页，周三下午要给客户做汇报。

**传统方式**：人工快读 + 摘抄关键数据 → 耗时 1~2 天，易遗漏。

**本产品方式**：
1. Amy 打开系统，拖 5 份 PDF 到文档库
2. 系统自动解析（MinerU 识别表格 + 图表 + 正文）并抽取实体（公司、高管、财务年份、市场数据）
3. 3~5 分钟后 5 份文档状态全部变为 `indexed`
4. Amy 进入 QA，问 "2023 年该行业前五名公司的营收增长率对比"
5. 系统实时展示检索过程，1 秒内出答案 + 5 个源引用徽章
6. Amy 点击源引用徽章 → 自动跳到对应 PDF 页、高亮对应数字所在的表格单元格
7. Amy 验证无误后复制答案到汇报材料

**产品价值**：2 天工作 → 30 分钟，且每个数字都有原文依据。

#### 场景二：论文知识图谱构建（研究人员）

> **李教授**，研究团队需要快速梳理近五年 AI 领域 50 篇重要论文中的人物、机构、技术演进关系。

**本产品方式**：
1. 批量上传 50 篇论文 PDF
2. 进入知识图谱页，选择"全部文档 + PERSON + COMPANY 实体类型"
3. 系统生成力导向图，可视化展示作者之间的合作关系、机构关系
4. 点击某个节点（如"Yoshua Bengio"）→ 弹出详情 + "在哪些论文中出现"列表
5. 点击具体论文 → 跳转 PDF，高亮该作者出现的位置
6. 继续问答："哪些论文同时被 Bengio 和 LeCun 引用？"

**产品价值**：从"人工翻 50 篇"到"交互式探索知识网络"。

#### 场景三：合同条款精确查询（企业合规）

> **张律师**，收到一份 100 页合同，客户急问某条具体条款。

**本产品方式**：
1. 上传合同
2. 等待 2 分钟索引完成
3. 问 "合同中关于数据保护的条款有哪些？第几条？"
4. 系统给出答案 + 条款编号 + 具体页码的源引用
5. 点击源引用 → 跳到 PDF 第 47 页，bbox 高亮出具体段落

**产品价值**：从"人工翻 100 页"到"秒级定位 + 精确引用"。

### 1.6 价值主张

**一句话定位**：「**上传即可问，问必带证据**」的企业知识问答系统。

**三大差异化**：
1. **布局感知**：不是把 PDF 转成纯文本，而是保留页、段、bbox 的层级结构
2. **证据可追溯**：每个答案都能点击回跳到原文高亮位置
3. **流式透明**：每一步 Agent 做什么、找到什么、在生成什么，用户全程可见

---

## 2. 产品流程

### 2.1 主线用户旅程（Happy Path）

```
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 1: 入口            阶段 2: 上传         阶段 3: 索引            │
│  ─────────            ─────────          ─────────                  │
│  打开系统 →           拖拽 PDF →          自动 4-stage 流水线       │
│  看到文档库           配置选项（可选）      SSE 实时进度              │
└────────────────────────────────────┬────────────────────────────────┘
                                       │
┌────────────────────────────────────▼────────────────────────────────┐
│  阶段 4: 验证            阶段 5: 问答         阶段 6: 溯源            │
│  ─────────            ─────────          ─────────                  │
│  进入文档详情 →        新建 QA 会话 →       点击源引用徽章 →          │
│  看 PDF + bbox 高亮    流式回答 + 源列表    自动跳 PDF 页 + pulse 高亮│
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 端到端详细流程

#### Step 1：入口（0s）
- 用户打开 `https://app.example.com`
- 默认跳转 `/documents` 文档库页
- 如果 localStorage 无会话，显示登录页（登录由后续迭代提供；当前原型跳过）

#### Step 2：上传（0s - 10s）
- **触发**：用户拖拽 PDF 到页面任意位置，或点击"上传"按钮
- **前端行为**：
  1. 展示文件列表预览（文件名、大小、类型）
  2. 可选项配置（默认值即可）：
     - 语言：中文/英文/日文（默认中文）
     - 模型：`pipeline`（快）/`vlm`（精）/`MinerU-HTML`
     - 启用表格识别：✅
     - 启用公式识别：✅
     - OCR 模式：仅扫描件启用
  3. 点击"开始上传"或拖拽后自动上传
  4. `POST /api/v1/documents` 发起 multipart 请求
  5. 上传进度条展示（0 → 100%）
- **后端行为**：
  1. 接收文件，计算 SHA-256
  2. 查重：同租户同 SHA 已存在 → 返回已有 `document_id`（幂等）
  3. 存 OSS：`s3://muti-rag/raw/{id}/origin.{ext}`
  4. 写 `documents` 表，`status=created`
  5. 触发 Celery 任务 `parse`
  6. 返回 202 + `document_id` + `pipeline.task_id`
- **用户可见**：
  - Toast："报告.pdf 上传成功，正在解析"
  - 文档库列表顶部出现新行，状态徽章为 `created`

#### Step 3：索引流水线（10s - 3min）
**4-Stage 异步 Pipeline**，每阶段前端通过 SSE 实时接收进度：

| Stage | 动作 | 典型耗时 | 前端展示 |
|-------|------|---------|---------|
| **parse** | MinerU 解析文档为 `layout.json` + `full.md` | 30s - 2min | 状态条 `parsing` + 进度 `N / total pages` |
| **extract** | LangExtract 从 Markdown 抽取实体（COMPANY/PERSON/LOCATION/YEAR） | 10s - 30s | 状态条 `extracting` + `chunks_done / chunks_total` |
| **bridge** | Bridge Pipeline 合并 layout 信息，给每个实体注入 `page_idx`/`pixel_bbox` | <5s | 状态条 `bridged` |
| **index** | 实体向量化后写入 FAISS + PostgreSQL | <5s | 状态条 `indexed`（✅ 绿色） |

**SSE 事件流**：
```
event: stage_started    data: {"stage":"parse"}
event: stage_progress   data: {"stage":"parse","progress":{"extracted_pages":12,"total_pages":42}}
event: stage_completed  data: {"stage":"parse","artifacts":{...}}
event: stage_started    data: {"stage":"extract"}
...
event: pipeline_done    data: {"document_id":"...","status":"indexed"}
```

**失败处理**：
- 可重试错误（MinerU 5xx / 网络抖动）→ 后端 Celery 自动指数退避重试
- 不可重试错误（文件损坏 / 格式不支持）→ `state=failed` + `error_message`
- 前端在失败 stage 展示 Retry 按钮（`POST /pipeline/tasks/{id}/retry`）

#### Step 4：进入文档详情（3min+）
- **触发**：用户点击文档库中状态为 `indexed` 的行
- **路由**：`/documents/:id`
- **默认 Tab**：`Overview`，展示元数据统计
- **Tab 切换**：
  - **PDF Viewer**：三栏布局
    - 左：页面缩略图（pdfjs-dist 懒加载）
    - 中：PDF 单页 + `BBoxOverlay` 实体高亮层
    - 右：当前页实体列表（按类型过滤）
  - **Markdown**：`GET /documents/{id}/markdown` 渲染
  - **Extractions**：全文档实体表格，可按类型、页、关键词过滤，支持导出（CSV / JSONL / GraphML）
  - **Pipeline**：竖向时间轴展示 4 stage 详细状态 + artifacts 下载

#### Step 5：发起 QA 问答
- **入口 A**：详情页右上角"去问答"按钮 → 预填 `document_ids=[当前文档]`
- **入口 B**：侧边栏 QA 菜单 → `/qa` 新建会话
- **操作**：
  1. 首次进入创建会话：`POST /api/v1/qa/sessions`，返回 `session_id`
  2. 三栏布局：左侧会话列表、中间消息区、右侧上下文面板
  3. ChatComposer（底部）：
     - 自动扩展 textarea
     - "限定文档范围"多选 chip
     - ⌘Enter 发送
  4. 用户输入问题，按发送
  5. 前端发起 `POST /qa/sessions/{id}/query/stream`（SSE）
- **流式渲染**（详见 §4.4）：
  - 用户消息立即显示
  - 助手消息从 `AgentStateBadge` 开始：
    - `thinking` → `retrieving (attempt 1/3)` → `grading` → `generating`
  - `generating` 阶段开始后，Markdown 内容逐字流入
  - `done` 事件到来后，底部浮现 Source 徽章列表

#### Step 6：源引用溯源
- **触发**：用户点击某个 Source 徽章 `[报告.pdf · p.15 · score 0.92]`
- **前端行为**：
  1. `navigate('/documents/{docId}?tab=pdf&page=15&highlight={extractionId}')`
  2. DocumentDetailPage 读取 URL 参数
  3. PDFViewer 自动跳到第 15 页
  4. BBoxOverlay 定位目标实体 + 触发 2.5s `pulse` 动画（蓝色脉冲）
- **返回机制**：
  - 浏览器后退按钮 → 返回 QA 会话，对话上下文保留
  - 或使用右上角"返回 QA"按钮

#### Step 7：继续深入
- 用户可以：
  - 继续多轮对话（上下文自动保留）
  - 点其他源引用跳不同页
  - 打开知识图谱 `/graph` 可视化实体网络
  - 返回文档库处理下一批文档

### 2.3 边界与异常流程

| 场景 | 行为 |
|------|------|
| **文件超过 200MB** | 上传前拦截，Toast 提示"单文件最大 200MB" |
| **MinerU 配额用尽**（每租户 1000 页/天） | 上传后立即 `failed`，提示"今日配额用尽，N 小时后恢复" |
| **格式不支持** | 上传前校验扩展名白名单，拦截并提示 |
| **解析失败（扫描件太模糊）** | `stage=parse, state=failed` + 建议"尝试启用 OCR 模式" |
| **FAISS 检索为空** | QA 直接跳过 `retrieve`，回答标注"未从知识库找到相关信息"，`retrieved=false` |
| **SSE 断线** | 3s 内自动重连；超过 3 次失败则降级轮询 `GET /pipeline` 或 `GET /messages` |
| **会话超时** | JWT 过期 → 前端收到 401 → Toast 提示 + 跳登录（原型阶段不实现） |
| **用户删除正在处理的文档** | 二次确认弹窗 → 级联取消 Celery 任务 + 清 OSS + 删 DB + 删 FAISS 向量 |

---

## 3. 关键页面与模块清单

### 3.1 模块总览

| # | 模块 | 路由前缀 | P0/P1/P2 | 核心价值 |
|---|------|---------|----------|---------|
| M1 | **文档管理** | `/documents` | P0 | 上传、查看、管理文档生命周期 |
| M2 | **文档详情** | `/documents/:id` | P0 | 查看解析结果、PDF、实体、Markdown |
| M3 | **Pipeline 监控** | `/documents/:id/pipeline` | P0 | 可视化异步流水线进度 |
| M4 | **QA 问答** | `/qa`, `/qa/:sessionId` | P0 | 核心价值交付点：流式智能问答 |
| M5 | **知识图谱** | `/graph` | P1 | 实体网络可视化探索 |
| M6 | **系统管理** | `/admin` | P1 | 配额、模型、健康状态管理 |
| M7 | **登录注册** | `/login` | P2 | 用户鉴权（原型阶段跳过） |
| M8 | **仪表盘** | `/dashboard` | P2 | 租户级数据总览 |

### 3.2 详细页面设计

#### M1. 文档库 DocumentsListPage (`/documents`)

**职责**：文档生命周期管理的唯一入口

**布局**（桌面）：
```
┌────────────────────────────────────────────────────────────┐
│ PageHeader: "文档库" [上传按钮] [筛选] [搜索]             │
├────────────────────────────────────────────────────────────┤
│ UploadDropzone (虚线框，拖拽区，永驻顶部)                 │
├────────────────────────────────────────────────────────────┤
│ Filters: [状态▾] [语言▾] [标签▾]           [重置]         │
├────────────────────────────────────────────────────────────┤
│ DocumentTable:                                              │
│ ┌────────┬──────────┬─────────┬──────┬─────────┬────────┐ │
│ │ 文件名 │ 状态     │ 页数    │ 大小 │ 上传时间│ 操作   │ │
│ ├────────┼──────────┼─────────┼──────┼─────────┼────────┤ │
│ │ ...    │ 🟢索引完成│ 42     │ 5MB  │ 2h ago  │ ⋮     │ │
│ │ ...    │ 🟡解析中 │ 预估28 │ 3MB  │ 3m ago  │ ⋮     │ │
│ │ ...    │ 🔴失败   │ -      │ 8MB  │ 1h ago  │ 重试  │ │
│ └────────┴──────────┴─────────┴──────┴─────────┴────────┘ │
│         [Prev] 1 2 3 ... [Next]                            │
└────────────────────────────────────────────────────────────┘
```

**关键组件**：
- `UploadDropzone`：4 种状态（idle / dragover / uploading / error）
- `StatusBadge`：7 种状态（created / parsing / parsed / extracting / bridged / indexed / failed）
- `DocumentTable`：虚拟滚动（`@tanstack/react-virtual`），大数据量场景流畅
- `EntityFilters`：多维度筛选

**核心交互**：
- 拖拽文件到**页面任意位置**均可触发上传（不仅 dropzone）
- 未完成索引的行**自动订阅 SSE**（每个文档一个连接，最多并发 5 个）
- 行级进度条实时更新
- 右键或"⋮"菜单：打开 / 重试 / 删除 / 重新索引
- 删除二次确认："此操作不可恢复，将删除原文件及所有派生数据"

**数据源**：
- `GET /api/v1/documents?status=&page=&page_size=`
- `POST /api/v1/documents`（multipart）
- `DELETE /api/v1/documents/{id}`
- `GET /api/v1/documents/{id}/events`（SSE）

---

#### M2. 文档详情 DocumentDetailPage (`/documents/:id`)

**职责**：单文档的全方位检视 + PDF 交互

**布局**：
```
┌────────────────────────────────────────────────────────────┐
│ Breadcrumb: 文档库 > 报告.pdf                              │
│ ┌─────────────────────────────────────────────────────┐    │
│ │ 📄 报告.pdf  🟢indexed  · 42 页 · 5MB               │    │
│ │ [去问答] [下载 Markdown] [重跑 Pipeline] [⋮]       │    │
│ └─────────────────────────────────────────────────────┘    │
│ Tabs: [Overview] [PDF Viewer] [Markdown] [Extractions]     │
│        [Pipeline]                                           │
├────────────────────────────────────────────────────────────┤
│                                                             │
│               Tab 内容区（根据选中切换）                    │
│                                                             │
└────────────────────────────────────────────────────────────┘
```

**5 个 Tabs 详细**：

**Tab 1 · Overview**：
- 基础信息卡：文件名、mime、大小、页数、语言、上传时间、标签
- 统计卡：总实体数、按类型分布饼图（公司 18 / 人物 42 / 地点 26 / 年份 12）
- Artifacts 下载链接：origin / markdown / layout / extractions

**Tab 2 · PDF Viewer**（三栏）：
```
┌──────┬────────────────────────────┬──────────────┐
│ 缩略 │                            │ 当前页实体   │
│ 图条 │       PDF 页面 + bbox       │ [筛选]       │
│ 懒加 │       高亮层                │ [实体列表]   │
│ 载   │                            │              │
└──────┴────────────────────────────┴──────────────┘
```
- 左：每页缩略图 120px 宽；当前页高亮蓝边框
- 中：canvas 渲染 PDF 单页 + `BBoxOverlay` SVG 叠加
  - hover bbox：柔和脉冲 + tooltip（实体类 + text + attributes）
  - 点击 bbox：右栏 `EntityDetailDrawer` 滑出
- 右：当前页实体 `EntityList`，点击任一实体 → 中间 bbox 高亮脉冲

**Tab 3 · Markdown**：
- `react-markdown` 渲染 `full.md`
- GFM 支持（表格、代码块、checkbox）
- 代码块 Shiki 高亮
- 顶部"复制 Markdown"按钮

**Tab 4 · Extractions**：
- 全文档实体表格：`extraction_class | text | page | block_type | attributes | alignment_status`
- 过滤器：类型 + 页码范围 + 关键词
- 导出按钮：CSV / JSONL / GraphML

**Tab 5 · Pipeline**：嵌入 M3 PipelineMonitorPage 组件

**数据源**：
- `GET /api/v1/documents/{id}`
- `GET /api/v1/documents/{id}/markdown`
- `GET /api/v1/documents/{id}/layout`
- `GET /api/v1/documents/{id}/extractions`
- `GET /api/v1/documents/{id}/pages/{page_idx}/highlights`
- `GET /api/v1/documents/{id}/extractions/export?format=...`

---

#### M3. Pipeline 监控 PipelineMonitorPage

**职责**：可视化 4-stage 异步流水线状态

**布局**（竖向时间轴）：
```
┌─────────────────────────────────────────┐
│ ● parse          ✅ done                │
│ │  42/42 pages · 1m23s                  │
│ │  [下载 layout.json] [下载 markdown]   │
│ │                                        │
│ ● extract         🔄 running             │
│ │  18/30 chunks · 12s elapsed           │
│ │  [日志] [取消]                         │
│ │                                        │
│ ○ bridge         ⏸ pending              │
│ │                                        │
│ ○ index          ⏸ pending              │
└─────────────────────────────────────────┘
```

**关键组件**：
- `StageTimeline`：4 stage 的连续时间轴
- 每 stage：stage 名 + 状态图标 + 进度 + 耗时 + artifacts 链接 + 操作按钮
- 失败 stage：红色叹号 + error message + Retry 按钮

**交互**：
- SSE 订阅 `/documents/{id}/events`，事件到达时实时更新对应 stage
- 进度百分比有过渡动画（从当前值平滑到新值）
- 点 Retry → `POST /pipeline/tasks/{task_id}/retry`
- 点 Cancel → `POST /pipeline/tasks/{task_id}/cancel`

---

#### M4. QA 问答 QASessionPage (`/qa`, `/qa/:sessionId`)

**职责**：核心价值交付页 — 流式智能问答

**布局**（桌面三栏）：
```
┌────────┬─────────────────────────────────┬────────────────┐
│ 会话列 │                                 │ 上下文面板     │
│ 表     │   消息区（Message List）         │ (可折叠)       │
│        │   ┌─────────────────────────┐   │                │
│ [+新建]│   │ 👤 用户问题              │   │ 📎 检索源列表  │
│        │   └─────────────────────────┘   │ 📊 Trace 详情  │
│ ─────  │   ┌─────────────────────────┐   │ 📈 Token 消耗  │
│ 今天   │   │ 🤖 [AgentStateBadge]    │   │                │
│ · 会话1│   │    Markdown 答案...      │   │                │
│ · 会话2│   │    [Source][Source]...  │   │                │
│        │   └─────────────────────────┘   │                │
│ 昨天   │                                 │                │
│ · 会话3│                                 │                │
│        ├─────────────────────────────────┤                │
│        │ ChatComposer                    │                │
│        │ [限定文档范围 chips]            │                │
│        │ [textarea__________________]    │                │
│        │                    [⌘Enter 发送]│                │
└────────┴─────────────────────────────────┴────────────────┘
```

**核心组件**：
- `SessionSidebar`：按"今天 / 昨天 / 本周 / 更早"分组的会话列表
- `MessageList`：虚拟滚动，支持回到顶部按钮
- `MessageBubble`：4 种变体（user / assistant-thinking / assistant-streaming / assistant-done）
- `AgentStateBadge`：6 种状态（见 §4.4）
- `ChatComposer`：自动扩展 textarea + 文档范围选择 + 发送按钮
- `SourceCitation`：源引用徽章，点击跳 PDF
- `ContextPanel`（右侧）：显示 `retrieval_context`、`trace`、`usage`

**交互流程**：详见 §4.4

**数据源**：
- `POST /api/v1/qa/sessions`
- `GET /api/v1/qa/sessions/{id}/messages`
- `POST /api/v1/qa/sessions/{id}/query/stream`（SSE POST）
- `POST /api/v1/qa/feedback`
- `DELETE /api/v1/qa/sessions/{id}`

---

#### M5. 知识图谱 GraphPage (`/graph`)

**职责**：实体网络可视化探索

**布局**：
```
┌────────────────────────────────────────────────────────────┐
│ GraphToolbar:                                               │
│ [文档范围 ▾] [实体类型 ✓公司 ✓人物 ✓地点 ✓年份]            │
│ [布局: force|radial|tree ▾] [导出▾] [重置视图]             │
├────────────────────────────────────────────────────────────┤
│                                                             │
│        🟢─────🔵                                            │
│       /  \   /  \                                           │
│      🟢   🔵   🟠                                           │
│       \  /   \  /                                           │
│        🟢─────🟣                                            │
│                                                             │
│        （D3 力导向图 + drag + zoom）                        │
│                                                             │
├────────────────────────────────────────────────────────────┤
│ Legend: ● 公司 ● 人物 ● 地点 ● 年份                         │
└────────────────────────────────────────────────────────────┘
```

**关键组件**：
- `ForceGraph`：D3 力导向图（迁移自 legacy `index.html`，保留 drag / zoom / tooltip）
- `NodeDetailPopover`：点击节点弹出
  - 实体名 + 类型徽章
  - attributes 键值对
  - "在 N 个文档中出现"列表
  - "Show in PDF" 按钮 → 跳转文档详情页

**交互**：
- 拖拽节点重新布局
- 滚轮缩放 + 双指缩放
- 点击节点 → 弹出详情
- 点击空白 → 关闭弹层
- 双击节点 → 以该节点为中心的 ego network

---

#### M6. 系统管理 AdminPage (`/admin`)

**职责**：运维视角的系统状态展示

**布局**（Tab 式）：
- **Health**：各服务的连通性状态灯（DB / Redis / OSS / MinerU / DeepSeek）
- **Quota**：MinerU 今日配额进度条 + 历史曲线
- **Stats**：总文档数 / 总实体数 / FAISS 索引大小 / Celery 任务积压
- **Models**：当前 LLM + Embedding 模型展示 + 切换入口

---

## 4. 核心功能交互逻辑

### 4.1 文件上传交互

**状态机**：
```
idle → dragover → uploading(0-100%) → created → [SSE 接管] → parsing → ... → indexed
                                          ↓
                                        failed
```

**关键约束**：
- 单文件 ≤ 200MB，超限前端拦截
- 支持扩展名白名单：`.pdf` `.docx` `.pptx` `.html` `.png` `.jpg` `.jpeg` `.webp`
- **幂等**：同租户上传相同 SHA-256 文件 → 返回已有 `document_id`，不重复计费
- **并发**：单用户最多 5 个同时上传
- **取消**：上传中支持取消（AbortController）

**反馈**：
- 上传中：蓝色进度条 + 百分比
- 成功：绿色勾 + Toast "上传成功，开始解析"
- 失败：红色叹号 + 具体错误（文件过大/格式不支持/网络失败/配额用尽）

### 4.2 Pipeline 进度 SSE 订阅

**时序**：
```
Client                                      Server
  │                                            │
  ├─── GET /documents/{id}/events ─────────────▶
  │<─── event: stage_started(parse) ────────── │
  │<─── event: stage_progress(parse 15/42) ── │
  │<─── event: stage_progress(parse 30/42) ── │
  │<─── event: stage_completed(parse) ─────── │
  │<─── event: stage_started(extract) ─────── │
  │<─── event: stage_completed(extract) ──── │
  │<─── event: stage_started(bridge) ──────── │
  │<─── event: stage_completed(bridge) ────── │
  │<─── event: stage_started(index) ──────── │
  │<─── event: stage_completed(index) ────── │
  │<─── event: pipeline_done ────────────────│
  │                (connection closed)        │
```

**前端处理**：
- `useSSE(documentId)` hook：内部管理 EventSource 生命周期
- **断线重连**：指数退避（1s → 2s → 4s → 8s，最多 3 次）
- **重连成功**：`GET /pipeline` 拉取最新完整状态，避免丢事件
- **组件卸载**：自动关闭 SSE 连接
- **并发上限**：全局最多 8 个 SSE 连接，超出则 LRU 淘汰最早的

### 4.3 PDF + bbox 高亮联动

**坐标换算**：
```typescript
// bbox-utils.ts
function pixelBboxToViewport(
  pixel_bbox: [number, number, number, number],
  page_size: [number, number],      // MinerU 原始页尺寸
  viewport_size: [number, number]   // PDF.js 渲染后尺寸
): [number, number, number, number] {
  const [x0, y0, x1, y1] = pixel_bbox;
  const [pw, ph] = page_size;
  const [vw, vh] = viewport_size;
  const sx = vw / pw, sy = vh / ph;
  return [x0 * sx, y0 * sy, x1 * sx, y1 * sy];
}
```

**BBoxOverlay 渲染**：
- SVG 层绝对定位于 PDF canvas 之上
- 每个 bbox 一个 `<rect>` + 半透明填充（实体色 + 15% alpha）
- border 颜色 = 实体色（100%）
- hover：border 变粗 + 阴影
- 点击：右栏 Drawer 滑出显示实体详情

**跳转 + pulse 动画**：
1. URL 变化 `?tab=pdf&page=15&highlight=ext_xxx`
2. `useEffect` 监听 `searchParams`
3. 调用 `pdfViewer.goToPage(15)` — 滚动到目标页
4. `setTimeout(300ms)` 等待渲染
5. 调用 `bboxOverlay.pulse('ext_xxx')`
6. 目标 bbox 2.5s 内执行 CSS keyframe `bbox-pulse` 动画
7. 动画结束后恢复默认样式

### 4.4 QA 流式交互（核心）

**Agent 状态机**：
```
idle → thinking → ┌─ retrieving (可循环 1~3 次)
                  │      ↓
                  │    grading
                  │      ↓
                  │   ┌─ generating
                  │   │     ↓
                  │   │   done
                  │   │     ↓
                  │   │  [END]
                  │   └─ rewrite_question → retrieving (回到循环)
                  │
                  └─ generating (直接回答，无检索)
                        ↓
                      done
```

**前端 Reducer（伪代码）**：
```typescript
function reduceSSEEvent(msg, event) {
  switch (event.type) {
    case 'state':
      if (event.node === 'generate_query_or_respond') {
        msg.state = event.should_retrieve ? 'thinking' : 'generating';
      } else if (event.node === 'retrieve') {
        msg.state = 'retrieving';
        msg.retrieveAttempt = (msg.retrieveAttempt ?? 0) + 1;
        msg.sources = event.sources ?? [];
      } else if (event.node === 'grade_documents') {
        msg.state = 'grading';
      } else if (event.node === 'generate_answer') {
        msg.state = 'generating';
      } else if (event.node === 'rewrite_question') {
        msg.state = 'thinking';
      }
      break;
    case 'token':
      msg.partialAnswer += event.delta;
      break;
    case 'done':
      msg.state = 'done';
      msg.messageId = event.message_id;
      msg.sources = event.sources;   // 最终源列表（可能覆盖中间值）
      msg.usage = event.usage;
      break;
    case 'error':
      msg.state = 'error';
      msg.error = event.message;
      break;
  }
  return msg;
}
```

**UI 呈现细节**：

| State | 视觉 |
|-------|------|
| `thinking` | 3 个跳动的灰色小点，每点错开 200ms |
| `retrieving` | 放大镜图标 + "正在检索知识库... (第 1 次尝试)" + 旋转动画 |
| `grading` | 秤图标 + "评估检索结果相关性..." |
| `generating` | 🖊 光标图标 + partialAnswer 以 Markdown 逐字流入 |
| `done` | ✅ 绿色勾 + 答案完整显示 + 下方 Source 徽章从下往上淡入 |
| `error` | ❌ 红色叹号 + 错误信息 + 重试按钮 |

**性能优化**：
- partialAnswer 渲染：requestAnimationFrame 合并多个 token，避免每 token 都 rerender
- Markdown 组件：memoize，只有 content 变化才重渲染
- 代码块 Shiki 高亮：延迟到 `done` 后再高亮

### 4.5 源引用跳转交互

**源引用徽章设计**：
```
[📄 报告.pdf · p.15 · 0.92]
  ↑        ↑       ↑     ↑
  图标    文件名  页码  相关性分
```

**点击行为**：
```typescript
onClick={() => {
  // 记录返回路径
  const backTo = `/qa/${sessionId}`;
  // 跳转带 query param
  navigate(
    `/documents/${source.document_id}?tab=pdf&page=${source.page_idx}&highlight=${source.extraction_id}`,
    { state: { backTo } }
  );
}}
```

**DocumentDetailPage 响应**：
1. 解析 query params
2. 自动切换 tab 到 PDF Viewer
3. PDF 跳到目标页（带平滑滚动）
4. 等渲染完成后触发 BBoxOverlay pulse
5. 若 `state.backTo` 存在，显示"返回 QA"浮动按钮

### 4.6 知识图谱交互

**布局算法**：
- `force`（默认）：d3-force 力导向
- `radial`：以选中节点为圆心辐射
- `tree`：层级树（适合年份 + 人物的时间线）

**节点交互**：
- **单击**：弹出 `NodeDetailPopover`
  - 实体名 + 类型徽章
  - 属性键值对
  - 出现文档列表（N 个文档，每个可点）
  - "在 PDF 中查看" 按钮（如果属于单文档）
- **双击**：以该节点为中心，隐藏其他无关节点（ego network）
- **拖拽**：临时固定位置，释放后重新参与力模拟
- **右键**：复制实体名 / 导出子图

**边交互**：
- 鼠标 hover：tooltip 显示关系（如"共现于 5 份文档"）
- 点击：高亮该边及两端节点

**过滤**：
- 类型多选 checkbox → 实时过滤节点
- 文档多选 chip → 限定节点来源
- 过滤变化时用 200ms 过渡动画，非闪现

---

## 5. UI 设计规范

### 5.1 设计原则

1. **克制优先**：只用一种主色（蓝）+ 一组实体语义色（4 色），避免花哨
2. **信息分层清晰**：用字号、字重、留白、阴影建立视觉层级，不依赖彩色
3. **即时反馈**：每个用户操作 ≤100ms 必须有视觉反馈
4. **动画短促**：默认 200ms，最长不超过 360ms
5. **可访问性**：WCAG AA 对比度（4.5:1 以上），键盘导航完整
6. **一致性**：同类元素用同种视觉，跨页统一

### 5.2 配色方案

#### 5.2.1 品牌色（主色）

| 用途 | 颜色 | Token | 备注 |
|------|------|-------|------|
| Primary（按钮、链接、焦点）| `#2196F3` | `--color-primary` | 延续 Bridge Pipeline 原配色 |
| Primary Hover | `#1976D2` | - | 主色加深 10% |
| Primary FG（主色上文字）| `#FFFFFF` | `--color-primary-fg` | - |

#### 5.2.2 语义色（状态）

| 用途 | 颜色 | Token |
|------|------|-------|
| 成功（indexed / done） | `#22C55E` | `--color-success` |
| 警告（pending / retry）| `#F59E0B` | `--color-warning` |
| 危险（failed / delete）| `#EF4444` | `--color-danger` |
| 信息（info toast）| `#0EA5E9` | `--color-info` |

#### 5.2.3 实体语义色（对齐 Bridge Pipeline 规范）

| 实体类型 | 颜色 | Token |
|---------|------|-------|
| COMPANY 公司 | `#4CAF50` | `--color-entity-company` |
| PERSON 人物 | `#2196F3` | `--color-entity-person` |
| LOCATION 地点 | `#FF9800` | `--color-entity-location` |
| YEAR 年份 | `#9C27B0` | `--color-entity-year` |
| OTHER 其他 | `#607D8B` | `--color-entity-other` |

#### 5.2.4 中性色（亮色主题）

| 用途 | 颜色 | Token |
|------|------|-------|
| 页面背景 | `#FFFFFF` | `--color-bg` |
| 卡片/区块背景 | `#F5F5F7` | `--color-bg-muted` |
| 边框 | `#E5E7EB` | `--color-border` |
| 主文字 | `#0A0A0B` | `--color-fg` |
| 次要文字 | `#6B7280` | `--color-fg-muted` |

#### 5.2.5 中性色（深色主题）

| 用途 | 颜色 | Token |
|------|------|-------|
| 页面背景 | `#0A0A0B` | `--color-bg` |
| 卡片/区块背景 | `#18181B` | `--color-bg-muted` |
| 边框 | `#27272A` | `--color-border` |
| 主文字 | `#FAFAFA` | `--color-fg` |
| 次要文字 | `#A1A1AA` | `--color-fg-muted` |

### 5.3 布局系统

#### 5.3.1 栅格

- **基础单位**：4pt 网格
- **间距 token**：4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 px
- **容器最大宽度**：`max-w-7xl`（1280px），左右内边距 32px

#### 5.3.2 AppShell 尺寸

| 元素 | 尺寸 |
|------|------|
| Topbar 高度 | 56px |
| Sidebar 展开宽度 | 224px |
| Sidebar 折叠宽度 | 64px |
| 主内容区左右 padding | 32px |
| 主内容区上下 padding | 24px |

#### 5.3.3 字体

| 元素 | 字号 | 字重 | 行高 |
|------|------|------|------|
| 页面标题 H1 | 28px | 600 | 1.3 |
| 区块标题 H2 | 20px | 600 | 1.4 |
| 卡片标题 H3 | 16px | 600 | 1.5 |
| 正文 Body | 14px | 400 | 1.6 |
| 辅助文字 Caption | 13px | 400 | 1.5 |
| 小提示 Micro | 11px | 500 | 1.4 |

**字体栈**：
```
"Inter", "PingFang SC", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif
```

**数字对齐**：表格/统计卡的数字使用 `font-feature-settings: "tnum"` 等宽数字。

#### 5.3.4 圆角

| 元素 | 圆角 |
|------|------|
| 按钮、Input、Badge | 6px (`--radius`) |
| 卡片、对话框 | 12px (`--radius-lg`) |
| 头像、圆形图标 | 50% |
| 输入框 chip | 4px (`--radius-sm`) |

#### 5.3.5 阴影（亮色主题）

| 层级 | 阴影 | 用途 |
|------|------|------|
| `shadow-sm` | `0 1px 2px 0 rgba(0,0,0,0.05)` | 卡片默认 |
| `shadow` | `0 4px 12px -2px rgba(0,0,0,0.08)` | 卡片 hover / 弹层 |
| `shadow-lg` | `0 16px 32px -8px rgba(0,0,0,0.12)` | Dialog / Modal |

**深色主题**：阴影改为 `rgba(0,0,0,0.3)` 以上，保持层次感。

### 5.4 响应式策略

#### 5.4.1 断点

| 断点 | 宽度 | Tailwind 别名 |
|------|------|---------------|
| mobile | <640px | 默认 |
| tablet | 640-1024px | `sm` / `md` |
| desktop | 1024-1440px | `lg` |
| wide | ≥1440px | `xl` / `2xl` |

#### 5.4.2 各断点布局调整

| 页面 | mobile | tablet | desktop | wide |
|------|--------|--------|---------|------|
| AppShell | 显示"请用桌面版"横幅 | Sidebar 折叠仅图标 | 默认 | Sidebar 永展开 |
| DocumentsList | 只读列表（禁上传） | 表格隐藏"大小"列 | 默认 | - |
| DocumentDetail PDF Tab | 单列堆叠 | 两栏（PDF + 实体） | 三栏 320/1fr/360 | 三栏 360/1fr/400 |
| QA Session | 单栏 | 两栏（去掉右栏 ContextPanel） | 三栏 | 消息区 max-w-[760px] 居中 |
| Graph | 隐藏工具栏次要选项 | 默认 | 默认 | - |

#### 5.4.3 触控适配

- 按钮最小点击区域：44×44px（移动端必须）
- 长按替代右键菜单
- 滑动手势：侧边栏开关 / 消息列表左滑显示操作

### 5.5 组件样式规范

#### 5.5.1 按钮 Button

| 变体 | 背景 | 文字 | 边框 | 用途 |
|------|------|------|------|------|
| Primary | `var(--color-primary)` | 白 | 无 | 主操作（上传、发送） |
| Secondary | 透明 | `var(--color-fg)` | 1px border | 次操作 |
| Ghost | 透明 | `var(--color-fg)` | 无 | 表格行内操作 |
| Destructive | `var(--color-danger)` | 白 | 无 | 删除 |

**尺寸**：
- `sm`：高度 28px，水平内边距 10px，字号 13px
- `md`（默认）：高度 36px，水平内边距 14px，字号 14px
- `lg`：高度 44px，水平内边距 18px，字号 15px

**状态**：
- hover：亮度 +8%（Primary 变 `#1976D2`）
- active：亮度 -8%
- focus：2px 外描边 `var(--color-primary)`（键盘可见）
- disabled：opacity 40% + cursor not-allowed

#### 5.5.2 状态徽章 StatusBadge

| 状态 | 背景 | 文字 | 图标 |
|------|------|------|------|
| created | `#F3F4F6` | `#374151` | ⚪ 灰圆点 |
| parsing | `#FEF3C7` | `#92400E` | 🟡 黄圆点 + 脉冲 |
| parsed | `#DBEAFE` | `#1E40AF` | 🔵 蓝圆点 |
| extracting | `#FEF3C7` | `#92400E` | 🟡 脉冲 |
| bridged | `#DBEAFE` | `#1E40AF` | 🔵 |
| indexed | `#D1FAE5` | `#065F46` | 🟢 勾 |
| failed | `#FEE2E2` | `#991B1B` | 🔴 叹号 |

**规格**：高 24px，圆角 12px（全圆），水平内边距 10px，字号 12px，字重 500。

#### 5.5.3 实体徽章 EntityChip

```
┌────────────────────┐
│ ● COMPANY Apple    │  ← 背景 = 实体色 8% alpha，边框 = 实体色 40%
└────────────────────┘
   ↑ 圆点 = 实体色 100%
```

**规格**：
- 高度：sm 22px / md 26px / lg 30px
- 圆角：4px
- 字体：12px / 13px / 14px

#### 5.5.4 卡片 Card

- 背景：`var(--color-bg)`
- 边框：1px solid `var(--color-border)` OR 无边框 + `shadow-sm`
- 圆角：12px
- 内边距：24px（默认）/ 16px（紧凑）
- hover：shadow 加深

#### 5.5.5 输入框 Input / Textarea

- 边框：1px `var(--color-border)`
- 圆角：6px
- 内边距：10px 14px
- 字号：14px
- focus：边框色变 `var(--color-primary)` + 外描边 2px alpha 20%
- placeholder：`var(--color-fg-muted)`
- disabled：背景 `var(--color-bg-muted)` + opacity 60%

#### 5.5.6 进度条 Progress

- 轨道：`var(--color-bg-muted)`，高 6px，圆角 3px
- 填充：`var(--color-primary)`，圆角 3px，过渡 200ms
- 进度 100% 时变 `var(--color-success)`

#### 5.5.7 Toast 通知

- 位置：右下角
- 宽度：320-400px
- 出现：从右侧滑入 + 淡入（240ms）
- 停留：默认 4s，hover 暂停计时
- 消失：向右淡出

#### 5.5.8 对话框 Dialog

- 遮罩：`rgba(0,0,0,0.4)`（亮）/ `rgba(0,0,0,0.7)`（深）
- 宽度：sm 400px / md 560px / lg 720px
- 圆角：12px
- 阴影：`shadow-lg`
- 动画：遮罩淡入 + 内容缩放（scale 0.96→1）200ms

### 5.6 动效规范

| 类型 | 时长 | 曲线 | 用途 |
|------|------|------|------|
| 即时反馈 | 120ms | `ease-out` | hover / active / focus |
| 默认过渡 | 200ms | `cubic-bezier(0.16, 1, 0.3, 1)` | 大部分状态切换 |
| 页面转场 | 280ms | `ease-in-out` | 路由切换淡入淡出 |
| 强调动画 | 360ms | `cubic-bezier(0.16, 1, 0.3, 1)` | Drawer 滑入、Dialog 缩放 |
| bbox pulse | 2500ms | linear | 源引用高亮脉冲 |

**不用动画的场景**：
- 数据表格行切换（直接渲染，避免拖沓）
- QA token 流入（依赖内容逐字入场，不额外动画）

**减少动画（`prefers-reduced-motion`）**：
- 所有非必要动画缩短到 ≤100ms 或禁用

### 5.7 图标规范

- 统一使用 **Lucide React**
- 默认尺寸 16px（inline）/ 20px（按钮内）/ 24px（页面标题旁）
- 线宽 1.5px
- 颜色跟随父元素 `currentColor`

### 5.8 空态 / 加载 / 错误

| 场景 | 设计 |
|------|------|
| 空态（无文档） | 居中插画 + 提示文字 + 主操作按钮（"上传第一个文档"） |
| 加载（首次） | 骨架屏（`LoadingSkeleton`），形状接近最终内容 |
| 加载（后续） | 局部 Spinner + 半透明遮罩 |
| 错误 | 居中图标 + 错误描述 + Retry 按钮 + 技术详情可展开 |

---

## 6. 非功能性需求

### 6.1 性能指标

| 指标 | 目标 |
|------|------|
| 首屏 FCP | ≤ 1.2s（桌面，4G 网络） |
| TTI | ≤ 1.8s |
| 路由切换 | ≤ 150ms |
| PDF 首页渲染 | ≤ 1s |
| QA P50 端到端延迟 | ≤ 2s |
| QA P99 延迟 | ≤ 4s |
| SSE 首包延迟 | ≤ 500ms |
| 文档列表 100 行滚动帧率 | ≥ 58 fps |

### 6.2 可用性

- **可用性 SLA**：99.5%（每月停机 ≤ 3.6 小时）
- **SSE 断线重连**：3s 内自动重连
- **错误恢复**：所有可重试错误 Celery 自动指数退避重试

### 6.3 安全

- 前端：XSS 防护（React 默认 + DOMPurify）、CSRF 防护（SameSite cookie）
- 文件上传：类型白名单 + 病毒扫描（后端）+ 大小限制
- 数据隔离：多租户 `tenant_id` 贯穿所有查询
- 敏感数据：JWT 存 `httpOnly` cookie（迭代 5）；API 密钥不落地前端
- 审计日志：所有写操作记录 `user_id` + `request_id`

### 6.4 可访问性

- WCAG 2.1 Level AA
- 键盘导航完整（Tab / Shift+Tab / Enter / Esc）
- 对比度 ≥ 4.5:1
- 语义化 HTML + ARIA 标签
- 屏幕阅读器测试（NVDA / VoiceOver）

### 6.5 兼容性

| 浏览器 | 最低版本 |
|--------|---------|
| Chrome | 最新 2 版本 |
| Safari | 16+ |
| Edge | 最新 2 版本 |
| Firefox | 115+ |
| 移动端 | iOS Safari 16+ / Chrome Android 最新 |

**不支持**：IE、Chrome < 100、Safari < 15

### 6.6 国际化

- 原型阶段：中文为主，部分技术术语保留英文
- 后续迭代：中英双语切换（`i18next`）

### 6.7 可观测性

- 前端错误：Sentry 上报
- 用户行为：关键事件打点（上传成功 / QA 发送 / 源引用点击）
- 性能：Web Vitals 上报
- 追踪 ID：每个请求前端生成 `X-Request-ID`，贯穿到后端日志

---

## 7. 发布计划与里程碑

### 7.1 里程碑

| 里程碑 | 日期 | 交付物 | 负责方 |
|--------|------|--------|--------|
| **M0：PRD 确认** | 2026-04-24 | 本文档 | 产品 |
| **M1：后端骨架** | 2026-05-08 | FastAPI 脚手架 + Documents + Indexing 同步版 | 后端 |
| **M2：前端骨架 + 设计稿** | 2026-05-08 | Vite+React 骨架 + Storybook + 所有页面空态 | 前端 |
| **M3：异步 Pipeline** | 2026-05-22 | Celery + Redis + 4-stage SSE | 后端 |
| **M4：核心联调（P0）** | 2026-06-05 | 文档库 + 详情 + Pipeline + QA 五页打通 | 前后端 |
| **M5：知识图谱 + Admin** | 2026-06-19 | P1 全功能 + FAISS 持久化 | 前后端 |
| **M6：性能与安全** | 2026-07-03 | 性能优化 + 鉴权 + 多租户 | 全员 |
| **M7：内测** | 2026-07-10 | 内部用户试用 + 反馈收集 | 产品 |
| **M8：公开测试版** | 2026-07-24 | 对外 beta 发布 | 全员 |

### 7.2 版本规划

| 版本 | 日期 | 范围 |
|------|------|------|
| v0.1 | M2 | 设计稿 + 骨架（不可用） |
| v0.2 | M4 | 端到端可用（内部） |
| v0.3 | M5 | 全功能（内测） |
| v1.0 | M8 | 公开 beta |

---

## 8. 成功度量指标

### 8.1 产品指标

| 维度 | 指标 | 目标 |
|------|------|------|
| **激活** | 上传第一份文档的用户占比 | ≥ 70% |
| **使用** | 上传后发起至少 1 次 QA 的占比 | ≥ 60% |
| **留存** | 次周留存率 | ≥ 40% |
| **深度** | 平均会话消息数 | ≥ 5 条 |
| **完整度** | 源引用点击率 | ≥ 30% |

### 8.2 质量指标

| 维度 | 指标 | 目标 |
|------|------|------|
| **解析成功率** | 上传文档成功索引的比例 | ≥ 95% |
| **答案质量** | 用户点赞率（👍 占 👍+👎） | ≥ 80% |
| **源准确性** | 源引用确实包含支撑答案信息的比例（人工抽检） | ≥ 90% |
| **幻觉率** | 明显编造答案的比例（人工抽检） | ≤ 3% |

### 8.3 体验指标

| 维度 | 指标 | 目标 |
|------|------|------|
| **NPS** | 净推荐值 | ≥ 30 |
| **主观等待体验** | 用户评分 | ≥ 4.2/5 |
| **系统稳定性** | 错误率 | ≤ 0.5% |

---

## 9. 附录

### 9.1 术语表

| 术语 | 解释 |
|------|------|
| **MinerU** | OpenDataLab 开发的高精度文档解析工具 |
| **LangExtract** | Google 开发的 LLM 驱动的实体抽取库 |
| **Bridge Pipeline** | 本项目自研，桥接 MinerU 布局信息与 LangExtract 实体抽取结果 |
| **Agentic-RAG** | 基于 LangGraph 的 Agent 编排问答系统 |
| **FAISS** | Facebook 开源的向量相似度检索库 |
| **bbox** | Bounding Box，矩形边界框 `[x0, y0, x1, y1]` |
| **Extraction** | 从文档抽取出的结构化实体 |
| **Pipeline Stage** | 异步流水线的一个阶段（parse/extract/bridge/index） |
| **SSE** | Server-Sent Events，服务端推送事件流 |
| **TTI** | Time to Insight，从上传到获得答案的总耗时 |

### 9.2 设计资产

- **设计语汇参考**：[Linear](https://linear.app/) / [Vercel Dashboard](https://vercel.com/dashboard) / [Notion](https://www.notion.so/)
- **字体**：[Inter](https://rsms.me/inter/) / [PingFang SC](https://en.wikipedia.org/wiki/PingFang)
- **图标库**：[Lucide Icons](https://lucide.dev/)
- **组件库**：[shadcn/ui](https://ui.shadcn.com/)

### 9.3 关联文档索引

| 文档 | 作用 |
|------|------|
| `Backend-Architecture-v0.1.md` | 后端服务架构与 API 规范（本 PRD 与之一一对应） |
| `Frontend-Prototype-v0.1.md` | 前端原型 + 设计系统（本 PRD 的实施说明） |
| `AgenticRAG - v1.0.md` | QA 问答响应格式规范（§4.4 依据） |
| `BridgePipeline - v1.0.md` | 实体数据格式规范（§5.2.3 实体色依据） |
| `MinerU - v0.1.md` | 文档解析能力与限制（§6.5 兼容性依据） |
| `LangExtract - SPECv0.1.md` | 实体抽取引擎规范 |

### 9.4 开放问题（待决策）

| # | 问题 | 状态 | 负责人 |
|---|------|------|--------|
| Q1 | 是否支持中文 OCR？MinerU 中文 OCR 精度是否满足需求？ | 待验证 | 后端 |
| Q2 | FAISS 索引容量上限？何时需要迁移到 Qdrant/Milvus？ | 预估 10 万文档 | 架构 |
| Q3 | 是否在 v1.0 支持文档共享（协作场景）？ | 倾向不支持 | 产品 |
| Q4 | QA 答案的反馈数据如何回流到模型？ | 迭代 7 后决定 | 算法 |
| Q5 | 是否提供 API SDK 给第三方集成？ | v2.0 考虑 | 产品 |

### 9.5 假设与约束

**假设**：
- 用户主要在桌面端使用（移动端非首要场景）
- 用户单次上传文档数 ≤ 20 份
- 单文档页数 ≤ 200 页（受 MinerU 限制）
- LLM API（DeepSeek）保持可用性 ≥ 99%

**约束**：
- MinerU 每账号 1000 页/天
- DeepSeek API 速率限制（按租户计费）
- 单文件最大 200MB
- 浏览器不支持 Safari 15 以下

---

**文档完**

> 本 PRD 是产品研发的单一真相来源（SSoT）。任何需求变更需发起 RFC 并更新此文档。
>
> 如有疑问请联系产品负责人。
