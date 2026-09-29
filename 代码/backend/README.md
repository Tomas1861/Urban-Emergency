# 重大演绎活动应急预案智能生成系统 —— 后端 MVP

面向重大演绎活动的应急预案智能生成教学实践平台后端。围绕"事件识别—预案生成—任务分解—人机协同—复盘沉淀"闭环，实现应急预案的智能编制、执行支撑与案例沉淀。

本仓库是后端脚手架：数据模型、API、Agent 编排逻辑均已实现并通过端到端联调；大模型/向量检索的具体调用是唯一留空的部分（见「当前状态与已知缺口」）。

## 技术栈

- **FastAPI** + **Pydantic v2** —— API 与数据校验
- **SQLAlchemy 2.0** + **Alembic** —— ORM 与数据库迁移
- **SQLite**（开发默认，`DATABASE_URL` 可切换为其他数据库）
- **python-docx** / **pypdf** —— 文档导出与解析

## 目录结构

```text
backend/
├── app/
│   ├── main.py              # FastAPI 入口，异常处理器与路由挂载
│   ├── core/                # 配置、数据库会话、统一响应体、业务异常
│   ├── models/               # 18 张业务表（SQLAlchemy ORM）
│   ├── schemas/              # Pydantic Schema，对应各 Agent 的结构化输出
│   ├── agents/                # 4 类 Agent 的 prompt 构造 + 调用编排
│   ├── services/              # LLM/RAG/文档解析/导出/版本管理服务
│   ├── api/                   # 8 个路由模块，对应 7 条业务流程
│   ├── workflows/             # 事件主链路状态机定义
│   ├── repositories/          # 预留数据访问层（当前直接在 api 层用 ORM）
│   └── prompts/               # 预留 prompt 模板目录
├── migrations/                # Alembic 迁移脚本
├── tests/                     # 预留测试目录
├── pyproject.toml
└── .env.example
```

## 核心业务闭环

```text
创建活动场景 → 录入突发事件 → 事件结构化 → 检索知识 → 生成预案 → 人工审核
→ 确认预案 → 分解岗位任务 → 人工调整任务 → 记录任务执行 → 生成复盘报告
→ 人工修订 → 沉淀为案例
```

事件从创建到复盘确认的状态机（`app/workflows/states.py`）：

```text
EVENT_CREATED → EVENT_ANALYZING → EVENT_CONFIRMED → KNOWLEDGE_RETRIEVING
→ KNOWLEDGE_SELECTED → PLAN_GENERATING → PLAN_DRAFTED → PLAN_CONFIRMED
→ TASKS_GENERATING → TASKS_DRAFTED → TASKS_CONFIRMED → TASKS_EXECUTING
→ EVENT_CLOSED → REPORT_GENERATING → REPORT_DRAFTED → REPORT_CONFIRMED
```

## 数据模型

18 张表，`app/models/__init__.py` 统一导出，核心关系：

```text
Activity ─ Scene ─ SceneArea
    │
  Event ── RetrievalRecord
    │
   Plan ── PlanVersion
    │
   Task ── TaskExecution
    │
  Report ── ReportVersion

KnowledgeDocument ── KnowledgeChunk（支撑事件分析/预案生成/任务分解/复盘改进）
AgentRun（每次大模型调用的完整记录：输入、原始输出、解析结果、耗时、成败）
AuditLog（预留，当前未在业务路由中写入）
```

## Agent 架构

| Agent | 文件 | 输出 Schema | 说明 |
|---|---|---|---|
| 事件分析 | `agents/event_analyzer.py` | `EventStructuredData` | 自然语言事件描述 → 结构化字段 |
| 知识检索 | `agents/knowledge_retriever.py` | `RetrievalResult` | 构造查询文本，调用 `RagService` 分类返回相关预案/案例/岗位职责/场景知识 |
| 预案生成 | `agents/plan_generator.py` | `PlanStructuredContent` | 九部分结构化预案，支持整体生成与按章节局部重新生成 |
| 任务分解 | `agents/task_generator.py` | `TaskGenerationOutput` | 与预案生成使用同一底层模型，但独立 prompt / schema / 调用记录 |
| 复盘报告 | `agents/report_generator.py` | `ReportStructuredContent` | 统计数字由代码预先算好传入，大模型只做归纳解释，返回后强制以代码结果覆盖，防止模型篡改数字 |

所有 Agent 继承 `agents/base.py` 的 `BaseAgent`，统一处理：

1. 每次调用写入 `AgentRun` 记录（模型名、prompt 版本、输入摘要、原始输出、耗时、成败），**独立于外层业务事务提交**，即使后续生成失败也可追溯；
2. JSON 解析 + Pydantic Schema 校验，失败自动重试一次；
3. 仍失败则抛出 `AgentGenerationError`，携带 `agent_run_id` 和 `retryable`，由 `main.py` 的异常处理器转换为统一错误响应。

## API 一览

活动前方案编制新增 `POST /api/risk-reports/context` 和 `POST /api/risk-reports/generate`：按 `activity_id` 读取活动、关联场地及岗位配置，用文本匹配筛选已启用知识，再由 `RiskReportGenerator` 调用现有模型。展示活动可传入明确标注的教学资料，与真实活动数据隔离。返回结构化风险、措施与岗位建议及来源快照，前端同版本输出活动预案和风险评估报告。

生成沿用 `BaseAgent` 的 JSON 校验、一次重试与数据库调用记录；额外校验风险引用 ID 必须属于本次资料。模型不能改写活动人数等结构化事实，新增岗位人数留空，风险等级及落实情况待人工核实。用户的明确事实修订可随再次生成传回保留。未配置模型或模型调用失败时返回明确错误。

统一响应体：`{success, code, message, data, request_id}`，业务异常经 `app/core/exceptions.py` 统一转换。

| 模块 | 路由文件 | 端点 |
|---|---|---|
| 活动 | `api/activities.py` | 增删改查 `/api/activities` |
| 场景 | `api/scenes.py` | 增删改查 `/api/scenes`（含区域/通道/岗位配置） |
| 事件 | `api/events.py` | 创建（表单/自然语言）、分析、确认、关闭、执行汇总 |
| 知识库 | `api/knowledge.py` | 文档上传解析切分、检索、检索结果人工选择 |
| 预案 | `api/plans.py` | 生成、版本管理、局部重新生成、确认、导出 |
| 岗位任务 | `api/tasks.py` | 生成、CRUD、基础校验、确认清单 |
| 任务执行 | `api/executions.py` | 状态流转（开始/完成/未完成/取消）、执行记录 |
| 复盘报告 | `api/reports.py` | 生成、版本管理、确认、沉淀为案例、导出 |

完整端点清单可运行服务后访问 `/docs`（Swagger UI）查看。

## 快速开始

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env          # 按需修改 DATABASE_URL / LLM_* 等配置

# 首次建表（两种方式二选一）
.venv/bin/python -m alembic upgrade head      # 推荐：走迁移
# 或者直接启动，main.py 的 startup 钩子会自动 create_all（仅适合本地试跑）

.venv/bin/uvicorn app.main:app --reload
```

启动后访问 `http://127.0.0.1:8000/docs` 查看接口文档，`/api/health` 做健康检查。

### 生成新的迁移

修改 `app/models/` 下的表结构后：

```bash
.venv/bin/python -m alembic revision --autogenerate -m "描述改动"
.venv/bin/python -m alembic upgrade head
```

## 当前状态与已知缺口

### 已验证可用
数据模型、API 路由、状态机、版本管理、任务基础校验、Word 导出、案例沉淀回写知识库均已实现，并跑通了从建活动到导出复盘报告的完整链路（含正常路径与异常路径，如非法状态跳转、无效任务转换会被正确拦截）。

**大模型已真实接入并联调通过**：`app/services/llm_service.py` 支持 DeepSeek / Kimi(Moonshot) 两个 OpenAI 兼容 provider，通过 `.env` 的 `LLM_PROVIDER` 切换，配置见 `.env.example`。四个 Agent（事件分析/预案生成/任务分解/复盘报告）已用真实 API 跑通完整链路：事件分析→预案生成（9部分结构化，~10s）→任务分解（9项任务，~17s）→复盘报告（统计数字保持代码计算结果，定性内容由模型生成，~10s），均一次通过 Schema 校验。

关键经验：prompt 里只用中文描述"九个部分"是不够的——模型会自创英文字段名（如 `event_overview`、`disposal_process`），必须在 prompt 里给出逐字段 JSON 骨架（骨架字段名需与对应 Pydantic Schema 完全一致），才能稳定通过校验。四个 Agent 的 prompt 模板（`app/agents/*.py`）均已包含骨架，供后续调整参考。

### 有意留空
- **向量检索/embedding** 尚未接入；`RagService` 已采用中英文词项匹配检索启用文档，并按活动 ID 关联最近已确认的事前方案。检索快照保存在检索记录中。
- **PDF 导出**：`export_service.py` 中 `export_markdown_to_pdf()` 未实现，仅 Word 导出可用。

### 原始需求文档接口清单本身的缺口
以下功能在需求文档的模块清单中提到，但接口清单（第十节）未给出具体路径。岗位与事件/预案/复盘的查询类接口已补最小实现（见各 `api/*.py` 文件内注释），登录鉴权与岗位协同操作审计已在 2026-09-17 实现：
- 用户登录与权限管理（`users` 表已建，无 `/api/auth/*`，已新增 /api/auth/* 与 /api/workbench/*，旧业务 API 同步纳入身份保护）
- 系统日志查询（`audit_logs` 表已建，岗位协同路由已写入操作审计；旧业务路由尚未全部补齐审计）

接入公开网络前，建议先补齐登录鉴权。

## 2026-09-17：事前方案持久化与流程保护

- `GET/POST /api/activities/{activity_id}/preparations` 保存不可变的方案版本，两份文档、结构化资料、来源与确认记录绑定同一快照。
- 保存须传入 `base_version_id`；并发写入冲突返回 409，不覆盖旧记录。确认时验证人名、两份成果与资料一致。
- 新增增量迁移 `20260917_preparations`；本地启动的 create_all 也会创建新增表，现有表结构不变。已有本地数据库重启前使用 SQLite backup 备份于 `backups/`，不包含在测试中。
- 已确认任务不可直接删除或编辑；重复确认保留执行状态；前置任务完成后才能启动，未确认任务不能执行。事件有未处理任务时不能结束，结束后冻结执行与处置方案。
- 当前方案审批已通过审核台绑定登录身份；生成请求仍同步执行，尚无持久化作业队列。
- 测试：`.venv-local/bin/python -m unittest discover -s tests -v`，使用内存 SQLite，不修改运行数据库。

## 复兴小智岗位协同（2026-09-17）

`/api/auth/setup-status` 与本机 `/api/auth/setup` 完成首次管理员初始化；登录、会话读取和退出位于 `/api/auth/*`。没有预置账号。会话 Cookie 是 HttpOnly，数据库只保存 token 哈希；密码使用 scrypt。当前允许本机前端来源，部署需配置 HTTPS 与来源。

`/api/workbench/*` 提供活动成员授权、任务分派与状态流转、受保护照片、独立验收、方案审核和经验发布撤回。普通用户的职责按活动隔离；旧业务管理接口默认仅管理员访问，方案编制接口另按活动授权。新增表的迁移为 `20260918_workbench`，本地 create_all 可增量建表。照片与数据库须共同备份。

权限与流程测试：`tests/test_workbench.py`。浏览器验收：前端 `tests/browser/workbench.cjs` 使用临时数据库，不影响实际数据。
