"""Frozen teaching sessions with one authorization projection for every student surface."""
import copy
import json
from fastapi import APIRouter, Depends
from .core import (current_user, transaction, get_doc, list_docs, save_doc, require_roles,
                   fail, new_id, now, check_rev, nonempty, public_user, audit)

router=APIRouter()
ROLES=('coordinator','analyst','planner','reviewer','executor','observer')
MODES=('discussion','focused','roles')

def owned(c, cid, user):
    room=get_doc(c,'classroom',cid)
    if room['owner']!=user['id'] or user['role']!='teacher':fail(403,'仅本课堂授课教师可操作')
    return room

def member(c, cid, user):
    room=get_doc(c,'classroom',cid)
    if room['owner']==user['id'] and user['role']=='teacher':return room
    if user['role']!='student' or user['id'] not in room['student_ids'] or room['status']=='draft':
        fail(403,'没有此课堂访问权限')
    return room

def stages(room):
    return sorted(room['package']['stages'],key=lambda x:x['order'])

def available_ids(room, index=None):
    n=room['stage_index'] if index is None else index
    return {s['id'] for s in stages(room)[:n+1]}

def visible_materials(room,index=None):
    ids=available_ids(room,index)
    result=[]
    for m in room['package']['materials']:
        if m.get('visibility')=='student' and m['stage_id'] in ids:
            # Whitelist; source_refs may contain titles/URLs that expose outcomes.
            item={k:copy.deepcopy(m[k]) for k in ('id','title','text','stage_id','synthetic') if k in m}
            item['source_refs']=[{k:r[k] for k in ('source_id','version','locator') if k in r} for r in m.get('source_refs',[]) if isinstance(r,dict)]
            result.append(item)
    for correction in room.get('corrections',[]):
        if correction['stage_id'] in ids:
            result.append({'id':correction['id'],'title':'更正：'+correction['title'],'text':correction['text'],
                           'stage_id':correction['stage_id'],'synthetic':room['package']['kind']=='synthetic','correction':True,'at':correction['at']})
    return result

def visible_tasks(room,index=None):
    ids=available_ids(room,index)
    fields=('id','title','prompt','goal','stage_id','material_ids','deliverable','rubric','work_type','required','ai_allowed','minutes')
    return [{k:copy.deepcopy(t[k]) for k in fields if k in t} for t in room['package']['tasks'] if t['stage_id'] in ids]

def projection(room,user,preview_index=None):
    teacher=room['owner']==user['id'] and preview_index is None
    if teacher:
        out=copy.deepcopy(room)
        out.update(tasks=out['package']['tasks'],materials=out['package']['materials'],stages=stages(room))
        return out
    # Never serialize raw classroom then remove a few known secret fields.
    out={k:copy.deepcopy(room[k]) for k in ('id','title','course','mode','status','stage_index','rev','created_at') if k in room}
    out['objectives']=room['package'].get('objectives',[])
    out['minutes']=room['package'].get('minutes',90)
    opened=available_ids(room,preview_index)
    out['stages']=[{'id':s['id'],'order':s['order'],'title':s['title'] if s['id'] in opened else f'阶段{s["order"]}（待开放）'} for s in stages(room)]
    out['tasks']=visible_tasks(room,preview_index)
    out['materials']=visible_materials(room,preview_index)
    uid=user['id'] if preview_index is None else '__preview__'
    out['students']=[s for s in room['students'] if s['id']==uid]
    out['groups']=[copy.deepcopy(g) for g in room['groups'] if uid in g['member_ids']]
    group_ids={g['id'] for g in out['groups']}
    group_members={x for g in out['groups'] for x in g['member_ids']}
    out['group_members']=[{'id':s['id'],'name':s['name']} for s in room['students'] if s['id'] in group_members]
    out['answers']=[copy.deepcopy(a) for a in room['answers'] if a['user_id']==uid]
    out['group_work']=[copy.deepcopy(g) for g in room['group_work'] if g['group_id'] in group_ids]
    out['feedback']=[copy.deepcopy(f) for f in room['feedback'] if f['student_id']==uid and f.get('published')]
    out['assessments']=[copy.deepcopy(f) for f in room['assessments'] if f['student_id']==uid and f.get('published')]
    out['reflections']=[copy.deepcopy(r) for r in room['reflections'] if r['user_id']==uid]
    out['corrections']=[copy.deepcopy(x) for x in room['corrections'] if x['stage_id'] in available_ids(room,preview_index)]
    open_tasks={t['id'] for t in room['package']['tasks'] if t['stage_id'] in available_ids(room,preview_index)}
    out['task_corrections']=[{'id':x['id'],'task_id':x['task_id'],'reason':x['reason'],'at':x['at'],
                              'before':{k:v for k,v in x['before'].items() if k in STUDENT_CORRECTABLE},
                              'after':{k:v for k,v in x['after'].items() if k in STUDENT_CORRECTABLE}}
                             for x in room.get('task_corrections',[]) if x['task_id'] in open_tasks and set(x['after'])&set(STUDENT_CORRECTABLE)]
    out['events']=[{k:e[k] for k in ('action','at')} for e in room['events'] if e['action'] in ('publish','pause','resume','next_stage','review','complete','publish_grades','reopen')]
    out['seats']=copy.deepcopy(room['seats']) if room['mode']=='roles' else {}
    out['seat_names']={role:next((s['name'] for s in room['students'] if s['id']==student_id),'同学') for role,student_id in out['seats'].items()}
    out['workflow']=copy.deepcopy(room['workflow']) if room['mode']=='roles' else {}
    out['grades_published']=room.get('grades_published',False)
    return out

def event(c,room,user,action,detail=''):
    room['events'].append({'action':action,'at':now(),'user_id':user['id'],'detail':detail})
    audit(c,user,action,room['id'],detail)

def validate_roster(c, ids, groups, seats, mode):
    if not isinstance(ids,list) or not all(isinstance(x,str) for x in ids) or len(ids)!=len(set(ids)) or len(ids)>500:
        fail(422,'学生名单重复或超过500人')
    rows=[]
    for uid in ids:
        row=c.execute('SELECT * FROM users WHERE id=? AND role=? AND active=1',(uid,'student')).fetchone()
        if not row:fail(422,'名单中有不存在或已停用的学生')
        rows.append(public_user(row))
    if not isinstance(groups,list) or not isinstance(seats,dict):fail(422,'分组和岗位格式错误')
    all_members=[]; gids=[]
    for group in groups:
        if not isinstance(group,dict):fail(422,'小组格式错误')
        gids.append(nonempty(group.get('id'),'小组标识',100))
        nonempty(group.get('name'),'小组名称',100)
        members=group.get('member_ids',[])
        if not isinstance(members,list) or not members or not all(isinstance(x,str) for x in members) or not set(members)<=set(ids):fail(422,'小组成员必须来自课堂名单')
        all_members.extend(members)
    if len(gids)!=len(set(gids)) or len(all_members)!=len(set(all_members)):
        fail(422,'小组标识或学生分组重复')
    if not all(isinstance(x,str) for x in seats.values()) or not set(seats)<=set(ROLES) or not set(seats.values())<=set(ids):fail(422,'岗位必须分配给本课堂学生')
    if len(seats.values())!=len(set(seats.values())):fail(422,'综合分岗需要六个独立学生账号')
    return rows

def validate_package_local(package):
    from .packages import validate_package
    errors=validate_package(package)
    if errors:fail(422,errors)

def create_room(c,body,user,package,case_id):
    mode=body.get('mode',package.get('mode','discussion'))
    if mode not in MODES:fail(422,'课堂模式无效')
    ids=body.get('student_ids',[]); groups=body.get('groups',[]); seats=body.get('seats',{})
    students=validate_roster(c,ids,groups,seats,mode)
    room={'id':new_id('class'),'owner':user['id'],'title':nonempty(body.get('title'),'课堂名称',200),
          'course':nonempty(body.get('course',package.get('course')),'课程名称',200),'case_id':case_id,
          'mode':mode,'package':copy.deepcopy(package),'status':'draft','stage_index':0,
          'student_ids':ids,'students':students,'groups':groups,'seats':seats,
          'answers':[],'group_work':[],'feedback':[],'assessments':[],'reflections':[],
          'corrections':[],'events':[],'workflow':{},'grades_published':False}
    event(c,room,user,'create','从已审核案例建立独立课堂副本')
    return save_doc(c,'classroom',room)

@router.get('/classrooms')
def list_classrooms(archived:bool=False,user=Depends(current_user)):
    with transaction() as c:
        rooms=list_docs(c,'classroom')
    return [{**{k:r[k] for k in ('id','title','course','mode','status','stage_index','rev','owner')},'archived':bool(r.get('archived'))} for r in rooms
            if (archived or not r.get('archived')) and
               ((user['role']=='teacher' and r['owner']==user['id']) or
                (user['role']=='student' and user['id'] in r['student_ids'] and r['status']!='draft'))]

@router.post('/classrooms')
def new_classroom(body:dict,user=Depends(current_user)):
    require_roles(user,'teacher')
    with transaction() as c:
        case=get_doc(c,'case',body.get('case_id',''))
        if case['owner']!=user['id']:fail(403,'请通过案例包导入与本地复核使用其他教师的案例')
        if case.get('status')!='approved':fail(409,'请先完成事实与教学双层独立审核')
        package=case.get('package')
        validate_package_local(package)
        room=create_room(c,body,user,package,case['id'])
        return projection(room,user)

@router.post('/classrooms/{cid}/archive')
def archive_classroom(cid:str,body:dict,user=Depends(current_user)):
    flag=body.get('archived',True)
    if not isinstance(flag,bool):fail(422,'archived必须是布尔值')
    with transaction() as c:
        room=owned(c,cid,user)
        if room['status'] in ('active','paused','review'):fail(409,'进行中的课堂不能归档，请先结课（或在草稿阶段归档）')
        room['archived']=flag
        event(c,room,user,'archive' if flag else 'unarchive');save_doc(c,'classroom',room)
        return projection(room,user)

@router.get('/classrooms/{cid}')
def get_classroom(cid:str,user=Depends(current_user)):
    with transaction() as c:return projection(member(c,cid,user),user)

@router.put('/classrooms/{cid}')
def update_classroom(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user);check_rev(room,body)
        if room['status']!='draft':fail(409,'已发布课堂已冻结，请创建新课堂或新增显式更正')
        if 'package' in body:
            validate_package_local(body['package'])
            room['package']=copy.deepcopy(body['package'])
        for field in ('title','course'):
            if field in body:room[field]=nonempty(body[field],field,200)
        for field in ('student_ids','groups','seats'):
            if field in body:room[field]=copy.deepcopy(body[field])
        room['students']=validate_roster(c,room['student_ids'],room['groups'],room['seats'],room['mode'])
        event(c,room,user,'edit','课堂草稿更新')
        save_doc(c,'classroom',room)
        return projection(room,user)

@router.get('/classrooms/{cid}/preview')
def preview(cid:str,stage:int=0,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user)
        if not 0<=stage<len(stages(room)):fail(422,'阶段不存在')
        return projection(room,user,stage)

def completion_errors(room):
    errors=[]
    required=[t for t in room['package']['tasks'] if t.get('required',True)]
    if room['stage_index']!=len(stages(room))-1:errors.append('尚有未开放阶段')
    for uid in room['student_ids']:
        for task in required:
            a=next((a for a in room['answers'] if a['user_id']==uid and a['task_id']==task['id']),None)
            if not a or not a.get('final'):
                errors.append(f'{uid} / {task["title"]} 尚未提交修订成果');continue
            f=next((f for f in room['feedback'] if f['student_id']==uid and f['task_id']==task['id'] and f['answer_version']==a['final']['id']),None)
            if not f:errors.append(f'{uid} / {task["title"]} 尚无对应成果反馈')
            if task.get('work_type')=='group':
                group=next((g for g in room['groups'] if uid in g['member_ids']),None)
                work=next((g for g in room['group_work'] if group and g['group_id']==group['id'] and g['task_id']==task['id']),None)
                if not work or not any(x['user_id']==uid for x in work['contributions']):errors.append(f'{uid} 尚未登记小组贡献')
        if not any(r['user_id']==uid for r in room['reflections']):errors.append(f'{uid} 尚未提交课后反思')
    if room['mode']=='roles' and not room['workflow'].get('approve_experience'):errors.append('综合分岗的独立审核、验收与经验复盘尚未完成')
    return errors

@router.post('/classrooms/{cid}/control')
def control(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user);check_rev(room,body)
        action=body.get('action');status=room['status']
        allowed={'publish':('draft',),'pause':('active',),'resume':('paused',),'next_stage':('active',),
                 'review':('active','paused'),'reopen':('review',),'complete':('review',),'publish_grades':('review','completed')}
        if action not in allowed or status not in allowed[action]:fail(409,'当前课堂状态不允许此操作')
        if action=='publish':
            validate_package_local(room['package'])
            if not room['student_ids']:fail(422,'请先添加至少一位学生')
            if room['mode']=='roles' and set(room['seats'])!=set(ROLES):fail(422,'综合分岗需要六个独立岗位')
            if any(t.get('work_type')=='group' for t in room['package']['tasks']):
                if set(x for g in room['groups'] for x in g['member_ids'])!=set(room['student_ids']):fail(422,'小组任务须为每位学生分组')
            room['status']='active';room['published_at']=now()
        elif action=='pause':room['status']='paused'
        elif action in ('resume','reopen'):room['status']='active'
        elif action=='next_stage':
            if room['stage_index']>=len(stages(room))-1:fail(409,'已经是最后阶段')
            room['stage_index']+=1
        elif action=='review':room['status']='review'
        elif action=='complete':
            errors=completion_errors(room)
            if errors:fail(409,{'message':'尚未满足结课条件','items':errors})
            room['status']='completed';room['completed_at']=now()
        elif action=='publish_grades':
            if not room['feedback'] and not room['assessments']:fail(409,'尚无评价可发布')
            for f in room['feedback']:
                a=next((a for a in room['answers'] if a['user_id']==f['student_id'] and a['task_id']==f['task_id']),None)
                if not a or not a.get('final') or a['final']['id']!=f['answer_version']:fail(409,'成果已更新，请先重新评价')
                f['published']=True
            for f in room['assessments']:f['published']=True
            room['grades_published']=True
        event(c,room,user,action)
        save_doc(c,'classroom',room)
        return projection(room,user)

def writable_student(c,cid,user):
    require_roles(user,'student')
    room=member(c,cid,user)
    if room['status']!='active':fail(409,'课堂未开放提交，请等待教师恢复课堂')
    return room

def task_for(room,task_id):
    task=next((t for t in visible_tasks(room) if t['id']==task_id),None)
    if not task:fail(403,'任务未开放或不存在')
    return task

def snapshot(room,task):
    return copy.deepcopy([m for m in visible_materials(room) if m['id'] in task['material_ids'] or m.get('correction')])

def submission_context(room):
    # Late submissions must not look like judgments made with only an earlier phase's information.
    return {'submitted_stage_index':room['stage_index'],
            'available_stage_ids':[s['id'] for s in stages(room) if s['id'] in available_ids(room)],
            'available_material_snapshot':copy.deepcopy(visible_materials(room))}

@router.post('/classrooms/{cid}/answers')
def answer(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=writable_student(c,cid,user);task=task_for(room,body.get('task_id'))
        text=nonempty(body.get('text'),'作答内容');kind=body.get('kind')
        a=next((a for a in room['answers'] if a['user_id']==user['id'] and a['task_id']==task['id']),None)
        if kind=='initial':
            if a:
                if a['initial']['text']==text:return projection(room,user)
                fail(409,'独立初稿已经锁定，请使用修订成果保留变化理由')
            record={'id':new_id('answer'),'user_id':user['id'],'student_id':user['id'],'task_id':task['id'],
                    'stage_id':task['stage_id'],'initial':{'id':new_id('initial'),'text':text,'at':now(),
                    'material_snapshot':snapshot(room,task),**submission_context(room)},'revisions':[],'final':None,'hints':[]}
            room['answers'].append(record)
        elif kind=='revision':
            if not a:fail(409,'请先提交独立初稿，AI提示为可选')
            reason=nonempty(body.get('reason'),'修订理由（保留原判断也请说明依据）')
            if a.get('final') and a['final']['text']==text and a['final']['reason']==reason:return projection(room,user)
            revision={'id':new_id('revision'),'text':text,'reason':reason,'at':now(),'material_snapshot':snapshot(room,task),**submission_context(room)}
            a['revisions'].append(revision);a['final']=revision
            for f in room['feedback']:
                if f['student_id']==user['id'] and f['task_id']==task['id']:f['published']=False
            for f in room['assessments']:
                if f['student_id']==user['id']:f['published']=False
            room['grades_published']=False
        else:fail(422,'作答类型必须是 initial 或 revision')
        event(c,room,user,'answer_'+kind,task['id'])
        save_doc(c,'classroom',room)
        return projection(room,user)

@router.post('/classrooms/{cid}/hints')
def hints(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=writable_student(c,cid,user);task=task_for(room,body.get('task_id'))
        if not task.get('ai_allowed'):fail(403,'教师已关闭本题学习提示')
        a=next((a for a in room['answers'] if a['user_id']==user['id'] and a['task_id']==task['id']),None)
        if not a:fail(409,'请先提交并锁定独立初稿')
        materials=snapshot(room,task)
        initial_text=a['initial']['text']
        initial_id=a['initial']['id']
    from .analysis import generate_learning_hint
    candidate=generate_learning_hint(task,materials,initial_text)
    with transaction() as c:
        room=writable_student(c,cid,user)
        task=task_for(room,body.get('task_id'))
        a=next((a for a in room['answers'] if a['user_id']==user['id'] and a['task_id']==task['id']),None)
        if not a or a['initial']['id']!=initial_id:fail(409,'作答上下文已变化，请重试')
        hint={**candidate,'id':new_id('hint'),'context_material_ids':[m['id'] for m in materials],'at':now()}
        a['hints'].append(hint);save_doc(c,'classroom',room)
        return hint

@router.post('/classrooms/{cid}/groups/{gid}/work')
def group_work(cid:str,gid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=writable_student(c,cid,user);task=task_for(room,body.get('task_id'))
        group=next((g for g in room['groups'] if g['id']==gid and user['id'] in g['member_ids']),None)
        if not group or task.get('work_type')!='group':fail(403,'不是本小组的共同任务')
        if not any(a['user_id']==user['id'] and a['task_id']==task['id'] for a in room['answers']):fail(409,'请先提交个人独立初稿')
        text=nonempty(body.get('text'),'共同成果');contribution=nonempty(body.get('contribution'),'本人贡献')
        work=next((w for w in room['group_work'] if w['group_id']==gid and w['task_id']==task['id']),None)
        if not work:
            work={'id':new_id('groupwork'),'group_id':gid,'task_id':task['id'],'text':'','contributions':[],'history':[],'rev':0};room['group_work'].append(work)
        expected=body.get('expected_work_rev')
        if expected is not None and expected!=work.get('rev',0):fail(409,'共同成果已被组员更新，请刷新后比较再保存，未覆盖已有内容')
        if text!=work['text']:
            work['history'].append({'text':text,'user_id':user['id'],'at':now()});work['text']=text;work['rev']=work.get('rev',0)+1
        mine=next((x for x in work['contributions'] if x['user_id']==user['id']),None)
        if not mine:
            work['contributions'].append({'user_id':user['id'],'text':contribution,'at':now(),'version':1,'confirmations':[]})
        elif mine['text']!=contribution:
            mine.setdefault('history',[]).append({'text':mine['text'],'at':mine['at'],'version':mine.get('version',1)})
            mine.update(text=contribution,at=now(),version=mine.get('version',1)+1,confirmations=[])
        event(c,room,user,'group_work',task['id']);save_doc(c,'classroom',room)
        return projection(room,user)

@router.post('/classrooms/{cid}/groups/{gid}/contributions/{uid}/confirm')
def confirm_contribution(cid:str,gid:str,uid:str,body:dict,user=Depends(current_user)):
    """A group member (not the author) or the teacher confirms one contribution version; editing it clears confirmations."""
    with transaction() as c:
        if user['role']=='teacher':
            room=owned(c,cid,user)
            if room['status']=='draft':fail(409,'课堂尚未发布')
            role='teacher'
        else:
            room=writable_student(c,cid,user);role='member'
            group=next((g for g in room['groups'] if g['id']==gid and user['id'] in g['member_ids']),None)
            if not group:fail(403,'不是本小组成员')
            if uid==user['id']:fail(422,'不能确认自己的贡献，请由组员或教师确认')
        work=next((w for w in room['group_work'] if w['group_id']==gid and w['task_id']==body.get('task_id')),None)
        mine=next((x for x in work['contributions'] if x['user_id']==uid),None) if work else None
        if not mine:fail(404,'该成员尚未登记贡献')
        if body.get('version')!=mine.get('version',1):fail(409,'该成员的贡献已更新，请刷新后确认最新版本')
        if not any(x['by']==user['id'] for x in mine.setdefault('confirmations',[])):
            mine['confirmations'].append({'by':user['id'],'role':role,'at':now(),'version':mine.get('version',1)})
        event(c,room,user,'contribution_confirm',{'group_id':gid,'student_id':uid});save_doc(c,'classroom',room)
        return projection(room,user)

def validate_scores(scores,rubric):
    if not isinstance(scores,list) or len(scores)!=len(rubric):fail(422,'评分项数量必须与量规一致')
    for score,item in zip(scores,rubric):
        if isinstance(score,bool) or not isinstance(score,(int,float)) or not 0<=score<=item['max_score']:fail(422,'分数必须在对应量规范围内')

@router.post('/classrooms/{cid}/feedback')
def feedback(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user)
        if room['status']=='draft':fail(409,'课堂尚未发布')
        uid=body.get('student_id');task=task_for(room,body.get('task_id'))
        a=next((a for a in room['answers'] if a['user_id']==uid and a['task_id']==task['id']),None)
        if not a or not a.get('final'):fail(409,'学生尚未提交修订成果')
        scores=body.get('scores');validate_scores(scores,task['rubric'])
        item={'id':new_id('feedback'),'student_id':uid,'task_id':task['id'],'scores':scores,'total':sum(scores),
              'comment':nonempty(body.get('comment'),'评价意见'),'answer_version':a['final']['id'],'at':now(),'published':False}
        old=next((f for f in room['feedback'] if f['student_id']==uid and f['task_id']==task['id']),None)
        if old:room.setdefault('feedback_history',[]).append(copy.deepcopy(old));room['feedback'].remove(old)
        room['feedback'].append(item);room['grades_published']=False
        event(c,room,user,'feedback',{'student_id':uid,'task_id':task['id']});save_doc(c,'classroom',room)
        return projection(room,user)

@router.post('/classrooms/{cid}/assessment')
def assessment(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user)
        if room['status']=='draft' or body.get('student_id') not in room['student_ids']:fail(422,'学生不存在或课堂未发布')
        scores=body.get('scores');validate_scores(scores,[{'max_score':25}]*4)
        item={'student_id':body['student_id'],'scores':scores,'total':sum(scores),'comment':nonempty(body.get('comment'),'总评依据'),'published':False,'at':now()}
        room['assessments']=[f for f in room['assessments'] if f['student_id']!=body['student_id']]+[item]
        room['grades_published']=False;save_doc(c,'classroom',room)
        return projection(room,user)

@router.post('/classrooms/{cid}/reflection')
def reflection(cid:str,body:dict,user=Depends(current_user)):
    require_roles(user,'student')
    with transaction() as c:
        room=member(c,cid,user)
        if room['status'] not in ('active','review'):fail(409,'当前阶段不能提交反思')
        text=nonempty(body.get('text'),'个人反思')
        room.setdefault('reflection_history',[]).extend([x for x in room['reflections'] if x['user_id']==user['id']])
        room['reflections']=[r for r in room['reflections'] if r['user_id']!=user['id']]+[{'user_id':user['id'],'text':text,'at':now()}]
        save_doc(c,'classroom',room);return projection(room,user)

@router.post('/classrooms/{cid}/corrections')
def correction(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user)
        if room['status'] in ('draft','completed'):fail(409,'请在课堂开放后、结课前发布更正')
        if body.get('stage_id') not in available_ids(room):fail(422,'更正必须属于已经开放的阶段')
        item={'id':new_id('correction'),'title':nonempty(body.get('title'),'更正标题',200),'text':nonempty(body.get('text'),'更正内容'),'stage_id':body['stage_id'],'at':now(),'user_id':user['id']}
        room['corrections'].append(item);event(c,room,user,'correction',item['id']);save_doc(c,'classroom',room)
        return projection(room,user)

CORRECTABLE=('prompt','goal','deliverable','teacher_guide','minutes','rubric')
STUDENT_CORRECTABLE=('prompt','goal','deliverable','minutes','rubric')

@router.post('/classrooms/{cid}/task-corrections')
def task_correction(cid:str,body:dict,user=Depends(current_user)):
    """Fix wording/time/rubric labels of an opened task with a trace; earlier answers and their snapshots stay as submitted."""
    with transaction() as c:
        room=owned(c,cid,user);check_rev(room,body)
        if room['status'] in ('draft','completed'):fail(409,'请在课堂开放后、结课前更正题目；草稿阶段可直接编辑')
        task=next((t for t in room['package']['tasks'] if t['id']==body.get('task_id')),None)
        if not task or task['stage_id'] not in available_ids(room):fail(422,'只能更正已经开放阶段的任务')
        changes=body.get('changes')
        if not isinstance(changes,dict) or not changes or not set(changes)<=set(CORRECTABLE):fail(422,'可更正字段：'+'、'.join(CORRECTABLE))
        reason=nonempty(body.get('reason'),'更正原因',2000)
        for key in ('prompt','goal','deliverable','teacher_guide'):
            if key in changes:changes[key]=nonempty(changes[key],key,20000)
        if 'minutes' in changes:
            m=changes['minutes']
            if not isinstance(m,int) or isinstance(m,bool) or not 1<=m<=1440:fail(422,'时限应为1至1440分钟')
        if 'rubric' in changes:
            new=changes['rubric'];old=task['rubric']
            if not isinstance(new,list) or len(new)!=len(old):fail(422,'更正量规不能改变评分项数量')
            for n,o in zip(new,old):
                if not isinstance(n,dict) or n.get('max_score')!=o['max_score']:fail(422,'更正量规不能改变分值，以免已有评分失效')
            changes['rubric']=[{**o,'label':nonempty(n.get('label'),'量规说明',500)} for n,o in zip(new,old)]
        before={k:copy.deepcopy(task[k]) for k in changes if k in task}
        task.update(copy.deepcopy(changes))
        item={'id':new_id('taskfix'),'task_id':task['id'],'before':before,'after':copy.deepcopy(changes),'reason':reason,'at':now(),'user_id':user['id']}
        room.setdefault('task_corrections',[]).append(item)
        event(c,room,user,'task_correction',item['id']);save_doc(c,'classroom',room)
        return projection(room,user)

@router.get('/classrooms/{cid}/materials/{mid}')
def material(cid:str,mid:str,user=Depends(current_user)):
    with transaction() as c:
        room=member(c,cid,user)
        materials=projection(room,user)['materials']
        item=next((m for m in materials if m['id']==mid),None)
        if not item:fail(403,'材料未开放或无权查看')
        return item

@router.get('/classrooms/{cid}/search')
def search(cid:str,q:str='',user=Depends(current_user)):
    with transaction() as c:
        room=member(c,cid,user)
        return [m for m in projection(room,user)['materials'] if q.lower() in (m['title']+' '+m['text']).lower()]

@router.get('/classrooms/{cid}/export')
def export(cid:str,user=Depends(current_user)):
    with transaction() as c:
        room=member(c,cid,user)
        return {'exported_at':now(),'report_type':'教师教学档案' if room['owner']==user['id'] else '个人学习档案','classroom':projection(room,user)}

@router.post('/classrooms/{cid}/workflow')
def workflow(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=writable_student(c,cid,user)
        if room['mode']!='roles':fail(409,'普通课堂不产生业务审核或验收状态')
        action=body.get('action');w=room['workflow']
        rules={'submit_plan':('planner',None),'approve_plan':('reviewer','submit_plan'),
               'submit_execution':('executor','approve_plan'),'accept_execution':('observer','submit_execution'),
               'submit_experience':('coordinator','accept_execution'),'approve_experience':('analyst','submit_experience')}
        if action not in rules:fail(422,'未知岗位操作')
        role,prereq=rules[action]
        if room['seats'].get(role)!=user['id']:fail(403,'当前岗位不能执行此操作')
        if prereq and not w.get(prereq):fail(409,'请先完成前一交接步骤')
        if prereq and action in ('approve_plan','accept_execution','approve_experience') and w[prereq]['user_id']==user['id']:fail(403,'须由独立账号完成审核或验收')
        if action in w:fail(409,'本步骤已经完成，不能重复覆盖')
        w[action]={'user_id':user['id'],'text':nonempty(body.get('text'),'操作证据与意见'),'at':now(),'id':new_id('work')}
        event(c,room,user,action);save_doc(c,'classroom',room)
        return projection(room,user)

@router.post('/classrooms/{cid}/rotate')
def rotate(cid:str,body:dict,user=Depends(current_user)):
    with transaction() as c:
        room=owned(c,cid,user)
        if room['status']!='completed' or room['mode']!='roles':fail(409,'仅已结课的综合分岗课堂可以轮岗')
        ids=[room['seats'][role] for role in ROLES]
        body=dict(title=body.get('title') or room['title']+' · 新轮次',course=room['course'],mode='roles',student_ids=room['student_ids'],groups=room['groups'],seats=dict(zip(ROLES,ids[1:]+ids[:1])))
        new=create_room(c,body,user,room['package'],room['case_id'])
        new['previous_classroom_id']=room['id'];save_doc(c,'classroom',new)
        return projection(new,user)
