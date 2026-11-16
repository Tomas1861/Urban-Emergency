from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '文档' / '展示材料'
OUT.mkdir(parents=True, exist_ok=True)
DEST = OUT / '复兴小智教学实践展示与操作指南-20261014.docx'
BASE = 'http://127.0.0.1:5173'
CLASS_URL = BASE + '/showcase/activities?view=teaching&class=CLASS-ddcb2b2fda45'
TASK_URL = BASE + '/workbench/dispatch?activity=ACT-16fd4ffb6409'

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin, sec.bottom_margin = Inches(.66), Inches(.65)
sec.left_margin, sec.right_margin = Inches(.72), Inches(.72)
sec.header_distance, sec.footer_distance = Inches(.25), Inches(.28)
FONT = 'Hiragino Sans GB'


def font(run, size=None, bold=False, color='000000'):
    run.font.name = FONT
    if size is not None:
        run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rp = run._element.get_or_add_rPr()
    rf = rp.rFonts
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rp.insert(0, rf)
    for attr in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        rf.set(qn('w:' + attr), FONT)
    for attr in list(rf.attrib):
        if attr.endswith('Theme'):
            del rf.attrib[attr]
    return run


for name, size in [('Normal', 11), ('Title', 21), ('Subtitle', 12), ('Heading 1', 17), ('Heading 2', 12)]:
    s = doc.styles[name]
    s.font.name = FONT
    s.font.size = Pt(size)
    s.font.color.rgb = RGBColor(0, 0, 0)
    s.font.italic = False
    rf = s._element.get_or_add_rPr().rFonts
    for attr in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        rf.set(qn('w:' + attr), FONT)
    for attr in list(rf.attrib):
        if attr.endswith('Theme'):
            del rf.attrib[attr]
    s.paragraph_format.space_after = Pt(5)
    s.paragraph_format.line_spacing = Pt(16)
    if name in ('Title', 'Heading 1', 'Heading 2'):
        s.font.bold = True
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.space_before = Pt(7 if name == 'Heading 2' else 0)
        s.paragraph_format.line_spacing = Pt(28 if name == 'Title' else 22 if name == 'Heading 1' else 18)
        for b in s._element.xpath('./w:pPr/w:pBdr'):
            b.getparent().remove(b)
doc.styles['Normal'].paragraph_format.widow_control = True

header = sec.header.paragraphs[0]
font(header.add_run('复兴小智  教学实践展示与操作指南'), 9)
header.paragraph_format.space_after = Pt(0)
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
font(footer.add_run('2026年10月14日展示用  ·  '), 8.5, color='666666')
font(footer.add_run('第 '), 8.5, color='666666')
fld = OxmlElement('w:fldSimple')
fld.set(qn('w:instr'), 'PAGE')
footer._p.append(fld)
font(footer.add_run(' 页'), 8.5, color='666666')


def p(text='', lead=None, small=False):
    para = doc.add_paragraph()
    if lead:
        font(para.add_run(lead), 10 if small else 11, True)
    font(para.add_run(text), 9 if small else 11, color='555555' if small else '000000')
    if small:
        para.paragraph_format.line_spacing = Pt(13)
        para.paragraph_format.space_after = Pt(4)
    return para


def h(text, level=2):
    para = doc.add_paragraph(text, style=f'Heading {level}')
    for run in para.runs:
        font(run, 17 if level == 1 else 12, True)
    return para


def page(title):
    para = h(title, 1)
    para.paragraph_format.page_break_before = True


def link(para, label, url):
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), para.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement('w:r')
    rp = OxmlElement('w:rPr')
    rf = OxmlElement('w:rFonts')
    for attr in ('ascii', 'hAnsi', 'eastAsia'):
        rf.set(qn('w:' + attr), FONT)
    rp.append(rf)
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '17665C')
    rp.append(color)
    size = OxmlElement('w:sz')
    size.set(qn('w:val'), '22')
    rp.append(size)
    run.append(rp)
    t = OxmlElement('w:t')
    t.text = label
    run.append(t)
    hyperlink.append(run)
    para._p.append(hyperlink)


def table(headers, rows, widths, size=10.3):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for c, w in zip(t.columns, widths):
        c.width = Inches(w)
    for c, text in zip(t.rows[0].cells, headers):
        c.text = text
    for row in rows:
        cells = t.add_row().cells
        for c, text in zip(cells, row):
            c.text = text
    props = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for name in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        edge = OxmlElement('w:' + name)
        edge.set(qn('w:val'), 'single')
        edge.set(qn('w:sz'), '4')
        edge.set(qn('w:color'), 'D9D9D9')
        borders.append(edge)
    props.append(borders)
    for i, row in enumerate(t.rows):
        cant = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(cant)
        if i == 0:
            repeat = OxmlElement('w:tblHeader')
            row._tr.get_or_add_trPr().append(repeat)
        for j, cell in enumerate(row.cells):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp = cell._tc.get_or_add_tcPr()
            shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), '203E4A' if i == 0 else ('F1F5F6' if i % 2 else 'FFFFFF'))
            cp.append(shade)
            margins = OxmlElement('w:tcMar')
            for side, value in [('top', 90), ('bottom', 90), ('left', 110), ('right', 110)]:
                e = OxmlElement('w:' + side)
                e.set(qn('w:w'), str(value))
                e.set(qn('w:type'), 'dxa')
                margins.append(e)
            cp.append(margins)
            for para in cell.paragraphs:
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = Pt(15)
                if j == 0:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    font(run, size, i == 0, 'FFFFFF' if i == 0 else '000000')
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(5)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(3)
    font(spacer.add_run(''), 3)
    return t


# 第1页 领导介绍
doc.add_paragraph('复兴小智教学实践展示与操作指南', style='Title')
doc.add_paragraph('面向应急管理专业领导的15分钟演示', style='Subtitle')
p('展示日期 2026年10月14日  |  内容核对 2026年10月13日', small=True)
p('复兴小智把应急情境、岗位协同和学习评价组织到同一堂实践课中。教师设置课程任务，学生以独立身份承担六类岗位责任，小智提供建议，教师根据个人判断、实际操作与反思评价学习成果。')
p('本次展示重点：一堂课如何开起来，六类岗位如何接力，学生用了AI后如何保留独立思考，教师如何看见每个人的学习过程。')
h('四项教学优势')
p('现有八类模拟情境配有资料、学习目标和岗位任务书。教师可关联课程、班级和小组，调整目标与难度，让理论知识进入具体判断任务。', lead='课程有具体情境。')
p('六岗使用独立账号。方案编制与审核、任务执行与验收分别承担责任，退回意见和补做记录可追溯，训练学生说明依据和完成交接。', lead='协作有明确责任。')
p('先留存独立初稿，再查看本岗位小智建议，最后提交修订成果及采纳或否决理由。示例学生因容量资料缺失而未采纳限流建议，可直接展示其判断依据。', lead='AI使用有思考过程。')
p('教师结合初稿、修订、个人行动和反思，按四个维度评价；完成后可建立关联下一轮并轮岗，对照同一学生的策略与成果变化。', lead='评价有过程依据。')
h('开场可直接这样讲')
p('“今天主要展示它怎样支持应急管理实践教学。老师先确定学习目标和模拟情境，学生分岗完成判断、编制、审核、执行与验收。小智会给建议，学生要说明为什么采用或者不采用。最后老师可以看到每个人的判断和操作过程，据此评价，再安排轮岗练习。”')
p('阅读顺序：第1至2页用于介绍价值与分工；第3至4页可照着现场演示；第5页是实际开课步骤；第6页用于演示准备和答问。', small=True)

# 第2页 角色与课程流程
page('一堂实践课如何运行')
p('建议以“强降雨与通道积水”起步。一组六名学生各承担一个岗位，每组拥有独立课堂、任务与评价记录。六岗沿用活动保障场景，重点训练风险判断、信息核查和应急协作。以下90分钟安排是教学建议，教师可按课程调整。')
p('前15分钟：读任务书并提交独立判断。中间45分钟：核查资料、编制审核、分派执行与独立验收，教师可注入情境变化。最后30分钟：课堂复盘、个人反思与教师评价。')
h('不同用户各做什么')
table(['用户', '主要操作', '形成的结果'], [
    ['管理员', '创建独立教师账号，维护账号与活动职责', '授课入口和使用权限'],
    ['教师', '建课与发布，配置六岗学生，发布情境变化，组织复盘和评价', '课程要求、课堂进度、个人评价与总结'],
    ['学生', '独立判断，核查小智建议，完成本岗操作与交接，提交反思', '个人学习成果和岗位行动证据'],
], [.8, 3.65, 2.61])
h('六个学生岗位各交付什么')
table(['岗位', '要完成的工作', '可查看的学习证据'], [
    ['组织与调度', '核对资料、编制预案与风险报告、分派任务、处理异常', '方案版本、任务安排、排序和升级理由'],
    ['方案审核', '核对事实与措施，独立批准或退回方案', '审核意见、缺口与补证要求'],
    ['保安执行', '模拟巡查、秩序与通道核查，记录现象并反馈', '操作步骤、模拟照片、异常与执行结果'],
    ['保洁执行', '模拟清理与警示，说明处理范围和能力边界', '前后对照证据、处理说明与交接'],
    ['独立验收', '对照完成标准核查材料，验收或退回补做', '验收依据、补做要求与再次提交'],
    ['经验审核', '核对小智提炼的候选经验，修改并明确适用范围', '来源任务、审核意见与发布记录'],
], [1.1, 3.15, 2.81])
p('协同顺序：教师发布 → 六岗独立判断 → 编制与独立审核 → 任务分派与模拟执行 → 独立验收 → 经验审核 → 教师带领复盘。')
p('小智负责辅助分析、整理依据、生成草稿和提炼候选经验；学生承担岗位判断，教师承担教学组织和评价。普通学生不手工提交经验，候选由任务验收后的自动提炼形成。', small=True)

# 第3页 15分钟演示表
page('15分钟现场演示路线')
p('采用“设置入口展示＋已完成课堂回看”。演示记录来自系统中的合成教学示例，用于说明功能与流程。完整多人实践课按第5页开展。')
table(['分钟', '现场操作', '重点展示', '讲解要点'], [
    ['0至1', '打开运行总览，随后进入“教学实践与推演”', '定位与教学入口', '今天围绕一堂课展示学生怎样判断和协作。'],
    ['1至3', '查看“创建教学活动”的八情境、课程、小组和独立判断选项', '教师如何设计课程任务', '情境、课程目标和岗位成果可以对应。'],
    ['3至5', '选择已完成的强降雨第三组，查看“岗位与学生账号”及任务书', '六岗独立身份与职责', '每个人有自己的任务，审核与执行分别承担责任。'],
    ['5至8', '点“学习评价 · 个人能力”，选择组织与调度岗学生', '独立初稿、小智建议、修订及理由', '学生能拒绝缺少依据的建议，老师能看到理由。'],
    ['8至11', '点“查看岗位工作台”，打开保洁任务详情', '证据、退回补做、再次提交和验收', '提交结果还需要另一岗位核查，协作有具体标准。'],
    ['11至13', '返回课堂，查看“评价记录”和“课堂复盘总结”', '个人四维评价与课堂总结', '评价依据个人判断和行动，AI建议质量另行评价。'],
    ['13至15', '展开“再次练习与岗位轮换”，介绍下一轮设置', '同一学生换岗再练', '保留上一轮成果，围绕不足设定下一轮目标。'],
], [.8, 2.24, 1.72, 2.3], size=10.2)
h('现场抓住两个具体例子')
p('组织与调度岗在修订理由中指出，场地容量资料缺失，因此未采用小智关于限流的建议。讲清“建议需要依据”即可，不必逐字读全部初稿。', lead='AI建议的核查。')
p('保洁任务首次缺少清理前的对照证据，被独立验收岗退回；补充材料和处理范围说明后再通过。讲清“执行与验收各有责任”。', lead='岗位交接的质量。')
p('结束语：“我们希望把学生为什么判断、怎样协作、如何改进留下来，供老师评价，也供学生下一轮有目标地练习。”')

# 第4页 可逐步照做
page('现场照着操作的六个步骤')
para = p('访问入口：')
link(para, '教学活动控制台', BASE + '/showcase/activities?view=teaching')
font(para.add_run('  ·  '), 11)
link(para, '本次示例课堂', CLASS_URL)
font(para.add_run('  ·  '), 11)
link(para, '本次岗位任务', TASK_URL)
p('本路线适用于当前管理员视角。示例名为“强降雨与通道积水情景推演 · 第三组”，状态为“已完成”。使用已保存成果回看，先核对当前课堂名称。')
h('1 展示教师的课程设置')
p('在左侧点“教学实践与推演”，查看“创建教学活动”。展示八类情境、关联课程、班级、小组、学习目标，以及“先独立判断，再查看小智建议”。可展开“查看模拟资料与提交成果”。现场介绍设置后向下看“选择课堂”。')
h('2 打开第三组并展示六岗')
p('在“选择课堂”的下拉框选上述示例，确认状态为“已完成”。向下找到“岗位与学生账号”，展开任一“岗位任务书”，指出本次任务、需要判断、提交成果和评价要求。')
h('3 展示一个学生如何核查小智')
p('点击“学习评价 · 个人能力”。在“选择学生”中选“王晨 · 组织与调度岗”，下方出现“该学生的初稿、建议与修订成果”。先看独立判断，再展开“小智建议与输入快照”，最后看“修订成果”和“采纳、否决与修改理由”。重点讲容量资料缺失时为何不采纳限流建议。')
h('4 展示退回补做和独立验收')
p('回到课堂摘要，点“查看岗位工作台”。在“协同调度”页面确认当前活动仍是教学第三组，向下找到“活动任务进展”，点击“东侧通道表面积水清理与警示”。展示验收标准、模拟照片，再看“协同与操作记录”中的退回、补做和验收通过。点“关闭”返回。')
h('5 展示教师怎样评价')
p('点“返回课堂／查看个人记录与教师评价”，向下找到“评价记录”和“课堂复盘总结”。四维分别是事实与证据、判断与岗位履职、协作与交接、反思与改进，每项25分。示例评价说明功能，不作为真实教学成效数据。')
h('6 展示下一轮如何改进')
p('在课堂展开“再次练习与岗位轮换”，展示下一轮名称、轮换岗位数和策略目标。0表示保持岗位，1至5表示轮换。现场介绍到设置即可；正式建立下一轮时按第5页执行。')
p('找不到区域时，可用浏览器页面查找：Windows按Ctrl+F，Mac按Command+F，输入上面引号中的区域名称。已完成课堂的岗位操作为只读，按钮灰色属于正常状态。', small=True)

# 第5页 实际开课指南
page('教师和学生实际使用的步骤')
h('教师先建立并发布课堂')
p('① 管理员在教学控制台展开“创建独立教师账号”，为授课教师开通入口。教师登录后进入教学控制台；学生登录后进入“我的岗位实践”。')
p('② 在“创建教学活动”选情境，填写课程、班级、小组、学习目标和时长；建议保留“先独立判断，再查看小智建议”，按需勾选资料缺失、信息冲突或资源不足。')
p('③ 核对创建预览后点“创建教学活动”。多班级、多小组按“班级×小组”创建独立课堂，单批最多20间；创建结果是待发布草稿。')
p('④ 在所选课堂的“关联独立学生账号”中逐岗填写学生姓名或学号、登录账号和初始密码，点“创建并关联学生”，直至六岗齐备。修改要求后点“保存教学设置”，再点“发布模拟情境”。')
h('学生先完成学习成果再按岗履职')
p('① 登录并选择本人课堂，读“我的岗位学习任务”及任务书。填写事实、未知、拟采取行动和依据，点“提交并锁定独立初稿”。')
p('② 点“获取本岗位的小智建议”，核对输入依据。填写最终判断及修改、采纳或否决理由，点“保存修订成果与理由”。成果可随实践继续修订。')
p('③ 点“进入我的岗位”，按“关键资料核实清单”组织补证与独立核验。调度岗通过“小智辅助编制”编制并核对，保存方案版本后“提交审核”；审核岗“批准当前版本”或“退回修改”。调度岗“确认分派”，执行岗“开始任务”，按操作步骤提交模拟证据，再“提交完成，等待验收”。')
p('④ 验收岗对照标准“验收通过”或“退回补做”；任务验收后小智自动提炼候选，经验审核岗“核对并修改候选”，填写适用边界，再“审核发布”或“退回候选”。')
h('教师组织复盘并发布个人评价')
p('① 实践中可在“课堂控制与事件变化”填写新信息，点“发布情境变化”；也可填写原因后暂停或继续演练。')
p('② 在“确认学习结论，进入复盘”选择有依据的结论，再点“冻结岗位成果，进入复盘”。支持按计划完成、核查后无可复用经验、维持限制或暂停处置三类结论；后两类需教师理由和过程依据，并满足各自完成条件。')
p('③ 六名学生分别“提交个人复盘”。教师在“选择学生”中逐人选择行动依据，填写四维评分与意见，点“保存学生评价”；全员反思和评价齐备后，填写课堂总结并“完成复盘并发布个人评价”。学生查看自己的已发布成绩。')
p('④ 完成后展开“再次练习与岗位轮换”，填写下一轮目标，点“创建关联下一轮”。复用学生账号，新建独立活动，教师仍需发布；再用“与上一轮对照”回看个人成果。')

# 第6页 展示准备及常见答问
page('演示前准备与常见答问')
h('明天开始前完成这六项核对')
p('1. 打开 http://127.0.0.1:5173/，确认页面、登录和教学列表可用。该地址供本机访问；学生多设备使用需另行配置可访问的部署地址。')
p('2. 提前打开本次示例课堂，走一遍第4页；确认初稿与修订、任务照片、退回补做、个人评价均能显示。')
p('3. 准备管理员展示账号；如需演示学生视角，另备一个已授权学生账号，在不同设备或独立浏览器配置文件中登录。普通同浏览器标签页共用登录状态。口令单独保管。')
p('4. 现场以已保存成果回看为主；若展示实时生成，提前核对模型可用性并留出等待时间。模型未返回时继续展示已有建议与修订。')
p('5. 本次示例材料和记录用于教学模拟。若准备现场新建课堂，另选一个演示草稿，并在演示前配置六岗账号与材料。')
p('6. 本文PDF保存在展示电脑；临时无法联网或服务异常时，按第3页讲路线和两个例子。投屏前预览字号，并关闭无关页面。')
h('领导可能关注的五个问题')
p('应急管理概论、风险评估与预案编制、应急指挥与协同、应急演练与评估均可据此设计实践任务。具体学习目标和评分要求由任课教师按本校教学大纲确定。', lead='怎样进入专业课程？ ')
p('系统保留独立初稿、建议、修订和理由。教师同时查看岗位行动及个人反思，学生需要说明证据和取舍。四维成绩由教师评定，AI建议质量另行评价。', lead='用了AI怎样评价学生？ ')
p('每组单独课堂，教师可查看各组进度、发布变化、暂停演练。每名学生有自己的岗位任务与成果，教师可以按个人记录追问和评价。', lead='教师怎样组织全班？ ')
p('系统允许有依据地维持限制或暂停处置，也允许核查后没有可复用经验。课堂学习结论与方案批准、任务验收、经验发布分别记录。', lead='没有成功处置还能结课吗？ ')
p('当前可以展示上述教学流程和评价机制。真实课程中的学习效果仍需采集课堂证据；示例分数、操作次数或第二轮进步不能直接当作AI提高教学效果的证明。', lead='已有成效怎样表述？ ')
h('当前能力范围')
p('已具备八类合成情境、六岗独立账号、教师情境注入、独立判断与小智建议、版本审核、执行证据和验收、经验审核、个人评价与轮岗对照。情境变化由教师组织；自动分支、专业物理仿真、校级名册对接及真实案例自动教学化开发仍需后续建设。', small=True)
p('核对依据：现有教师与学生课堂实践指南、教学控制台与岗位工作台实现，以及2026年10月13日本机页面的只读走查。演示路线已按当前可访问的第三组示例记录核对。', small=True)

doc.core_properties.title = '复兴小智教学实践展示与操作指南'
doc.core_properties.subject = '应急管理专业领导展示和教师学生操作'
doc.core_properties.author = '复兴小智项目'
doc.core_properties.keywords = '应急管理 教学实践 六岗协同 操作指南'
doc.save(DEST)
print(DEST)
print('paragraphs', len(doc.paragraphs), 'tables', len(doc.tables))
