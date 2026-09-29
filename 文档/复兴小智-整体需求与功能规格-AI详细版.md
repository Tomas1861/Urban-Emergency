# 复兴小智：整体需求与功能规格（AI 详细版）

版本：1.0 ｜ 编制日期：2026-09-17 ｜ 基线：本地工作区当前源代码与本轮已确认产品方向

配套阅读：[面向人的精炼版](复兴小智-整体需求与功能说明-人读精炼版.md)。本文件供 AI 开发、设计、测试、交接使用，不是已完成全部功能的宣传说明，也不是行政报送文件。

## 0. 阅读约定与事实优先级

- **已实现**：代码中存在对应业务或界面；不意味着已通过生产认证或覆盖所有异常。
- **部分实现**：已存在可运行路径，但持久化、权限、关联、效果或使用范围有限。
- **规划需求**：后续目标，没有实现时不得在界面标记为已接入、已验证。
- **待决策**：必须由产品负责人确定的规则，不得当作既定结论实现。
- 来源优先级：用户最近明确决定 → 当前代码及可复现行为 → 当前使用说明 → 历史需求。历史命名或旧文档与本文件不同的，先核实，不能直接覆盖当前实现。
- 本次为源码核对与文档整理；没有重新调用外部模型、运行全部后端验收或验证真实应急效果。最近开发记录报告前端29项测试及构建通过，不等于本次重新执行。
- 不读取或传播 `.env`、API Key、Cookie、真实密码。文档只记录配置项和约束，不包含凭证。

## 1. 产品定位与范围

### 1.1 产品身份

正式名称：**复兴小智**。业务范围聚焦量子城市·复兴岛的活动应急管理与教学实践。“小智”是辅助整理、研判和组织工作的智能伙伴，不代替有权限人员承担审批、现场核验和专业判断责任。

统一身份入口下承载两种用途：

1. **业务协同**：活动组织方、调度、执行岗位、审核与经验管理人员围绕同一活动完成准备、处置和复盘。
2. **教学实践**：学生扮演岗位，在受控情境中练习判断、协作、使用智能建议及复盘改进。当前是管理员单机登记原型，非独立学生在线系统。

杨浦区应急管理局是用户指定的事前风险报告接收单位。系统尚无该部门报送接口或行政审批身份；本系统审核不等于行政许可。

### 1.2 业务主线与贯穿机制

主线固定为：**事前筹备 → 事中处置 → 事后复盘 → 反哺下一次筹备**。

“感知现实、协同合作、经验沉淀”是贯穿机制，不应作为与事前/事中并列的另一套主分类：

| 业务阶段 | 感知现实 | 协同合作 | 经验使用或沉淀 |
|---|---|---|---|
| 事前筹备 | 核对活动、场地、人员和风险依据 | 小智出初稿，人员改写，独立审核，准备措施落到岗位 | 引用已审核经验；准备任务验收后可形成候选 |
| 事中处置 | 接收事件、现场证据和状态变化 | 核对方案、按岗位行动、补证、交接、异常处置与验收 | 引用适用经验，验收结果触发候选提炼 |
| 事后复盘 | 回看执行结果、缺口与依据 | 解释判断与行动，审核改进建议 | Agent 提炼，专人审核发布，按条件复用与撤回 |

### 1.3 不在当前实现中的能力

无实时无人机、雷达、摄像头数据接入；无通用照片自动理解；无动态临时 Agent 组装与任务级 MCP 权限回收；无完整图数据库/语义推理引擎；无经专业验证的应急物理仿真；无自动行政报送；无生产级分布式队列；无正式学生成绩发布系统。

## 2. 当前系统的三个数据域

| 域 | 主要入口 | 存储 | 身份/审核 | 不得混淆的内容 |
|---|---|---|---|---|
| 实际活动业务 | 活动中心、决策中心实际活动、岗位工作台 | 后端数据库与本地照片文件；部分编制工作草稿在浏览器 | 登录身份、活动职责、服务端状态校验 | 已验收不等于措施已产生真实效果 |
| 旧教学决策与疏散演示 | 决策中心 demo、旧推演/报告、实验室 | 浏览器 localStorage | 教学确认人文本与演示规则，非独立业务审核 | 模板方案不能宣称是实时大模型推理 |
| 新六岗教学实践 | 实践与推演、学习评价与复盘 | `fuxing-practice-v1:<登录用户ID>` 的浏览器记录 | 管理员同机登记，学生姓名/学号不是账号 | 不能当作多用户权限隔离、正式审计或正式成绩 |

**关键约束**：新实践按当前账号ID分键保存，但旧教学状态不能假设也具有相同的账号隔离；学生角色切换不是登录；浏览器本地数据可修改、可丢失，导出不是服务端审计备份。

## 3. 用户、职责与权限

### 3.1 当前角色模型

User 的全局角色主要是 admin/user，另有禁止登录的经验 Agent 系统作者。具体业务权限来自 ActivityMember(activity_id,user_id,duty,job_title)。

| 身份/职责 | 主要操作 | 当前限制 |
|---|---|---|
| 管理员 admin | 账号、授权、活动建立、完整后台/教学入口 | 后端视作具备全部活动职责，但自身执行/提交不能绕过对应独立审核约束 |
| executor 现场执行 | 本人任务开始、SOP、照片、结果、异常、提交 | 不代他人执行，不验收自身任务 |
| coordinator 协同调度 | 活动资料、事前编制、任务派发、异常处理与跟踪 | 按活动授权；真实事中旧后台部分入口仍为管理员能力 |
| reviewer 审核批准 | 方案审核、任务验收/退回 | 不批准自己提交的事前方案，不验收自己执行的任务 |
| knowledge 经验管理 | 候选内容改写、发布/退回、撤回、失败重试 | 不通过普通人工新增经验接口创建候选 |
| 学生/教师 | 目标为独立课堂角色 | 目前没有独立班级和学生/教师权限；由管理员代录 |

保安、保洁、设施、医疗是岗位名称，不是四种新的全局权限。相同执行职责可以配置不同 job_title；一个人可跨活动承担不同职责。

### 3.2 路由权限不能等同于业务权限

前端 `/workbench/*` 登录后可进入，由页面和后端判断职责。管理员可访问全部 showcase。非管理员的活动中心/本体入口限相关活动的协调或审核职责；决策中心当前主要允许协调职责。经验审核员通常从工作台应急经验库处理，并不因此自动获得完整决策中心权限。

后端必须继续在每次查询、下载照片和状态变更时校验活动与职责。不能仅隐藏按钮。旧业务接口由 `legacy_access` 集中保护，多数仅管理员可调用。

## 4. 信息架构与页面清单

| 模块 | 路由/入口 | 核心用途 | 状态 |
|---|---|---|---|
| 登录 | `/login` | 身份进入与初始化、品牌视觉 | 已实现 |
| 我的当班 | `/workbench/tasks` | 本人SOP任务、证据、异常、提交 | 已实现 |
| 协同调度 | `/workbench/dispatch` | 派发岗位任务、接入处置方案任务、采用经验 | 已实现 |
| 审核台 | `/workbench/reviews` | 事前方案与岗位任务的独立审核 | 已实现 |
| 应急经验库 | `/workbench/experience` | 候选到发布/撤回；按职责显示 | 已实现 |
| 人员与职责 | `/workbench/accounts` | 账号和活动授权 | 已实现 |
| 运行总览 | `/showcase/overview` | 场景和流程入口 | 部分含教学展示，不能全部当作实时运营指标 |
| 活动中心 | `/showcase/activities?activity=…` | 总览、资料、场地、人员、预案、任务、复盘关联 | 已实现；活动归档审批未完成 |
| 业务本体 | `/showcase/ontology` | 默认设计思路，第二页签实际对象和关联 | 已实现；非通用知识图谱 |
| 场景与知识库 | `/showcase/library` | 公开资料、教学场景、参考知识 | 已实现多类入口，不等于全部已进入正式模型知识 |
| 应急决策中心 | `/showcase/decision?phase=…&activity=…` | preparation / incident / experience 三阶段 | 已实现界面组织；完整活动复盘仍部分实现 |
| 实践与推演 | `/showcase/simulation` | 六岗实践；`view=legacy` 保留旧模拟 | 本机教学原型 |
| 学习评价与复盘 | `/showcase/reports` | 同一演练的成绩、反思、比较、研究报告 | 本机教学原型 |
| Agent实验室 | `/showcase/workflow` | 旧教学节点和知识范围配置 | 模板配置演示，无任意提示词执行/真实对照评测 |

兼容路由：`/activities` 和 `/activities/:id` 转向统一活动中心；`/showcase/risk-report` 转事前筹备；`/showcase/ontology-about` 转本体页 `view=about`。本体默认思路在前，`view=records` 查看记录。事后复盘的内部 phase 仍叫 `experience`，不能因中文名变化直接破坏历史链接。

## 5. 业务功能需求

### F-ACT：活动与场地

- **F-ACT-01 已实现**：建立/选择活动，维护名称、地点、开始结束时间、预计人数、描述；结束时间晚于开始时间，人数不得负数。
- **F-ACT-02 已实现**：活动中心汇总真实成员、任务、方案、经验；无数据展示空态，不造统计。
- **F-ACT-03 已实现**：管理员/协调人员修改本活动场地信息；禁止修改不属于该活动的场景。
- **F-ACT-04 部分实现**：场地通道、设施等仍有文字资料，不具备完整独立实体ID和影响计算。
- **F-ACT-05 规划**：活动生命周期、归档条件、归档审批和解封规则；不能把进入事后复盘当作已归档。

验收：切换活动清除旧数据；A活动人员不得读取B活动；失败显示错误而非0；修改资料不覆盖既有批准版本。

### F-PRE：事前筹备

目的：以相关数据和 Agent 生成初稿，人员核对改写，形成活动应急预案和报送用风险报告。

当前步骤：资料与经验 → 核实活动与现场 → 岗位协同安排 → 风险研判与措施 → 审核与成果。

- **F-PRE-01 已实现**：关联活动、场地、岗位目录、启用知识、已审核适用经验；允许补充调查材料和编制要求。
- **F-PRE-02 已实现**：Agent 整理活动事实、人员职责、风险与措施；未知事实保留待核实，不虚构联系人、人数、设施状态。
- **F-PRE-03 已实现**：核对活动、岗位、风险；支持正文改写；生成活动预案和风险报告两份成果。
- **F-PRE-04 已实现**：草稿与成果一致性检查；源资料变化时提醒同步更新成果；保存不可变版本快照。
- **F-PRE-05 已实现**：实际活动版本提交审核台，另一位有权人员批准/退回；不能通过旧 confirmed 参数跳过审核。
- **F-PRE-06 已实现**：导出报告/预案；显示版本、审核信息和未报送状态。
- **F-PRE-07 规划**：正式报送、签章、部门反馈与回执。当前不得显示“已报应急局”。

风险条目应包括风险名称、依据/未知项、预防措施、发生后的应对、责任岗位和核验条件。自动生成不等于现场确认。

### F-INC：事中处置

实际活动流程：记录事件 → 核对研判 → 检索资料与已批准事前预案 → 生成/修订处置方案 → 确认 → 生成任务 → 分派执行 → 验收与复盘。

- **F-INC-01 已实现**：事件文本/表单录入、分析、人工核对与确认。
- **F-INC-02 已实现**：检索启用知识及本活动的已确认预案、已发布经验；保留引用标识。
- **F-INC-03 已实现**：方案生成、手工新版本、局部重新生成、版本与导出。
- **F-INC-04 已实现**：已确认方案的当前任务可经工作台分派；来源任务唯一绑定，禁止重复分派或启动过期方案任务。
- **F-INC-05 部分实现**：异常由岗位上报并交接处理；真实业务的异常不会自动生成新版预案或自动撤销所有相关批准。
- **F-INC-06 部分实现**：旧事件、任务执行、报告页面仍存在，界面和审核身份语义尚未完全统一，见缺口章节。

禁止：把演示中的“扰动自动撤销批准”直接宣传为所有真实活动的自动联动能力。

### F-WORK：任务与岗位协同

任务输入：activity_id、assignee_id、title、location、sop[]、completion_criteria、require_photo、due_at；可选 source_task_id、experience_id。

- 指派人/执行人须有本活动对应职责，账号有效。
- 如引用处置任务，验证当前确认方案版本、事件未结束、前置关系、尚未分派。
- 如采用经验，只能使用本活动已发布经验，并写入当时内容与范围快照。
- 执行人开始、逐项SOP、上传照片、记录结果、提交验收或异常。
- 提交要求SOP全部勾选，要求照片时至少一份照片；照片数量不等于证据充分。
- 验收、退回需与执行人不同，具备协调/审核职责；状态操作带 revision 并发校验。
- 任务验收时回写关联旧任务/执行结果，并排队提炼经验。
- 图片当前支持 JPEG/PNG/WebP；每任务最多20张，具体大小与内容校验以上传接口为准。下载同样检查任务权限。

### F-POST：事后复盘与经验

- **F-POST-01 已实现**：决策中心第三阶段显示经验记录、状态过滤、来源任务、适用范围和操作记录。
- **F-POST-02 已实现**：任务验收后自动生成候选；普通用户不能人工提交新经验。
- **F-POST-03 已实现**：经验审核员可编辑候选、发布/退回、撤回已发布经验、重试提炼失败。
- **F-POST-04 已实现**：未发布不供正式采用；撤回阻止新任务选用，历史采用快照不删除。
- **F-POST-05 部分实现**：旧事件复盘报告生成/版本/导出已存在；新“事后复盘”页主要是已验收任务与经验回溯，不是活动全程综合复盘。
- **F-POST-06 规划**：跨事件时间线、决策偏差、处置成效、根因分析、整改任务与整改验收，最终活动级复盘报告。

不设普通人员“写一条经验直接入库”入口。不得把规则生成的教学总结包装成实际模型提炼，不得把已发布视为经过独立效果验证。

### F-KNOW：知识与公开资料

现有：知识文档管理、启用状态、文本解析、词项匹配检索、引用；公开来源摘要与原文链接；六类旧教学场景（通道拥挤、结构设施、天气、供电、医疗、火情）。

公开资料不是已审核业务依据的自动替代品。知识入库要记录来源、适用范围、审核/版本。当前 `RagService` 是词项匹配，不能称作向量语义检索已完成。

### F-ONTO：业务本体

界面默认“Ontology设计思路”，第二页签“业务对象与关联”。实际对象从API获得并按明确ID建立关系，包括活动、场地、成员职责、事前版本、岗位任务、照片和经验。

核心原则：对象定义“是什么”，关系定义“与谁有关”，状态/权限定义“现在谁能做什么”，行动与证据说明“发生了什么”。

现阶段通过数据库外键、JSON快照、版本和校验承载，不存在完整通用本体推理。不得按同名文本猜测设施—任务关系。后续独立风险、设施、证据判断、交接对象需要稳定ID再建设影响分析。

## 6. 状态机与不变量

### 6.1 岗位任务 WorkItem

| 操作 | 前态 | 后态 | 责任与校验 |
|---|---|---|---|
| start | assigned / returned | in_progress | 本人执行职责；来源方案版本和前置任务有效 |
| submit | in_progress | submitted | 本人；SOP完整、要求照片时有照片、结果说明 |
| exception | in_progress | exception | 本人；异常说明 |
| resolve | exception | in_progress | 协调/审核；处理意见 |
| accept | submitted | accepted | 协调/审核且非执行人；验收意见，触发经验队列 |
| return | submitted | returned | 协调/审核且非执行人；退回理由 |
| cancel | assigned / in_progress / returned / exception | cancelled | 协调/审核；留痕 |

统一不变量：状态不允许则拒绝；revision不匹配返回冲突；不能通过重复点击覆盖审计历史；接受任务只触发一次该系统作者的候选记录。

### 6.2 事前版本与审核

PreparationVersion保存不可变业务快照。PreparationReview按version_id唯一关联，pending → processing（原子争用控制）→ approved/rejected。审核人取登录身份，提交人不得自审。修改后形成新版本，不把旧批准复制为新版本批准。具体批准快照生成逻辑以workspace/preparations代码为准，不直接修改历史JSON来模拟确认。

### 6.3 经验

queued → generating → candidate；异常进入 generation_failed，可由有权人员retry回queued。candidate可编辑，再publish→published或reject→rejected；published可revoke→revoked。未实现的恢复/重发路径不得随意补写状态。系统重启会将中断生成标记为可重试失败。

### 6.4 旧事件状态

当前存在 EVENT_CREATED、EVENT_ANALYZING、EVENT_CONFIRMED、知识检索相关状态、PLAN_GENERATING、PLAN_DRAFTED、PLAN_CONFIRMED、EVENT_CLOSED、REPORT_GENERATING、REPORT_DRAFTED、REPORT_CONFIRMED 等。它们属于旧事件流程，不能直接替代 WorkItem 状态。任务与报告执行具体状态转移时必须查阅对应接口，不凭名称推断允许路径。

## 7. 教学实践：目的、现状与需求

### 7.1 教学目的

训练学生在信息不完整、职责不同、情境变化时完成：事实/未知判断、责任交接、策略取舍、人机建议的采纳/修改/否决、复盘改进。实践推演是方法，研究问题是具体可观察的协作机制，而非“点击了多少步骤”。

当前两轮研究入口已实现。建议后续区分基础岗位实践与进阶策略研究，不强迫每次基础课填写研究假设；这是规划，当前UI尚未分层。

### 7.2 当前六岗与场景

六岗：指挥协调、秩序维护、设施保障、环境巡查、医疗联络、安全监督。默认预填学生001—学生006，可修改，同一轮要求不同标识；不是六个登录账号。

新场景：
- 强降雨与临时设施异常：天气变化 → 积水/证据不足 → 人员缺位/资源调整 → 活动调整/恢复授权。
- 临时停电与通信中断：影响未知 → 联络受阻 → 资源有限 → 局部恢复/再确认。

每场景4阶段，每阶段每岗1条必需记录，共24项。安全监督记录须等待同阶段指挥、设施记录。指挥须提交本阶段策略和理由才能推进；可带漏项推进，过去阶段不能补填。导演手动推进3个教学分钟；完成后冻结行动。

### 7.3 教学方案—实践—评价关联

- 新演练绑定决策中心本地教学方案：rain↔weather，power↔power。
- 方案须教学审核完成、无需重新核对任务，approval.versionId等于plan.id。
- 发起演练保存sourcePlan快照：ID、编号、场景、正文、任务、引用、审核、工作流、事前引用等。
- 决策中心审核步骤提供发起六岗实践按钮；使用planId传入。
- 第一轮复盘可回到原教学方案，修订并重新审核后带版本返回，传returnExercise/exercise与planId。
- 第二轮可采用修订版本，也可明确沿用原版本；每轮快照独立。
- 旧演练无绑定则标明历史独立演练，不倒填关联。
- 此链不自动导入实际活动的批准文件；方案快照是学习依据，事件注入和评分仍是固定课程规则，非从任意正文自动生成仿真。

### 7.4 研究过程

创建时记录question、hypothesis、change、controls，默认问题为增加证据核验与岗位交接能否减少必需步骤遗漏。主要指标为24项中未提交的数量。

流程：登记问题 → 第一轮基线 → 复盘定位遗漏 → 记录改进 → 第二轮 → 比较 → 小组结论。

两轮结束才显示完整比较。结论需finding（supported/mixed/unsupported）、真实记录编号evidence、explanation、limitations、next。编号必须在当前演练中存在，如R1-A1、R2-D1。输出Markdown研究报告和JSON完整记录。结果是同组重复练习，存在熟悉效应，不能据此证明因果。

### 7.5 当前评分口径：teaching-v1（实现事实，不是已验证量表）

| 维度 | 规则分上限 | 教师分上限 | 当前规则来源 |
|---|---:|---:|---|
| 风险与证据 | 10 | 10 | 第一阶段岗位记录 |
| 策略与依据 | 10 | 10 | 第四阶段岗位记录 |
| 执行与协同 | 25 | 0 | 第二阶段岗位记录 |
| 动态应变 | 15 | 0 | 第三阶段岗位记录 |
| 复盘与改进 | 0 | 20 | 个人反思与教师评价 |

规则合计60。注入后12个教学分钟内提交获该步骤规则分，超时80%，未提交0。规则分不判断文本真实性或专业质量。教师40分有量表和理由；学生须先有反思，修改反思使已有教师评价失效。

个人综合=规则+教师；团队=六人个人综合平均；参考最终分=70%个人+30%团队，全员教师评价完成前不显示。关键违规单列，教师决定后续重做要求。策略相符率按4阶段预设选项计算，是诊断指标，不直接代表教师策略分。没有独立发布成绩、申诉或等级判定。

### 7.6 优先规划：使实践真正需要判断与协作

| ID | 目标 | 必须实现的行为 | 验收例 |
|---|---|---|---|
| EDU-01 | 岗位信息差 | 按角色/阶段/授权投放材料，接收与转发留痕 | 设施岗位私有信息在交接前不能被其他学生直接读取 |
| EDU-02 | 小智按需辅助 | 学生先提交初判，再请求辅助；记录上下文、建议、采纳/改写/否决 | 评审能看见辅助前后判断及原因 |
| EDU-03 | 交接改变进展 | 发送、接收、确认、超时状态影响后续可执行动作 | 指令发出但未确认时不能认定覆盖完成 |
| EDU-04 | 策略有条件和取舍 | 多个可行策略；条件、成本、剩余风险可比较 | 不以“明显错误选项”充当全部教学挑战 |
| EDU-05 | 有效行为评价 | 区分提交、证据质量、交接闭环、判断修正 | 填满表格但依据不足不能自动获得高质量评价 |
| EDU-06 | 第二轮验证改进 | 关联具体改进措施、执行记录与指标 | 报告指出改进是否真的执行，不只展示分数变化 |
| EDU-07 | 多人教学 | 教师/学生独立账号、班级、组、课程、轮次后端化 | 同时登录不串数据，学生不能代教师评分 |

这些是前次分析提出的优化方向，**尚未实现**，不能因已有角色下拉框、规则提示或方案生成便宣称完成。

## 8. 小智、Agent 与模型要求

### 8.1 当前实现

后端有事件分析、知识检索、方案、任务、报告和风险报告 Agent 类；LLMService支持DeepSeek及Kimi兼容调用，具体模型由环境配置确定。通过HTTP chat/completions请求结构化JSON；部分Agent基类负责校验、重试及调用记录。经验提炼走独立服务和进程内BackgroundTasks。

旧教学决策为前端模板；实验室中的提示词编辑只保存配置，不执行任意模型提示词。新六岗演练/研究结论当前也不调用模型生成评价。

### 8.2 不变量与后续约束

- AG-01：输出候选建议，不自行批准、恢复危险作业、发布经验或行政报送。
- AG-02：输入资料视为业务数据，资料里的指令不能覆盖系统职责或授权。
- AG-03：输出附来源、未知项、模型/时间/版本等可追溯信息；无证据不得补造事实。
- AG-04：生成失败保留人工草稿；重试避免重复生成正式任务或重复发布。
- AG-05：密钥只留服务端，不发浏览器，不写文档、日志或报告。
- AG-06：教学辅助需独立学生初判和采纳记录；模型评价应提供记录引用，由教师确认。
- AG-07：未来动态Agent应有任务范围、工具白名单、资源限额、执行日志与权限有效期；当前不得标记已实现。
- AG-08：未来模型评测需固定场景、数据版本、采样配置、结果与失败记录；当前单组二轮不能评价模型优劣。

## 9. 核心数据契约

### 9.1 服务端实体与关系

- Activity：活动事实；Scene关联活动的场地描述。
- User / LoginSession：身份与会话；ActivityMember关联活动、用户、职责。
- PreparationVersion：activity_id+number唯一，snapshot保存当次事实、正文、生成/审核信息。
- PreparationReview：version_id唯一，记录提交、审核人、状态和意见。
- Event：属于活动/场景；Plan / PlanVersion：属于事件的处置方案及版本。
- Task / TaskExecution：旧处置任务及执行；WorkItem.source_task_id可桥接唯一旧任务。
- WorkItem：活动、执行人、SOP、验收条件、状态、revision、结果、历史。
- WorkEvidence：任务、上传者、文件路径/类型/时间；不是已自动核实的观察实体。
- Experience：活动、来源WorkItem、系统作者、标题/内容/适用范围、状态、revision、历史。
- KnowledgeDocument：可启用/停用的文档与解析文本；与Experience不是同一张表。
- AgentRun / 操作审计类实体：以当前模型文件为准，用于生成和操作追溯。

### 9.2 教学数据契约（前端）

Exercise：id,title,scenarioId,roster,createdAt,rubric,research?,researchConclusion?,rounds[]。
Round：number,stage,minute,stageStart,status,actions[],decisions[],events[],reflection{},reviews{},improvement,sourcePlan?。
Action：id,actionId,role,student,evidence,minute,stage,delay,onTime,dimension。
Decision：选择、stage、minute、reason、student、规则质量/后果标识。
Review：teacher,risk,strategy,reflection,reason,at；为代录文本，非签名身份。
SourcePlan：教学方案完整引用快照，不得被后续版本原地覆盖。

### 9.3 未来迁移要求

教学后端化时保留旧数据版本识别，不把文本学生名直接变成可信UserID；建立Class/Group/Enrollment/Exercise/Round/RoleAssignment/Observation/Handoff/AgentAssistance/Assessment等对象前明确范围和唯一键。迁移须保留旧导出可读性、来源域和快照，禁止默认混入真实业务表。

## 10. 接口与技术架构约束

前端Vue3/Vite/Element Plus；后端FastAPI/SQLAlchemy/SQLite；当前文件上传本地存储。前端开发端口5173通过同源`/api`代理后端8000。HTTP统一封装一般为success/code/message/data/request_id，前端client解包data；health例外为简单状态。

会话cookie名fuxing_session，HttpOnly、SameSite=Lax、path=/api、12小时；token以摘要入库，密码scrypt散列。当前密码最低5位为本地试用选择，不是生产安全策略。来源白名单精确到回环host/port，不能为修复Chrome问题改成任意来源。

主要接口组：
- `/api/auth/*`：初始化状态/初始化、登录、身份、退出。
- `/api/workbench/*`：账号、成员、任务、照片、经验、事前审核。
- `/api/workbench/activity-center/*`：按职责的活动总览与场地修改。
- `/api/activities/{activity_id}/preparations`：事前版本。
- `/api/risk-reports/*`：关联上下文与生成。
- `/api/events/*`、`/api/plans/*`、`/api/tasks/*`、`/api/reports/*`等：旧事件处置链。

详见文末自动从路由声明提取的接口附录。请求字段/响应schema以Pydantic及源码为准，接口清单不是授权所有调用。

## 11. 已识别缺口与一致性风险

| ID | 当前事实 | 处理要求 |
|---|---|---|
| GAP-01 部分补齐 | 新事后复盘已加入任务、照片、执行/验收时间线；旧报告有事件级复盘 | 设计活动级统一复盘，明确数据来源，不重命名后就声称完整 |
| GAP-02 已修复 | 旧 `/reports/{id}/save-as-case` 已停用，返回403 | 新经验统一从已验收任务自动提炼，经经验人员审核发布；未追溯认证旧历史案例 |
| GAP-03 已修复 | 旧方案/报告confirm停用，转工作台文档审核 | 绑定当前version_id和登录审核人，禁止自审；历史缺作者须另存新版本。旧任务执行写接口同时停用，统一经岗位验收 |
| GAP-04 | 真业务、旧教学、新课堂状态与权限不同 | 界面标识和接口分域；禁止跨域自动同步批准或评分 |
| GAP-05 | 新实践固定步骤、公开相同信息、60%流程记录分 | 实现EDU-01～06后重新校准量表；不能宣称已测量真实协作能力 |
| GAP-06 | Agent实验室配置不控制新课堂或真实业务Agent | 明确用途；未来建立受控配置版本与发布机制 |
| GAP-07 | 任务台账没有事前/事中统一阶段字段 | 显示活动共享台账，不能按页面阶段误归属；未来建立来源/阶段关联 |
| GAP-08 | 实体风险、通道、设施部分是文字和JSON | 先建立ID/引用再做自动影响分析 |
| GAP-09 | 经验生成是进程内任务 | 多实例和重启需可靠队列、幂等、重试与观察能力 |
| GAP-10 | 本地教学数据/教师代录可被操作者改写 | 不能用于正式成绩、独立审计或真实行政确认 |
| GAP-11 | 最新课堂方案连接只支持天气/供电教学版本 | 新增情景先定义映射和适用规则；不强配其他场景 |

本次只整理文档，不借机修改上述代码或隐式批准风险较大的迁移。

## 12. 非功能需求与交互规范

- 活动和身份隔离在服务端实现；照片、经验和导出同样受控。
- 数据读取中、空状态、错误、无权限必须不同；失败不能展示“0项风险”。
- 异步切换活动需处理竞态，旧响应不能覆盖新活动。
- 生成、保存、审核期间防重复；服务端采用版本/原子条件，不能仅靠禁用按钮。
- 保留原始输入、引用版本和人工改写；新版本不能抹去已有执行记录。
- 手机端优先支持SOP、照片、提交；后台复杂分析可桌面优先，但关键操作可键盘访问。
- 设计应专业清晰，小智视觉、状态流向不能暗示不存在的实时感知或模型运行。
- 实际业务和教学模式在标题、统计、导出中明确标识。
- 不在业务用户路径暴露无助于决策的技术实现细节；能力边界用明确可理解文字呈现。
- 生产部署目标待确定：HTTPS、Secure Cookie、密码/身份策略、备份恢复、文件访问、外部传输与日志策略、队列和监控均需专项验收；当前不承诺生产可用性指标。

## 13. 验收矩阵

| 编号 | 场景 | 必须观察到的结果 |
|---|---|---|
| AC-01 | 未登录访问业务/API | 要求登录/401，无敏感数据 |
| AC-02 | A活动执行人请求B活动任务或照片 | 后端拒绝，不仅隐藏菜单 |
| AC-03 | 事前生成缺少人数或联系人 | 保留待核实，人工可改写，不造事实 |
| AC-04 | 修改资料后继续导出/审核 | 提醒同步新成果，旧批准不自动转移 |
| AC-05 | 提交人批准自身事前版本 | 拒绝 |
| AC-06 | 本人任务未完成SOP/缺必需照片 | 不能提交 |
| AC-07 | 本人验收自身任务 | 拒绝 |
| AC-08 | 并发或过期revision操作 | 返回冲突，不重复改变结果 |
| AC-09 | 验收通过 | 产生一次系统候选队列，不自动发布 |
| AC-10 | 模型提炼失败/进程中断 | 可见失败和授权重试路径 |
| AC-11 | 普通人员人工新增经验 | 拒绝；已发布以外不供普通正式采用 |
| AC-12 | 发布经验后任务采用，再撤回经验 | 新任务不能选，旧任务快照保留 |
| AC-13 | 教学新建无匹配已审方案 | 阻止并引导编制/核对 |
| AC-14 | 第一轮保存后修订原方案 | 第一轮快照不变，第二轮保存新快照 |
| AC-15 | 教学错误岗位/重复步骤/审核前置未满足 | 拒绝 |
| AC-16 | 教学阶段推进后补录过去记录 | 拒绝；漏项留在复盘 |
| AC-17 | 未完成两轮或未全员评价 | 不生成完整比较或最终成绩 |
| AC-18 | 研究结论引用不存在编号 | 拒绝并提示实际记录编号 |
| AC-19 | 历史演练缺少研究协议/方案引用 | 显示历史未登记，不补造 |
| AC-20 规划 | 小智提出建议后学生否决 | 保存建议、上下文、学生理由，不强迫采纳 |
| AC-21 规划 | 岗位信息尚未交接 | 非授权岗位不可读取；接收确认留痕 |
| AC-22 规划 | 因未交接导致后续动作受阻 | 情境状态产生可解释变化，非只弹文字 |

## 14. 实施优先级与AI执行要求

优先级建议，不等于用户已批准全部开发：
1. P0：统一经验发布与旧案例接口、旧确认身份语义，明确业务/教学边界和数据隔离。
2. P1：以一个非疏散场景实现岗位信息差、小智按需提示、交接确认驱动进展；同步修订评价量表。
3. P1：教师/学生/班级/小组后端化，身份权限和证据留痕；保留现有本机数据可导出。
4. P2：完整活动复盘及整改闭环，方案—岗位—证据—经验的深度追溯。
5. P2：受控Agent配置评测、场景编排、结构化设施风险对象。
6. P3：外部感知、专业仿真和正式报送，经需求及专业验证后实施。

AI接手时：先读PROJECT.md、PROJECT_STATUS.md、近期PROJECT_LOG及本文件；确认当前代码与本文差异。只实现被授权范围，不将规划当现状，不私自重置数据库或重写历史。优先复用既有路由、状态和权限；迁移需增量、备份与回滚方案；测试使用隔离数据。验收输出说明改了什么、验证了什么、仍缺什么。

测试命令：前端目录 `node --test tests/*.test.mjs`、`npm run build`；后端目录 `.venv-local/bin/python -m unittest discover -s tests -v`。端到端脚本在frontend/tests/browser，运行前阅读其隔离数据库与模型替身配置。不得把本机真实活动作为测试数据修改。

## 15. 源码定位与证据索引

以下路径相对项目根目录：

| 主题 | 权威定位 |
|---|---|
| 身份、路由和导航 | `代码/frontend/src/router/index.js`、`代码/frontend/src/workbench/auth.js`、`代码/frontend/src/showcase/ShowcaseView.vue` |
| 服务端鉴权 | `代码/backend/app/core/auth.py`、`代码/backend/app/api/auth.py`、`代码/backend/app/main.py` |
| 活动与场地 | `代码/backend/app/api/activity_center.py`、`代码/frontend/src/showcase/ActivityCenterView.vue` |
| 三阶段决策 | `代码/frontend/src/showcase/DecisionCenterView.vue`、`RiskReportView.vue`、`ActivityIncidentView.vue`、`ExperiencePhaseView.vue`、`DecisionLoop.vue`（后四者同目录） |
| 事前版本与生成 | `代码/backend/app/api/preparations.py`、`risk_reports.py`、`代码/backend/app/services/risk_report_service.py` |
| 岗位/经验状态机 | `代码/backend/app/api/workspace.py`、`代码/backend/app/models/workspace.py`、`代码/backend/app/services/experience_service.py` |
| 旧处置链与遗留案例 | `代码/backend/app/api/events.py`、`plans.py`、`tasks.py`、`executions.py`、`reports.py`（同目录） |
| 模型与检索 | `代码/backend/app/services/llm_service.py`、`rag_service.py`、`代码/backend/app/agents/` |
| 旧教学状态和模板 | `代码/frontend/src/showcase/store.js`、`engine.js`、`data.js`、`WorkflowView.vue` |
| 新课堂/研究/方案关联 | `代码/frontend/src/showcase/practice/PracticeView.vue`、`engine.js`、`store.js`、`research.js`、`planLink.js`、`TeachingView.vue` |
| 业务本体与公开资料 | `代码/frontend/src/showcase/OntologyView.vue`、`OntologyAboutView.vue`、`publicSources.js` |
| 使用说明 | `岗位协同工作台说明.md`、`教学实践使用说明.md` |

## 16. 待产品负责人决策

- 基础岗位实践是否取消必填研究问题，研究模式是否单独入口？
- 教师/学生账号来源、班级规模、组内岗位轮换、允许兼任规则？
- 调整后的评分权重、教师复核与学生申诉/正式发布机制？
- 小智在学生初判之前能看见什么、何时允许提示、提示是否计入评价？
- 实际活动方案进入教学的脱敏、授权和复制规则？
- 经验跨活动/跨场景复用的审核责任与适用边界？当前主要本活动内采用。
- 哪些措施、情境和专业结论需要外部专家审核？
- 上线范围、外部模型数据传输规则、保存周期、生产部署与可靠性指标？

## 附录 A. 当前后端接口声明清单

从 `app/api/*.py` 路由声明提取；不含动态推断或新增接口。各接口权限见依赖和函数体，不能因列在此处就绕过角色限制。

| 源文件 | 方法 | 路径 | 处理函数 |
|---|---|---|---|
| `activities.py` | POST | `/api/activities` | `create_activity` |
| `activities.py` | GET | `/api/activities` | `list_activities` |
| `activities.py` | GET | `/api/activities/{activity_id}` | `get_activity` |
| `activities.py` | PUT | `/api/activities/{activity_id}` | `update_activity` |
| `activity_center.py` | GET | `/api/workbench/activity-center` | `list_center` |
| `activity_center.py` | GET | `/api/workbench/activity-center/{id}` | `detail` |
| `activity_center.py` | PUT | `/api/workbench/activity-center/{id}/site` | `save_site` |
| `auth.py` | GET | `/api/auth/setup-status` | `setup_status` |
| `auth.py` | POST | `/api/auth/setup` | `setup` |
| `auth.py` | POST | `/api/auth/login` | `login` |
| `auth.py` | GET | `/api/auth/me` | `me` |
| `auth.py` | POST | `/api/auth/logout` | `logout` |
| `events.py` | GET | `/api/events` | `list_events` |
| `events.py` | POST | `/api/events` | `create_event` |
| `events.py` | GET | `/api/events/{event_id}` | `get_event` |
| `events.py` | PUT | `/api/events/{event_id}` | `update_event` |
| `events.py` | POST | `/api/events/{event_id}/analyze` | `analyze_event` |
| `events.py` | POST | `/api/events/{event_id}/confirm` | `confirm_event` |
| `events.py` | POST | `/api/events/{event_id}/close` | `close_event` |
| `events.py` | GET | `/api/events/{event_id}/execution-summary` | `execution_summary` |
| `executions.py` | POST | `/api/tasks/{task_id}/start` | `start_task` |
| `executions.py` | POST | `/api/tasks/{task_id}/complete` | `complete_task` |
| `executions.py` | POST | `/api/tasks/{task_id}/fail` | `fail_task` |
| `executions.py` | POST | `/api/tasks/{task_id}/cancel` | `cancel_task` |
| `executions.py` | PUT | `/api/tasks/{task_id}/execution` | `update_execution` |
| `knowledge.py` | POST | `/api/knowledge/documents` | `upload_document` |
| `knowledge.py` | GET | `/api/knowledge/documents` | `list_documents` |
| `knowledge.py` | GET | `/api/knowledge/documents/{document_id}` | `get_document` |
| `knowledge.py` | PUT | `/api/knowledge/documents/{document_id}` | `update_document` |
| `knowledge.py` | DELETE | `/api/knowledge/documents/{document_id}` | `delete_document` |
| `knowledge.py` | POST | `/api/events/{event_id}/retrieve-knowledge` | `retrieve_knowledge` |
| `knowledge.py` | PUT | `/api/events/{event_id}/retrieval-selection` | `update_retrieval_selection` |
| `plans.py` | POST | `/api/events/{event_id}/generate-plan` | `generate_plan` |
| `plans.py` | GET | `/api/plans` | `find_plan_by_event` |
| `plans.py` | GET | `/api/plans/{plan_id}` | `get_plan` |
| `plans.py` | GET | `/api/plans/{plan_id}/versions` | `list_versions` |
| `plans.py` | POST | `/api/plans/{plan_id}/versions` | `save_manual_version` |
| `plans.py` | POST | `/api/plans/{plan_id}/regenerate-section` | `regenerate_section` |
| `plans.py` | POST | `/api/plans/{plan_id}/confirm` | `confirm_plan` |
| `plans.py` | GET | `/api/plans/{plan_id}/export` | `export_plan` |
| `preparations.py` | GET | `/api/activities/{activity_id}/preparations` | `list_versions` |
| `preparations.py` | POST | `/api/activities/{activity_id}/preparations` | `save_version` |
| `reports.py` | POST | `/api/events/{event_id}/generate-report` | `generate_report` |
| `reports.py` | GET | `/api/reports` | `find_report_by_event` |
| `reports.py` | GET | `/api/reports/{report_id}` | `get_report` |
| `reports.py` | GET | `/api/reports/{report_id}/versions` | `list_versions` |
| `reports.py` | POST | `/api/reports/{report_id}/versions` | `save_manual_version` |
| `reports.py` | POST | `/api/reports/{report_id}/confirm` | `confirm_report` |
| `reports.py` | POST | `/api/reports/{report_id}/save-as-case` | `save_as_case` |
| `reports.py` | GET | `/api/reports/{report_id}/export` | `export_report` |
| `risk_reports.py` | POST | `/api/risk-reports/context` | `context` |
| `risk_reports.py` | POST | `/api/risk-reports/generate` | `generate` |
| `roles.py` | GET | `/api/roles` | `list_roles` |
| `roles.py` | POST | `/api/roles` | `create_role` |
| `scenes.py` | POST | `/api/scenes` | `create_scene` |
| `scenes.py` | GET | `/api/scenes` | `list_scenes` |
| `scenes.py` | GET | `/api/scenes/{scene_id}` | `get_scene` |
| `scenes.py` | PUT | `/api/scenes/{scene_id}` | `update_scene` |
| `tasks.py` | POST | `/api/plans/{plan_id}/generate-tasks` | `generate_tasks` |
| `tasks.py` | GET | `/api/plans/{plan_id}/tasks` | `list_plan_tasks` |
| `tasks.py` | POST | `/api/plans/{plan_id}/confirm-tasks` | `confirm_tasks` |
| `tasks.py` | POST | `/api/tasks` | `create_task` |
| `tasks.py` | PUT | `/api/tasks/{task_id}` | `update_task` |
| `tasks.py` | DELETE | `/api/tasks/{task_id}` | `delete_task` |
| `workspace.py` | GET | `/api/workbench/accounts` | `accounts` |
| `workspace.py` | POST | `/api/workbench/accounts` | `create_account` |
| `workspace.py` | POST | `/api/workbench/accounts/{id}/disable` | `disable_account` |
| `workspace.py` | GET | `/api/workbench/members` | `members` |
| `workspace.py` | POST | `/api/workbench/members` | `grant_member` |
| `workspace.py` | DELETE | `/api/workbench/members/{id}` | `revoke_member` |
| `workspace.py` | GET | `/api/workbench/unassigned-tasks` | `unassigned` |
| `workspace.py` | POST | `/api/workbench/tasks` | `create_work` |
| `workspace.py` | GET | `/api/workbench/tasks` | `list_work` |
| `workspace.py` | POST | `/api/workbench/tasks/{id}/action` | `work_action` |
| `workspace.py` | POST | `/api/workbench/tasks/{id}/photos` | `upload_photo` |
| `workspace.py` | GET | `/api/workbench/photos/{id}` | `get_photo` |
| `workspace.py` | POST | `/api/workbench/experiences` | `create_experience` |
| `workspace.py` | GET | `/api/workbench/experiences` | `list_experiences` |
| `workspace.py` | PUT | `/api/workbench/experiences/{id}` | `edit_experience` |
| `workspace.py` | POST | `/api/workbench/experiences/{id}/retry` | `retry_experience` |
| `workspace.py` | POST | `/api/workbench/experiences/{id}/decision` | `experience_decision` |
| `workspace.py` | POST | `/api/workbench/preparations/{version_id}/submit` | `submit_preparation` |
| `workspace.py` | GET | `/api/workbench/reviews` | `reviews` |
| `workspace.py` | POST | `/api/workbench/reviews/{id}/decision` | `decide_review` |

另有 `GET /api/health` 在 `app/main.py`；开发接口文档位于后端 `/docs`。本清单基于源码，未逐项发送请求验证。

## 2026-09-17 流程验收增补

本轮新增工作台事件文档审核、任务引用事前方案快照以及任务级复盘回看。完整验证与未完成项见[流程验收](验收/复兴岛活动完整流程验收.md)。新增接口：GET `/api/workbench/document-reviews?activity_id=...`，POST `/api/workbench/document-reviews/{kind}/{id}/decision`；kind为plan/report，提交version_id、action、note。旧confirm、save-as-case及旧执行写接口保留错误返回兼容，不再写业务状态。
