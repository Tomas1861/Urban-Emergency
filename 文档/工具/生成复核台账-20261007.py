"""冻结 2026-10-07 的源码复核结论；只读取旧编号，不执行旧生成器。"""
from pathlib import Path
from collections import Counter
import ast
import html
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '文档'
STEM = '系统全量问题复核-20261007'
rows = []
for node in ast.parse((OUT / '工具/生成问题台账.py').read_text()).body:
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'add':
        args = [ast.literal_eval(a) for a in node.value.args]
        rows.append(dict(zip(['id', 'title', 'status', 'priority', 'current', 'action', 'evidence'], args)))
assert len(rows) == 35
by_id = {r['id']: r for r in rows}

def update(id, **fields):
    by_id[id].update(fields)

update('A07', status='已修复', priority='已关闭',
       current='GET 活动详情已允许本活动调度与审核岗，PUT 仍仅调度。权限测试随本次全套回归通过。',
       action='保留审核可读、不可改、不可跨活动的回归。', evidence='代码/backend/app/core/auth.py:128')
update('A11', current='有 Cookie 的写请求只在 Origin 存在且不在白名单时拒绝；SameSite 已提供部分保护，缺头策略尚不完整。这是上线前防护设计缺口，本次未证实跨站攻击。',
       action='统一浏览器 Cookie 写请求的 Origin／CSRF 策略，明确合法非浏览器客户端；测试缺头、跨站、同源。实际代理与 Cookie 在部署后验收。')
update('B05', current='事件、方案、任务、报告、风险、辅导和经验已有来源、字段、数值或词面核查；主要业务成果核查绑定对象及内容指纹，改写后旧结果失效。仍不等于语义验真。',
       action='补错引、事实矛盾、缺依据、错误专业建议等标注样例；区分误报／漏报。报告时间问题见 N03，统计问题见 N04；真实模型评价见 X01。',
       evidence='代码/backend/app/services/grounding.py')
update('B08', status='部分完成', priority='P3·维护',
       current='workspace.py 已声明四组状态常量，但全库检索未发现其他模块引用；状态转换仍分散在接口。没有证据表明现有转换因此失效。',
       action='整理合法转换和入口职责；常量接入实际校验或删除“单一真源”的过度说明，不把机械替换字符串当业务修复。',
       evidence='代码/backend/app/models/workspace.py:8')
update('B09', status='已修复', priority='已关闭', current='不完整且未使用的 TASK_TRANSITIONS 已移除；实际操作继续受审核及 WorkItem 流程约束。', action='不恢复旧直接执行路径。')
update('B10', status='部分完成', priority='P2·检索与交付',
       current='“两者都是空实现”已过时：PDF 已接 ReportLab；RAG 已用中文二元组 TF-IDF／余弦并传递命中段落、版本和定位。尚无持久神经语义向量索引。',
       action='PDF功能存在，报告正文缺章节已由N05修复。用标准检索集先验证同义词、遗漏与误命中，再决定是否引入 embedding／重排；中文、长表及打印效果需专门验收。',
       evidence='代码/backend/app/services/vector_index.py')
update('C03', status='已修复', priority='已关闭', current='未使用的 src/stores/app.js 已删除，构建与前端测试通过。', action='保留正在使用的身份状态和业务 API；无需重建 Pinia。', evidence='代码/frontend/src/main.js')
update('D04', status='已修复', priority='已关闭', current='知识资料“用于决策实验”明确跳转 activity=demo，并提示已切换教学示例；不再带真实活动 ID。', action='继续保留真实活动与示例上下文分离。', evidence='代码/frontend/src/showcase/LibraryView.vue:20')
update('E02', current='新课堂个人行动、初稿／建议／修订、反思和教师成绩已服务端保存；关联轮次可按同一学生比较。原“过程不持久化”已解决。',
       action='尚缺跨班／跨课程／学期汇总及正式成绩单导出；先修 N01，再按学校量规确定成绩单字段。当前 JSON 导出不等于教务成绩单。')
update('E03', status='已修复', priority='已关闭',
       current='独立教师／学生、班组与多课程关联、课堂批量创建、暂停／继续／提前结束、情境注入及下一轮轮岗均已有。原“没有体系”的结论已过时。',
       action='名册导入和任意新课复用另列 N07；服务器多人实测另列 X02，不因扩展未做而否定现有课堂。')
update('E04', status='已修复', priority='已关闭',
       current='旧同机方案和演练按 cohort 筛选；新多人课堂按服务端课堂／活动授权。已解决原同场景下拉列表混班问题。',
       action='cohort 是演示分组而不是权限；统一三个教学入口见 N08，当前正式课堂使用多人活动。',
       evidence='代码/frontend/src/showcase/practice/PracticeView.vue:14')

new = [
 dict(id='N01', priority='P1·先修', title='切换课堂后，学习记录及导出可能串课', kind='已复现代码缺陷',
      current='loadLearning 没有请求序号／课堂 ID 回写校验；A 的慢响应可覆盖 B。exportReview 等待后读取当前 lesson，可把 B 的基本信息与 A 的学习成果拼接。服务器权限未被绕过，问题在已授权数据的前端错配。',
      action='捕获请求所属课堂、学生和组件生命周期，丢弃过期响应；切换先清空记录；导出冻结同一课堂快照，期间禁止切换或取消导出。检查同类评价、对照请求。',
      acceptance='A→B，强制 A 最后返回，页面与下载都只能含 B；导出中切换应安全取消或仍完整导出 A；覆盖账号退出／组件卸载。',
      evidence='代码/frontend/src/workbench/TeachingClassroomView.vue:37',
      proof='从当前源码原样提取 loadLearning／exportReview，使用可控延迟 Promise 复现：selected=B、learning=A；导出 id=B、learning.session_id=A。不是实际课堂数据泄露测试。'),
 dict(id='N02', priority='P1·先修', title='正常复盘被“必须发布经验／成功执行”绑定', kind='已确认业务规则缺口',
      current='progress 要求至少一条 published 经验、两执行岗均有 accepted 任务、当前预案批准，debrief 要求全部满足。候选全部有理由退回仍无法正常复盘；虽有提前结束入口，却将合理“不发布／暂停／不执行”也归为提前结束。',
      action='分开业务结果与学习完成：增加无可发布经验、证据不足、维持限制／暂停等结论；保存理由和教师确认。经验仍须专人审核，不放松真实业务批准／验收门槛。',
      acceptance='两条候选均合理驳回也能经教师确认复盘；无依据的跳步仍受阻；同一组可记录失败处置并正常完成学习评价。',
      evidence='代码/backend/app/api/teaching.py:63',
      proof='临时库加入一条 rejected 候选，progress.experience.done=false；源码第264行要求所有门槛通过。'),
 dict(id='N03', priority='P1·报告可信', title='报告时间线对无时区时间的解释不明确', kind='已复现代码缺陷',
      current='提示词示例不带时区；validate_report_timeline 把无时区时间当 UTC。上海本地时间输出可能被判为超出真实窗口而删除，且提示“疑似模型编造”。词面时间核查也未统一到同一时间点。',
      action='明确模型与接口时间约定，优先要求带偏移量；无时区项依据来源规范处理或转人工核对，禁止盲猜。统一时间窗口和 grounding 时间比较。',
      acceptance='UTC 05:00–07:00 窗口内，上海14:00带+08:00与按约定处理的本地写法结果一致；覆盖跨日、夏令时外部来源及真正越界。',
      evidence='代码/backend/app/services/version_service.py:118',
      proof='2026-10-07T14:00:00 被删1条；同一条加+08:00保留1条。输入窗口为2026-10-07T05:00:00Z至07:00:00Z。'),
 dict(id='N04', priority='P1·展示前修', title='成效统计未对齐核查字段，链耗时口径也不成立', kind='已复现代码缺陷',
      current='Finding.action 为 flag／repaired／dropped，严重度 block 在 severity；统计及卡片读 repair／flag／block，并只汇总成功运行。纠正、删除及失败中的阻断会漏计。machine_seconds 为不同样本的四环节均值相加，不是某次闭环实测用时；当前卡片未展示该耗时字段。',
      action='按动作、严重度、调用结果分别统计，明确是否完成核查；建立同一活动／事件／版本的运行关联后才算完整链耗时，不把接口时间当人工节时。',
      acceptance='用真实 Finding 结构测试 repaired、dropped、severity=block、失败与空记录；统计不重复也不漏。没有完整配对链时不报“全链用时”。',
      evidence='代码/backend/app/api/insights.py:70',
      proof='夹具含纠正1、删除1、成功阻断1、失败阻断1；接口输出repair=0、flag=1、block=0、repaired=1、dropped=1，界面只显示前3项。现有测试用的是旧action=repair，未覆盖真实结构。'),
 dict(id='N05', priority='P2·交付前修', title='导出的复盘报告遗漏三个内容块', kind='已复现代码缺陷',
      current='render_report_markdown 从第三部分开始，只输出时间线至第七部分；结构化成果的 event_summary、plan_summary、case_summary 未写入。Word 和 PDF 共用此正文，因此文件能生成，但信息不完整。',
      action='按结构化报告补事件概况、采用方案、案例沉淀及适用条件；已审核版本导出与页面内容对齐，保留来源／版本及人工审核信息。',
      acceptance='结构化内容中每个关键字段可在 Markdown、Word、PDF 找到；中文长内容不截断；空字段标未提供，不补造。',
      evidence='代码/backend/app/services/export_service.py:59',
      proof='向三个结构化字段分别写入唯一标记，当前渲染结果三个标记全部缺失，只有第三至第七部分标题。'),
 dict(id='N06', priority='P2·教学深化', title='一堂课只有一份独立初稿和一次小智建议', kind='功能缺口',
      current='TeachingLearning 按 session_id＋user_id 唯一，初稿不可覆盖且建议只能生成一次；修订有历史。教师虽可注入新情况，但新阶段没有独立判断、建议与评价节点。',
      action='在现有课堂下增加阶段／关键决策记录；每次变化关联输入材料版本、独立判断、小智建议、修订与理由。旧成果保留，按阶段可选启用，避免无意义多填。',
      acceptance='同一学生在第一次处置与“雨势加剧”后各有独立证据链；教师可看理由如何改变，而不是仅一份最终稿。',
      evidence='代码/backend/app/models/teaching.py:51', proof='源码确认；未声称当前单次初稿机制故障。'),
 dict(id='N07', priority='P2·正式开课前', title='批量建课堂之后，学生名册仍要逐人新建', kind='功能缺口',
      current='课程／班级／小组支持多选和批量草稿；students 接口创建新账号，复用只存在关联下一轮。不能按已有班级名册批量选学生进入任意新课。',
      action='提供名册导入、已有学生选择和岗位映射预览；班级身份与每课岗位分离，限定教师可管理范围。重试不重复建账号，重名／缺岗清楚报错。',
      acceptance='例如36名既有学生可进入6组新课，无需再造36个身份；前后课程记录连续、同一课堂角色约束保留。',
      evidence='代码/backend/app/api/teaching.py:219', proof='源码确认；36人仅为验收样例，非现有学生数量。'),
 dict(id='N08', priority='P2·教学整合', title='多人课堂、旧单机推演与实验结果仍未统一', kind='功能缺口',
      current='多人活动用服务器记录；旧 practice 用本地方案／学生名称与规则评分；疏散实验另存。八类情境加入了多人课堂目录，不能据此认为旧单机推演也有八套阶段规则。',
      action='明确课堂为主入口；推演作为该课堂的实验任务，携带课堂／组／轮次／方案版本，结果进入个人过程依据。旧示例保留示例标签，不混算正式成绩。',
      acceptance='从课堂进入推演再回到复盘，保留同一组与轮次；教师能引用实验结果评价，示例不会变成学生实际成绩。',
      evidence='代码/frontend/src/showcase/practice/PracticeView.vue:12', proof='服务端教学模型与本地 practice 引擎对照确认；整合方案尚未实施。'),
]


# After the source review, the user authorized the first five fixes.
resolutions = {
 'N01':'已加入课堂／账号请求校验、切换失效和卸载保护；对照组件按课堂重建，导出冻结同一课堂并在切换后取消。延迟响应与导出切换浏览器用例通过。',
 'N02':'增加无可复用经验、维持限制／暂停处置两种教学结论，须六岗成果、教师理由和本课堂过程依据。无经验路径仍检查候选已退回／撤回；业务未完成状态保留，不自动批准或验收。',
 'N03':'报告时间统一为带时区ISO；历史报告本地时间按上海解释，SQLite已知UTC字段先恢复偏移量再进入提示词。窗口与来源核查使用同一时间点比较，提示词版本已升级。',
 'N04':'按动作与严重度分别计数，包含失败调用，保留历史字段兼容；新记录显式标记已核查，历史空记录不推断已检查。取消非配对全链耗时，卡片按总发现数展示避免重复相加。',
 'N05':'补齐事件概况、采用方案摘要、案例教训／适用条件／标签与统计。旧版本导出也从当前选定结构化快照重建全文，注明版本和审核状态，不修改原存档或审批状态。',
}
for row in new:
    row['status'] = '已修复' if row['id'] in resolutions else '待推进'
    if row['id'] in resolutions:
        row['current'] = '修复前：' + row['current']
        row['resolution'] = resolutions[row['id']]
    else:
        row['resolution'] = '本轮未实施，按后续教学深化顺序推进。'

capabilities = [
 ('F01','多人同步教学','已实现，待部署实测','教师与学生独立登录、服务端隔离和轮询已有；不是必须使用 WebSocket。多设备验收见 X02。'),
 ('F02','AI事件—方案—任务—报告','基础链已实现','岗位权限、来源核查与旧审核绕过修复已有；N03—N05已修复；专业语义核查与多情境验证仍见B05、F07。'),
 ('F03','教学经验复用','教学域内已实现','验收后自动提炼，专人审核发布；不自动转为真实业务经验是正确隔离。改进正常不发布路径见 N02。'),
 ('F04','独立验收','已实现','执行与验收身份分离，有 SOP／照片／退回；本次相关测试通过。'),
 ('F05','教师／班组／轮岗','核心已实现','多课程、多班组批量创建和下一轮轮岗已有；通用名册见 N07，成绩汇总见 E02。'),
 ('F06','RAG／PDF','旧空实现结论已过时','TF-IDF 分块检索和 PDF 已有；神经语义检索效果未证明，PDF内容完整性已由N05修复。'),
 ('F07','多情境完整验证','P1·缺专项验收','现有八类材料创建／快照测试不等于八类全流程专业验证。先补停电／通信中断，再选火情或拥挤，走六岗、错误决策／退回／升级／不发布分支。'),
]
extras = [
 ('X01','真实 Agent 与教学效果','P1·证据建设','已有风险Agent三组配对对照、教师初稿—建议—修订评价工具；仍缺足量真实样本、专家独立评价及留出集。先定评分量规与严重错误，再采集人工基线，不报未经测量的准确率／节时率。'),
 ('X02','服务器、多设备、恢复','待部署后验收','遵循用户安排，暂不开展目标服务器实测。部署时验 HTTPS、代理信任、Cookie、并发、断网、上传、隐私及备份恢复。创建课堂等代码使用 crypto.randomUUID，须安全上下文；普通局域网 HTTP 不能沿用 localhost 的假设。'),
 ('X03','真实多元感知与图像识别','后续接入','固定摄像头／无人机图片与预设线索是模拟展示；岗位照片上传已实现。真实流接入、识别服务、误报漏报评价及告警到人工核验仍需开发。'),
 ('X04','模板真正驱动业务 Agent','P2·能力深化','实验室有编辑、启停、排序、删除／恢复、版本与人工节点保护；目前配置保存在本浏览器，作用于本地教学模板，自定义提示词未驱动后端模型。可先建设服务端模板版本、测试、审核发布和回退，避免直接追求通用自治编排。通用 ontology 推理未实现。'),
 ('X05','行政报送','范围外接口待确认','可编制面向应急部门的草稿；没有正式行政报送或审批接口，内部审核不代表行政批准。需要实际对接要求后建设。'),
 ('X06','活动级综合复盘','P2·功能补全','已有事件报告、任务证据、活动问题与整改；尚无跨事件的活动全程报告。应聚合既有事实，不新增一套脱节记录；与个人学习评价分开呈现。'),
 ('X07','外部证据变化失效联动','P2·一致性','活动／场地／岗位目录已分项重开核实；新文档版本、照片补证、实际到岗或气象突变尚未形成完整依赖关系。先列依赖范围与失效触发，再补自动重核。'),
 ('X08','本科课程适配与实证','待任课教师核对','八类情境和建议课程、目标、六岗任务已有；需与本校大纲、课时、评分量规对应。当前通用四维评分不等于每门课程已建立评价标准，更不等于学习成效已被证明。'),
 ('X09','Git与交付基线','P1·交付准备','本地 HEAD 为5d28c85（2026-10-06），当前源码含大量未提交／未跟踪更新；git remote 无输出。演示代码不等于已提交版本。整理差异、排除密钥／数据库／附件后形成可回退基线；远程地址和授权具备再推送，另备份数据库与上传目录。'),
]
priority = [
 ('第一批·已完成','N01 → N02 → N03 → N04 → N05','前五项修复已完成：114后端、48前端与构建通过，隔离课堂浏览器回归通过。本地服务已加载。'),
 ('第二批·下一步','F07 → B05／X01','完成停电六岗分支验收；建立专业答案与错误样例，再用真实模型与人工对照评测。并行整理 X09 交付基线。'),
 ('第三批·提高教学价值','N06 → N07 → N08 → E02／X08','阶段化个人证据、名册复用、推演回流、课程与学期评价。功能实现与教学效果测量分别验收。'),
 ('第四批·支撑持续优化','X04 → X06／X07 → B10／B08','业务 Agent 模板发布回退、活动综合复盘、证据变化追踪；按检索测试决定升级方案，再做状态整理。'),
 ('部署门槛与后期接入','A11；A06／X02；B11／X03／X05','来源策略可先改代码；目标服务器验收按用户安排部署后做。多进程队列、真实设备与行政接口按实际规模和需求启动。'),
]
counts = Counter(r['status'] for r in rows)
assert len(rows) == sum(counts.values()) == 35
e = html.escape
intro = ('核对日期：2026-10-07。依据原清单、10月1日台账、当前工作区源码及本次回归；Git HEAD 为5d28c85，但本报告分析包含尚未提交的最新代码，不能用该提交单独复原全部现状。'
         '复核后已按用户授权修复N01—N05并重启本地服务；未修改实际课堂／账号，未调用真实模型或开展服务器多设备测试。')
summary = '原35项：' + '；'.join(f'{k} {v}项' for k,v in counts.items()) + '。另列8项新增／重新定位问题（前5项现已修复，后3项待推进）、7项能力映射、9项边界；相互引用，不相加冒充独立漏洞总数。'
limits = [
 '本次全量回归：后端114项、前端48项全部通过；Vite生产构建通过，仍有大于500kB的分包警告。测试通过不覆盖所有业务分支，也不是模型准确率。',
 '本次定向验证：复核先以源码函数与可控响应复现；修复新增8个后端与4个前端用例，另在真实页面延迟A响应、切换至B并检查页面与下载。N02／N04用临时内存库，N03覆盖SQLite输入到提示词，N05验证Word／PDF全文与旧快照不变。不读取或改写实际学生记录。',
 '已有历史浏览器记录包含教师＋六学生强降雨闭环及八情境创建、多班组重试等；修复后重新完成教师＋六学生的审核／执行／照片／验收／经验发布／评价／轮岗流程，并追加迟到响应、取消导出、一致性下载与有依据暂停处置结课验证；均用临时库和模型替身。',
 '未做本轮真实模型质量试验、任课教师／学生实测、生产负载、多设备、真实设备或正式行政接口验收；这些应保留“待实测／待接入”。',
 '状态定义：“已修复”只针对原触发条件；“部分完成”写明已有能力和缺口；P1按近期课堂／可信展示影响排序，P2完善功能，P3维护／扩容。未发现新的P0阻断不等于全面安全认证。',
 '应保留：模型不自动审批、执行与验收分离、经验专人审核、教学与真实活动隔离、旧绕过审核入口停用。不能为课堂结课而放松真实业务安全门槛。',
 '不再沿用“所有学生只能共用admin”“没有验收”“PDF没实现”“没有RAG”“审核岗不能读活动”“没有教师轮岗”等旧结论。TF-IDF也属于向量空间检索，但不是神经语义embedding或持久向量数据库。',
 '“没有v-html所以不存在XSS”是过度推论；本次没有进行全面渗透或安全认证。模板可编辑不等于已动态优化业务 Agent；生成报告不等于正式报送。',
]

def md_table(headers, records):
    return ['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |'] + ['| '+' | '.join(str(x).replace('|','／').replace('\n','<br>') for x in row)+' |' for row in records]

def md_source(path):
    file, _, line = path.partition(':')
    return f'[{Path(file).name}{":"+line if line else ""}](../{file}{"#L"+line if line else ""})'

md = ['# 复兴小智 · 系统全量问题复核','',intro,'',summary,'','## 先看结论','',
      '基础业务和多人教学流程已有；N01—N05已修复并通过回归。下一步补停电情境全链验证与专业依据／真实模型评价，再推进阶段化学习、名册复用和推演整合。','',
      '## 推荐顺序',''] + md_table(['批次','编号','内容'], priority)
md += ['', '## 原35项逐项对照', ''] + md_table(['编号','原问题','状态／优先级','目前事实','剩余工作／验收要求','依据'],[(r['id'],r['title'],r['status']+'／'+r['priority'],r['current'],r['action'],md_source(r['evidence'])) for r in rows])
md += ['', '## 新增与重新定位的8项问题','']
for r in new:
    md += [f"### {r['id']} · {r['title']}（{r['priority']}）",'',f"**性质：**{r['kind']}；**状态：**{r['status']}",'',r['current'],'',f"**修复结果：**{r['resolution']}",'',f"**证据：**{r['proof']} {md_source(r['evidence'])}",'',f"**怎么改：**{r['action']}",'',f"**验收：**{r['acceptance']}",'']
md += ['## 7项业务能力重新判断',''] + md_table(['编号','能力','判断','缺口与边界'],capabilities)
md += ['', '## 9项补充边界与任务',''] + md_table(['编号','事项','优先级／状态','下一步'],extras)
md += ['', '## 验证、限制与旧结论纠正',''] + ['- '+s for s in limits]
md += ['', '## 文件与复核证据','',
       '- 原始清单：`../系统全量问题核对.md`（正文保留，仅加新版入口）。',
       '- 历史台账：`系统全量问题台账-20261001.md`（保持历史日期和结论）。',
       '- 当前复核数据：`系统全量问题复核-20261007.json`；本阅读版可由同名日期生成器重建。',
       '- 本次测试日志：`/tmp/fuxing-five-backend-final.log`、`/tmp/fuxing-five-frontend-final.log`、`/tmp/fuxing-five-build-final.log`；临时日志可能被系统清理，关键结果已冻结在本报告。',
       '- 后续修复按原编号更新状态，附针对触发条件的回归结果；前五项附修复结果，其余保持原状态。','']
(OUT / (STEM+'.md')).write_text('\n'.join(md))
(OUT / (STEM+'.json')).write_text(json.dumps(dict(date='2026-10-07',head='5d28c85',scope='current-dirty-worktree',counts=counts,issues=rows,new_issues=new,capabilities=capabilities,boundaries=extras,priority=priority,validation=limits),ensure_ascii=False,indent=2)+'\n')

def source(path):
    file, _, line = path.partition(':')
    target='../'+file+('#L'+line if line else '')
    return '<a href="'+e(target,quote=True)+'">'+e(Path(file).name+(':'+line if line else ''))+'</a>'

def table(headers, records):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(str(x))+'</td>' for x in row)+'</tr>' for row in records)+'</tbody></table></div>'

cards=''.join('<div class="metric"><b>'+str(v)+'</b><span>'+e(k)+'</span></div>' for k,v in counts.items())
issue_rows=''.join('<tr data-status="'+e(r['status'])+'"><td>'+r['id']+'</td><td><strong>'+e(r['title'])+'</strong><p class="badge">'+e(r['status'])+'</p><small>'+e(r['priority'])+'</small></td><td>'+e(r['current'])+'</td><td>'+e(r['action'])+'</td><td>'+source(r['evidence'])+'</td></tr>' for r in rows)
new_cards=''.join('<article class="finding" id="'+r['id']+'"><div class="finding-head"><span class="tag">'+r['id']+' · '+e(r['priority'])+'</span><small>'+e(r['kind']+' · '+r['status'])+'</small></div><h3>'+e(r['title'])+'</h3><p>'+e(r['current'])+'</p><p class="accept"><b>当前结果</b>　'+e(r['resolution'])+'</p><details><summary>核对依据与复现结果</summary><p>'+e(r['proof'])+'</p>'+source(r['evidence'])+'</details><p><b>修改方向</b>　'+e(r['action'])+'</p><p class="accept"><b>验收标准</b>　'+e(r['acceptance'])+'</p></article>' for r in new)
doc='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>复兴小智｜系统全量问题复核 · 2026-10-07</title>
<style>
:root{color-scheme:light;--ink:#183248;--muted:#587080;--line:#dce5eb;--teal:#14786d}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f3f6f8;color:var(--ink);font:15px/1.85 system-ui,-apple-system,"PingFang SC",sans-serif}header{background:linear-gradient(120deg,#0e263d,#143e50);color:white;padding:48px max(24px,calc((100% - 1220px)/2))}header p{color:#c3d6e0;max-width:1050px}.eyebrow{color:#8de0cd;font-size:12px;letter-spacing:2px}h1{font-size:36px;line-height:1.35;margin:12px 0 20px}h2{font-size:25px;margin:0 0 18px}h3{font-size:20px;line-height:1.6;margin:12px 0}main{max-width:1300px;padding:28px 24px 70px;margin:auto}section{background:white;border:1px solid var(--line);border-radius:15px;padding:26px;margin:24px 0}nav{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:24px}a{color:var(--teal);overflow-wrap:anywhere}nav a{text-decoration:none;background:white;border:1px solid var(--line);border-radius:30px;padding:6px 15px}.metrics{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}.metric{background:white;border:1px solid var(--line);border-radius:12px;padding:15px 20px}.metric b{font-size:29px;display:block}.metric span,small{color:var(--muted)}.note{background:#e8f4f1;border-left:4px solid var(--teal);padding:16px 20px;border-radius:6px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;min-width:750px}th{text-align:left;background:#edf3f6;color:#385163}td,th{padding:15px 13px;border-bottom:1px solid var(--line);vertical-align:top}td:nth-child(2){min-width:175px}#issues-table td:nth-child(3),#issues-table td:nth-child(4){min-width:235px}.badge,.tag{display:inline-block;font-size:12px;background:#e8f3f1;color:#176458;border-radius:5px;padding:2px 9px}.badge{margin:7px 0}.tools{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:20px 0}input,select,button{font:inherit;border:1px solid #b6c8d2;background:white;color:var(--ink);border-radius:8px;padding:8px 12px;max-width:100%}input{min-width:210px}button{cursor:pointer}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible,select:focus-visible{outline:3px solid #36a992;outline-offset:3px}.findings{display:grid;grid-template-columns:1fr 1fr;gap:18px}.finding{padding:22px;border:1px solid var(--line);border-radius:12px;min-width:0}.finding-head{display:flex;flex-wrap:wrap;align-items:center;gap:8px}.finding p{margin:12px 0}details{border-left:3px solid #a6c4d5;padding:6px 12px;background:#f6f9fb}summary{cursor:pointer;color:#395c72}.accept{background:#f0f6f4;padding:12px 14px;border-radius:8px}li{margin:10px 0}.subtle{color:var(--muted);font-size:13px}footer{color:var(--muted)}[hidden]{display:none!important}@media(max-width:850px){.findings{grid-template-columns:1fr}.metrics{grid-template-columns:repeat(3,1fr)}header{padding:30px 24px}h1{font-size:29px}}@media(max-width:500px){main{padding:20px 12px 40px}section{padding:20px 15px}.metrics{grid-template-columns:repeat(2,1fr)}.finding{padding:17px}.tools input{width:100%}h1{font-size:27px}}
@media print{html{scroll-behavior:auto}body{background:white;font-size:10pt}header{background:white;color:var(--ink);padding:0}header p{color:var(--ink)}main{max-width:none;padding:0}nav,.tools{display:none}.metrics{display:flex}.metric{padding:5px 14px}.metric b{font-size:20px}section{padding:14px 0;border:0}.findings{display:block}.finding{break-inside:avoid;margin:12px 0}.scroll{overflow:visible}table{min-width:0;font-size:9pt}td,th,#issues-table td:nth-child(3),#issues-table td:nth-child(4),td:nth-child(2){min-width:0;overflow-wrap:anywhere;padding:7px}tr{break-inside:avoid}h2,h3{break-after:avoid} @page{size:A4;margin:16mm}}
</style></head><body><header><div class="eyebrow">FUXING XIAOZHI / SOURCE REVIEW</div><h1>系统全量问题复核<br>先保证正确，再证明有效</h1><p>2026年10月7日 · 最新工作区复核<br>原35项逐条保留；已实现、尚缺失、待实测分别说明。</p></header><main>'''
doc+='<nav aria-label="文档目录"><a href="#priority">修改顺序</a><a href="#new">8项重点问题</a><a href="#original">原35项</a><a href="#capability">能力核对</a><a href="#boundary">补充边界</a><a href="#validation">证据与限制</a></nav><div class="metrics">'+cards+'</div><p class="subtle">'+e(summary)+'</p><p class="note">N01—N05已修复并通过回归。下一步：停电情境全链验证、专业依据和真实模型评价，再推进教学整合。</p><p class="subtle">'+e(intro)+'</p>'
doc+='<section id="priority"><h2>建议修改顺序</h2>'+table(['批次','编号','工作与门槛'],priority)+'</section><section id="new"><h2>新增与重新定位的重点问题</h2><p>前五项有定向复现或明确规则证据；后三项是教学能力深化，不标成现有功能故障。</p><div class="findings">'+new_cards+'</div></section>'
doc+='<section id="original"><h2>原35项 · 逐项核对</h2><div class="tools"><input id="query" aria-label="搜索原问题" placeholder="搜索编号、问题或关键词"><select id="status" aria-label="筛选原问题状态"><option value="">全部状态</option>'+''.join('<option>'+e(k)+'</option>' for k in counts)+'</select><button type="button" id="reset">清除筛选</button><button type="button" id="print">打印完整报告</button><span id="count" aria-live="polite">35项</span></div><div class="scroll"><table id="issues-table"><thead><tr><th>编号</th><th>原问题／状态</th><th>目前事实</th><th>剩余工作与验收</th><th>依据</th></tr></thead><tbody>'+issue_rows+'</tbody></table></div></section>'
doc+='<section id="capability"><h2>7项业务能力 · 重新判断</h2>'+table(['编号','能力','判断','缺口与边界'],capabilities)+'</section><section id="boundary"><h2>9项补充边界</h2>'+table(['编号','事项','状态／优先级','内容'],extras)+'</section><section id="validation"><h2>验证记录与结论边界</h2><ul>'+''.join('<li>'+e(s)+'</li>' for s in limits)+'</ul><p>本次测试日志位于 /tmp/fuxing-five-*-final.log；定向复现输入、输出保存在上述问题说明与配套 JSON。临时文件可能被系统清理。</p></section>'
doc+='<footer><a href="'+STEM+'.md">Markdown原文</a> · <a href="'+STEM+'.json">结构化核对记录</a> · <a href="系统全量问题台账-20261001.html">10月1日历史基线</a><p>此报告是当前已发现问题的可追踪清单，不是“系统没有其他问题”的保证。前五项业务修复已完成；其他未完成项保持待办。</p></footer></main>'
doc+='''<script>
const q=document.getElementById('query'),s=document.getElementById('status'),rows=[...document.querySelectorAll('#issues-table tbody tr')],count=document.getElementById('count');
function filter(){const key=q.value.trim().toLowerCase();let n=0;for(const r of rows){r.hidden=!!((s.value&&r.dataset.status!==s.value)||(key&&!r.textContent.toLowerCase().includes(key)));if(!r.hidden)n++}count.textContent=n+' / 35 项'}
q.addEventListener('input',filter);s.addEventListener('change',filter);document.getElementById('reset').addEventListener('click',()=>{q.value='';s.value='';filter()});document.getElementById('print').addEventListener('click',()=>window.print());
let printState;window.addEventListener('beforeprint',()=>{printState=[...document.querySelectorAll('details')].map(d=>[d,d.open]);for(const [d] of printState)d.open=true;rows.forEach(r=>r.hidden=false)});window.addEventListener('afterprint',()=>{if(printState)for(const [d,open] of printState)d.open=open;filter()});
</script></body></html>'''
(OUT / (STEM+'.html')).write_text(doc)
print(json.dumps(dict(counts=counts,new=len(new),files=[STEM+ext for ext in ['.md','.html','.json']]),ensure_ascii=False))
