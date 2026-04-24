# Frontend Prototype 技术规格文档 v0.1

> 多模态 RAG 问答系统 · Web 前端原型实施计划
> 更新日期：2026-04-24
> 状态：🟡 设计阶段（仅设计稿 + 最小骨架交付）
> 关联文档：
> - [`Backend-Architecture-v0.1.md`](./Backend-Architecture-v0.1.md)
> - [`MinerU - v0.1.md`](./MinerU%20-%20v0.1.md)
> - [`LangExtract - SPECv0.1.md`](./LangExtract%20-%20SPECv0.1.md)
> - [`BridgePipeline - v1.0.md`](./BridgePipeline%20-%20v1.0.md)
> - [`AgenticRAG - v1.0.md`](./AgenticRAG%20-%20v1.0.md)

---

## 概述

本文档定义多模态 RAG 问答系统的**Web 前端原型架构、设计系统、页面清单、交互逻辑**。对齐 FastAPI 后端（Backend-Architecture-v0.1.md）提供的 5 大模块 REST + SSE 接口，用现代化 React SPA 技术栈重构 `web/` 模块，替换原有 Flask + 单文件 HTML 雏形。

**本次交付定位**：设计评审阶段 — 仅交付**设计稿 + 最小骨架**（路由 + Layout + 空页面 + Storybook 组件库），不接后端、不做 Mock、不实现业务逻辑。后端联调留待下一迭代，直连真实 FastAPI。

---

## 1. 技术栈

### 1.1 选型表

| 层 | 选型 | 版本 | 说明 |
|----|------|------|------|
| 构建 | **Vite 5** + **React 18** + **TypeScript 5** | latest | strict 模式、HMR 秒开 |
| 路由 | **React Router v6** | latest | 嵌套路由 + loader 模式 |
| 样式 | **Tailwind CSS v3** + **CSS Variables** | latest | 原子化 + Design Tokens |
| UI 基元 | **shadcn/ui**（Radix + Tailwind） | latest | 复制式组件，无厂商锁定 |
| 图标 | **Lucide React** | latest | shadcn 默认，线条克制 |
| 服务端状态 | **TanStack Query v5** | latest | 结构位，本阶段不启用 |
| 客户端状态 | **Zustand** + **Immer** | latest | 轻量、并发友好 |
| 表单 | **React Hook Form** + **Zod** | latest | 性能 + schema 共享 |
| HTTP | **ofetch** | latest | fetch 薄封装，bundle < 4KB |
| SSE | **@microsoft/fetch-event-source** | latest | 支持 POST body + 自定义 header |
| PDF 渲染 | **pdfjs-dist** | latest | npm 包，非 CDN |
| 图可视化 | **D3.js v7** + **d3-force** | latest | 迁移自 legacy `index.html` |
| Markdown | **react-markdown** + **remark-gfm** + **rehype-highlight** | latest | QA 消息 + 文档预览共用 |
| 动画 | **Framer Motion** | latest | 页面转场、token 流、bbox pulse |
| 通知 | **Sonner** | latest | shadcn 御用 toast |
| 命令面板 | **cmdk** | latest | ⌘K 预留 |
| 主题 | **next-themes** | latest | 深/浅主题，无闪烁 |
| 组件演示 | **Storybook 8** | latest | **本次核心交付物之一** |
| 代码规范 | **ESLint** + **Prettier** + **TS strict** | latest | 严格模式 |
| 包管理 | **pnpm** | latest | 硬链接、快 |

### 1.2 选型决策

| 决策 | 原因 |
|------|------|
| 用 Vite 而非 Next.js | 原型不需要 SSR/RSC；后端 FastAPI 已托管 API，无需 BFF |
| 用 React 而非 Vue/Svelte | shadcn 在 React 生态最成熟；与 TS 类型共享友好 |
| 用 Tailwind + shadcn 而非 MUI/Chakra | Linear/Vercel 同源审美；视觉克制不"组件库感" |
| 用 Zustand 而非 Redux | 服务端状态走 TanStack Query 后，客户端状态面非常薄 |
| 用 ofetch 而非 axios | 原生 fetch 生态 + 更小 bundle + interceptor 模式 |
| 用 `fetch-event-source` 而非原生 `EventSource` | 支持 POST body（QA stream 需要）+ 自定义 Authorization header |
| 不用 MSW | 用户选"直连真实 FastAPI"，避免维护 Mock 层 |

---

## 2. 本次交付范围

### 2.1 ✅ 包含

1. **脚手架**：pnpm + Vite + React + TS + Tailwind + shadcn/ui + ESLint + Prettier
2. **Design Tokens**：`styles/tokens.css` 颜色 / 字体 / 间距 / 阴影 / 动效 + 深浅主题
3. **AppShell**：Sidebar + Topbar + 路由骨架 + 主题切换
4. **所有页面的空态 / 骨架态 UI**（无数据，展示布局与设计语言）：
   - `/documents` 文档库
   - `/documents/:id` 文档详情（含 Tabs：Overview / PDF / Markdown / Extractions / Pipeline）
   - `/documents/:id/pipeline` Pipeline 监控
   - `/qa` / `/qa/:sessionId` QA 问答三栏
   - `/graph` 知识图谱
   - `/admin` Admin
5. **Storybook 展示 10 组核心业务组件设计**（详见 §8）
6. **API 层骨架**：`lib/http.ts` + 每个 `features/*/api.ts` + `types.ts`（签名 + 类型对齐后端 Pydantic schema，不实际调用）
7. **响应式断点**：桌面优先，平板折叠 Sidebar，移动端展示"请使用桌面"提示
8. **README / CLAUDE.md**：启动与开发指引

### 2.2 ❌ 不包含（后续迭代）

- 鉴权 / 登录页（用户明确跳过）
- MSW Mock 层
- 真实后端 API 调用实现（留结构位）
- SSE 事件流实际订阅
- PDF 实际渲染联动（Storybook 展示静态视觉）
- Playwright E2E

---

## 3. 目录结构

```
web/
├── .env.example                   # VITE_API_BASE_URL
├── .eslintrc.cjs
├── .prettierrc
├── index.html                     # Vite entry（替换 Flask template）
├── package.json
├── pnpm-lock.yaml
├── postcss.config.cjs
├── tailwind.config.ts
├── tsconfig.json
├── vite.config.ts
├── README.md                      # 启动指引
├── CLAUDE.md                      # 更新：pnpm + Vite 启动说明
├── .storybook/
│   ├── main.ts
│   └── preview.ts
├── legacy/                        # 老 Flask 实现归档，不运行
│   ├── app.py
│   ├── run.py
│   ├── start.sh
│   ├── templates/index.html
│   └── static/
├── public/
│   ├── pdf.worker.min.mjs         # pdfjs-dist worker
│   └── favicon.svg
└── src/
    ├── main.tsx                   # React root + Providers
    ├── App.tsx
    ├── router.tsx                 # React Router 配置
    ├── env.ts                     # Zod 校验 env
    │
    ├── app/
    │   ├── providers.tsx          # QueryClient + Theme + Toaster
    │   ├── query-client.ts
    │   └── theme.tsx
    │
    ├── pages/
    │   ├── documents/
    │   │   ├── DocumentsListPage.tsx
    │   │   └── DocumentDetailPage.tsx
    │   ├── pipeline/
    │   │   └── PipelineMonitorPage.tsx
    │   ├── qa/
    │   │   ├── QALayout.tsx
    │   │   └── QASessionPage.tsx
    │   ├── graph/
    │   │   └── GraphPage.tsx
    │   ├── admin/
    │   │   └── AdminPage.tsx
    │   └── errors/
    │       ├── NotFoundPage.tsx
    │       └── ErrorBoundary.tsx
    │
    ├── layouts/
    │   ├── AppShell.tsx
    │   ├── Sidebar.tsx
    │   └── Topbar.tsx
    │
    ├── features/                  # 业务域（本阶段仅 UI 组件 + api 签名）
    │   ├── documents/
    │   │   ├── api.ts             # 函数签名，不实现
    │   │   ├── types.ts
    │   │   ├── DocumentTable.tsx  # 空态骨架
    │   │   ├── StatusBadge.tsx    # ★ Storybook
    │   │   └── UploadDropzone.tsx
    │   ├── pipeline/
    │   │   ├── api.ts
    │   │   ├── types.ts
    │   │   └── StageTimeline.tsx  # ★ Storybook
    │   ├── pdf/
    │   │   ├── PDFViewer.tsx      # 占位
    │   │   ├── BBoxOverlay.tsx    # ★ Storybook
    │   │   └── bbox-utils.ts
    │   ├── extractions/
    │   │   ├── api.ts
    │   │   ├── types.ts
    │   │   ├── EntityChip.tsx     # ★ Storybook
    │   │   ├── EntityList.tsx
    │   │   └── EntityDetailDrawer.tsx
    │   ├── qa/
    │   │   ├── api.ts
    │   │   ├── types.ts
    │   │   ├── MessageBubble.tsx  # ★ Storybook
    │   │   ├── AgentStateBadge.tsx# ★ Storybook
    │   │   ├── SourceCitation.tsx # ★ Storybook
    │   │   ├── ChatComposer.tsx
    │   │   └── MessageList.tsx
    │   ├── graph/
    │   │   ├── ForceGraph.tsx     # ★ Storybook（迁移 legacy D3）
    │   │   └── useGraphData.ts
    │   └── admin/
    │       ├── api.ts
    │       └── types.ts
    │
    ├── components/
    │   ├── ui/                    # shadcn 生成
    │   ├── EmptyState.tsx
    │   ├── LoadingSkeleton.tsx
    │   ├── PageHeader.tsx
    │   └── Kbd.tsx
    │
    ├── lib/
    │   ├── http.ts                # ofetch 实例骨架
    │   ├── sse.ts                 # fetch-event-source 封装骨架
    │   ├── colors.ts              # 实体色单一来源
    │   ├── format.ts
    │   └── logger.ts
    │
    ├── stores/
    │   ├── useUIStore.ts          # sidebar 折叠 + 主题
    │   └── useSelectionStore.ts   # 跨页选中状态（预留）
    │
    ├── styles/
    │   ├── globals.css
    │   ├── tokens.css             # ★ Design Tokens
    │   └── prose.css
    │
    └── types/
        ├── api.ts                 # 后端 schema 镜像
        └── shared.ts
```

**关键原则**：
- `features/*` = 业务能力单元，API + hooks + UI 组件同目录 → 改一个功能只动一个文件夹
- `components/ui/` 只放 shadcn 生成物；业务组件放 `features/*`
- `lib/` 纯函数与客户端；`stores/` 仅客户端 UI 状态（服务端状态一律走 TanStack Query）

---

## 4. 整体架构与设计哲学

### 4.1 设计语汇

参考：**Linear**（信息密度 + 键盘感）、**Notion**（柔和圆角 + 层次感）、**Vercel Dashboard**（深色主题 + 精致动画）。

### 4.2 设计哲学

1. **即用即懂**：无须文档，三次点击完成上传 → 问答 → 回跳
2. **流动感**：每一步后端在做什么，前端都有**具象的、动起来的**反馈（SSE 事件 → 节点 badge → token 流 → bbox pulse）
3. **信息单元的"可追溯闭环"**：答案 ↔ 源 ↔ 页面 ↔ bbox ↔ 实体，任一节点可双向跳
4. **视觉克制**：只用一种主色（蓝）+ 一组实体语义色；留白充足；动画短（<360ms）
5. **工程化底色**：TypeScript strict + Storybook + 组件化，绝不交付"demo-ware"

### 4.3 全局骨架 AppShell

```
┌─────────────────────────────────────────────────────────────────┐
│ Topbar: [logo][breadcrumb..........]   [⌘K][theme][avatar-mock] │  56px
├──────────┬──────────────────────────────────────────────────────┤
│ Sidebar  │                                                      │
│ 224px    │                  Main Content                        │
│ 折叠→64  │                  max-w-7xl px-8 py-6                 │
│          │                                                      │
│ · Docs   │                                                      │
│ · QA     │                                                      │
│ · Graph  │                                                      │
│ · Admin  │                                                      │
└──────────┴──────────────────────────────────────────────────────┘
```

- Sidebar `Cmd+B` 折叠切换；项 hover 有 Linear 风格微光
- Topbar 面包屑由路由自动生成
- Avatar 本阶段为静态占位（无鉴权）
- QA 页、PDF 详情页使用**内嵌次级 Sidebar**（three-pane），保持全局导航一致

---

## 5. 页面清单

### 5.1 路由表

| Path | Page | 骨架内容 | 对应后端 API |
|------|------|---------|-------------|
| `/` | → `/documents` | 重定向 | — |
| `/documents` | DocumentsListPage | PageHeader + UploadDropzone + DocumentTable 空态 | `GET /documents`, `POST /documents` |
| `/documents/:id` | DocumentDetailPage | 顶部元信息条 + Tabs（Overview/PDF/Markdown/Extractions/Pipeline） | `GET /documents/{id}`, `/markdown`, `/extractions`, `/pages/{idx}/highlights` |
| `/documents/:id/pipeline` | PipelineMonitorPage | 竖向 StageTimeline 展示 4 stage 静态视觉 | `GET /pipeline`, SSE `/events` |
| `/qa` | QASessionPage（新会话） | 三栏布局空态 + ChatComposer | `POST /qa/sessions` |
| `/qa/:sessionId` | QASessionPage（历史） | 三栏布局 + 静态 demo 消息（含 sources 徽章） | `/sessions/{id}/query/stream` SSE |
| `/graph` | GraphPage | GraphToolbar + D3 force graph（demo 数据内联） | `GET /documents/{id}/extractions` |
| `/admin` | AdminPage | 4 个 Card（Health / Quota / Stats / Models）静态视觉 | `/health`, `/ready`, `/admin/*` |
| `*` | NotFoundPage | 精致 404 | — |

### 5.2 各页面详述

#### DocumentsListPage
- **用途**：文档库，原型主入口
- **组件**：`PageHeader` + `UploadDropzone`（永驻顶部）+ `DocumentTable`（虚拟列表）+ `EntityFilters`（状态、tag、搜索）
- **交互**：拖拽上传 → 乐观插入一条 `CREATED` 行 → TanStack Query invalidate → 每行展示 `StatusBadge`（7 种状态：created/parsing/parsed/extracting/bridged/indexed/failed）→ 已上传但未完成索引的行自动订阅 `/events` SSE 实时刷新进度条

#### DocumentDetailPage
- **布局**：三区
  - 顶部：文件名 + status + 动作按钮（Re-run pipeline / Download markdown / Delete）
  - **Tabs**：`Overview` | `PDF Viewer` | `Markdown` | `Extractions` | `Pipeline`
- **PDF Viewer Tab**（复用 pdfjs-dist）
  - 左：缩略图条（懒加载）
  - 中：`PDFViewer` + `BBoxOverlay`（根据 `GET /pages/{idx}/highlights` 叠加实体 bbox 矩形）
  - 右：`EntityList`（当前页 + 类型过滤）
  - 鼠标 hover bbox → 脉冲 + tooltip；点击 → 右栏 `EntityDetailDrawer` 滑出
- **Markdown Tab**：`react-markdown` 渲染 `GET /documents/{id}/markdown`
- **Extractions Tab**：全文档实体表格，可导出 `GET /extractions/export?format=csv|jsonl|graphml`

#### PipelineMonitorPage
- **用途**：可视化 4-stage 异步流水线
- **组件**：竖向时间轴 `StageTimeline`（parse → extract → bridge → index），每个 `StageProgressCard` 展示 state / progress（如 `extracted_pages / total_pages`）/ artifacts 下载链接 / error
- **交互**：订阅 `GET /documents/{id}/events` SSE，事件 `stage_started` `stage_progress` `stage_completed` `pipeline_done` 即时更新；失败 stage 显示 Retry 按钮

#### QASessionPage — 最有"AI 产品感"的页面
- **三栏布局**：
  - 左：`SessionSidebar`（会话列表 + 新建）
  - 中：`MessageList` + `ChatComposer`（底部固定）
  - 右：`ContextPanel`（可折叠，展示 sources/retrieval_context/trace）
- **ChatComposer**：自动扩展 textarea + "限定文档范围"多选 chip + ⌘Enter 发送
- **流式渲染**（详见 §7.2）

#### GraphPage
- **用途**：知识图谱浏览（跨文档/单文档）
- **组件**：`GraphToolbar`（文档多选、类型过滤、布局算法切换）+ `ForceGraph`（复用 legacy D3 力导向）+ `NodeDetailPopover`（点击节点弹出：实体详情 + "在 PDF 中查看"按钮）

#### AdminPage
- **Tabs**：Health / Quota / Stats / Models
- **组件**：`HealthCard`（/ready 状态灯）、`QuotaCard`（MinerU 今日配额进度条）、`StatsCard`（总文档/实体/任务积压）、`ModelSwitcher`

---

## 6. Design System

### 6.1 Design Tokens（`src/styles/tokens.css`）

```css
:root {
  /* Neutral（Linear/Vercel 式中性灰）*/
  --color-bg:        hsl(0 0% 100%);
  --color-bg-muted:  hsl(240 5% 96%);
  --color-border:    hsl(240 6% 90%);
  --color-fg:        hsl(240 10% 4%);
  --color-fg-muted:  hsl(240 4% 46%);

  /* Brand（保留现有蓝）*/
  --color-primary:     hsl(211 100% 50%);  /* #2196F3 */
  --color-primary-fg:  hsl(0 0% 100%);

  /* Entity semantic（对齐 Bridge spec）*/
  --color-entity-company:  hsl(122 39% 49%);  /* #4CAF50 */
  --color-entity-person:   hsl(211 100% 50%); /* #2196F3 */
  --color-entity-location: hsl(36 100% 50%);  /* #FF9800 */
  --color-entity-year:     hsl(291 64% 42%);  /* #9C27B0 */
  --color-entity-other:    hsl(210 11% 42%);  /* #607D8B */

  /* Status */
  --color-success: hsl(142 71% 45%);
  --color-warning: hsl(38 92% 50%);
  --color-danger:  hsl(0 84% 60%);
  --color-info:    hsl(199 89% 48%);

  /* Typography */
  --font-sans: "Inter", "PingFang SC", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", monospace;
  --text-xs: 11px; --text-sm: 13px; --text-base: 14px;
  --text-lg: 16px; --text-xl: 20px; --text-2xl: 28px;

  /* Spacing — 4pt grid */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;
  --space-4: 16px; --space-6: 24px; --space-8: 32px;

  /* Radius */
  --radius-sm: 4px; --radius: 8px; --radius-lg: 12px;

  /* Shadow — subtle, Linear-esque */
  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --shadow:    0 4px 12px -2px rgb(0 0 0 / 0.08);
  --shadow-lg: 0 16px 32px -8px rgb(0 0 0 / 0.12);

  /* Motion */
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --dur-fast: 120ms; --dur: 200ms; --dur-slow: 360ms;
}

[data-theme="dark"] {
  --color-bg:        hsl(240 10% 4%);
  --color-bg-muted:  hsl(240 6% 10%);
  --color-border:    hsl(240 4% 16%);
  --color-fg:        hsl(0 0% 98%);
  --color-fg-muted:  hsl(240 5% 65%);
  --color-primary:   hsl(211 100% 62%);
  /* 实体色在深色主题下饱和度 +8%，保持可读 */
}
```

**字体对齐**：首选 Inter（英文）+ 苹方 SC（中文回落）；数字统一用 `font-feature-settings: "tnum"` 保证表格对齐。

### 6.2 深浅主题

- `next-themes` 模式（纯 CSS var 切换，无闪烁）
- 默认跟随系统；Topbar 太阳/月亮按钮可切换
- PDF 预览区在深色主题下用**中灰背景**（不用纯黑）避免对比度刺眼

### 6.3 响应式断点

| 断点 | 宽度 | 主要调整 |
|------|------|---------|
| `mobile` | `<640px` | 原型**不追求移动端可用性**；展示"请使用桌面版"横幅 + 只读降级 |
| `tablet` | `640–1024px` | Sidebar 默认折叠（仅图标）；PDF 详情页 Tabs 横滚；QA 三栏变两栏（右侧 ContextPanel 改为 Drawer） |
| `desktop` | `1024–1440px` | 默认布局 |
| `wide` | `>1440px` | Sidebar 固定展开；QA 页 MessageList `max-w-[760px]` 居中；PDF 详情三栏 `320px / 1fr / 360px` |

Tailwind 使用 `sm`/`md`/`lg`/`xl`/`2xl` 默认断点，保持与社区习惯一致。

---

## 7. 核心交互逻辑

### 7.1 端到端主流（上传 → 索引 → 问答）

```
[DocumentsListPage]
  1. 用户拖 PDF → UploadDropzone
  2. POST /documents (multipart)，后端返回 202 + document_id
  3. 乐观插入列表，StatusBadge = "created"
  4. 对该行自动 open SSE /documents/{id}/events
       ↓ 收到 stage_started(parse)
       StatusBadge → "parsing" + 进度条
       ↓ 收到 stage_completed(parse/extract/bridge/index)
       StatusBadge → 依次 "parsed"/"extracting"/"bridged"/"indexed"
  5. Toast: "报告.pdf 已索引完成" + "打开" + "去问答" 两个按钮

[DocumentDetailPage]
  6. 打开 PDF Tab，先读 layout.json 取 page_count
  7. PDFViewer 渲染第 1 页，右栏并发请求 /pages/0/highlights
  8. BBoxOverlay 叠加实体矩形（颜色按 entity class）

[QASessionPage]
  9. 用户点"去问答" → POST /qa/sessions {document_ids: [id]}
  10. 输入问题 → POST /sessions/{id}/query/stream
  11. SSE 事件流渲染（见 §7.2）
  12. 答案带 sources，点击 source 徽章 → 跳回 DocumentDetailPage?tab=pdf&page=N&highlight=X
  13. BBoxOverlay 定位 + 脉冲动画
```

### 7.2 流式 QA 事件渲染策略

```typescript
// features/qa/useQAStream.ts (伪代码精华)
type AgentState =
  | 'idle' | 'thinking'  // generate_query_or_respond
  | 'retrieving'         // retrieve (可带 attempt 1/3)
  | 'grading'            // grade_documents
  | 'generating'         // generate_answer (token 流开始)
  | 'done' | 'error';

const message = {
  id, state: 'thinking',
  partialAnswer: '',        // 累加 token.delta
  sources: [] as Source[],  // state.node='retrieve' 时填充
  trace: { retrieved: false, last_node: null, retrieval_context: [] },
  usage: null, messageId: null,
};

fetchEventSource('/qa/sessions/xxx/query/stream', {
  method: 'POST', body, headers: { Authorization: `Bearer ${jwt}` },
  onmessage(ev) {
    const data = JSON.parse(ev.data);
    switch (ev.event) {
      case 'state':
        if (data.node === 'retrieve') {
          message.state = 'retrieving';
          message.sources = data.sources ?? [];
        } else if (data.node === 'grade_documents') {
          message.state = 'grading';
        } else if (data.node === 'generate_answer') {
          message.state = 'generating';
        }
        break;
      case 'token':
        message.partialAnswer += data.delta;
        break;
      case 'done':
        message.state = 'done';
        message.messageId = data.message_id;
        message.sources = data.sources;
        message.usage = data.usage;
        break;
    }
    // Zustand setState → React 自动重渲染
  },
});
```

**UI 呈现**：
- 头像左侧 → `AgentStateBadge`（带动画的小胶囊）
  - `thinking`: 3 个跳动的点
  - `retrieving`: 放大镜图标 + "正在检索知识库... (attempt 1/3)"
  - `grading`: 秤图标 + "评估相关性..."
  - `generating`: 光标图标 + 同时底部 streaming answer 开始逐字出现
- `partialAnswer` 用 `react-markdown` 每次重渲染（<1KB 文本可接受 cost）；代码块用 Shiki 异步高亮
- `done` 后 Sources 从下方淡入（Framer Motion `AnimatePresence`）

### 7.3 源引用 → PDF bbox 联动

**设计决策**：使用 URL 作为 single source of truth，方便分享链接。

```typescript
// SourceCitation.tsx
onClick = () => {
  navigate(
    `/documents/${source.document_id}?tab=pdf&page=${source.page_idx}&highlight=${source.extraction_id}`,
    { state: { fromQA: sessionId } }  // 返回按钮可回到 QA
  );
};

// DocumentDetailPage 监听 search params
useEffect(() => {
  const page = Number(searchParams.get('page'));
  const highlight = searchParams.get('highlight');
  if (page) pdfViewerRef.current?.goToPage(page);
  if (highlight) {
    setTimeout(() => bboxOverlayRef.current?.pulse(highlight), 200);
  }
}, [searchParams]);
```

**BBoxOverlay 动画**：
```css
@keyframes bbox-pulse {
  0%   { box-shadow: 0 0 0 0 rgb(33 150 243 / 0.6); background: transparent; }
  40%  { box-shadow: 0 0 0 12px rgb(33 150 243 / 0); background: rgb(33 150 243 / 0.15); }
  100% { box-shadow: 0 0 0 0 rgb(33 150 243 / 0); background: transparent; }
}
```

**坐标换算**：`pixel_bbox` 是 MinerU 原图像素坐标；PDFViewer 用 `viewport.width / page.originalWidth` 比例缩放。封装在 `features/pdf/bbox-utils.ts` 中。

### 7.4 图节点 → PDF 跳转

- `ForceGraph` 节点点击 → `NodeDetailPopover` 显示实体详情 + 按钮 "Show in PDF"
- 点按钮 → 同 §7.3 路由跳转

---

## 8. Storybook 核心故事

所有组件在 `src/features/*/XXX.stories.tsx` 下提供至少 3 种变体：

| Component | Stories |
|-----------|---------|
| `StatusBadge` | created / parsing / parsed / extracting / bridged / indexed / failed（7 种） |
| `StageTimeline` | 全 pending / 第 2 stage running / 第 3 stage failed / 全 done |
| `AgentStateBadge` | thinking / retrieving (attempt 1/3) / grading / generating / done / error |
| `EntityChip` | 5 种类型 + size 变体（sm/md/lg）+ hoverable |
| `SourceCitation` | 默认 / hover / 带 attributes tooltip |
| `BBoxOverlay` | 单 bbox / 多 bbox 同页 / 触发 pulse 动画 |
| `MessageBubble` | user / assistant-thinking / assistant-streaming / assistant-done-with-sources |
| `ForceGraph` | 5 节点 demo / 20 节点 demo / 空态 |
| `UploadDropzone` | idle / dragover / uploading / error |
| `EmptyState` | 无文档 / 无实体 / 无会话 |

---

## 9. 关键复用（迁移自 `web/legacy/`）

| 现有资产 | 迁移目标 | 说明 |
|----------|----------|------|
| `ENTITY_COLORS` map | `src/lib/colors.ts` | 同时生成 CSS var，Tailwind / D3 共用 |
| D3 force simulation 代码 | `src/features/graph/ForceGraph.tsx` | 逻辑保留，换 React 生命周期管理；加 ResizeObserver；drag/zoom/tooltip 保留 |
| `renderEntityList` | `src/features/extractions/EntityList.tsx` | 重写为组件，加虚拟化预留 |
| `pdfjsLib.getDocument` 渲染 | `src/features/pdf/PDFViewer.tsx` | 换 `pdfjs-dist` npm 包 + React Ref 管理 canvas |
| 拖拽上传区样式 | `src/features/documents/UploadDropzone.tsx` | Tailwind 重实现，用 `react-dropzone` |

**丢弃**：`processWithURL` 等硬编码 Flask API 轮询流程，全部删除。

---

## 10. 关键新建文件清单

### 10.1 脚手架与配置
- `web/package.json`
- `web/vite.config.ts`
- `web/tsconfig.json`
- `web/tailwind.config.ts`
- `web/postcss.config.cjs`
- `web/.eslintrc.cjs` / `.prettierrc`
- `web/.env.example`
- `web/index.html`
- `web/.storybook/main.ts` / `preview.ts`

### 10.2 入口与路由
- `web/src/main.tsx`
- `web/src/App.tsx`
- `web/src/router.tsx`
- `web/src/env.ts`
- `web/src/app/providers.tsx`
- `web/src/app/theme.tsx`
- `web/src/app/query-client.ts`

### 10.3 Design System
- `web/src/styles/tokens.css` ★
- `web/src/styles/globals.css`
- `web/src/styles/prose.css`

### 10.4 Layout
- `web/src/layouts/AppShell.tsx`
- `web/src/layouts/Sidebar.tsx`
- `web/src/layouts/Topbar.tsx`

### 10.5 Pages（空态骨架）
- `web/src/pages/documents/{DocumentsListPage.tsx,DocumentDetailPage.tsx}`
- `web/src/pages/pipeline/PipelineMonitorPage.tsx`
- `web/src/pages/qa/{QALayout.tsx,QASessionPage.tsx}`
- `web/src/pages/graph/GraphPage.tsx`
- `web/src/pages/admin/AdminPage.tsx`
- `web/src/pages/errors/{NotFoundPage.tsx,ErrorBoundary.tsx}`

### 10.6 Features（组件 + 类型 + api 签名）
- `web/src/features/documents/{api.ts,types.ts,DocumentTable.tsx,StatusBadge.tsx,UploadDropzone.tsx}` + `.stories.tsx`
- `web/src/features/pipeline/{api.ts,types.ts,StageTimeline.tsx}` + `.stories.tsx`
- `web/src/features/pdf/{PDFViewer.tsx,BBoxOverlay.tsx,bbox-utils.ts}` + `BBoxOverlay.stories.tsx`
- `web/src/features/extractions/{api.ts,types.ts,EntityChip.tsx,EntityList.tsx,EntityDetailDrawer.tsx}` + `EntityChip.stories.tsx`
- `web/src/features/qa/{api.ts,types.ts,MessageBubble.tsx,AgentStateBadge.tsx,SourceCitation.tsx,ChatComposer.tsx,MessageList.tsx}` + `.stories.tsx` × 3
- `web/src/features/graph/{ForceGraph.tsx,useGraphData.ts}` + `ForceGraph.stories.tsx`
- `web/src/features/admin/{api.ts,types.ts}`

### 10.7 Components (shadcn + 自研)
- `web/src/components/ui/*`（shadcn CLI 生成：button, dialog, dropdown-menu, tabs, tooltip, popover, sheet, card, input, textarea, badge, separator, skeleton, scroll-area）
- `web/src/components/EmptyState.tsx` + `.stories.tsx`
- `web/src/components/LoadingSkeleton.tsx`
- `web/src/components/PageHeader.tsx`
- `web/src/components/Kbd.tsx`

### 10.8 Lib / Stores / Types
- `web/src/lib/{http.ts,sse.ts,colors.ts,format.ts,logger.ts}`
- `web/src/stores/{useUIStore.ts,useSelectionStore.ts}`
- `web/src/types/{api.ts,shared.ts}`

### 10.9 文档
- `web/README.md`（新建，覆盖启动 + 开发指引）
- `web/CLAUDE.md`（更新为 pnpm + Vite 指引）

### 10.10 归档
- `web/legacy/app.py`（移动自 `web/app.py`）
- `web/legacy/run.py`
- `web/legacy/start.sh`
- `web/legacy/templates/index.html`
- `web/legacy/static/`

---

## 11. 执行时序（1 周交付骨架）

| 日 | 任务 |
|---|------|
| **D1** | 归档 legacy；pnpm + Vite + TS + Tailwind + shadcn 初始化；tokens.css；ESLint/Prettier |
| **D2** | AppShell + Sidebar + Topbar + 路由骨架；主题切换；NotFoundPage |
| **D3** | Storybook 搭建；`StatusBadge` + `EntityChip` + `AgentStateBadge` + `SourceCitation` + `MessageBubble` 五组件 + stories |
| **D4** | `StageTimeline` + `UploadDropzone` + `EmptyState` + `ForceGraph`（迁移 legacy D3）+ stories |
| **D5** | 所有 Pages 空态骨架实现（Documents List / Detail Tabs / Pipeline / QA 三栏 / Graph / Admin） |
| **D6** | API 层签名与类型（`lib/http.ts` + 各 `features/*/api.ts` + `types/api.ts` 镜像 Pydantic schema） |
| **D7** | 响应式调整（tablet/wide 断点）；深色主题走查；README + CLAUDE.md；交付 |

---

## 12. 验证方法

### 12.1 本地启动
```bash
cd /Users/qishiyi/Desktop/claude_project/muti-rag/web
pnpm install
pnpm dev          # http://localhost:5173
```
**验收**：所有路由可访问、骨架态清晰、主题切换无闪烁、Sidebar 折叠正常。

### 12.2 Storybook 查看
```bash
pnpm storybook    # http://localhost:6006
```
**验收**：§8 列表 10 组核心组件全部 stories 可见，每组件至少 3 变体，交互状态完整。

### 12.3 类型检查 / Lint
```bash
pnpm typecheck    # tsc --noEmit
pnpm lint         # eslint
```
**验收**：零错误零警告。

### 12.4 视觉走查（手动）
- [ ] 对比 Linear / Vercel Dashboard，AppShell 与字体 / 留白 / 阴影质感一致
- [ ] 深浅主题切换，5 种实体色与状态色均清晰可辨
- [ ] 桌面（1440px）、平板（768px）、移动（375px）三档响应式各自合理
- [ ] 关键业务组件（StageTimeline / AgentStateBadge / MessageBubble）有产品感、信息层次清晰

---

## 13. 后续迭代（不在本次范围）

| 迭代 | 内容 |
|------|------|
| Iter-2 | 接入真实 FastAPI：实现 `lib/http.ts` + `features/*/api.ts`；接 Documents List + Detail 基本 CRUD |
| Iter-3 | SSE 接入：`lib/sse.ts` 启用；Pipeline 实时进度 + QA token 流 |
| Iter-4 | PDF 真实渲染：`features/pdf/PDFViewer.tsx` 接入 `pdfjs-dist` + `BBoxOverlay` 与 highlights API 联动 |
| Iter-5 | 鉴权：登录页 + JWT interceptor + 401 自动跳转 |
| Iter-6 | Command Palette（⌘K）：跳转页面/搜文档/新对话 |
| Iter-7 | Playwright E2E：上传 → 索引 → 问答 → 跳 PDF 一镜到底 demo 脚本 |
| Iter-8 | i18n（中英）、多租户 UI、移动端适配 |

---

## 14. 参考资料

- [Vite 官方文档](https://vitejs.dev/)
- [React Router v6](https://reactrouter.com/)
- [Tailwind CSS](https://tailwindcss.com/)
- [shadcn/ui](https://ui.shadcn.com/)
- [TanStack Query](https://tanstack.com/query/latest)
- [Zustand](https://zustand-demo.pmnd.rs/)
- [Framer Motion](https://www.framer.com/motion/)
- [Storybook 8](https://storybook.js.org/)
- 本仓库关联文档：
  - [`Backend-Architecture-v0.1.md`](./Backend-Architecture-v0.1.md)（API 对齐源）
  - [`AgenticRAG - v1.0.md`](./AgenticRAG%20-%20v1.0.md) §5.1（QA 响应字段规范）
  - [`BridgePipeline - v1.0.md`](./BridgePipeline%20-%20v1.0.md)（实体 bbox / page_idx 字段规范）
- 现有代码迁移参考：
  - `web/legacy/templates/index.html`（D3 力导向图 ~line 900-1060 + PDF.js 渲染 ~line 720-750）
