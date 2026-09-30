"""Convert the checked Word document to a standalone, offline HTML reading page."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from html import escape

root = Path(__file__).resolve().parents[1]
name = '复兴小智应急决策岗位与Agent职责说明'
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def text(el):
    return ''.join('\n' if x.tag.endswith('}br') else (x.text or '') for x in el.iter() if x.tag.endswith('}t') or x.tag.endswith('}br'))
def safe(t): return escape(t).replace('\n','<br>')
with ZipFile(root / (name+'.docx')) as z:
    body = E.fromstring(z.read('word/document.xml')).find('w:body',ns)
sections = [{'title':'流程总览', 'blocks':[]}]
for el in body:
    if el.tag.endswith('}p'):
        t=text(el).strip()
        if not t or t.startswith('阅读顺序：'): continue
        st=el.find('w:pPr/w:pStyle',ns)
        style=st.get('{'+ns['w']+'}val','') if st is not None else ''
        if style=='Heading1': sections.append({'title':t, 'blocks':[]})
        elif style=='Heading2': sections[-1]['blocks'].append(('h',t))
        elif style not in ('Title','Subtitle') and not t.startswith(('适用对象','依据版本')): sections[-1]['blocks'].append(('p',t))
    elif el.tag.endswith('}tbl'):
        rows=[[text(c) for c in r.findall('w:tc',ns)] for r in el.findall('w:tr',ns)]
        sections[-1]['blocks'].append(('table',rows))
# HTML is maintained against the current code; the source Word retains its dated baseline.
replacements = {
 '旧事件接口仍为管理员后台路径。': '真实业务事件链路已按活动授权开放：调度负责录入、分析、检索与编制，审核人员确认事件信息；学生、教师及教学活动仍不开放该旧链路。',
 '有权业务人员核对、补证后确认事件。': '调度人员整理、补证后，由本活动审核人员确认事件信息。',
 '人员选择参考依据后交处置方案Agent。': '本活动调度人员选择参考依据后交处置方案Agent；审核人员可读取已授权的事件资料。',
 '人员核对任务合理性及资源约束，确认后由调度分派给具体账号，生成工作台任务及SOP。': '调度人员核对任务合理性及资源约束，由本活动审核人员确认任务清单，再由调度分派给具体账号，生成工作台任务及SOP。',
 '后台事件自然语言录入后': '本活动调度人员通过事件入口进行自然语言录入后',
 '如进入后台事件流程': '真实业务中调度进入事件处置流程',
 '当前仍有独立 /teaching 页面。': '真实业务事件页面现按活动与调度／审核职责开放；普通执行岗不能访问完整事件编制链路。当前仍有独立 /teaching 页面。',
}
def update_text(t):
 for old,new in replacements.items(): t=t.replace(old,new)
 return t
for section in sections:
 section['blocks']=[(kind, [[update_text(v) for v in row] for row in data] if kind=='table' else update_text(data)) for kind,data in section['blocks']]
sections[0]['blocks'].insert(0, ('p','本次更新依据代码版本27a8231：真实业务事件链路已向本活动调度与审核人员开放，独立审核和教学隔离保持。本文HTML已更新；原Word仍保留9d712d8基线，涉及最新权限时以本阅读版为准。'))
sections[2]['blocks'].extend([
 ('h','当前事件链路权限与接力'),
 ('table',[
 ['操作','责任与权限','输出及边界'],
 ['读取事件、方案、任务与报告','本活动调度或审核人员','按对象实际所属活动鉴权；不能通过修改链接参数跨活动读取。'],
 ['录入／分析／检索／生成与修订','本活动调度人员','形成事实整理、引用或草稿；生成不等于批准。'],
 ['确认事件信息／确认任务清单','本活动审核人员','事件可进入后续研判，清单可交调度分派；不代表实际任务完成。'],
 ['正式批准方案与报告','工作台独立版本审核','旧confirm入口仍停用，不能自审或绕过当前版本审核。'],
 ['执行、照片反馈与验收','已授权工作台执行人与独立验收人','旧start、complete等执行入口保持停用。'],
 ['岗位目录','已授权活动／事件范围内可只读','目录维护、全局场景和知识文档管理仍限管理员。'],
 ['学生与教师','沿用六岗课堂流程','不因真实业务权限开放而获得旧事件链路访问权。']]),
 ('p','事件接力：调度录入与分析 → 审核人员确认事件信息 → 调度选择知识并生成方案 → 工作台独立审核 → 调度生成任务草稿 → 审核人员确认清单 → 调度到人 → 统一工作台执行验收 → 调度生成复盘报告 → 工作台独立审核。'),
 ('p','界面边界：部分事件编辑器的写入按钮仍可能对只读审核人员显示，后端会拒绝越权操作；逐角色按钮展示仍待优化。总览仍有演示数据，不应理解为实时监控。')
])
sections.extend([{'title': '八 教学实践目的与完整课堂流程',
  'blocks': [('h', '学生练什么，小智承担什么'),
             ('p',
              '教学目标是训练基于证据的判断、岗位履职和跨岗位交接。学生需要说明依据从哪里来、哪些信息仍未知、为什么接受或修改小智建议，以及结果是否满足验收条件。完成按钮和生成一份文本本身不等于达到学习目标。'),
             ('p',
              '一组由一名教师组织六名学生，使用独立账号承担六岗。课堂复用活动资料、风险预案、审核、岗位任务、照片与经验流程；教学数据按活动与账号逻辑隔离。学生产出的模拟方案和批准记录不构成真实活动的批准。'),
             ('table',
              [['阶段与责任人', '输入', '必须完成的动作', '输出与下一步'],
               ['1 教师准备课堂',
                '教学目标、模拟情境、六名学生',
                '选择强降雨与通道积水，或停电与通信中断；创建课堂并关联六个专用账号。',
                '课堂草稿、合成材料、岗位名单 → 发布情境'],
               ['2 教师发布／学生分岗',
                '六岗账号和课堂材料',
                '教师发布；学生各自登录，查看情境和本人职责，进入对应工作台。',
                '已发布课堂、各岗待办 → 资料核实'],
               ['3 调度编制／审核核验',
                '模拟活动、场地、人员、来源与未知项',
                '分配补证；独立核验资料；调度调用风险预案Agent，核对并改写初稿，保存版本送审。',
                '有来源的预案版本、缺口清单、审核意见 → 批准或退回'],
               ['4 调度分派／两岗执行',
                '最新已审核预案、SOP及完成条件',
                '给保安和保洁分派本人任务；学生执行模拟操作，提交照片、结果与异常。',
                '个人行动与待验收任务 → 独立验收'],
               ['5 验收／经验审核',
                '任务步骤、照片、完成标准、验收结果',
                '验收岗通过或退回；通过后Agent自动提炼候选；经验岗核对、改写并发布或退回。',
                '验收与经验审核记录 → 教师检查复盘条件'],
               ['6 教师冻结／全员反思',
                '岗位成果与完整过程记录',
                '教师确认条件齐备后冻结业务成果；六名学生提交个人反思，教师引用本人行动评分。',
                '只读成果、个人反思、评价草稿 → 发布评价'],
               ['7 教师发布／学生查看',
                '六份反思、六份评价、课堂总结',
                '教师完成复盘并发布；学生查看本人分项成绩、理由和改进建议。',
                '个人学习反馈、课堂总结及可导出的记录']]),
             ('h', '两类情境怎样使用'),
             ('p',
              '强降雨与通道积水：重点核对通行与排水依据，组织模拟巡查、环境检查与反馈。停电与通信中断：重点辨别电气资料缺口、专业授权边界及备用通信条件，学生不操作真实电气设备。预填预计200人等是合成教学条件，真实容量、排水能力和电气状态不能据此推定。'),
             ('h', '课堂的状态与放行条件'),
             ('p',
              '草稿 → 已发布 → 复盘中 → '
              '已完成。未发布不能开展岗位业务；进入复盘后业务成果只读。进入复盘须满足：六岗齐备；最新预案已独立审核；保安与保洁均有已验收任务且全部任务已验收或取消；候选经验均已处理且至少发布一条。完成复盘还须六人均提交反思、六人均有教师评价，并填写课堂总结。')]},
 {'title': '九 教学岗位与小智协作分工',
  'blocks': [('p',
              '学生沿用前文六个业务岗位。下表进一步说明每个岗位的学习任务、如何使用小智，以及交给教师评价的个人成果。教师组织和观察课堂，不代替学生完成岗位业务写操作。'),
             ('table',
              [['参与者', '实践职责与输入', '与小智的关系', '可核对的输出'],
               ['指导教师',
                '输入情境、学习目标、学生名单；组织发布、过程观察、冻结、评分与复盘。',
                '引导学生核查模型建议；最终成绩由教师给出，目前没有自主评分Agent。',
                '课堂设置、引用行动的分项评价、反馈理由、课堂总结。'],
               ['组织与调度学生',
                '输入资料、核实结果和资源条件；完成编制、送审、分派与异常协调。',
                '调用A1风险预案Agent；保留生成来源，辨别事实与条件性建议并改写。',
                '核实分工、预案版本、修改理由、审核申请、本人分派记录。'],
               ['方案审核学生',
                '输入当前版本、来源和缺项；独立核验并提出批准或退回意见。',
                '审查AI输出，不以生成成功代替批准；不另设模型审核人。',
                '核验依据、问题说明、版本绑定的审批记录。'],
               ['保安学生',
                '输入本人SOP和任务标准；模拟巡查、报告通道和秩序问题。',
                '查看已批准依据与本人待办；不是由Agent替其执行现场动作。',
                '本人步骤、照片、结果、异常、提交验收记录。'],
               ['保洁学生',
                '输入本人范围与完成要求；模拟环境检查和清理反馈。',
                '使用任务中的依据和提示；实际完成情况由学生提交并接受验收。',
                '照片、作业范围、未解决问题、与他岗交接记录。'],
               ['独立验收学生',
                '输入待验收任务、步骤、照片和结果；对照标准通过或退回。',
                '可查看规则生成的摘要；独立作判断，通过后触发A7提炼。',
                '有理由的验收或退回意见、整改复验记录。'],
               ['经验审核学生',
                '输入Agent候选及任务来源；核对适用范围、改写、发布、退回或撤回。',
                '审查A7经验提炼结果；不从头手工提交候选冒充自动积累。',
                '候选修改、发布理由、适用边界和版本记录。']]),
             ('h', '课堂主线实际使用哪些Agent'),
             ('p',
              '当前多人课堂直接复用A1风险预案Agent与A7经验提炼Agent；资料核实、待办和验收摘要由规则工具支持。A2事件分析、A3知识检索、A4处置方案、A5任务分解、A6事件报告属于前文后台事件能力，不能表述为学生已能直接调用的完整课堂链路。'),
             ('p',
              '没有新增独立的教师Agent、保安Agent或保洁Agent来代替人员。模型失败保留失败和来源并允许重试；照片附件上传不等于模型已经看懂图像。教学模型上下文使用本课堂资料并排除全局内部私有知识；私有任务与经验不可直接跨活动采用。')]},
 {'title': '十 学习评价、策略复盘与再次推演',
  'blocks': [('h', '评价依据来自过程，而非操作次数'),
             ('p',
              '系统保留资料核实、模型调用、方案版本、审核、任务分派、步骤与照片、验收、经验审核、整改和个人反思记录。教师按人查看时间线，必须引用该学生在本课堂的行动作为评价依据；不能拿他人记录代替本人表现。'),
             ('table',
              [['维度', '分值', '教师观察重点', '可引用证据示例'],
               ['事实与证据', '0—25', '能否区分已知与未知，判断来源和补证是否充分。', '资料核实记录、来源、照片与结果的对应关系。'],
               ['判断与岗位履职', '0—25', '是否履行本岗职责，能否解释接受、修改或退回方案的理由。', '预案修订、审批意见、执行结果或独立验收理由。'],
               ['协作与交接', '0—25', '是否明确向谁交接，是否发现并反馈异常或条件不足。', '任务分派、异常记录、退回补做及复验过程。'],
               ['反思与改进', '0—25', '能否基于个人行动提出具体、可检验的改进。', '个人反思与关联行动，教师反馈。']]),
             ('p',
              '四项合计100分，由教师判断，不自动按任务量或点击数计算。参考尺度：0—5分未形成有效依据，6—12分部分完成，13—19分基本完整，20—25分依据充分、理由清楚且改进具体。评分版本与理由留存；发布前学生看不到草稿成绩，发布后仅看本人分项、总分及反馈。'),
             ('h', '建议采用的课堂复盘问法'),
             ('p',
              '每位学生依次回答：我当时知道什么、还不知道什么？小智给了哪些建议，我采用或修改了哪些，理由是什么？我向谁交接了什么证据，对方为什么接受或退回？如果再做一次，我会改变哪个动作，并用什么指标检查改善？这些是建议的教学组织方法，不是已经新增的系统表单字段。'),
             ('h', '实践、推演与研究问题的关系'),
             ('p',
              '多人实践训练真实的岗位协作过程；推演在设定情境下比较不同策略可能造成的结果；评价与复盘利用两者留下的证据检查学习表现。三者围绕同一个问题组织，例如：面对通道信息不足，先补证再分派，是否比立即分派减少返工？'),
             ('p',
              '建议第一轮保留完整操作与方案记录，复盘后只明确改变一项策略，再在可比较情境中进行第二轮，观察首次提交通过率、退回原因、关键依据缺失情况和交接用时。以上是建议研究设计；当前多人课堂没有自动计算这些研究指标或自动完成跨轮因果分析。'),
             ('h', '现有两种教学方式的边界'),
             ('table',
              [['方式', '目前能做什么', '当前限制'],
               ['多人教学课堂',
                '教师发布，六岗独立登录；服务端保留本人行动，教师证据评分。',
                '一课堂专用六账号；暂无发布后换岗、跨课复用或批量导入。再次开课需新建课堂，不能当作自动关联的第二轮。'],
               ['原单机实践／规则推演',
                '管理员同机组织角色、策略与两轮记录，开展设定场景推演。',
                '主要为浏览器本机记录和代录；不自动迁移为多人课堂个人成绩，旧规则计分与新课堂四维评分不是同一口径。'],
               ['课堂研究与对照评价',
                '可利用已有记录与导出材料开展人工对照分析。',
                '没有自动研究结论；单次课堂成绩或二轮改善不等于Agent有效性或教学因果证据。']]),
             ('h', '开课前的实际检查'),
             ('p',
              '当前教学入口为 '
              '/teaching，岗位业务进入统一工作台；将课堂组织融入既有活动管理和复盘模块仍是整合方向。不同学生使用独立浏览器会话或各自设备；学生电脑不能用教师电脑的127.0.0.1地址访问课堂。正式多设备授课前需配置局域网入口并实测登录、上传与审核交接，现有本机隔离测试不代表已完成校园网联调或班级规模压测。'),
             ('p',
              '核对依据：文档/多人教学活动模式说明.md；代码/backend/app/services/teaching.py（岗位、情境及权限）；代码/backend/app/api/teaching.py（状态门槛、行动、反思与评价）。本部分补充教学流程说明，未修改系统教学功能。')]}])
labels=['流程总览','核心岗位','支撑与审核','事前与核查 Agent','处置与复盘 Agent','规则工具与 MCP','协同交接案例','教学与实现边界','教学实践流程','教学人机分工','评价与再次推演']
parts=[]
for i,sec in enumerate(sections):
    out=[f'<section id="s{i}" aria-labelledby="h{i}"><div class="section-heading"><span>{i+1:02}</span><h2 id="h{i}">{safe(sec["title"])}</h2></div>']
    agent_open=False
    for kind,data in sec['blocks']:
        if kind=='h':
            if agent_open: out.append('</article>');agent_open=False
            if data.startswith(tuple('A'+str(n) for n in range(1,8))):
                out.append('<article class="agent-card">');agent_open=True
            out.append('<h3>'+safe(data)+'</h3>')
        elif kind=='p':
            if i in (3,4) and '：' in data:
                a,b=data.split('：',1)
                if len(a)<10:data='<strong>'+safe(a)+'：</strong>'+safe(b)
                else:data=safe(data)
            else:data=safe(data)
            out.append('<p>'+data+'</p>')
        else:
            headers=data[0]
            if i==1:
                out.append('<div class="role-grid">')
                for n,row in enumerate(data[1:],1):
                    title,*code=row[0].split('\n')
                    out.append(f'<article class="role-card"><div class="role-top"><span class="role-no">{n:02}</span><h3>{safe(title)}</h3></div><span class="badge">{safe(" / ".join(code))}</span><dl>')
                    for k,v in zip(headers[1:],row[1:]):out.append(f'<dt>{safe(k)}</dt><dd>{safe(v)}</dd>')
                    out.append('</dl></article>')
                out.append('</div>')
            else:
                out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th scope="col">'+safe(h)+'</th>' for h in headers)+'</tr></thead><tbody>')
                for row in data[1:]:out.append('<tr>'+''.join(f'<td data-label="{escape(h,quote=True)}">{safe(v)}</td>' for h,v in zip(headers,row))+'</tr>')
                out.append('</tbody></table></div>')
    if agent_open:out.append('</article>')
    out.append('</section>');parts.append(''.join(out))
nav=''.join(f'<a href="#s{i}"><span>{i+1:02}</span>{safe(label)}</a>' for i,label in enumerate(labels))
css='''
:root{--ink:#183044;--muted:#61758a;--accent:#087f8c;--line:#dce6ed;--paper:#fff;--bg:#f3f6fa;--nav:#102c3d}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:28px}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.85 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}a{color:var(--accent)}a:focus-visible,button:focus-visible{outline:3px solid #e9aa3d;outline-offset:4px}.skip{position:fixed;top:-100px;left:20px;z-index:5;background:white;padding:12px}.skip:focus{top:10px}.sidebar{width:254px;position:fixed;inset:0 auto 0 0;background:var(--nav);padding:38px 22px;color:#e8f5fb;overflow:auto}.brand{font-size:25px;font-weight:750;letter-spacing:2px}.brand small{display:block;font-size:11px;letter-spacing:2px;color:#83c3ce;margin:6px 0 30px}.sidebar nav a{display:flex;gap:12px;text-decoration:none;color:#bccedb;font-size:13px;line-height:1.55;padding:13px 10px;border-radius:8px;margin:3px 0}.sidebar nav a span{font:12px/1.8 monospace;color:#74a2b5}.sidebar nav a:hover,.sidebar nav a.active{background:#20485a;color:white}.side-note{border-top:1px solid #365060;margin-top:28px;padding:18px 10px;font-size:12px;color:#9eb6c5}.layout{margin-left:254px;max-width:1400px;padding:40px 52px 70px}.hero{background:linear-gradient(125deg,#153b50,#145967);color:white;padding:38px 42px;border-radius:18px;margin-bottom:26px}.eyebrow{font-size:12px;letter-spacing:2px;color:#a3dedc}.hero h1{font-size:34px;line-height:1.35;margin:12px 0}.hero p{color:#c6dce5;max-width:700px;margin:10px 0}.meta{font-size:12px;margin-top:22px;color:#afd0dc}.hero-bottom{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap}.print-btn{border:1px solid #77a9b4;background:transparent;color:white;padding:8px 18px;font:inherit;font-size:13px;border-radius:7px;cursor:pointer}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:28px}.metric{background:white;padding:20px 24px;border:1px solid var(--line);border-radius:12px}.metric strong{font-size:28px;color:var(--accent);margin-right:10px}.metric span{font-size:14px}.metric small{display:block;color:var(--muted);font-size:12px}.phase-line{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:0 0 22px;font-size:14px;color:var(--muted)}.phase-line b{color:var(--ink);background:#e4edf2;padding:6px 18px;border-radius:30px}section{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:30px 34px;margin:0 0 24px;scroll-margin-top:24px;overflow-wrap:anywhere}.section-heading{display:flex;align-items:baseline;gap:14px;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:22px}.section-heading>span{font:14px monospace;color:var(--accent)}h2{margin:0;font-size:23px;line-height:1.5}h3{font-size:18px;line-height:1.6;margin:24px 0 12px;color:#17445a}p{margin:12px 0}strong{color:#123d50}.table-wrap{margin:20px 0;overflow-x:auto;border:1px solid var(--line);border-radius:9px}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.8}th{background:#edf4f7;text-align:left;font-size:13px;color:#335469;font-weight:650}td,th{padding:15px 16px;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{font-weight:600;color:#24576a;min-width:110px}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#fafcfd}.role-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:24px}.role-card{padding:23px;border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;background:#fbfdfe}.role-top{display:flex;align-items:center;gap:13px}.role-top h3{margin:0}.role-no{color:#80a6b2;font:16px monospace}.badge{display:inline-block;margin:10px 0 0;background:#e5f2f3;color:#256c76;font:12px monospace;padding:5px 9px;border-radius:5px}dl{margin:16px 0 0}dt{font-size:12px;font-weight:700;color:#49798a;margin-top:14px;letter-spacing:1px}dd{margin:5px 0;font-size:14px;line-height:1.9}.agent-card{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:9px;margin:20px 0;padding:20px 24px;background:#fbfdfe}.agent-card h3{margin-top:0}.agent-card p{font-size:15px}footer{color:var(--muted);font-size:12px;text-align:center;padding:14px}.toplink{display:block;margin-top:12px}#s7{border-top:3px solid #cf9842}#s7 h3{color:#735c32}
@media(min-width:1600px){.layout{margin-right:auto;margin-left:calc(254px + (100vw - 1654px)/2)}}
@media(max-width:1100px){.sidebar{width:214px;padding:30px 16px}.layout{margin-left:214px;padding:26px}.hero{padding:28px}.hero h1{font-size:29px}.role-grid{grid-template-columns:1fr}section{padding:25px}.metric{padding:16px}.metric strong{display:block}}
@media(max-width:760px){.sidebar{position:relative;width:100%;padding:20px}.brand{font-size:21px}.brand small,.side-note{display:none}.sidebar nav{display:flex;overflow:auto;gap:6px;margin-top:15px}.sidebar nav a{white-space:nowrap;padding:9px 12px;flex-shrink:0}.sidebar nav a span{display:none}.layout{margin:0;padding:16px}.hero{padding:24px}.hero h1{font-size:26px}.metrics{gap:8px}.metric{padding:12px}.metric strong{font-size:23px}.metric span{font-size:12px}.metric small{font-size:11px}section{padding:22px 18px}.section-heading{gap:9px}h2{font-size:20px}.role-card{padding:18px}.agent-card{padding:18px}.table-wrap{border:0;overflow:visible}table,tbody,tr,td{display:block;width:100%}thead{display:none}tr{border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-bottom:14px;padding:6px 0}td{padding:10px 14px;border:0}td:before{content:attr(data-label);display:block;color:var(--muted);font-size:11px;font-weight:500;margin-bottom:3px}td:first-child{background:#eef4f7}body{font-size:15px}.phase-line{font-size:12px;gap:5px}.phase-line b{padding:5px 12px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{body{background:white;font-size:10pt}.sidebar,.metrics,.print-btn,.toplink,.skip{display:none}.layout{margin:0;padding:0;max-width:none}.hero{color:black;background:white;padding:0;border-radius:0}.hero p,.meta,.eyebrow{color:#444}.hero h1{font-size:24pt}section{border:0;border-top:1px solid #bbb;padding:16px 0;break-before:page;border-radius:0}section:first-of-type{break-before:auto}.role-card,.agent-card,tr{break-inside:avoid}.role-grid{display:block}.role-card{margin-bottom:15px}.agent-card{background:white}table{font-size:9pt}thead{display:table-header-group}h2,h3{break-after:avoid}a{color:inherit;text-decoration:none}@page{size:A4;margin:17mm}}
'''
js='''const links=[...document.querySelectorAll('nav a')];const sections=[...document.querySelectorAll('main section')];function mark(){let current=sections[0];for(const s of sections){if(s.getBoundingClientRect().top<160)current=s;}for(const a of links){const active=a.hash==='#'+current.id;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');}}window.addEventListener('scroll',mark,{passive:true});mark();document.querySelector('.print-btn').addEventListener('click',()=>window.print());'''
html='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="复兴小智应急决策岗位与Agent职责、输入输出和人工交接说明"><title>复兴小智 · 岗位与 Agent 职责说明</title><style>'''+css+'''</style></head><body><a class="skip" href="#main">跳转到正文</a><aside class="sidebar"><div class="brand">复兴小智<small>岗位与 AGENT 协同手册</small></div><nav aria-label="文档目录">'''+nav+'''</nav><div class="side-note">事前筹备 · 事中处置 · 事后复盘<br>人承担责任，小智提供辅助。<br>依据、版本与交接可追溯。</div></aside><main id="main" class="layout"><header class="hero" id="top"><div class="eyebrow">应急决策流程 / 阅读版</div><h1>谁负责，谁辅助，<br>成果交给谁。</h1><p>岗位与 Agent 职责及输入输出说明。以当前系统代码为依据，串起资料核实、方案编制、岗位执行、独立验收与经验复用。</p><div class="hero-bottom"><div class="meta">整理日期 2026.09.30 · 代码依据 27a8231 · 支持离线阅读</div><button class="print-btn" type="button">打印 / 保存 PDF</button></div></header><div class="metrics"><div class="metric"><strong>6</strong><span>核心协同岗位</span><small>业务分工与权限分别说明</small></div><div class="metric"><strong>7</strong><span>Agent / 检索能力</span><small>模型生成与规则工具有区别</small></div><div class="metric"><strong>3</strong><span>业务阶段</span><small>感知与协作贯穿全过程</small></div></div><div class="phase-line"><b>事前筹备</b><span>→</span><b>事中处置</b><span>→</span><b>事后复盘</b><span>→ 审核后复用</span></div>'''+''.join(parts)+'''<footer>复兴小智 · 应急决策岗位与 Agent 职责说明<br>本文区分当前实现与规划能力，不代表现场批准或模型效果认证。<a class="toplink" href="#top">返回顶部 ↑</a></footer></main><script>'''+js+'''</script></body></html>'''
(root / (name+'.html')).write_text(html,encoding='utf-8')
print(f'Created {len(sections)} sections, {len(html)} characters')
