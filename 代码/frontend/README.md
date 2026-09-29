# 复兴小智 —— 岗位协同入口

根入口 `/` 进入 `/workbench`，未登录转 `/login`。首次本机打开创建管理员；管理员创建人员账号并按活动授权。工作台支持现场执行、调度、审核、经验管理和人员授权，详细用法见项目根目录 `岗位协同工作台说明.md`。

新增 `tests/browser/workbench.cjs` 用真实隔离后端验证多岗位流程。旧业务页面受登录和权限保护；演示工作区仅管理员可进入，协调人员可进入已授权活动的事前编制页。

# 复兴小智 —— 前端

连接 [../backend](../backend) 的真实可操作前端应用。Vue 3 + Vite + Element Plus，深色科技风视觉延续了 `复兴岛应急决策MVP演示.html` 的配色体系。

## 应急决策中心：事前筹备与事中处置

入口：`/showcase/decision?phase=preparation`，或左侧导航“应急决策中心”。旧入口 `/showcase/risk-report` 自动跳转，已有本地草稿和版本继续保留。无阶段参数的旧决策链接仍进入事中处置。

事前筹备选择活动后，后端归集该活动的场地、岗位及已启用知识，调用已配置的 DeepSeek / Kimi 编制风险措施初稿；也可选用明确标记的教学示例资料。用户核对、改写同一结构化方案，输出“活动应急预案”和面向“上海市杨浦区应急管理局”的“风险评估报告”。两份成果共用保存版本与人工确认记录；改动任一正文或结构化资料后，当前确认失效，历史记录保留。真实活动版本保存于后端；教学示例保留最近 30 个本地版本。支持 Markdown 导出和打印／另存 PDF。

真实活动的“事中处置”列出该活动事件，并接入已有事件研判、知识选择、处置方案、任务执行与复盘业务页面。知识检索采用可追溯词项匹配，带入同一活动最近已确认的事前预案；显式取消选用的资料不会再次被自动加入。教学活动仍使用独立的本地推演流程。

真实活动保存版本与确认记录写入后端 `preparation_versions` 表。工作草稿仍缓存在浏览器，须点击“保存新版本”持久化；切换活动分别保留草稿。服务器验证版本冲突，刷新浏览器或新浏览器可恢复已保存版本。已接入本地账号与活动职责，方案须送审核台，由另一位审核人员批准；未接入外部审批或报送。

验证：`node --test tests/*.test.mjs`、`npm run build`；后端 `.venv-local/bin/python -m unittest discover -s tests -v`。浏览器验收位于 `tests/browser/preparation.cjs`，使用 Playwright/Chrome 和隔离 API 测试数据，覆盖生成、保存、确认、清空本地缓存后恢复、活动隔离及事中入口，不调用真实模型或改写业务数据。

## 技术栈

- **Vue 3**（`<script setup>`）+ **Vite**
- **Vue Router** + **Pinia**
- **Element Plus**（深色主题，CSS 变量覆盖为品牌色）
- **Axios**

## 目录结构

```text
src/
├── main.js              # 应用入口，注册 Element Plus / Pinia / Router，强制深色主题
├── App.vue               # 侧边栏 + 顶栏布局
├── style.css              # 全局深色主题变量与工具类
├── api/                    # 每个后端模块一个文件，薄封装 axios 调用
├── router/                 # 路由表
├── stores/app.js            # 岗位列表等跨页共享状态
├── components/
│   ├── StatusChip.vue        # 状态徽标，统一把后端状态码映射为中文
│   └── EventStepper.vue       # 事件六步骤导航条（事件确认→…→复盘报告）
├── views/                     # 对应需求文档第七节的 10 个页面
│   ├── ActivityListView.vue      # 页面2 活动列表
│   ├── ActivityDetailView.vue    # 页面3 活动详情（含场景配置）
│   ├── EventEditorView.vue       # 页面4 事件录入与确认（含新建/编辑两种模式）
│   ├── KnowledgeSelectionView.vue # 页面5 知识检索
│   ├── PlanEditorView.vue        # 页面6 预案生成与编辑
│   ├── TaskBoardView.vue         # 页面7 岗位任务清单
│   ├── ExecutionPanelView.vue    # 页面8 任务执行
│   ├── ReportEditorView.vue      # 页面9 复盘报告
│   ├── KnowledgeAdminView.vue    # 页面10 知识库后台
│   └── DashboardView.vue         # 额外增设的"态势大屏"人群疏散仿真演示
└── sampleData.js               # 演示兜底用的示例预案/任务/复盘内容
```

## 快速开始

```bash
cd frontend
npm install
cp .env.development .env.development.local   # 按需修改 VITE_API_BASE，默认 http://127.0.0.1:8000
npm run dev
```

同时需要启动后端（见 `../backend/README.md`）：

```bash
cd ../backend
.venv/bin/uvicorn app.main:app --reload
```

## 演示兜底机制

后端已接入真实大模型（DeepSeek，见 `../backend/README.md`），「AI 生成」按钮正常情况下会在 10~20 秒内返回真实结果。但现场网络、API 额度、模型限流都可能导致临时失败，所以仍保留了兜底路径：所有生成类页面（预案生成、任务分解、复盘报告）在 AI 调用失败后，都提供一个「载入示例XX（演示兜底）」按钮，会调用后端"保存人工版本"接口写入与需求文档一致的示例内容，确保演示现场无论如何都能不中断地走完整个流程：

```
事件确认 → 知识检索（启用文档与本活动已确认事前预案） → 预案生成（AI失败→载入示例） → 任务分解（AI失败→载入示例）
→ 执行跟踪（真实状态机） → 复盘报告（统计数字真实计算，AI失败→载入示例定性内容）→ 沉淀为案例
```

接入真实模型后，「AI 生成」按钮会直接产出结果，兜底按钮不再需要，但不影响其正常工作。

## 与旧演示的关系

`../复兴岛应急决策MVP演示.html` 是独立的人群疏散仿真剧本演示（canvas + 打字机式多智能体会商日志），本次原样移植进 `views/DashboardView.vue`，作为应用内的"态势大屏"页面，逻辑未改动。它与其余页面是并列关系：`态势大屏` 用于开场吸引注意力，其余页面用于展示预案生成这条真实业务闭环。

## 本次联调中发现并修复的后端问题

开发前端过程中发现并修复了以下此前未暴露的问题（详见 `../backend/app/`）：
- `SceneOut` schema 缺少 `activity_id` 字段，导致前端无法把场景关联回活动。
- 需求文档第十节接口清单遗漏了"按 activity 查事件列表"“按 event 查预案/复盘报告”“岗位管理”三类查询，已在 `roles.py` 与 `events.py`/`plans.py`/`reports.py` 中补充最小实现（均已注明来源）。
- `AgentRun` 失败记录曾因外层事务回滚而丢失（见 `../backend/app/agents/base.py`），已修复为独立提交。
