from .core import transaction, password_hash, save_doc, now

def sample_package():
    rubric = [{'label':'依据材料与识别未知','max_score':25}, {'label':'判断与可行性','max_score':25}, {'label':'论证与表达','max_score':25}, {'label':'修订与反思','max_score':25}]
    return {'schema_version':1,'package_id':'rainfall-demonstration','version':1,
      'title':'校园活动中的天气变化','kind':'synthetic','course':'突发事件风险管理',
      'objectives':['区分事实、推断和未知','比较方案与资源约束','依据新增材料修订判断'],
      'minutes':90,'mode':'discussion',
      'stages':[{'id':'s1','title':'初始研判','order':1},{'id':'s2','title':'动态变化与复盘','order':2}],
      'materials':[
        {'id':'m1','title':'活动与天气简报','text':'【教学合成情境】校内活动预计有200名参与者。天气预报提示未来两小时可能出现强降雨。场地有南北两个出口，出口通行能力尚未核实。值班人员尚未提供现场积水测量。请勿把预计人数当作实时人数。','stage_id':'s1','visibility':'student','source_refs':[],'synthetic':True},
        {'id':'m2','title':'现场新消息','text':'【教学设定】北侧通道出现积水，现场报告约10厘米，测量方法待核对；无线通信间歇中断。南侧通道可用宽度尚未确认。活动现场人数仍待核实。','stage_id':'s2','visibility':'student','source_refs':[],'synthetic':True},
        {'id':'mt','title':'教师指导与追问','text':'不要在缺少出口容量依据时给出固定限流人数。接受不同方案，但须说明触发条件、证据和补证安排。','stage_id':'s1','visibility':'teacher','source_refs':[],'synthetic':True}],
      'tasks':[
        {'id':'t1','title':'事实与未知清单','prompt':'依据当前材料，列出三项事实、两项未知和优先补证方式。','goal':'区分事实、推断和未知','stage_id':'s1','material_ids':['m1'],'deliverable':'事实｜出处｜未知｜补证方式（可逐行填写）','rubric':rubric,'teacher_guide':'预计人数不等于实到人数；出口容量、降雨与积水需继续核查。','work_type':'individual','required':True,'ai_allowed':True,'minutes':20,'source_refs':[]},
        {'id':'t2','title':'行动方案比较','prompt':'比较继续、调整和暂停活动三种方案，说明选择、条件与责任人。','goal':'比较方案与资源约束','stage_id':'s1','material_ids':['m1'],'deliverable':'方案｜收益｜风险｜触发条件｜责任人','rubric':rubric,'teacher_guide':'不设唯一关键词答案，按证据和可操作性评价。','work_type':'individual','required':True,'ai_allowed':False,'minutes':25,'source_refs':[]},
        {'id':'t3','title':'修订处置与信息通报','prompt':'结合新材料，修订原方案并写一段公众通报，明确未证实信息。','goal':'依据新增材料修订判断','stage_id':'s2','material_ids':['m1','m2'],'deliverable':'原判断｜新证据｜调整措施｜通报｜待核实事项','rubric':rubric,'teacher_guide':'保留未知，不把通信中断视为灾害原因。','work_type':'individual','required':True,'ai_allowed':True,'minutes':25,'source_refs':[]}],
      'teacher_guide':'先独立分析，再讨论修订。可关闭AI完成整堂课。全部内容为教学合成，不对应真实事故。',
      'analysis':{'type':'synthetic','summary':'课堂演示合成案例'},'source_versions':[],
      'reviews':[{'reviewer_id':'u_reviewer','layer':'facts','decision':'approve','comment':'确认全部为教学合成设定'},{'reviewer_id':'u_reviewer','layer':'teaching','decision':'approve','comment':'演示任务与量规对应'}]}

def seed_demo():
    with transaction() as c:
        accounts=[('teacher','授课教师','teacher'),('teacher2','第二课程教师','teacher'),('reviewer','案例审核教师','reviewer'),('reviewer2','第二审核教师','reviewer'),('admin','系统管理员','admin')]
        accounts += [(f'student{i}',f'学生{i:02d}','student') for i in range(1,7)]
        for username,name,role in accounts:
            if not c.execute('SELECT 1 FROM users WHERE username=?',(username,)).fetchone():
                c.execute('INSERT INTO users(id,username,name,role,password_hash) VALUES(?,?,?,?,?)',
                          ('u_'+username,username,name,role,password_hash('Demo123!')))
        if not c.execute('SELECT 1 FROM docs WHERE id=?',('case_demo',)).fetchone():
            package=sample_package()
            save_doc(c,'case',{'id':'case_demo','owner':'u_teacher','title':package['title'],'kind':'synthetic','purpose':'90分钟风险管理样板课',
              'status':'approved','sources':[],'analysis':package['analysis'],'analysis_confirmed':True,'candidates':[],'package':package,
              'reviewers':['u_reviewer'],'reviews':package['reviews'],'approved_at':now(),'impacts':[]})
