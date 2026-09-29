# 重大演绎活动应急预案智能生成系统MVP需求规格

## 一、MVP建设目标

MVP面向重大演绎活动中的典型突发事件，重点实现以下三项核心能力：

1. **应急预案智能生成**：根据活动场景、事件信息和知识库内容，生成结构完整、依据可追溯的应急预案；
2. **岗位任务清单自动分解**：将确认后的应急预案分解为不同岗位可直接执行的结构化任务；
3. **复盘报告智能生成**：根据事件信息、最终预案、岗位任务及任务执行记录，自动形成复盘报告和改进建议。

MVP不建设实时监测、人员定位、人群疏散仿真、自动资源优化和真实任务派发系统。

MVP的完整业务闭环为：

> 创建活动场景 → 录入突发事件 → 事件结构化 → 检索知识 → 生成预案 → 人工审核 → 确认预案 → 分解岗位任务 → 人工调整任务 → 模拟记录执行情况 → 生成复盘报告 → 人工修订 → 沉淀为案例。

------

# 二、MVP用户角色

## 1. 系统管理员

负责系统基础配置，包括：

- 用户管理；
- 场景管理；
- 岗位管理；
- 知识库管理；
- 模型参数配置；
- 预案模板管理；
- 复盘报告模板管理；
- 系统日志查看。

## 2. 教师或实验组织者

负责创建实验场景和事件，主要权限包括：

- 创建活动；
- 配置场景；
- 录入事件；
- 生成和修改预案；
- 确认岗位任务；
- 填写或模拟任务执行结果；
- 生成复盘报告；
- 查看历史版本。

## 3. 学生或实验参与者

根据教师设置的权限，可以：

- 查看活动与事件；
- 运行预案生成；
- 修改预案；
- 调整岗位任务；
- 填写任务执行结果；
- 生成复盘报告；
- 提交实验结果。

MVP阶段可简化为两类权限：

- 管理员；
- 普通用户。

------

# 三、核心业务对象

系统围绕以下七类业务对象运行：

1. **活动项目**：某次重大演绎活动；
2. **活动场景**：活动地点、区域、岗位和基本资源；
3. **突发事件**：活动过程中发生的具体事件；
4. **知识文档**：预案、案例、岗位职责和场景资料；
5. **应急预案**：针对具体事件生成的处置方案；
6. **岗位任务**：从预案中分解出的可执行任务；
7. **复盘报告**：根据事件处置过程形成的总结报告。

对象关系如下：

```text
活动项目
   └──活动场景
         └──突发事件
               ├──应急预案
               │      └──岗位任务
               │             └──任务执行记录
               └──复盘报告

知识文档
   ├──支撑事件分析
   ├──支撑预案生成
   ├──支撑任务分解
   └──支撑复盘改进
```

------

# 四、MVP总体业务状态流

## 1. 活动状态

```text
草稿
  ↓
已启用
  ↓
已结束
  ↓
已归档
```

## 2. 事件状态

```text
草稿
  ↓
待确认
  ↓
已确认
  ↓
预案生成中
  ↓
预案待审核
  ↓
预案已确认
  ↓
任务执行中
  ↓
事件已结束
  ↓
已复盘
```

## 3. 预案状态

```text
生成中
  ↓
初稿
  ↓
人工修订中
  ↓
已确认
  ↓
已归档
```

## 4. 任务状态

```text
待确认
  ↓
未开始
  ↓
执行中
  ├──已完成
  ├──未完成
  └──已取消
```

## 5. 复盘报告状态

```text
待生成
  ↓
生成中
  ↓
初稿
  ↓
人工修订中
  ↓
已确认
  ↓
已归档
```

------

# 五、详细业务流程

# 流程一：创建活动及场景

## 1. 用户操作

用户创建一个活动项目，填写：

- 活动名称；
- 活动类型；
- 活动地点；
- 开始时间；
- 结束时间；
- 预计人数；
- 活动负责人；
- 活动说明。

用户选择已有场景模板，或创建新的场景。

## 2. 场景配置内容

场景至少包括：

- 场景名称；
- 场景文字说明；
- 场地平面图；
- 场地区域；
- 关键通道；
- 出入口；
- 关键设施；
- 可参与岗位；
- 基本资源说明。

## 3. MVP约束

MVP不要求使用GIS和三维模型。场地区域以结构化文本和二维图片表示即可。

## 4. 系统输出

生成活动ID和场景ID，作为后续事件、预案和任务的关联主键。

------

# 流程二：录入突发事件

## 1. 事件录入方式

系统支持两种录入方式：

### 方式A：表单录入

用户逐项填写事件字段。

### 方式B：自然语言录入

例如：

> 演出开始30分钟后，东侧主要通道因临时设施故障无法通行，预计20分钟内无法恢复。目前东侧附近观众较多，现场已有4名保安、3名引导员和2名设备保障人员。

系统调用事件分析Agent，将自然语言转换为结构化事件。

## 2. 事件必填字段

- 事件名称；
- 事件类型；
- 发生时间；
- 发生地点；
- 事件描述；
- 当前影响；
- 已采取措施。

## 3. 事件选填字段

- 风险等级；
- 预计持续时间；
- 涉及人数；
- 涉及区域；
- 涉及岗位；
- 可用人员；
- 可用设备；
- 补充材料；
- 图片附件。

## 4. 事件分析Agent输出

事件分析Agent应输出JSON数据：

```json
{
  "event_name": "东侧通道设施故障",
  "event_type": "facility_failure",
  "occurred_at": "2026-07-22T19:30:00+08:00",
  "location": "东侧主要通道",
  "risk_level": "L2",
  "current_impact": "主要通道暂时无法通行，周边观众可能聚集",
  "estimated_duration_minutes": 20,
  "affected_areas": ["东侧通道", "东侧观演区域"],
  "involved_roles": ["总指挥", "保安", "引导员", "设备保障"],
  "available_resources": [
    {
      "role": "保安",
      "quantity": 4
    },
    {
      "role": "引导员",
      "quantity": 3
    },
    {
      "role": "设备保障",
      "quantity": 2
    }
  ],
  "response_objectives": [
    "控制故障区域",
    "避免人员继续进入",
    "引导观众使用备用通道",
    "尽快确认设施恢复时间"
  ],
  "missing_information": [
    "备用通道是否可以正常使用",
    "现场广播设备是否可用"
  ]
}
```

## 5. 人工确认

用户必须能够修改：

- 事件类型；
- 风险等级；
- 影响范围；
- 参与岗位；
- 资源情况；
- 处置目标；
- 信息缺口。

用户点击“确认事件”后，事件状态变为“已确认”。

------

# 流程三：知识检索

## 1. 检索触发条件

事件确认后，用户点击“检索相关知识”。

系统根据以下字段构造查询：

- 事件类型；
- 发生地点；
- 风险等级；
- 活动类型；
- 参与岗位；
- 处置目标。

## 2. 检索范围

MVP知识库包括：

- 总体应急预案；
- 专项处置预案；
- 历史案例；
- 场地资料；
- 岗位职责；
- 预案模板；
- 复盘报告模板。

## 3. 检索结果分类

系统应分别返回：

### 相关预案

- 文档名称；
- 相关章节；
- 相似度；
- 内容摘要；
- 引用定位。

### 相似案例

- 案例名称；
- 事件类型；
- 主要处置措施；
- 处置结果；
- 经验教训。

### 岗位职责

- 岗位名称；
- 标准职责；
- 处置要求；
- 信息报告要求。

### 场景知识

- 相关区域；
- 通道和设施；
- 场景限制；
- 可用替代区域。

## 4. 人工选择

用户可以：

- 选中某条知识；
- 取消某条知识；
- 查看原文；
- 标记“不适用”；
- 添加人工参考材料。

只有被选中或系统确认有效的知识，才传递给预案生成Agent。

## 5. 检索记录

系统保存：

- 查询文本；
- 检索时间；
- 返回文档；
- 相似度；
- 用户选择结果；
- 最终引用内容。

------

# 流程四：应急预案生成

## 1. 输入数据

预案生成Agent接收：

- 已确认的事件信息；
- 活动信息；
- 场景信息；
- 选中的知识内容；
- 预案模板；
- 岗位职责；
- 用户补充要求。

## 2. 预案生成结构

MVP预案固定包含以下九个部分：

### 第一部分：事件概况

- 事件时间；
- 事件地点；
- 事件性质；
- 当前状态；
- 影响范围。

### 第二部分：处置目标

- 首要目标；
- 次要目标；
- 处置完成标准。

### 第三部分：响应原则

- 安全优先；
- 统一指挥；
- 分工协同；
- 信息及时；
- 人工确认。

### 第四部分：组织与职责

- 总指挥职责；
- 各岗位职责；
- 协同关系；
- 信息报告关系。

### 第五部分：处置流程

至少划分为：

- 立即响应阶段；
- 现场控制阶段；
- 专业处置阶段；
- 恢复确认阶段。

### 第六部分：岗位处置要求

概括各岗位需要承担的任务。

### 第七部分：信息报告机制

- 报告人；
- 接收人；
- 报告内容；
- 报告时间；
- 异常升级方式。

### 第八部分：升级、恢复与终止条件

- 风险升级条件；
- 请求增援条件；
- 恢复条件；
- 响应终止条件。

### 第九部分：知识引用

- 参考预案；
- 参考案例；
- 场景依据；
- 岗位职责依据。

## 3. 预案结构化输出

预案生成Agent不能只返回Markdown全文，还必须返回结构化JSON：

```json
{
  "title": "东侧通道设施故障应急处置预案",
  "event_summary": {
    "time": "演出开始后30分钟",
    "location": "东侧主要通道",
    "description": "临时设施故障导致通道无法通行",
    "impact": "可能造成东侧区域人员聚集"
  },
  "objectives": [
    {
      "priority": 1,
      "content": "立即控制故障区域并阻止人员进入"
    },
    {
      "priority": 2,
      "content": "引导观众使用备用通道"
    }
  ],
  "principles": [
    "统一指挥",
    "安全优先",
    "岗位协同",
    "及时反馈"
  ],
  "roles": [
    {
      "role_name": "总指挥",
      "responsibilities": [
        "确认预案启动",
        "协调各岗位行动",
        "决定是否升级响应"
      ]
    }
  ],
  "phases": [
    {
      "phase_code": "P1",
      "phase_name": "立即响应",
      "target": "控制现场并启动信息报告",
      "actions": [
        "设置临时隔离",
        "发布通道关闭提示"
      ]
    }
  ],
  "reporting": {
    "report_to": "现场总指挥",
    "frequency": "关键状态变化时立即报告",
    "required_fields": [
      "现场状态",
      "任务进展",
      "异常情况"
    ]
  },
  "escalation_conditions": [
    "备用通道无法使用",
    "现场出现明显聚集",
    "设施短时间内无法恢复"
  ],
  "recovery_conditions": [
    "故障排除",
    "通道安全检查完成",
    "总指挥确认恢复开放"
  ],
  "citations": [
    {
      "document_id": "doc_001",
      "document_title": "重大演绎活动现场应急预案",
      "section": "设施故障处置"
    }
  ]
}
```

## 4. 生成失败处理

发生以下情况时，不直接生成正式预案：

- 事件信息不足；
- 未检索到任何有效知识；
- 大模型返回格式错误；
- JSON无法解析；
- 必要章节为空。

系统应：

1. 标记错误类型；
2. 保存原始模型返回；
3. 自动重试一次；
4. 仍失败时提示用户补充信息或重新生成。

## 5. 人工审核功能

用户可以：

- 修改预案标题；
- 修改任意章节；
- 删除不适用内容；
- 增加处置措施；
- 修改参与岗位；
- 查看引用来源；
- 局部重新生成；
- 恢复上一版本；
- 保存为新版本；
- 确认最终预案。

## 6. 局部重新生成

支持按章节重新生成，例如：

- 重新生成“处置目标”；
- 重新生成“设备保障岗位职责”；
- 重新生成“恢复条件”。

局部重生成时，应保留其他章节不变。

## 7. 版本规则

每次以下操作产生新版本：

- 完整重新生成；
- 用户点击“保存新版本”；
- 局部重新生成并确认；
- 最终预案确认。

版本字段包括：

- 版本号；
- 来源类型；
- 修改人；
- 修改时间；
- 修改说明；
- 是否最终版本。

------

# 流程五：岗位任务清单分解

## 1. 触发条件

只有状态为“已确认”的预案，才能生成岗位任务清单。

## 2. 输入数据

任务分解Agent接收：

- 最终预案JSON；
- 场景中的岗位列表；
- 岗位职责知识；
- 事件信息；
- 用户补充要求。

## 3. 任务生成原则

每项任务必须满足：

- 责任主体明确；
- 动作具体；
- 地点明确；
- 时间要求明确；
- 完成标准明确；
- 反馈方式明确；
- 异常处理明确。

不得生成以下模糊任务：

- 做好现场管理；
- 加强安全保障；
- 及时处置；
- 密切关注情况。

应转换为：

- 2分钟内在东侧入口设置隔离带；
- 每5分钟向总指挥反馈东侧区域聚集情况；
- 完成设施检查后报告预计恢复时间。

## 4. 任务字段

每项任务包括：

```json
{
  "task_id": "TASK-001",
  "task_name": "设置东侧通道临时隔离",
  "role_id": "security",
  "role_name": "保安",
  "phase_code": "P1",
  "location": "东侧主要通道入口",
  "action": "使用隔离带封闭故障通道入口，阻止观众继续进入",
  "trigger_condition": "预案确认启动后立即执行",
  "planned_start_offset_minutes": 0,
  "deadline_minutes": 3,
  "required_people": 2,
  "required_resources": [
    "隔离带",
    "警示标识"
  ],
  "collaborating_roles": [
    "引导员"
  ],
  "dependencies": [],
  "completion_criteria": "故障通道入口完成封闭，无新增观众进入",
  "feedback_requirement": "完成后向总指挥报告并填写执行结果",
  "exception_action": "隔离设施不足时，立即请求补充物资并安排人工值守",
  "source_plan_section": "第五部分：处置流程—立即响应阶段"
}
```

## 5. 任务分组

系统支持三种视图：

### 按岗位

- 总指挥；
- 保安；
- 引导员；
- 保洁；
- 设备保障。

### 按处置阶段

- 立即响应；
- 现场控制；
- 专业处置；
- 恢复确认。

### 按计划时间

- T+0；
- T+3；
- T+5；
- T+10。

## 6. 人工调整功能

用户可以：

- 修改任务名称；
- 修改任务动作；
- 修改责任岗位；
- 修改地点；
- 修改时限；
- 修改所需人数；
- 修改所需资源；
- 修改完成标准；
- 修改异常处理；
- 增加任务；
- 删除任务；
- 调整排序；
- 设置任务前置依赖；
- 保存新版本；
- 确认任务清单。

## 7. 基础校验

MVP保留轻量校验，不做优化求解。

系统检查：

- 是否存在无责任岗位的任务；
- 是否存在无完成标准的任务；
- 是否存在无处置阶段的任务；
- 是否存在引用了不存在岗位的任务；
- 是否存在依赖自身的任务；
- 是否存在任务ID重复；
- 是否存在任务内容为空。

出现严重问题时，不允许确认任务清单。

------

# 流程六：任务执行记录

## 1. 执行方式

MVP不向真实工作人员派单，而是在系统内模拟任务执行。

## 2. 执行状态

任务状态包括：

- 未开始；
- 执行中；
- 已完成；
- 未完成；
- 已取消。

状态转换规则：

```text
未开始 → 执行中 → 已完成
未开始 → 已取消
执行中 → 未完成
执行中 → 已取消
```

已完成任务不能直接改回未开始，必须由用户执行“重新打开任务”。

## 3. 执行记录字段

```json
{
  "execution_id": "EXEC-001",
  "task_id": "TASK-001",
  "status": "completed",
  "actual_start_time": "2026-07-22T19:31:00+08:00",
  "actual_end_time": "2026-07-22T19:34:00+08:00",
  "executor": "保安组A",
  "execution_result": "已完成东侧通道隔离",
  "issues": "现场隔离带数量不足，临时增加人工值守",
  "temporary_adjustments": "增加1名保安在入口值守",
  "evidence": [],
  "remarks": "通道封闭后现场秩序稳定"
}
```

## 4. 任务执行页面功能

- 一键开始任务；
- 一键完成任务；
- 标记未完成；
- 标记取消；
- 填写实际时间；
- 填写执行结果；
- 填写问题；
- 填写临时调整；
- 上传图片或附件；
- 查看任务来源预案；
- 查看任务历史记录。

## 5. 事件结束

当关键任务已完成或用户决定结束演练时，可以点击“结束事件”。

结束事件前系统提示：

- 未开始任务数量；
- 执行中任务数量；
- 未完成任务数量；
- 是否确认结束。

确认后事件状态变为“事件已结束”，并允许生成复盘报告。

------

# 流程七：复盘报告生成

## 1. 触发条件

满足以下条件之一：

- 事件状态为“事件已结束”；
- 管理员手动允许提前复盘。

## 2. 输入数据

复盘报告Agent接收：

- 活动信息；
- 原始事件信息；
- 最终确认预案；
- 最终任务清单；
- 所有任务执行记录；
- 预案版本记录；
- 任务修改记录；
- 用户补充复盘说明；
- 复盘报告模板；
- 相似历史案例。

## 3. 自动统计指标

系统先通过代码计算，不交给大模型计算：

- 任务总数；
- 已完成任务数；
- 未完成任务数；
- 已取消任务数；
- 按时完成任务数；
- 延误任务数；
- 有临时调整的任务数；
- 各岗位任务数量；
- 各岗位完成率；
- 计划响应时间；
- 实际响应时间。

大模型只能基于系统计算结果进行解释，不得自行编造统计数字。

## 4. 复盘报告结构

### 第一部分：事件基本情况

- 活动名称；
- 事件名称；
- 时间地点；
- 事件经过；
- 初始影响；
- 最终结果。

### 第二部分：预案生成与确认情况

- 预案生成时间；
- 主要知识依据；
- 人工修改内容；
- 最终预案版本。

### 第三部分：应急处置时间线

按时间顺序列出：

- 事件录入；
- 预案确认；
- 任务启动；
- 关键任务完成；
- 临时调整；
- 事件结束。

### 第四部分：岗位任务执行情况

按岗位汇总：

- 任务总数；
- 完成数量；
- 未完成数量；
- 延误数量；
- 主要执行情况。

### 第五部分：有效做法

识别：

- 预案中有效的安排；
- 执行顺利的任务；
- 有效的跨岗位协同；
- 及时的临时调整。

### 第六部分：存在问题

识别：

- 预案内容问题；
- 岗位职责问题；
- 任务表达问题；
- 时间设置问题；
- 信息报告问题；
- 执行过程问题。

### 第七部分：改进建议

分别提出：

- 预案改进建议；
- 岗位任务改进建议；
- 知识库补充建议；
- 场景管理建议；
- 教学实验建议。

### 第八部分：案例沉淀摘要

输出适合写入案例库的结构化摘要：

- 事件特征；
- 关键措施；
- 有效经验；
- 主要问题；
- 适用条件；
- 检索标签。

## 5. 复盘报告结构化输出

```json
{
  "report_title": "东侧通道设施故障事件复盘报告",
  "event_summary": {},
  "plan_summary": {},
  "timeline": [
    {
      "time": "19:30",
      "type": "event_occurred",
      "description": "发现东侧通道设施故障"
    }
  ],
  "task_statistics": {
    "total": 12,
    "completed": 10,
    "incomplete": 1,
    "cancelled": 1,
    "delayed": 2
  },
  "role_statistics": [
    {
      "role_name": "保安",
      "total": 4,
      "completed": 4,
      "completion_rate": 1.0
    }
  ],
  "effective_practices": [],
  "problems": [],
  "recommendations": {
    "plan": [],
    "tasks": [],
    "knowledge_base": [],
    "teaching": []
  },
  "case_summary": {
    "event_features": [],
    "key_actions": [],
    "lessons": [],
    "tags": []
  }
}
```

## 6. 人工修订

用户可以：

- 修改报告正文；
- 修改问题判断；
- 删除不合理建议；
- 增加专家意见；
- 修改案例标签；
- 保存版本；
- 确认报告；
- 导出Word或PDF；
- 保存为新案例。

------

# 六、功能模块清单

## 模块1：用户与权限

### 必须功能

- 登录；
- 退出；
- 用户新增；
- 用户停用；
- 角色分配；
- 操作权限控制。

### MVP可简化

- 不做单点登录；
- 不做复杂组织架构；
- 不做多租户。

------

## 模块2：活动与场景管理

### 必须功能

- 活动新增、编辑、删除和查询；
- 场景新增、编辑、删除和查询；
- 活动绑定场景；
- 上传场地图片；
- 配置场地区域；
- 配置岗位；
- 配置基础资源。

------

## 模块3：事件管理

### 必须功能

- 事件创建；
- 自然语言解析；
- 表单编辑；
- 事件确认；
- 事件状态管理；
- 事件附件上传；
- 事件列表查询；
- 历史事件查看。

------

## 模块4：知识库管理

### 必须功能

- 文档上传；
- 文档分类；
- 文档解析；
- 文本切分；
- 向量化；
- 语义检索；
- 检索结果展示；
- 文档启用或停用；
- 知识原文查看。

### 文档分类

- 场景资料；
- 应急预案；
- 历史案例；
- 岗位职责；
- 预案模板；
- 复盘模板。

------

## 模块5：预案生成与编辑

### 必须功能

- 启动知识检索；
- 选择引用知识；
- 生成预案；
- 显示生成进度；
- 结构化展示预案；
- Markdown或富文本编辑；
- 局部重新生成；
- 版本保存；
- 版本对比；
- 最终确认；
- 导出文档。

------

## 模块6：岗位任务生成与编辑

### 必须功能

- 从预案生成任务；
- 按岗位展示；
- 按阶段展示；
- 按时间展示；
- 任务新增；
- 任务编辑；
- 任务删除；
- 任务排序；
- 任务校验；
- 清单确认；
- 任务表导出。

------

## 模块7：任务执行记录

### 必须功能

- 修改任务状态；
- 填写实际时间；
- 填写执行结果；
- 填写问题和调整措施；
- 上传附件；
- 查看执行历史；
- 汇总执行进度。

------

## 模块8：复盘报告

### 必须功能

- 计算任务统计；
- 生成事件时间线；
- 生成复盘报告；
- 显示报告结构；
- 人工编辑；
- 版本保存；
- 导出报告；
- 沉淀为案例。

------

## 模块9：系统日志

记录：

- 用户登录；
- 事件修改；
- 预案生成；
- 预案编辑；
- 预案确认；
- 任务修改；
- 任务状态修改；
- 复盘报告生成；
- 文档上传和删除；
- 模型调用异常。

------

# 七、页面设计

## 页面1：登录页

- 用户名；
- 密码；
- 登录按钮。

## 页面2：活动列表

展示：

- 活动名称；
- 活动时间；
- 场景；
- 事件数量；
- 当前状态；
- 操作按钮。

## 页面3：活动详情

包含：

- 活动信息；
- 场景信息；
- 场地图片；
- 岗位列表；
- 事件列表；
- 创建事件按钮。

## 页面4：事件创建与确认

页面布局：

### 左侧

- 自然语言输入框；
- 表单字段；
- 附件上传。

### 右侧

- AI提取结果；
- 风险等级建议；
- 影响范围；
- 参与岗位；
- 信息缺口。

操作：

- 重新分析；
- 保存草稿；
- 确认事件。

## 页面5：知识检索

展示：

- 相关预案；
- 相似案例；
- 岗位职责；
- 场景资料。

每条结果支持：

- 查看摘要；
- 查看原文；
- 选择或取消；
- 标记不适用。

## 页面6：预案生成与编辑

页面布局建议：

### 左侧

预案章节导航。

### 中间

预案正文编辑器。

### 右侧

- 引用知识；
- 生成记录；
- 版本记录；
- Agent状态。

操作：

- 生成预案；
- 局部重新生成；
- 保存版本；
- 比较版本；
- 确认预案；
- 导出。

## 页面7：岗位任务清单

顶部支持切换：

- 按岗位；
- 按阶段；
- 按时间。

表格字段：

- 任务编号；
- 岗位；
- 阶段；
- 任务；
- 地点；
- 时限；
- 完成标准；
- 状态；
- 操作。

## 页面8：任务执行

展示：

- 总体完成率；
- 各岗位进度；
- 未开始任务；
- 执行中任务；
- 已完成任务；
- 未完成任务。

点击任务打开执行记录弹窗。

## 页面9：复盘报告

页面包括：

- 任务统计卡片；
- 事件时间线；
- 岗位完成率；
- 复盘报告正文；
- 问题清单；
- 改进建议；
- 案例沉淀摘要。

## 页面10：知识库后台

- 文档列表；
- 上传文档；
- 文档分类；
- 解析状态；
- 向量化状态；
- 启用或停用；
- 删除文档。

------

# 八、Agent工作流

## 1. Agent组成

MVP后台建议拆成四个Agent或服务节点：

1. 事件分析Agent；
2. 知识检索Agent；
3. 预案与任务生成Agent；
4. 复盘报告Agent。

“预案生成”和“任务分解”可使用同一模型，但应使用不同提示词、输出Schema和独立调用。

## 2. 工作流状态

```text
EVENT_CREATED
    ↓
EVENT_ANALYZING
    ↓
EVENT_CONFIRMED
    ↓
KNOWLEDGE_RETRIEVING
    ↓
KNOWLEDGE_SELECTED
    ↓
PLAN_GENERATING
    ↓
PLAN_DRAFTED
    ↓
PLAN_CONFIRMED
    ↓
TASKS_GENERATING
    ↓
TASKS_DRAFTED
    ↓
TASKS_CONFIRMED
    ↓
TASKS_EXECUTING
    ↓
EVENT_CLOSED
    ↓
REPORT_GENERATING
    ↓
REPORT_DRAFTED
    ↓
REPORT_CONFIRMED
```

## 3. Agent调用记录

每次模型调用保存：

- 调用类型；
- 业务对象ID；
- 模型名称；
- 提示词版本；
- 输入数据摘要；
- 原始输出；
- 解析后输出；
- 调用时间；
- 耗时；
- Token使用量；
- 是否成功；
- 错误信息。

------

# 九、数据库核心表

## 1. users

- id；
- username；
- password_hash；
- role；
- status；
- created_at。

## 2. activities

- id；
- name；
- type；
- location；
- start_time；
- end_time；
- expected_attendance；
- description；
- status；
- created_by。

## 3. scenes

- id；
- name；
- description；
- map_file_url；
- metadata_json；
- status。

## 4. scene_areas

- id；
- scene_id；
- area_name；
- area_type；
- description；
- metadata_json。

## 5. roles

- id；
- role_code；
- role_name；
- description；
- responsibility_text；
- status。

## 6. activity_roles

- id；
- activity_id；
- role_id；
- available_quantity；
- resource_notes。

## 7. events

- id；
- activity_id；
- scene_id；
- event_name；
- event_type；
- occurred_at；
- location；
- description；
- current_impact；
- risk_level；
- estimated_duration；
- structured_data_json；
- status；
- created_by。

## 8. knowledge_documents

- id；
- title；
- category；
- file_url；
- parsed_text；
- status；
- version；
- created_at。

## 9. knowledge_chunks

- id；
- document_id；
- chunk_index；
- content；
- metadata_json；
- embedding_reference。

## 10. retrieval_records

- id；
- event_id；
- query_text；
- result_json；
- selected_chunk_ids；
- created_at。

## 11. plans

- id；
- event_id；
- title；
- current_version_id；
- status；
- created_by；
- confirmed_by；
- confirmed_at。

## 12. plan_versions

- id；
- plan_id；
- version_number；
- source_type；
- structured_content_json；
- markdown_content；
- citation_json；
- change_summary；
- created_by；
- created_at。

## 13. tasks

- id；
- plan_id；
- plan_version_id；
- task_code；
- task_name；
- role_id；
- phase_code；
- location；
- action_text；
- trigger_condition；
- planned_start_offset；
- deadline_minutes；
- required_people；
- required_resources_json；
- collaborating_roles_json；
- dependencies_json；
- completion_criteria；
- feedback_requirement；
- exception_action；
- sort_order；
- status。

## 14. task_executions

- id；
- task_id；
- status；
- actual_start_time；
- actual_end_time；
- executor；
- execution_result；
- issues；
- temporary_adjustments；
- evidence_json；
- remarks；
- updated_by；
- updated_at。

## 15. reports

- id；
- event_id；
- title；
- current_version_id；
- status；
- confirmed_by；
- confirmed_at。

## 16. report_versions

- id；
- report_id；
- version_number；
- structured_content_json；
- markdown_content；
- statistics_json；
- change_summary；
- created_by；
- created_at。

## 17. agent_runs

- id；
- run_type；
- business_object_type；
- business_object_id；
- model_name；
- prompt_version；
- input_json；
- raw_output；
- parsed_output_json；
- status；
- error_message；
- duration_ms；
- created_at。

## 18. audit_logs

- id；
- user_id；
- action；
- object_type；
- object_id；
- before_json；
- after_json；
- created_at。

------

# 十、建议后端接口

## 活动与场景

```text
POST   /api/activities
GET    /api/activities
GET    /api/activities/{id}
PUT    /api/activities/{id}

POST   /api/scenes
GET    /api/scenes
GET    /api/scenes/{id}
PUT    /api/scenes/{id}
```

## 事件

```text
POST   /api/events
GET    /api/events/{id}
PUT    /api/events/{id}
POST   /api/events/{id}/analyze
POST   /api/events/{id}/confirm
POST   /api/events/{id}/close
```

## 知识库

```text
POST   /api/knowledge/documents
GET    /api/knowledge/documents
GET    /api/knowledge/documents/{id}
PUT    /api/knowledge/documents/{id}
DELETE /api/knowledge/documents/{id}

POST   /api/events/{id}/retrieve-knowledge
PUT    /api/events/{id}/retrieval-selection
```

## 预案

```text
POST   /api/events/{id}/generate-plan
GET    /api/plans/{id}
GET    /api/plans/{id}/versions
POST   /api/plans/{id}/versions
POST   /api/plans/{id}/regenerate-section
POST   /api/plans/{id}/confirm
GET    /api/plans/{id}/export
```

## 岗位任务

```text
POST   /api/plans/{id}/generate-tasks
GET    /api/plans/{id}/tasks
POST   /api/tasks
PUT    /api/tasks/{id}
DELETE /api/tasks/{id}
POST   /api/plans/{id}/confirm-tasks
```

## 任务执行

```text
POST   /api/tasks/{id}/start
POST   /api/tasks/{id}/complete
POST   /api/tasks/{id}/fail
POST   /api/tasks/{id}/cancel
PUT    /api/tasks/{id}/execution
GET    /api/events/{id}/execution-summary
```

## 复盘报告

```text
POST   /api/events/{id}/generate-report
GET    /api/reports/{id}
GET    /api/reports/{id}/versions
POST   /api/reports/{id}/versions
POST   /api/reports/{id}/confirm
POST   /api/reports/{id}/save-as-case
GET    /api/reports/{id}/export
```

------

# 十一、核心接口返回规范

所有接口统一返回：

```json
{
  "success": true,
  "code": "OK",
  "message": "操作成功",
  "data": {},
  "request_id": "REQ-20260722-001"
}
```

错误示例：

```json
{
  "success": false,
  "code": "PLAN_GENERATION_FAILED",
  "message": "预案生成失败，模型输出格式不完整",
  "data": {
    "agent_run_id": "RUN-001",
    "retryable": true
  },
  "request_id": "REQ-20260722-002"
}
```

------

# 十二、关键非功能需求

## 1. 可追溯性

每份预案必须能够追溯：

- 对应事件；
- 使用的知识；
- 模型调用记录；
- 人工修改记录；
- 确认人员；
- 历史版本。

## 2. 结构化输出稳定性

大模型输出必须经过JSON Schema校验。

处理顺序：

1. 模型生成；
2. JSON解析；
3. Schema校验；
4. 字段补全检查；
5. 失败自动修复或重试；
6. 保存结构化结果。

## 3. 人工确认

AI生成的预案和任务不得自动视为正式结果。必须由用户确认。

## 4. 数据安全

- 支持本地模型；
- 文档和预案默认存储在本地服务器；
- 用户操作记录日志；
- 删除操作需要二次确认。

## 5. 性能目标

建议MVP目标：

- 普通页面查询响应时间小于2秒；
- 知识检索时间小于5秒；
- 预案生成时间控制在60秒以内；
- 岗位任务生成时间控制在30秒以内；
- 复盘报告生成时间控制在60秒以内。

上述时间作为开发目标，不作为绝对保证。

## 6. 可恢复性

模型生成失败时：

- 不丢失用户已经录入的数据；
- 保留失败记录；
- 支持重新生成；
- 支持从上一步继续。

------

# 十三、MVP验收用例

## 用例1：生成设施故障预案

### 输入

- 场景：复兴岛船台公园；
- 事件：东侧通道设施故障；
- 岗位：总指挥、保安、引导员、设备保障。

### 预期结果

- 成功提取结构化事件；
- 检索到相关预案和岗位职责；
- 生成包含九个部分的预案；
- 显示至少一条知识引用；
- 支持人工修改和确认。

## 用例2：生成岗位任务清单

### 前置条件

预案已确认。

### 预期结果

- 至少生成4类岗位任务；
- 每项任务包含岗位、动作、地点、时限和完成标准；
- 支持人工新增、修改和删除；
- 无责任岗位或无完成标准的任务不能通过确认。

## 用例3：记录任务执行

### 预期结果

- 能修改任务状态；
- 能记录实际时间；
- 能记录问题和临时调整；
- 能汇总各岗位完成情况。

## 用例4：生成复盘报告

### 前置条件

事件已结束，至少部分任务有执行记录。

### 预期结果

- 自动计算任务统计；
- 自动生成事件时间线；
- 自动汇总各岗位执行情况；
- 识别未完成和延误任务；
- 生成问题和改进建议；
- 支持人工修改和导出。

## 用例5：知识引用追踪

### 预期结果

- 点击预案引用可查看对应知识原文；
- 可查看知识文档名称和具体片段；
- 取消某条知识后重新生成时，该知识不再作为依据。

## 用例6：版本管理

### 预期结果

- 保存AI初稿；
- 保存人工修订稿；
- 保存最终确认稿；
- 可查看任意历史版本；
- 可比较两个版本的主要差异。

------

# 十四、开发优先级

## P0：必须完成

- 用户登录；
- 活动与场景管理；
- 事件录入和结构化；
- 知识文档上传与检索；
- 预案生成；
- 预案人工编辑；
- 岗位任务分解；
- 任务人工编辑；
- 任务执行记录；
- 复盘报告生成；
- Word或PDF导出；
- 基础版本管理。

## P1：建议完成

- 局部重新生成；
- 版本对比；
- 知识引用定位；
- 任务按岗位、阶段和时间切换；
- 报告保存为案例；
- 模型调用日志。

## P2：后续迭代

- 多模型切换；
- Prompt后台配置；
- 高级任务依赖图；
- 移动端；
- 外部数据接口；
- 视频与物联网接入；
- 数字场景推演；
- 自动评价和评分。

------

# 十五、建议的代码目录

```text
backend/
├── app/
│   ├── api/
│   │   ├── activities.py
│   │   ├── scenes.py
│   │   ├── events.py
│   │   ├── knowledge.py
│   │   ├── plans.py
│   │   ├── tasks.py
│   │   ├── executions.py
│   │   └── reports.py
│   ├── agents/
│   │   ├── event_analyzer.py
│   │   ├── knowledge_retriever.py
│   │   ├── plan_generator.py
│   │   ├── task_generator.py
│   │   └── report_generator.py
│   ├── schemas/
│   │   ├── event.py
│   │   ├── plan.py
│   │   ├── task.py
│   │   └── report.py
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── rag_service.py
│   │   ├── document_service.py
│   │   ├── export_service.py
│   │   └── version_service.py
│   ├── models/
│   ├── repositories/
│   ├── prompts/
│   ├── workflows/
│   └── core/
├── tests/
└── migrations/

frontend/
├── src/
│   ├── pages/
│   │   ├── ActivityList.vue
│   │   ├── ActivityDetail.vue
│   │   ├── EventEditor.vue
│   │   ├── KnowledgeSelection.vue
│   │   ├── PlanEditor.vue
│   │   ├── TaskBoard.vue
│   │   ├── ExecutionPanel.vue
│   │   └── ReportEditor.vue
│   ├── components/
│   ├── api/
│   ├── stores/
│   ├── types/
│   └── utils/
```

------

# 十六、MVP最小交付结果

开发完成后，系统至少能够完整演示以下流程：

1. 创建“复兴岛船台公园重大演绎活动”；
2. 输入“东侧通道设施故障”事件；
3. AI提取并结构化事件信息；
4. 系统检索预案、案例和岗位职责；
5. AI生成结构化应急预案；
6. 用户修改并确认预案；
7. 系统生成总指挥、保安、引导员和设备保障任务清单；
8. 用户修改并确认任务；
9. 用户模拟填写各项任务执行情况；
10. 系统自动汇总执行数据；
11. AI生成复盘报告和改进建议；
12. 用户修改、确认并导出复盘报告。

MVP成功的核心标准不是功能数量，而是完整跑通：

> **事件输入—预案生成—任务分解—执行记录—复盘报告。**