from pathlib import Path
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
D=Document();sec=D.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.6);sec.left_margin=Cm(1.8);sec.right_margin=Cm(1.8)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
 s=D.styles[name];s.font.name='Arial';s._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Hiragino Sans GB');s.font.color.rgb=RGBColor(0,0,0)
 s.paragraph_format.space_after=Pt(6)
D.styles['Normal'].font.size=Pt(10.5);D.styles['Normal'].paragraph_format.line_spacing=Pt(15)
for name,size in [('Title',25),('Heading 1',18),('Heading 2',12.5)]:D.styles[name].font.size=Pt(size)
D.styles['Heading 1'].paragraph_format.space_after=Pt(12)
D.styles['Heading 2'].paragraph_format.space_before=Pt(11)
header=sec.header.paragraphs[0];header.text='复兴小智  应急决策流程说明';header.style='Caption';header.runs[0].font.color.rgb=RGBColor(0,0,0);header.runs[0].font.size=Pt(8)
f=sec.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.RIGHT
f.add_run('岗位与 Agent 职责  |  ')
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');f._p.append(fld)
for r in f.runs:r.font.size=Pt(8)
def p(t,style=None):return D.add_paragraph(t,style)
def h(t):D.add_heading(t,2)
def page(t):
 pp=D.add_heading(t,1);pp.paragraph_format.page_break_before=True
def table(headers,rows,widths):
 t=D.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 for c,w in zip(t.columns,widths):c.width=Cm(w)
 for row,values in [(t.rows[0],headers)]+[(t.add_row(),row) for row in rows]:
  idx=t.rows.index(row) if False else 0
  for j,(c,text) in enumerate(zip(row.cells,values)):
   c.width=Cm(widths[j]);c.text=text;c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   pr=c._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
   for side in ['top','left','bottom','right']:
    x=OxmlElement('w:'+side);x.set(qn('w:w'),'90');x.set(qn('w:type'),'dxa');mar.append(x)
   pr.append(mar)
   for pp in c.paragraphs:
    pp.paragraph_format.space_after=Pt(3);pp.paragraph_format.space_before=Pt(2);pp.paragraph_format.line_spacing=Pt(13)
    for r in pp.runs:r.font.size=Pt(9)
  trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
 for i,row in enumerate(t.rows):
  for c in row.cells:
   shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'173E50' if i==0 else ('F0F5F7' if i%2==0 else 'FFFFFF'));c._tc.get_or_add_tcPr().append(shade)
   if i==0:
    for pp in c.paragraphs:
     for r in pp.runs:r.font.bold=True;r.font.color.rgb=RGBColor(255,255,255)
 t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
 b=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');b.append(el)
 t._tbl.tblPr.append(b);p('')
 return t
D.add_heading('复兴小智应急决策流程',0)
p('岗位与 Agent 职责及输入输出说明','Subtitle')
p('适用对象  项目负责人  开发人员  业务组织者  指导教师')
p('依据版本  9d712d8    整理日期  2026年9月30日')
h('文档用途')
p('本文以当前系统代码为依据，说明谁负责、谁辅助、需要什么资料、形成什么成果，以及成果交给谁。业务主线是事前筹备、事中处置、事后复盘；感知现实和协同合作贯穿全过程，经验审核后才能复用。')
p('复兴小智是统一的智能辅助伙伴。系统已具备模型生成、规则整理、岗位执行和人工审核能力；最终批准、现场验收和经验发布由有权人员承担。本文不把生成成功、附件上传或任务状态等同于事实核实。')
h('完整流程及交接')
table(['环节','主要责任方','关键输入','输出与下一步'],[
['资料核实','调度岗组织\n责任人补证\n方案审核岗核验','活动、场地、人员、资源资料','核实记录与缺口 → 事前编制'],
['风险报告与预案','调度／编制岗\n风险预案 Agent','已收集资料、来源、人工要求','可改写初稿 → 独立审核'],
['事件研判与处置编排','有权业务人员\n事件及方案类 Agent','事件描述、已确认信息、知识','处置方案与任务草稿 → 审核分派'],
['岗位执行与验收','调度岗、执行岗\n独立验收人员','已批准依据、SOP、完成条件','照片、结果、异常、验收记录'],
['复盘与经验沉淀','复盘责任人\n经验审核岗\n报告及经验 Agent','方案版本、行动、结果与证据','复盘建议、候选经验 → 人工审核'],
['教学评价','教师及各岗学生','个人行动、证据、个人反思','教师分项评价与个人反馈']
],[2.7,3.5,4.3,6.9])
p('阅读顺序：第2—3页看人员职责，第4—5页看Agent，第6页看规则与MCP，第7页看交接案例，第8页看教学映射和实现边界。')
page('一 核心协同岗位')
p('系统实际授权采用 coordinator、reviewer、executor、knowledge 四类活动职责。以下六岗是清晰的业务分工，并已用于六岗教学；真实活动允许兼任，但须遵守禁止自审等约束。')
table(['岗位及授权','具体职责','输入','输出及交接'],[
['组织与调度岗\ncoordinator','组织资料核实；调用小智编制并改写；送审；将批准依据落实为人员任务；处理异常。','活动信息、核实清单、场地与资源、模型初稿、审核意见、异常反馈。','资料分工、预案版本、审核申请、任务/SOP/期限/验收标准、异常处理意见。交审核岗与执行岗。'],
['方案审核岗\nreviewer','独立核验资料；核对事实与推测、风险措施、岗位安排和文档一致性；批准或退回当前版本。','核实依据及有效期；风险报告、活动预案；编制身份、来源、版本号与缺项。','核验记录、批准/退回意见、审核人和绑定版本。批准后交调度；退回则编制补证。'],
['保安执行岗\nexecutor','按本人任务开展模拟或授权范围内的通道、秩序等巡查；逐步执行、拍照、记录结果和异常。','本人SOP、地点、期限、完成条件；已审核方案快照及适用经验。','勾选步骤、照片、结果说明、异常上报、提交验收。交独立验收或调度。'],
['保洁执行岗\nexecutor','按任务完成环境检查、清理和现场反馈；说明实际完成范围与尚未解决事项。','本人任务、清理范围、地点、完成标准、协作要求及安全限制。','作业反馈、照片、步骤完成记录、未解决问题、验收申请。交独立验收或调度。'],
['独立验收岗\nreviewer','对照SOP、照片和结果核验；通过或退回补做；对整改完成情况独立复验。','待验收任务、步骤记录、照片、结果、异常处置过程和完成标准。','验收意见、通过/退回状态、复验记录。通过触发经验提炼；退回执行人。'],
['经验审核岗\nknowledge','核对Agent候选的任务来源与适用边界；改写、发布、退回或撤回；生成失败时重试。','已验收任务快照、候选经验、照片凭证、提炼记录、适用条件。','已审核经验及版本、审核理由、撤回记录。发布后供本活动后续任务采用。']
],[2.7,4.9,4.7,5.1])
h('业务岗位名称与系统权限的关系')
p('保安、保洁是执行岗实例。设施保障、医疗联络、志愿者等可按任务需要配置岗位名称与职责；目前并非每个专业岗位都有独立权限类型、专业处置模块或已验证的SOP。医疗、电气等专业工作不能仅因分配了软件任务就获得专业授权。')
page('二 支撑岗位和人工责任边界')
table(['岗位或责任主体','输入与具体职责','输出与边界'],[
['资料核实责任人\n按项指定','接收核实项目、要求、来源线索；补充人数、通道、到岗、资源等证据，声明有效期。','提交核实依据与待补项；不是独立系统角色，可由活动已授权人员承担。不能核验自己提交的依据。'],
['活动负责人或现场指挥\n业务组织中的责任人','汇总风险、资源、现场反馈；决定升级、增援、暂停、恢复等重大事项。','有权人员的决定、理由及后续安排。当前没有完整独立的“指挥审批”权限模块；不能把Agent建议写成负责人已批准。'],
['系统管理员\nadmin','维护账号、活动及授权；创建教师账号；进入运行总览，管理后台事件流程。','账号、授权和配置记录。管理员权限较广，不应作为正常教学学生账号；独立审核约束仍须遵守。'],
['指导教师\nteacher','创建教学活动与情境，关联六个学生账号，发布课堂；观察过程；引用行动证据评分并带领复盘。','课堂状态、个人评价、教师总结和成绩发布。教师不能代替学生完成教学岗位业务写操作。'],
['学生\nstudent','使用独立账号承担一个教学岗位；完成相应业务动作、证据提交和个人反思。','实名行动记录、岗位成果、个人复盘。学生不是新增第七个业务岗位；权限由本课堂岗位确定。'],
['报告接收部门\n杨浦区应急管理局','接收拟报送的活动风险报告与预案。','当前仅是报告接收对象；尚未实现政务报送、部门账号或正式行政审批接口。']
],[3.6,7,6.8])
h('必须保留的人工关口')
p('① 资料提交人与独立核验人分开；② 方案提交人不能批准自己的方案；③ 任务执行人不能验收自己的任务；④ 经验候选须由指定人员审核后发布；⑤ 教学成绩须由教师依据记录评价。')
p('教学模式进一步分开方案审核岗和独立验收岗，二者不能互相代办。真实活动的reviewer职责可覆盖方案和验收，且现有任务接口也允许有权调度参与部分验收操作，因此不能宣称所有真实活动都已强制六人分离。')
h('各环节最少保留什么')
p('责任账号、活动ID、对象ID、来源与依据、当前版本、操作时间、操作理由、处理状态及下一步责任人。资料不足应保留“待核实”，生成失败应保留失败与重试入口，不得补造批准、到岗或现场结果。')
page('三 事前与事件核查 Agent')
p('Agent按业务能力划分，不要求每项使用不同模型。当前以Python服务、提示词和结构化输出组成工作流，模型调用通过统一LLMService接入；DeepSeek与Kimi可按配置切换。')
h('A1 风险预案 Agent')
p('职责与触发：组织与调度／编制人员在事前筹备发起生成；整理活动风险、人员建议、预防和应对措施，形成可编辑初稿。')
p('输入：activity_id；活动、场地、人员和可用资料；带ID的来源清单；用户补充要求instructions；现有草稿current_draft。教学上下文使用课堂资料并排除全局内部知识文档。')
p('输出：overview、resources、response、personnel、risks、missing_information。每条风险含名称、区域、原因、预防、响应、责任岗位、时限和source_ids。系统将结果与事实字段组装为草稿，再呈现风险报告和活动预案。')
p('交接与限制：编制人核对改写、保存版本并送审；不能自动批准。新增岗位是建议，不能冒充实际配置。来源ID检查和JSON校验不等于事实真实性核验。生成记录保存调用人、上下文指纹、来源和检查结果。')
h('A2 事件分析 Agent')
p('职责与触发：后台事件自然语言录入后，将原始事件描述结构化，便于人工确认和后续检索。直接表单录入不应被算作一次模型分析。')
p('输入：事件ID、原始描述raw_text。输出：事件名称、类型、时间、地点、风险等级、当前影响、预计持续时间、影响区域、涉及岗位、可用资源、响应目标、缺失信息。')
p('交接与限制：有权业务人员核对、补证后确认事件。风险等级及影响判断不能直接当成已核实结论；当前不读取无人机视频或照片像素，不承担自动视觉预警。旧事件接口仍为管理员后台路径。')
h('A3 知识检索 Agent')
p('职责与触发：在事件研判阶段，根据事件类型、地点、风险等级、活动类型、岗位及响应目标构造查询，调用RagService查找参考材料。')
p('输入：已结构化事件、活动类型和活动ID。输出：相关预案、类似案例、来源定位，以及同活动已审核事前预案和已发布经验。人员选择参考依据后交处置方案Agent。')
p('实现边界：当前是确定性的词项匹配服务，不调用大模型作检索推理，也不是向量数据库检索。外部参考分块检索另有BM25实现，二者不能混称为同一套向量RAG。检索命中不等于材料适用或事实成立。')
page('四 处置与复盘 Agent')
h('A4 处置方案生成 Agent')
p('职责：在人工确认事件、选择参考依据后，生成针对该事件的处置方案，并支持指定章节再生成。它与事前风险预案Agent用途不同。')
p('输入：事件结构化JSON、选中的知识及引用、岗位职责参考、补充要求；局部再生成还需当前方案与章节。输出：事件概况、目标、原则、组织职责、阶段行动、岗位要求、报告机制、升级／增援／恢复／终止条件、知识引用。')
p('交接：人工编制、保存版本并由另一有权人员审核。输出只是建议方案，不自动启动响应、解除风险或恢复作业。旧直接确认入口已停用，审核走当前版本审核流程。')
h('A5 任务分解 Agent')
p('职责：将方案拆成可检查的岗位行动。输入：事件、方案内容与版本、岗位资源信息、补充要求。输出：任务名称、岗位ID、阶段、地点、动作、触发条件、开始偏移、期限、人数、资源、协作岗位、依赖关系、完成条件、反馈要求、异常动作及来源章节。')
p('交接：人员核对任务合理性及资源约束，确认后由调度分派给具体账号，生成工作台任务及SOP。Agent生成的是任务草稿，不是已经派单，也不代表人员到岗或任务执行。')
h('A6 复盘报告 Agent')
p('职责：对事件处置过程形成可编辑复盘报告。输入：事件、方案、任务与执行记录、代码计算的任务／岗位统计、版本历史、类似案例及补充说明。')
p('输出：事件及方案摘要、时间线、任务与岗位统计、有效做法、问题、预案／任务／知识库／教学改进建议、案例摘要。统计数字由代码计算并用于校正，模型主要解释和归纳。')
p('交接：报告编制人核对证据和归因，保存并送独立审核。当前为事件级报告能力，不等于已实现综合活动复盘报告或自动教师评分；报告中的案例摘要也不能绕过经验发布审核。')
h('A7 经验提炼 Agent')
p('职责与触发：任务独立验收通过后，自动从该任务快照生成候选经验。输入：任务ID与修订、地点、SOP、执行结果、完成标准、历史、照片凭证ID。输出：title、content、scope及候选状态。')
p('交接与限制：经验审核岗核查、修改后发布／退回，发布后可撤回。模型本次不读取照片，仅拿到附件ID；不能声称已识别画面或证明措施有效。失败保留来源，可重试；当前为后台任务，尚非可靠的持久化消息队列。')
page('五 规则工具与 Agent 的协作方式')
table(['能力','输入 → 输出','当前实现及边界'],[
['关键资料核实清单','活动类型、场地、人数与条件线索 → 核实项目、要求、待补证状态','规则生成和变更跟踪；责任人补证、独立核验。不是大模型认定事实。'],
['小智协助与验收摘要','资料变更、照片关联、任务提交、角色与状态 → 差异、摘要、本人待办、历史记录','确定性规则整理；不自动派单、验收、批准或发布。'],
['气象信息','活动关联点位、缓存与按需刷新 → 预报、时效及天气提示','已接天气服务与缓存；提示不是官方预警，也不是自主气象Agent。'],
['文档分块检索','公开参考、活动文档、审核状态、查询词 → 命中片段、来源、版本','外部资料有分块与BM25检索；未审核／失效材料有采用限制，不等于完整预案库。'],
['照片与多元感知','岗位上传 → 附件凭证；模拟图库 → 预设线索展示','照片上传已实现。无人机／摄像头真实接入、视觉自动识别尚未实现。'],
['教学评价','学生账号、岗位行动、个人反思、教师选中依据 → 四维分数与反馈','教师评分与发布；不按点击数自动计分，不存在已投用的自主评分Agent。']
],[3.5,7.1,6.8])
h('当前开发方式')
p('业务接口组织上下文 → 专项Agent构造提示词 → LLMService调用模型 → JSON与Schema校验 → 保存结果和版本 → 人工改写／审核 → 授权接口执行业务动作。BaseAgent记录模型、提示词、原始及解析输出、状态、耗时和失败，默认失败后可自动重试一次。')
p('日志形式并非完全统一：模型生成类主要写agent_runs；经验提炼保存来源快照和经验历史；知识检索走检索服务。不能声称全部Agent均已具备同一套追踪字段或统一自治编排。')
h('MCP 在哪里')
p('本地stdio MCP提供9个授权查询工具：活动列表、活动上下文、核实清单、任务结果、已发布经验、整改问题、气象查询、外部文档检索、参考片段检索。气象刷新可能更新缓存，不触发业务审批。')
p('MCP是连接业务数据的工具协议，不是模型或审批者。目前服务与协议测试已实现，内部Agent仍主要直接读取服务／数据库，尚未整体迁移为MCP调用，也没有动态组装多Agent自主指挥系统。')
page('六 一次事件如何在人与 Agent 之间交接')
p('以下是复兴岛户外活动“通道疑似积水”的教学示例，不是当前真实现场事实；人数、发生时间、严重程度均须在具体课堂或活动中核对。')
table(['步骤','输入及处理者','输出与放行条件'],[
['1 获取线索','保安上传照片与文字；调度记录“东侧通道疑似积水”，来源和时间齐备。','形成待核问题；照片仅是证据，不自动判定通行安全。'],
['2 补证并确认','核实责任人补充范围、通行条件与排水记录；独立审核人员核验。','已核实事项与仍未知事项分开；依据不足继续补证。'],
['3 辅助编制','事前用A1生成风险报告和预案；如进入后台事件流程，则用A2结构化、A3检索、A4生成处置方案。','形成可编辑草稿与引用。课堂主线使用事前预案与岗位任务，不强行开放后台事件接口。'],
['4 审核并分派','方案审核岗核对并批准；调度根据批准版本给保安、保洁分派任务。事件方案可由A5辅助拆分。','本人任务、SOP、完成标准、期限和依据快照；教学任务必须关联最新已审核预案。'],
['5 执行与补证','保安执行通道模拟巡查；保洁执行环境检查／清理反馈，提交照片与结果；异常交调度。','待验收记录；不能自己验收，未完成步骤或缺必需照片不得提交完成。'],
['6 独立验收','验收岗对照完成条件查验照片、结果和异常处理；不足时退回补做。','通过或退回及理由；通过后A7自动生成经验候选。'],
['7 复盘与复用','经验岗核查候选后发布；复盘人员整理问题与整改，事件报告可用A6辅助生成。','经验带来源与适用边界；发布后供本活动任务采用。尚无跨活动推广效果验证。'],
['8 教师带领复盘','课堂完成条件齐备后冻结成果；学生反思，教师引用本人行动记录评分。','个人成绩、反馈与课堂总结；全员反思和评价完成后发布。']
],[1.9,8.2,7.3])
h('交接时检查四件事')
p('谁负责：必须落到真实账号或待指定责任人。依据是什么：来源、版本和附件能回查。现在什么状态：草稿、待审、执行中、待验收等不可混用。下一步去哪：明确补证、审核、分派、验收或复盘入口。')
page('七 教学映射和当前实现边界')
h('教学与真实业务怎样衔接')
p('学生使用同一套岗位工作台履行六岗职责，教师使用教学控制台组织、观察和评价。新课堂将记录保存到后端，按教学活动ID与独立账号作逻辑隔离；它不是物理独立数据库，也不是原单机推演的自动升级。')
p('当前仍有独立 /teaching 页面。将课堂组织并回活动管理、将教师复盘与学习评价嵌回现有模块，是已讨论的整合方向，尚未实施；本文不把目标布局写成当前功能。管理员登录默认进入 /showcase/overview。')
h('已具备什么')
p('已实现专项生成Agent、岗位授权、资料核实、方案版本审核、SOP与照片反馈、独立验收、候选经验审核、个人行动与教师评价；已有风险Agent任务约定、调用记录、开发／留出案例和人工对照评价入口。软件流程测试通过不等于已证明模型准确率、节省时间或真实应急效果。')
h('哪些不能对外宣称已实现')
p('无人机与摄像头真实视频接入及自动预警；模型自动批准、恢复作业或发布经验；全功能指挥岗位审批链；动态Agent组装与自治调度；所有Agent通过MCP调用；向量语义RAG；跨活动经验自动推广；自动教师评分；面向应急部门的正式报送与行政审批。')
h('源码核对入口')
table(['核对内容','相对项目根目录的依据'],[
['岗位与权限','代码/backend/app/core/auth.py\n代码/backend/app/api/workspace.py\n代码/backend/app/services/teaching.py'],
['生成与检索Agent','代码/backend/app/agents/ 下的 risk_report_generator、event_analyzer、knowledge_retriever、plan_generator、task_generator、report_generator、base.py'],
['经验与检索实现','代码/backend/app/services/experience_service.py\n代码/backend/app/services/rag_service.py\n代码/backend/app/services/risk_report_service.py'],
['字段与工具','代码/backend/app/schemas/ 下的 risk_report、event、plan、task、report.py\n代码/backend/app/mcp/server.py'],
['教学与验证','代码/backend/app/api/teaching.py\n代码/backend/tests/test_teaching.py\n文档/风险预案Agent验证与人工对照指南.md']
],[4.1,13.3])
p('本说明用于产品梳理、开发交接和课堂分工，采用当前代码及项目状态为依据。后续增减角色、改动权限或接入新Agent时，应同步更新输入输出和人工交接条件。')
# Disable inherited document grid and decorative paragraph borders.
for st in D.styles:
 if st.type == 1:
  pr=st.element.get_or_add_pPr()
  for el in list(pr):
   if el.tag == qn('w:pBdr'):pr.remove(el)
  el=OxmlElement('w:snapToGrid');el.set(qn('w:val'),'0');pr.append(el)
for pp in D.paragraphs:
 pr=pp._p.get_or_add_pPr();el=OxmlElement('w:snapToGrid');el.set(qn('w:val'),'0');pr.append(el)
for tt in D.tables:
 for row in tt.rows:
  for cc in row.cells:
   for pp in cc.paragraphs:
    pr=pp._p.get_or_add_pPr();el=OxmlElement('w:snapToGrid');el.set(qn('w:val'),'0');pr.append(el)
D.save(Path(__file__).resolve().parents[1] / '复兴小智应急决策岗位与Agent职责说明.docx')
print('saved')
