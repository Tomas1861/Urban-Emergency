// 业务对象与关系：每个对象对应真实的数据表，每条关系对应真实的外键或流程规则，不放没有载体的概念。
// target 是"进入对应业务页面处理"的落点（OntologyView 的 enter）。
export const layers = [
  { id: 'context', title: '组织与现场', english: 'CONTEXT', color: '#3f8f84' },
  { id: 'prepare', title: '事前筹备', english: 'PREPARE', color: '#6f86a3' },
  { id: 'respond', title: '事中处置', english: 'RESPOND', color: '#c27c5a' },
  { id: 'act', title: '行动与核验', english: 'ACTION', color: '#b8913f' },
  { id: 'learn', title: '复盘与经验', english: 'LEARNING', color: '#8a79b0' },
  { id: 'assist', title: '智能辅助与教学', english: 'ASSIST', color: '#6f9a5b' },
]

export const objects = [
  ['activity', 'context', '活动', '业务主线', 'Flag', '一场活动的基本资料与协同范围，其他对象都挂在活动下面。',
    [['载体', '活动表（activities）'], ['主要事实', '时间、地点、预计人数、活动说明'], ['边界', '管理员创建，协调人员维护；预计人数为登记数，不是核定容量']], 'activities'],
  ['site', 'context', '场地与区域', '空间资料', 'MapLocation', '活动使用的场地、出入口、通道、设施和资源说明。',
    [['载体', '场地表、场地区域表，归属活动'], ['关联', '事件可指向发生的场地'], ['边界', '通道、设施目前仍是文字资料，没有独立对象标识，不推断它们与任务的关系']], 'site'],
  ['role', 'context', '岗位目录', '全局字典', 'Postcard', 'AI 生成任务时可选的岗位清单（保安、引导员、设施保障、总指挥、保洁），任务的责任主体必须来自这里。',
    [['载体', '岗位表（roles），全局共用，不分活动'], ['关联', '每项处置任务指向一个岗位'], ['边界', '目录里的岗位与活动登记的岗位名称须保持一致；目录外的岗位无法确认任务清单']], 'people'],
  ['membership', 'context', '人员与活动职责', '责任关系', 'User', '账号通过活动授权承担职责；岗位名称描述分工，权限由职责决定。',
    [['关系键', '活动 + 账号 + 职责'], ['四种职责', '现场执行 / 协同调度 / 审核批准 / 经验审核'], ['边界', '授权不等于到岗；撤销或停用后不能继续操作']], 'people'],

  ['check', 'prepare', '关键资料核实', '事实门槛', 'Checked', '容量、通道出口、到岗、资源联络、气象避险等资料，按"分派 → 举证 → 独立核验"逐项核实。',
    [['载体', '活动核实项（activity_checks），带有效期和修订号'], ['规则', '责任人提交依据，另一人核验；过期自动失效'], ['边界', '全部核实通过才允许批准事前方案；核实通过不等于现场安全']], 'plan'],
  ['preparation', 'prepare', '事前方案', '版本成果', 'Document', '风险报告和活动预案，保存为活动下不可变的版本，含风险、人员与措施。',
    [['载体', '方案版本表（preparation_versions）'], ['来源', '活动资料与模型初稿，须人工核对；风险与措施保存在版本内容里，没有独立风险台账'], ['边界', '资料修改须另存新版本再送审，旧批准不会自动更新']], 'plan'],
  ['review', 'prepare', '方案审核', '人工决策', 'DocumentChecked', '审核对象是提交的某一个版本，审核人身份来自登录会话。',
    [['载体', '方案审核记录（preparation_reviews）'], ['状态', '待审核 → 批准 / 退回'], ['边界', '提交人不能批准自己的方案；审核意见不等于行政审批']], 'reviews'],

  ['event', 'respond', '突发事件', '事中起点', 'Warning', '现场发生的突发情况，录入原文并由模型提取结构化字段，经独立审核人确认后进入处置。',
    [['载体', '事件表（events），保留原文和结构化数据'], ['关联', '属于活动，可指向场地'], ['边界', '原文没有的日期、人数、时长会被纠正或移除并写入信息缺口；风险等级由模型判断，须人工确认']], 'events'],
  ['retrieval', 'respond', '依据检索', '选用依据', 'Search', '为事件检索可用依据：启用的知识文档、本活动已批准的事前方案、本活动已发布经验，由人选定。',
    [['载体', '检索记录（retrieval_records），保存结果与所选依据'], ['排序', '按文本相关度，已发布经验低于阈值不带回'], ['边界', '检索是词频向量相似度，不理解同义改写']], 'events'],
  ['plan', 'respond', '处置方案', '版本成果', 'Notebook', '九段式处置方案：事件概况、目标、原则、职责、流程、岗位要求、报告机制、升降级条件、知识引用。',
    [['载体', '处置方案与版本（plans / plan_versions），含引用'], ['来源', '模型起草，引用必须来自选定依据；生成时附"输出与依据对应校验"'], ['边界', '须另一位审核人批准后才能生成任务']], 'events'],
  ['task', 'respond', '处置任务', '执行对象', 'List', '由已批准方案分解的岗位任务，带阶段、地点、依赖、完成标准。',
    [['载体', '任务表（tasks），指向方案版本和岗位'], ['规则', '确认时校验：阶段须在方案里、岗位须在目录里、依赖须指向清单内的任务且不能成环'], ['边界', '任务清单由审核人确认，协调人员不能自行确认']], 'events'],

  ['work', 'act', '派工与执行', '执行对象', 'Operation', '把处置任务（或独立巡查、保障任务）分派给具体账号，记录 SOP、进度和结果。',
    [['载体', '工作项表（work_items），可通过 source_task_id 指向处置任务'], ['状态', '待开始 → 执行 → 提交 → 验收 / 退回'], ['边界', '前置任务验收后才能开始后续任务；执行人不能验收自己的任务']], 'tasks'],
  ['evidence', 'act', '现场证据', '依据记录', 'Camera', '任务照片、逐项完成情况和结果说明，供核验使用。',
    [['载体', '证据表（work_evidence），指向工作项'], ['访问', '受任务和活动职责限制'], ['边界', '上传照片不等于措施有效；系统没有自动识别图片内容']], 'tasks'],
  ['acceptance', 'act', '独立验收', '人工决策', 'CircleCheck', '另一位人员核对结果与证据，通过或要求补做。',
    [['载体', '工作项的状态与操作历史'], ['触发', '验收通过后自动排队提炼经验，并让后续依赖任务可以开始'], ['边界', '验收不代表整体风险解除']], 'reviews'],

  ['report', 'learn', '复盘报告', '版本成果', 'DataAnalysis', '事件结束后生成的复盘：时间线、岗位执行统计、有效做法、问题、改进建议。',
    [['载体', '复盘报告与版本（reports / report_versions）'], ['来源', '统计数字由代码计算，时间线取自真实执行时间，陈述取自事件、方案和执行人的提交与验收原话'], ['边界', '须另一位审核人批准；报告不能直接写入可用案例']], 'events'],
  ['experience', 'learn', '经验', '知识沉淀', 'Collection', '验收后由模型提炼候选，经验审核员核对来源、适用边界后发布、退回或撤回。',
    [['载体', '经验表（workspace_experiences），指向来源工作项'], ['复用', '只有已发布经验才会被后续检索带回'], ['边界', '提炼内容里的编号和时间点必须来自来源记录；撤回后停止新采用']], 'experience'],
  ['adoption', 'learn', '经验采用快照', '追溯关系', 'Connection', '任务采用经验时，保留当时的版本、内容和适用范围。',
    [['载体', '工作项操作历史里的采用记录'], ['关联', '经验、版本、工作项'], ['边界', '后续撤回不改写历史采用；已撤回的经验不能继续采用']], 'tasks'],

  ['agent', 'assist', 'Agent 调用', '智能辅助', 'MagicStick', '事件分析、风险报告、处置方案、任务分解、复盘、经验提炼、教学辅导，每次调用都留痕。',
    [['载体', '调用记录（agent_runs）：提示词、原始输出、解析结果、耗时、对应校验结果'], ['规则', '输出须通过结构校验和"输出与依据对应校验"；越界的输出会被打回重试'], ['边界', 'Agent 只出初稿或候选，不批准、不派单、不宣布安全']], 'workflow'],
  ['teaching', 'assist', '教学课堂', '教学映射', 'School', '教师开设的独立教学活动：六个学生岗位分别映射到四种职责，复用同一套业务机制。',
    [['载体', '教学课堂与岗位（teaching_sessions / teaching_seats），各绑定一个独立教学活动'], ['规则', '学生先独立判断，再看小智建议，并写明采纳或否决理由'], ['边界', '不复制真实业务数据；教学结果不等同现场效果']], 'teaching'],
].map(([id, layer, name, type, icon, desc, facts, target]) => ({ id, layer, name, type, icon, desc, facts, target }))

// [起点, 终点, 关系]——全部有外键或明确的流程规则作依据。
export const relations = [
  ['activity', 'site', '使用场地'], ['activity', 'membership', '授权职责'], ['activity', 'check', '须核实'], ['activity', 'preparation', '保存版本'],
  ['membership', 'check', '举证与核验'], ['check', 'preparation', '全部核实才能批准'], ['preparation', 'review', '提交审核'], ['membership', 'review', '审核职责'],
  ['activity', 'event', '发生事件'], ['site', 'event', '发生地点'], ['event', 'retrieval', '检索依据'], ['preparation', 'retrieval', '已批准方案作依据'],
  ['experience', 'retrieval', '已发布经验作依据'], ['retrieval', 'plan', '选用依据'], ['event', 'plan', '处置对象'], ['plan', 'task', '分解为任务'], ['role', 'task', '责任岗位'],
  ['task', 'work', '分派到人'], ['membership', 'work', '执行人'], ['work', 'evidence', '提交依据'], ['work', 'acceptance', '独立验收'], ['evidence', 'acceptance', '支撑核验'],
  ['acceptance', 'experience', '通过后提炼候选'], ['experience', 'adoption', '发布后可采用'], ['adoption', 'work', '保留采用快照'],
  ['event', 'report', '复盘对象'], ['work', 'report', '执行记录汇总'],
  ['agent', 'event', '分析事件'], ['agent', 'preparation', '起草风险报告'], ['agent', 'plan', '起草方案'], ['agent', 'task', '分解任务'], ['agent', 'report', '起草复盘'], ['agent', 'experience', '提炼候选'],
  ['teaching', 'activity', '独立教学活动'], ['teaching', 'membership', '岗位映射为职责'],
]

// 对象对应实际记录页里的哪一类记录（没有的对象不单独列出）。
export const recordTypes = {
  activity: '活动', site: '场地', membership: '人员职责', check: '资料核实', preparation: '方案版本', review: '方案版本',
  event: '事件', plan: '处置方案', task: '处置任务', work: '派工任务', evidence: '证据', acceptance: '派工任务',
  report: '复盘报告', experience: '经验', adoption: '派工任务',
}
