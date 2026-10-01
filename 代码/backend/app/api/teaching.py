"""Teacher-led classroom using isolated activity scope and dedicated student accounts."""
from datetime import datetime,timezone,timedelta
from typing import Literal
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field,field_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.auth import current_user,hash_password,require_admin
from app.core.exceptions import BusinessError
from app.core.response import ok
from app.api.auth import Credentials
from app.models.user import User
from app.models.activity import Activity
from app.models.workspace import ActivityMember,WorkItem,WorkEvidence,Experience,PreparationReview,ActivityCheck,ActivityFinding
from app.models.preparation import PreparationVersion
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.models.teaching import TeachingSession,TeachingSeat,TeachingGrade,TeachingReflection,TeachingLearning
from app.services.teaching import SEATS,SCENARIOS,BRIEFS

router=APIRouter(prefix='/api/teaching',tags=['teaching'])
def now():return datetime.now(timezone.utc).isoformat()
def event(user,action,note):return dict(user_id=user.id,action=action,at=now(),note=note)
def lesson(db,user,id,teacher=False):
 s=db.get(TeachingSession,id)
 if not s:raise BusinessError('NOT_FOUND','课堂不存在',status_code=404)
 owner=user.role=='admin' or (user.role=='teacher' and s.teacher_id==user.id)
 member=db.query(TeachingSeat).filter_by(session_id=id,user_id=user.id).first()
 if not owner and (teacher or not member):raise BusinessError('FORBIDDEN','只能访问自己的课堂',status_code=403)
 return s

def journal(db,s):
 rows=[]
 def add(id,user,action,at,object_id,note):
  if at:
   stamp=at if isinstance(at,datetime) else datetime.fromisoformat(str(at).replace('Z','+00:00'))
   at=(stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
  if user:rows.append(dict(id=id,user_id=user,action=action,at=at or '',object_id=object_id,note=note or ''))
 for w in db.query(WorkItem).filter_by(activity_id=s.activity_id):
  for i,h in enumerate(w.history):add(f'work:{w.id}:{i}',h.get('user_id'),h.get('action'),h.get('at'),w.id,h.get('note'))
  for p in db.query(WorkEvidence).filter_by(work_id=w.id):add('photo:'+p.id,p.uploaded_by,'上传照片',p.created_at,w.id,'照片凭证 '+p.id)
 for v in db.query(PreparationVersion).filter_by(activity_id=s.activity_id):add('prep:'+v.id,v.snapshot.get('author_id'),'保存方案版本',v.created_at,v.id,'教学方案 V'+str(v.number))
 for r in db.query(PreparationReview).filter_by(activity_id=s.activity_id):
  add('submit:'+r.id,r.submitted_by,'提交方案审核',r.created_at,r.id,'方案 '+r.version_id)
  if r.reviewer_id:
   log=db.query(AuditLog).filter_by(object_id=r.id,user_id=r.reviewer_id).order_by(AuditLog.created_at.desc()).first()
   add('review:'+r.id,r.reviewer_id,'方案审核 '+r.status,log.created_at if log else None,r.id,r.comment)
 for c in db.query(ActivityCheck).filter_by(activity_id=s.activity_id):
  for i,h in enumerate(c.history):add(f'check:{c.id}:{i}',h.get('user_id'),'资料核实 '+h.get('action',''),h.get('at'),c.id,h.get('note'))
 for e in db.query(Experience).filter_by(activity_id=s.activity_id):
  for i,h in enumerate(e.history):add(f'exp:{e.id}:{i}',h.get('user_id'),'经验 '+h.get('action',''),h.get('at'),e.id,h.get('note'))
 for f in db.query(ActivityFinding).filter_by(activity_id=s.activity_id):
  for i,h in enumerate(f.history):add(f'finding:{f.id}:{i}',h.get('user_id'),'整改 '+h.get('action',''),h.get('at'),f.id,h.get('note'))
 for r in db.query(AgentRun).filter_by(business_object_id=s.activity_id):add('agent:'+r.id,(r.input_json or {}).get('requested_by'),'调用小智 '+r.status,r.created_at,r.id,'模型 '+str(r.model_name)+'；生成成功不代表已审核')
 for r in db.query(TeachingReflection).filter_by(session_id=s.id):add('reflection:'+r.id,r.user_id,'个人复盘',r.created_at,r.id,r.content)
 for r in db.query(TeachingLearning).filter_by(session_id=s.id):
  for i,h in enumerate(r.history):add(f'learning:{r.id}:{i}',r.user_id,h['action'],h['at'],r.id,h['note'])
 return sorted(rows,key=lambda r:r['at'])

def progress(db,s):
 seats=db.query(TeachingSeat).filter_by(session_id=s.id).all()
 versions=db.query(PreparationVersion).filter_by(activity_id=s.activity_id).order_by(PreparationVersion.number.desc()).all()
 works=db.query(WorkItem).filter_by(activity_id=s.activity_id).all()
 exps=db.query(Experience).filter_by(activity_id=s.activity_id).all()
 executed={w.assignee_id for w in works if w.status=='accepted'}
 executors={x.user_id for x in seats if x.seat in ('security','cleaning')}
 learned={r.user_id for r in db.query(TeachingLearning).filter_by(session_id=s.id) if r.final}
 learning_done=(not s.scenario.get('teaching',{}).get('course')) or bool(seats) and {x.user_id for x in seats}<=learned
 return [dict(key='roster',title='六个岗位独立账号',done=len(seats)==6),
 dict(key='plan',title='当前教学预案已独立审核',done=bool(versions and versions[0].snapshot.get('approval'))),
 dict(key='work',title='两类执行岗均完成任务且全部任务已验收/取消',done=bool(executors) and executors<=executed and all(w.status in ('accepted','cancelled') for w in works)),
 dict(key='learning',title='六岗均提交个人判断与修订成果',done=learning_done),
 dict(key='experience',title='候选经验全部处理且至少发布一条',done=bool(exps) and any(e.status=='published' for e in exps) and all(e.status in ('published','rejected','revoked') for e in exps))]

@router.get('')
def listing(user=Depends(current_user),db:Session=Depends(get_db)):
 q=db.query(TeachingSession)
 if user.role=='teacher':q=q.filter_by(teacher_id=user.id)
 elif user.role!='admin':q=q.filter(TeachingSession.id.in_(db.query(TeachingSeat.session_id).filter_by(user_id=user.id)))
 return ok(dict(sessions=[dict(id=s.id,title=s.title,activity_id=s.activity_id,status=s.status,revision=s.revision,progress=progress(db,s) if user.role in ('teacher','admin') else []) for s in q.order_by(TeachingSession.created_at.desc())],seats=SEATS,scenarios=SCENARIOS))

@router.post('/teachers')
def teacher_account(p:Credentials,user=Depends(current_user),db:Session=Depends(get_db)):
 require_admin(user)
 u=User(username=p.username,password_hash=hash_password(p.password),role='teacher');db.add(u)
 try:db.commit()
 except IntegrityError:db.rollback();raise BusinessError('USERNAME_EXISTS','账号已存在',status_code=409)
 return ok(dict(id=u.id,username=u.username))

class TeachingConfig(BaseModel):
 course:str=Field(min_length=2,max_length=120)
 class_name:str=Field(min_length=1,max_length=100)
 group_name:str=Field(min_length=1,max_length=80)
 objectives:list[str]=Field(min_length=1,max_length=10)
 duration_minutes:int=Field(ge=30,le=480)
 independent_first:bool=True
 conditions:list[Literal['missing','conflict','limited']]=Field(default_factory=list,max_length=3)
 @field_validator('course','class_name','group_name')
 @classmethod
 def nonblank(cls,v):
  if not v.strip():raise ValueError('内容不能为空')
  return v.strip()
 @field_validator('objectives')
 @classmethod
 def goals(cls,values):
  if any(not v.strip() or len(v)>500 for v in values):raise ValueError('每项学习目标需1至500字')
  return [v.strip() for v in values]

class ConfigUpdate(TeachingConfig):
 revision:int

class NewClass(BaseModel):
 title:str=Field(min_length=2,max_length=180)
 scenario:Literal['rain','power']
 teaching:TeachingConfig|None=None

@router.post('')
def create(p:NewClass,user=Depends(current_user),db:Session=Depends(get_db)):
 if user.role not in ('admin','teacher'):raise BusinessError('FORBIDDEN','仅教师可创建课堂',status_code=403)
 sc={**SCENARIOS[p.scenario]};sc['materials']+=condition_text(p.teaching.conditions if p.teaching else [])
 start=datetime.now(timezone.utc)+timedelta(days=1)
 a=Activity(name='【教学】'+p.title,type='教学演练',location='复兴岛模拟场地',start_time=start,end_time=start+timedelta(minutes=p.teaching.duration_minutes if p.teaching else 120),expected_attendance=200,description=sc['brief']+'\n'+sc['materials'])
 db.add(a);db.flush()
 s=TeachingSession(activity_id=a.id,teacher_id=user.id,title=p.title,scenario={'key':p.scenario,**sc,**({'teaching':p.teaching.model_dump()} if p.teaching else {})},history=[event(user,'create','创建独立教学活动，未复制真实业务数据')]);db.add(s);db.flush()
 for duty in ('coordinator','reviewer','knowledge'):db.add(ActivityMember(activity_id=a.id,user_id=user.id,duty=duty,job_title='指导教师'))
 db.commit();return ok(dict(id=s.id,activity_id=a.id))

class Student(Credentials):
 seat:Literal['dispatch','plan_review','security','cleaning','acceptance','knowledge']
 student_name:str=Field(min_length=1,max_length=100)
 revision:int

@router.post('/{id}/students')
def student(id:str,p:Student,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 if s.status!='draft':raise BusinessError('CLASS_LOCKED','发布后岗位名单不可变更；另建课堂进行新一轮',status_code=409)
 count=db.query(TeachingSession).filter_by(id=id,revision=p.revision,status='draft').update({'revision':p.revision+1},synchronize_session=False)
 if not count:raise BusinessError('VERSION_CONFLICT','课堂已更新，请刷新',status_code=409)
 u=User(username=p.username,password_hash=hash_password(p.password),role='student');db.add(u)
 try:
  db.flush();db.add(TeachingSeat(session_id=id,user_id=u.id,seat=p.seat,student_name=p.student_name))
  db.add(ActivityMember(activity_id=s.activity_id,user_id=u.id,duty=SEATS[p.seat]['duty'],job_title=SEATS[p.seat]['name']))
  s.history=[*s.history,event(user,'student.add',p.student_name+' / '+p.seat)];db.commit()
 except IntegrityError:db.rollback();raise BusinessError('DUPLICATE_STUDENT','账号或该岗位已存在，请使用独立账号',status_code=409)
 return ok(dict(id=u.id,username=u.username))

@router.get('/{id}')
def detail(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id);owner=user.role=='admin' or s.teacher_id==user.id
 seats=db.query(TeachingSeat).filter_by(session_id=id).all();rows=journal(db,s)
 grades=db.query(TeachingGrade).filter_by(session_id=id).all()
 return ok(dict(id=s.id,title=s.title,activity_id=s.activity_id,status=s.status,revision=s.revision,scenario=s.scenario if owner or s.status!='draft' else {'brief':'等待教师发布模拟情境','materials':'','objectives':[]},summary=s.summary,teacher=owner,history=s.history if owner else [],
 roster=[dict(user_id=x.user_id,seat=x.seat,student_name=x.student_name,username=db.get(User,x.user_id).username) for x in seats],
 briefs=BRIEFS,progress=progress(db,s),actions=rows if owner else [r for r in rows if r['user_id']==user.id],
 grades=[dict(student_id=g.student_id,revision=g.revision,scores=g.scores,total=sum(g.scores.values()),feedback=g.feedback,evidence_ids=g.evidence_ids,history=g.history) for g in grades if owner or (s.status=='completed' and g.student_id==user.id)]))

class Control(BaseModel):
 action:Literal['publish','debrief','complete','pause','resume','stop']
 revision:int
 summary:str=Field(default='',max_length=12000)

@router.post('/{id}/control')
def control(id:str,p:Control,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 expected,target={'publish':('draft','published'),'debrief':('published','debrief'),'complete':('debrief','completed'),'pause':('published','paused'),'resume':('paused','published'),'stop':(s.status,'debrief')}[p.action]
 if p.action=='stop' and (s.status not in ('published','paused') or len(p.summary.strip())<10):raise BusinessError('INVALID_STOP','提前结束仅限实践中或暂停课堂，须填写至少10字原因')
 if p.action in ('pause','resume') and not p.summary.strip():raise BusinessError('REASON_REQUIRED','请填写暂停或继续原因')
 if s.status!=expected:raise BusinessError('INVALID_STATE','课堂阶段不匹配',status_code=409)
 gates=progress(db,s)
 if p.action=='publish' and not gates[0]['done']:raise BusinessError('INCOMPLETE_ROSTER','请先配置六个独立岗位账号')
 if p.action=='debrief' and not all(x['done'] for x in gates):raise BusinessError('INCOMPLETE_FLOW','尚有未完成的教学流程',data={'progress':gates})
 if p.action=='complete':
  students={x.user_id for x in db.query(TeachingSeat).filter_by(session_id=id)}
  graded={g.student_id for g in db.query(TeachingGrade).filter_by(session_id=id)}
  reflected={r.user_id for r in db.query(TeachingReflection).filter_by(session_id=id)}
  if not p.summary.strip() or not students<=graded or not students<=reflected:raise BusinessError('INCOMPLETE_REVIEW','需每位学生提交个人复盘、教师完成六岗评价并填写课堂总结')
 changed=db.query(TeachingSession).filter_by(id=id,revision=p.revision,status=expected).update({'status':target,'revision':p.revision+1,'summary':p.summary,'history':[*s.history,event(user,p.action,p.summary)]},synchronize_session=False)
 if not changed:raise BusinessError('VERSION_CONFLICT','课堂已更新，请刷新',status_code=409)
 db.commit();return ok(dict(status=target))

class Reflection(BaseModel):
 content:str=Field(min_length=10,max_length=8000)
@router.post('/{id}/reflections')
def reflect(id:str,p:Reflection,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id)
 if user.role!='student' or s.status!='debrief':raise BusinessError('INVALID_STATE','学生在教师开启复盘后提交个人反思',status_code=403)
 r=TeachingReflection(session_id=id,user_id=user.id,content=p.content);db.add(r);db.commit();return ok(dict(id=r.id))

class Scores(BaseModel):
 evidence:int=Field(ge=0,le=25)
 judgment:int=Field(ge=0,le=25)
 collaboration:int=Field(ge=0,le=25)
 reflection:int=Field(ge=0,le=25)
class GradeInput(BaseModel):
 revision:int=0
 scores:Scores
 feedback:str=Field(min_length=10,max_length=6000)
 evidence_ids:list[str]=Field(min_length=1,max_length=100)
@router.put('/{id}/grades/{student_id}')
def grade(id:str,student_id:str,p:GradeInput,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 if s.status!='debrief':raise BusinessError('INVALID_STATE','请在课堂复盘阶段评价',status_code=409)
 if not db.query(TeachingSeat).filter_by(session_id=id,user_id=student_id).first():raise BusinessError('FORBIDDEN','学生不属于本课堂',status_code=403)
 valid={r['id'] for r in journal(db,s) if r['user_id']==student_id}
 if not set(p.evidence_ids)<=valid:raise BusinessError('INVALID_EVIDENCE','只能引用该学生在本课堂的真实行动记录')
 g=db.query(TeachingGrade).filter_by(session_id=id,student_id=student_id).first()
 h=dict(at=now(),teacher_id=user.id,scores=p.scores.model_dump(),feedback=p.feedback,evidence_ids=p.evidence_ids)
 if g:
  n=db.query(TeachingGrade).filter_by(id=g.id,revision=p.revision).update(dict(revision=p.revision+1,scores=h['scores'],feedback=p.feedback,evidence_ids=p.evidence_ids,history=[*g.history,h]),synchronize_session=False)
  if not n:raise BusinessError('VERSION_CONFLICT','评价已更新，请刷新',status_code=409)
 else:
  if p.revision!=0:raise BusinessError('VERSION_CONFLICT','评价版本不匹配',status_code=409)
  db.add(TeachingGrade(session_id=id,student_id=student_id,teacher_id=user.id,scores=h['scores'],feedback=p.feedback,evidence_ids=p.evidence_ids,history=[h]))
 try:db.commit()
 except IntegrityError:db.rollback();raise BusinessError('VERSION_CONFLICT','评价已由其他窗口创建，请刷新',status_code=409)
 return ok(dict(saved=True))

@router.put('/{id}/configuration')
def configure(id:str,p:ConfigUpdate,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 if s.status!='draft':raise BusinessError('CLASS_LOCKED','课程设置须在发布前完成',status_code=409)
 config=p.model_dump(exclude={'revision'})
 if any(not x.strip() or len(x)>500 for x in config['objectives']):raise BusinessError('INVALID_OBJECTIVES','学习目标不能为空或超过500字')
 n=db.query(TeachingSession).filter_by(id=id,revision=p.revision,status='draft').update(dict(scenario={**s.scenario,'teaching':config,'materials':SCENARIOS[s.scenario['key']]['materials']+condition_text(p.conditions)},revision=p.revision+1,history=[*s.history,event(user,'configure','更新课程、小组与学习要求')]),synchronize_session=False)
 if not n:raise BusinessError('VERSION_CONFLICT','课堂设置已更新，请刷新',status_code=409)
 activity=db.get(Activity,s.activity_id)
 activity.end_time=activity.start_time+timedelta(minutes=p.duration_minutes)
 activity.description=s.scenario['brief']+'\n'+SCENARIOS[s.scenario['key']]['materials']+condition_text(p.conditions)
 db.commit();return ok(dict(saved=True))

def learning_row(db,s,user):return db.query(TeachingLearning).filter_by(session_id=s.id,user_id=user.id).first()
def learning_value(r):
 return None if not r else dict(id=r.id,user_id=r.user_id,revision=r.revision,initial=r.initial,advice=r.advice,final=r.final,reason=r.reason,history=r.history)

def learner_session(db,user,id):
 s=lesson(db,user,id)
 if user.role!='student' or s.status!='published':raise BusinessError('CLASS_READ_ONLY','仅本课堂学生可在实践阶段提交学习成果',status_code=403)
 return s

@router.get('/{id}/learning')
def learning(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id);owner=user.role=='admin' or s.teacher_id==user.id
 q=db.query(TeachingLearning).filter_by(session_id=id)
 if not owner:q=q.filter_by(user_id=user.id)
 return ok([learning_value(r) for r in q])

class InitialInput(BaseModel):
 content:str=Field(min_length=10,max_length=8000)

@router.post('/{id}/learning/initial')
def initial(id:str,p:InitialInput,user=Depends(current_user),db:Session=Depends(get_db)):
 s=learner_session(db,user,id)
 if len(p.content.strip())<10:raise BusinessError('INVALID_INPUT','请填写至少10字的独立判断')
 r=TeachingLearning(session_id=id,user_id=user.id,initial=p.content,history=[dict(action='提交独立判断',at=now(),note=p.content)])
 db.add(r)
 try:db.commit()
 except IntegrityError:db.rollback();raise BusinessError('INITIAL_LOCKED','独立初稿已经留存，请在修订成果中补充',status_code=409)
 return ok(learning_value(r))

class LearningRevision(BaseModel):
 revision:int

@router.post('/{id}/learning/advice')
def advice(id:str,p:LearningRevision,user=Depends(current_user),db:Session=Depends(get_db)):
 from app.agents.teaching_coach import TeachingCoach
 s=learner_session(db,user,id);r=learning_row(db,s,user)
 if not r:raise BusinessError('INITIAL_JUDGMENT_REQUIRED','请先提交个人初稿',status_code=409)
 if r.revision!=p.revision or r.advice:raise BusinessError('VERSION_CONFLICT','建议已生成或记录已更新，请刷新',status_code=409)
 seat=db.query(TeachingSeat).filter_by(session_id=id,user_id=user.id).one()
 # No pending business writes are passed to the shared Agent transaction.
 agent=TeachingCoach(db)
 if not agent.llm_service.api_key:raise BusinessError('MODEL_NOT_CONFIGURED','小智模型尚未配置，初稿已保留，可稍后重试',status_code=503)
 class_revision=s.revision
 snapshot=dict(scenario=s.scenario,brief=BRIEFS[seat.seat],initial=r.initial)
 agent.trace_metadata={'requested_by':user.id,'class_id':id,'learning_id':r.id}
 output=agent.run(business_object_type='teaching_learning',business_object_id=r.id,prompt=agent.build_prompt(**snapshot),prompt_version='teaching-coach-v1')
 db.refresh(s);db.refresh(r)
 if s.status!='published' or s.revision!=class_revision:raise BusinessError('CLASS_READ_ONLY','课堂状态或情境已变化，建议未写入学习成果，请刷新重试',status_code=409)
 saved=dict(content=output.model_dump(),model=agent.llm_service.model_name,run_ids=agent.run_ids,at=now(),sources=snapshot)
 note='小智建议：'+str(output.model_dump())
 n=db.query(TeachingLearning).filter_by(id=r.id,revision=p.revision).update(dict(advice=saved,revision=p.revision+1,history=[*r.history,dict(action='查看小智建议',at=now(),note=note)]),synchronize_session=False)
 if not n:raise BusinessError('VERSION_CONFLICT','学习记录已更新，请刷新',status_code=409)
 db.commit();db.refresh(r);return ok(learning_value(r))

class FinalInput(LearningRevision):
 content:str=Field(min_length=10,max_length=8000)
 reason:str=Field(min_length=10,max_length=4000)

@router.put('/{id}/learning/final')
def final_learning(id:str,p:FinalInput,user=Depends(current_user),db:Session=Depends(get_db)):
 s=learner_session(db,user,id);r=learning_row(db,s,user)
 if not r:raise BusinessError('INITIAL_JUDGMENT_REQUIRED','请先留存初稿',status_code=409)
 if s.scenario.get('teaching',{}).get('independent_first') and not r.advice:raise BusinessError('ADVICE_REQUIRED','请先查看小智建议，再说明采纳或否决的理由',status_code=409)
 if min(len(p.content.strip()),len(p.reason.strip()))<10:raise BusinessError('INVALID_INPUT','成果及修改理由均需至少10字')
 n=db.query(TeachingLearning).filter_by(id=r.id,revision=p.revision).update(dict(final=p.content,reason=p.reason,revision=p.revision+1,history=[*r.history,dict(action='提交修订成果',at=now(),note=p.content+'\n修改及采纳/否决理由：'+p.reason)]),synchronize_session=False)
 if not n:raise BusinessError('VERSION_CONFLICT','学习记录已更新，请刷新',status_code=409)
 db.commit();db.refresh(r);return ok(learning_value(r))


CONDITIONS={
 'missing':'【缺失资料】本轮不提供现场排查记录，须列出补证问题和核查责任。',
 'conflict':'【冲突信息】模拟通知A称东侧通道可通行，通知B称已限制通行；来源和时间尚未核实，不得任选一个当作事实。',
 'limited':'【资源受限】本轮只有一组模拟机动保障力量，学生需说明任务排序、协同和升级申请理由。',
}
def condition_text(keys):return ''.join('\n'+CONDITIONS[k] for k in dict.fromkeys(keys))

class InjectInput(BaseModel):
 revision:int
 title:str=Field(min_length=2,max_length=120)
 content:str=Field(min_length=10,max_length=4000)

@router.post('/{id}/changes')
def inject(id:str,p:InjectInput,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 if s.status not in ('published','paused'):raise BusinessError('CLASS_LOCKED','仅实践中或暂停课堂可发布情境变化',status_code=409)
 change=dict(id='CHANGE-'+str(s.revision+1),title=p.title,content=p.content,at=now(),by=user.id)
 changes=[*s.scenario.get('changes',[]),change]
 n=db.query(TeachingSession).filter_by(id=id,revision=p.revision,status=s.status).update(dict(revision=p.revision+1,scenario={**s.scenario,'changes':changes},history=[*s.history,event(user,'inject',p.title+'：'+p.content)]),synchronize_session=False)
 if not n:raise BusinessError('VERSION_CONFLICT','课堂已更新，请刷新',status_code=409)
 a=db.get(Activity,s.activity_id);a.description=(a.description or '')+'\n【教师新增模拟情境】'+p.title+'：'+p.content
 db.commit();return ok(change)

class NextRound(BaseModel):
 revision:int
 title:str=Field(min_length=2,max_length=180)
 rotation:int=Field(default=1,ge=0,le=5)
 strategy:str=Field(min_length=10,max_length=2000)

@router.post('/{id}/next-round')
def next_round(id:str,p:NextRound,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True)
 if s.status!='completed':raise BusinessError('CLASS_LOCKED','完成本轮评价后再创建下一轮，保留完整对照',status_code=409)
 seats=db.query(TeachingSeat).filter_by(session_id=id).all()
 if len(seats)!=6:raise BusinessError('INCOMPLETE_ROSTER','需要完整六岗')
 if s.scenario.get('next_round'):raise BusinessError('ROUND_EXISTS','本轮已有后续课堂，请打开已有课堂',status_code=409)
 n=db.query(TeachingSession).filter_by(id=id,revision=p.revision,status='completed').update(dict(revision=p.revision+1),synchronize_session=False)
 if not n:raise BusinessError('VERSION_CONFLICT','课堂已更新，请刷新',status_code=409)
 old=db.get(Activity,s.activity_id);start=datetime.now(timezone.utc)+timedelta(days=1)
 a=Activity(name='【教学】'+p.title,type='教学演练',location=old.location,start_time=start,end_time=start+timedelta(minutes=s.scenario.get('teaching',{}).get('duration_minutes',120)),expected_attendance=old.expected_attendance,description=s.scenario['brief']+'\n'+s.scenario['materials']+'\n本轮策略假设：'+p.strategy)
 db.add(a);db.flush()
 sc={k:v for k,v in s.scenario.items() if k not in ('changes','previous_round','next_round','strategy')}
 sc.update(previous_round=s.id,strategy=p.strategy)
 target=TeachingSession(activity_id=a.id,teacher_id=s.teacher_id,title=p.title,scenario=sc,history=[event(user,'next_round','从 '+s.id+' 创建独立练习，岗位轮换 '+str(p.rotation))]);db.add(target);db.flush()
 for duty in ('coordinator','reviewer','knowledge'):db.add(ActivityMember(activity_id=a.id,user_id=s.teacher_id,duty=duty,job_title='指导教师'))
 keys=list(SEATS)
 for member in seats:
  newseat=keys[(keys.index(member.seat)+p.rotation)%6]
  db.add(TeachingSeat(session_id=target.id,user_id=member.user_id,seat=newseat,student_name=member.student_name))
  db.add(ActivityMember(activity_id=a.id,user_id=member.user_id,duty=SEATS[newseat]['duty'],job_title=SEATS[newseat]['name']))
 s.scenario={**s.scenario,'next_round':target.id};s.history=[*s.history,event(user,'next_round',target.id)]
 db.commit();return ok(dict(id=target.id,activity_id=a.id))

@router.get('/{id}/comparison')
def comparison(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
 s=lesson(db,user,id,True);previous=s.scenario.get('previous_round')
 if not previous:return ok(dict(rows=[],notice='尚无上一轮关联'))
 before=lesson(db,user,previous,True)
 def snapshot(session,seat):
  r=db.query(TeachingLearning).filter_by(session_id=session.id,user_id=seat.user_id).first()
  g=db.query(TeachingGrade).filter_by(session_id=session.id,student_id=seat.user_id).first()
  return dict(session_id=session.id,title=session.title,status=session.status,seat=seat.seat,strategy=session.scenario.get('strategy',''),initial=r.initial if r else '',final=r.final if r else '',reason=r.reason if r else '',scores=g.scores if g else None,feedback=g.feedback if g else '',actions=[x for x in journal(db,session) if x['user_id']==seat.user_id])
 old={x.user_id:x for x in db.query(TeachingSeat).filter_by(session_id=before.id)}
 return ok(dict(rows=[dict(student_id=x.user_id,name=x.student_name,before=snapshot(before,old[x.user_id]),after=snapshot(s,x)) for x in db.query(TeachingSeat).filter_by(session_id=id) if x.user_id in old],notice='岗位、练习熟悉程度、情境变化均可能影响结果；分数变化不等于AI的因果效果。'))

class AIEvaluationInput(BaseModel):
 learning_revision:int
 initial_quality:int=Field(ge=0,le=4)
 final_quality:int=Field(ge=0,le=4)
 suggestion_quality:int=Field(ge=0,le=4)
 errors:str=Field(min_length=2,max_length=3000)
 missed:str=Field(min_length=2,max_length=3000)
 human_boundary:str=Field(min_length=10,max_length=3000)
 rationale:str=Field(min_length=10,max_length=4000)
 independent_minutes:int|None=Field(default=None,ge=0,le=480)
 assisted_minutes:int|None=Field(default=None,ge=0,le=480)

@router.post('/{id}/ai-evaluations/{student_id}')
def evaluate_ai(id:str,student_id:str,p:AIEvaluationInput,user=Depends(current_user),db:Session=Depends(get_db)):
 from app.models.teaching import TeachingAIEvaluation
 s=lesson(db,user,id,True)
 if s.status not in ('debrief','completed'):raise BusinessError('INVALID_STATE','请在复盘阶段评价小智效果',status_code=409)
 r=db.query(TeachingLearning).filter_by(session_id=id,user_id=student_id).first()
 if not r or not r.advice or not r.final:raise BusinessError('INSUFFICIENT_EVIDENCE','需要该学生的独立初稿、小智建议和修订成果')
 if r.revision!=p.learning_revision:raise BusinessError('VERSION_CONFLICT','学习成果已更新，请重新对照',status_code=409)
 result=TeachingAIEvaluation(session_id=id,student_id=student_id,teacher_id=user.id,content={**p.model_dump(),'snapshot':learning_value(r),'method':'教师非盲对照评价；耗时为人工记录，非系统活跃用时'})
 db.add(result);db.commit();return ok(dict(id=result.id))

@router.get('/{id}/ai-evaluations')
def ai_evaluations(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
 from app.models.teaching import TeachingAIEvaluation
 lesson(db,user,id,True)
 return ok([dict(id=r.id,student_id=r.student_id,teacher_id=r.teacher_id,at=r.created_at.isoformat(),content=r.content) for r in db.query(TeachingAIEvaluation).filter_by(session_id=id).order_by(TeachingAIEvaluation.created_at)])
