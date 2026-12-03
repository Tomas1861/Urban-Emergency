import hashlib
import json
from uuid import UUID, NAMESPACE_URL, uuid5
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.auth import current_user, require_admin, require_duty, duties, hash_password, DUTIES
from app.core.database import get_db
from app.core.config import get_settings
from app.core.response import ok
from app.core.exceptions import BusinessError, NotFoundError
from app.services.teaching import seat_action, session_for
from app.models.user import User
from app.models.activity import Activity
from app.models.audit_log import AuditLog
from app.models.workspace import ActivityMember, WorkItem, WorkEvidence, Experience, PreparationReview, LoginSession
from app.models.task import Task, TaskExecution
from app.models.event import Event
from app.models.preparation import PreparationVersion
from app.api.auth import Credentials
from app.api.preparations import PreparationSave, save_version, version_out

from app.services.activity_checks import approval_checks
from app.services.experience_service import queue_experience, extract_experience, ExperienceDraft

router=APIRouter(prefix='/api/workbench',tags=['workbench'])

def now(): return datetime.now(timezone.utc).isoformat()
def audit(db,user,action,obj):
    db.add(AuditLog(user_id=user.id,action=action,object_type=obj.__tablename__,object_id=obj.id,after_json={'status':getattr(obj,'status',None)}))
def get_or_404(db,model,id):
    row=db.get(model,id)
    if not row: raise NotFoundError('记录不存在')
    return row

def check_activity(db,user,id,*allowed):
    get_or_404(db,Activity,id)
    require_duty(db,user,id,*(allowed or tuple(DUTIES)))

def check_work(db,user,id):
    w=get_or_404(db,WorkItem,id)
    require_duty(db,user,w.activity_id,*DUTIES)
    ds=duties(db,user,w.activity_id)
    if w.assignee_id!=user.id and not ds.intersection({'coordinator','reviewer','knowledge'}):
        raise BusinessError('FORBIDDEN','只能查看分配给自己的任务',status_code=403)
    return w

def names(db,id):
    u=db.get(User,id)
    return u.username if u else '已停用人员'

def work_out(db,w):
    return dict(id=w.id,activity_id=w.activity_id,title=w.title,location=w.location,sop=w.sop,
        assignee_id=w.assignee_id,assignee=names(db,w.assignee_id),created_by=w.created_by,
        completion_criteria=w.completion_criteria,require_photo=w.require_photo,due_at=w.due_at,
        status=w.status,revision=w.revision,result=w.result,checked_steps=w.checked_steps,history=w.history,
        source_task_id=w.source_task_id,evidence=[dict(id=e.id,url=f'/api/workbench/photos/{e.id}',created_at=e.created_at,uploaded_by=e.uploaded_by,uploader=names(db,e.uploaded_by))
            for e in db.query(WorkEvidence).filter_by(work_id=w.id).order_by(WorkEvidence.created_at).all()])

class MemberInput(BaseModel):
    activity_id: str
    user_id: str
    duty: Literal['executor','coordinator','reviewer','knowledge']
    job_title: str=Field(default='',max_length=100)
class AccountInput(Credentials):
    pass

@router.get('/accounts')
def accounts(user=Depends(current_user),db:Session=Depends(get_db)):
    require_admin(user)
    return ok([dict(id=u.id,username=u.username,status=u.status,admin=u.role=='admin') for u in db.query(User).filter(User.role!='agent').all()])

@router.post('/accounts')
def create_account(payload:AccountInput,user=Depends(current_user),db:Session=Depends(get_db)):
    require_admin(user)
    account=User(username=payload.username,password_hash=hash_password(payload.password),role='user')
    db.add(account)
    try: db.flush()
    except IntegrityError as exc:
        db.rollback();raise BusinessError('USERNAME_EXISTS','账号已存在',status_code=409) from exc
    audit(db,user,'account.create',account);db.commit()
    return ok({'id':account.id,'username':account.username})

@router.post('/accounts/{id}/disable')
def disable_account(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    require_admin(user)
    account=get_or_404(db,User,id)
    if account.id==user.id or account.role=='admin': raise BusinessError('FORBIDDEN','不能停用管理员',status_code=403)
    account.status='disabled';db.query(LoginSession).filter_by(user_id=id).delete()
    audit(db,user,'account.disable',account);db.commit();return ok({'disabled':True})

@router.get('/members')
def members(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','reviewer','knowledge')
    rows=db.query(ActivityMember).filter_by(activity_id=activity_id).all()
    return ok([dict(id=m.id,user_id=m.user_id,username=names(db,m.user_id),duty=m.duty,job_title=m.job_title) for m in rows])

@router.post('/members')
def grant_member(payload:MemberInput,user=Depends(current_user),db:Session=Depends(get_db)):
    require_admin(user);get_or_404(db,Activity,payload.activity_id);account=get_or_404(db,User,payload.user_id)
    if account.status!='active': raise BusinessError('DISABLED','账号已停用')
    if session_for(db,payload.activity_id) or account.role in ('student','teacher'):
        raise BusinessError('TEACHING_MEMBERSHIP','教学授权请通过教学控制台管理，不能混入真实业务',status_code=403)
    member=db.query(ActivityMember).filter_by(activity_id=payload.activity_id,user_id=payload.user_id,duty=payload.duty).first()
    if not member:
        member=ActivityMember(**payload.model_dump());db.add(member)
    else: member.job_title=payload.job_title
    db.flush();audit(db,user,'membership.grant',member);db.commit();return ok({'id':member.id})

@router.delete('/members/{id}')
def revoke_member(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    require_admin(user);member=get_or_404(db,ActivityMember,id)
    if session_for(db,member.activity_id):raise BusinessError('TEACHING_MEMBERSHIP','教学岗位发布后固定，不从业务授权入口撤销',status_code=403)
    audit(db,user,'membership.revoke',member);db.delete(member);db.commit();return ok({'revoked':True})

class PerceptionPhotoInput(BaseModel):
    photo_id: str = Field(min_length=1, max_length=40)
    request_id: UUID
    model_observation: str = Field(default='', max_length=5000)


class WorkInput(BaseModel):
    activity_id:str
    assignee_id:str
    title:str=Field(min_length=1,max_length=300)
    location:str=Field(default='',max_length=300)
    sop:list[str]=Field(min_length=1,max_length=30)
    completion_criteria:str=Field(min_length=1,max_length=5000)
    require_photo:bool=True
    due_at:str=Field(default='',max_length=40)
    source_task_id:str|None=None
    experience_id:str|None=None
    preparation_version_id:str|None=None
    perception_photo: PerceptionPhotoInput | None = None

@router.get('/unassigned-tasks')
def unassigned(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    assigned={w.source_task_id for w in db.query(WorkItem).filter_by(activity_id=activity_id).all()}
    tasks=db.query(Task).all()
    return ok([dict(id=t.id,title=t.task_name,location=t.location,action=t.action_text,completion_criteria=t.completion_criteria)
        for t in tasks if t.plan and db.get(Event,t.plan.event_id).activity_id==activity_id and t.id not in assigned
        and t.status=='not_started' and t.plan.status=='confirmed' and t.plan_version_id==t.plan.current_version_id])

@router.post('/tasks')
def create_work(payload:WorkInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,payload.activity_id,'coordinator')
    seat_action(db,user,payload.activity_id,{'dispatch'})
    if session_for(db,payload.activity_id) and not payload.preparation_version_id:
        raise BusinessError('PREPARATION_REQUIRED','教学任务必须关联本课堂最新已审核预案')
    account=get_or_404(db,User,payload.assignee_id)
    if account.status!='active' or 'executor' not in duties(db,account,payload.activity_id):
        raise BusinessError('INVALID_ASSIGNEE','请选择该活动已授权的现场执行人员')
    if any(not s.strip() or len(s)>3000 for s in payload.sop): raise BusinessError('INVALID_SOP','每个步骤须有内容且不超过 3000 字')
    values=payload.model_dump(exclude={'experience_id','preparation_version_id','perception_photo'})
    history=[{'action':'assigned','by':user.username,'user_id':user.id,'at':now(),'note':'任务已分派'}]
    source = payload.perception_photo
    if source:
        photo = get_or_404(db, WorkEvidence, source.photo_id)
        original = check_work(db, user, photo.work_id)
        if original.activity_id != payload.activity_id:
            raise BusinessError('INVALID_SOURCE_PHOTO', '照片与核查任务须属于同一活动')
        values['id'] = 'WORK-' + uuid5(NAMESPACE_URL, f'{user.id}/{payload.activity_id}/{source.request_id}').hex
        signature = hashlib.sha256(payload.model_dump_json().encode()).hexdigest()
        history[0]['perception_photo'] = {
            'photo_id': photo.id, 'work_id': original.id, 'title': original.title,
            'uploaded_at': photo.created_at.isoformat(), 'uploader': names(db, photo.uploaded_by),
            'model_observation': source.model_observation, 'signature': signature,
        }
    if payload.source_task_id:
        t=get_or_404(db,Task,payload.source_task_id)
        e=get_or_404(db,Event,t.plan.event_id)
        if e.activity_id!=payload.activity_id or t.status!='not_started' or t.plan.status!='confirmed' or t.plan_version_id!=t.plan.current_version_id or e.status=='EVENT_CLOSED' or e.status.startswith('REPORT_'):
            raise BusinessError('INVALID_SOURCE_TASK','只能分派本活动当前已确认方案中尚未开始的任务')
        # Generated task requirements are authoritative; dispatch may not replace them.
        values.update(title=t.task_name,location=t.location or '',sop=[t.action_text],completion_criteria=t.completion_criteria)
    if payload.preparation_version_id:
        approval_checks(db,payload.activity_id)
        version=get_or_404(db,PreparationVersion,payload.preparation_version_id)
        latest=db.query(PreparationVersion).filter_by(activity_id=payload.activity_id).order_by(PreparationVersion.number.desc()).first()
        if version.activity_id!=payload.activity_id or not version.snapshot.get('approval') or not latest or latest.id!=version.id:
            raise BusinessError('INVALID_PREPARATION','请使用本活动最新且已审核的事前方案；修订中的版本需先审核')
        history.append({'action':'preparation_linked','by':user.username,'user_id':user.id,'at':now(),
            'version_id':version.id,'number':version.number,'snapshot':version.snapshot,
            'note':f'依据已审核事前方案 V{version.number} 分派，保存采用时快照'})
    if payload.experience_id:
        exp=get_or_404(db,Experience,payload.experience_id)
        if exp.activity_id!=payload.activity_id or exp.status!='published': raise BusinessError('INVALID_EXPERIENCE','只能选用本活动已发布的经验')
        history.append({'action':'experience_adopted','by':user.username,'at':now(),'experience_id':exp.id,'revision':exp.revision,'title':exp.title,'scope':exp.scope,'content':exp.content})
    w=WorkItem(**values,created_by=user.id,history=history)
    db.add(w)
    try: db.flush()
    except IntegrityError as exc:
        db.rollback()
        if source:
            existing = db.get(WorkItem, values['id'])
            if existing and existing.history[0].get('perception_photo', {}).get('signature') == signature:
                return ok(work_out(db, existing))
            if existing:
                raise BusinessError('VERSION_CONFLICT', '该次核查任务已创建，请刷新后查看', status_code=409) from exc
        raise BusinessError('ALREADY_ASSIGNED','该方案任务已分派',status_code=409) from exc
    audit(db,user,'task.assign',w);db.commit();return ok(work_out(db,w))

@router.get('/tasks')
def list_work(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    q=db.query(WorkItem).filter_by(activity_id=activity_id)
    if not duties(db,user,activity_id).intersection({'coordinator','reviewer','knowledge'}):q=q.filter_by(assignee_id=user.id)
    return ok([work_out(db,w) for w in q.order_by(WorkItem.created_at.desc()).all()])

class ActionInput(BaseModel):
    revision:int
    action:Literal['start','submit','exception','resolve','accept','return','cancel']
    note:str=Field(default='',max_length=5000)
    checked_steps:list[int]=Field(default_factory=list,max_length=30)

@router.post('/tasks/{id}/action')
def work_action(id:str,payload:ActionInput,background_tasks:BackgroundTasks,user=Depends(current_user),db:Session=Depends(get_db)):
    w=check_work(db,user,id)
    if w.revision!=payload.revision:raise BusinessError('VERSION_CONFLICT','任务已更新，请刷新后重试',status_code=409)
    action=payload.action
    seat_action(db,user,w.activity_id,{'security','cleaning'} if action in ('start','submit','exception') else {'acceptance'} if action in ('accept','return') else {'dispatch'})
    if action in ('start','submit','exception'):
        require_duty(db,user,w.activity_id,'executor')
        if w.assignee_id!=user.id: raise BusinessError('FORBIDDEN','只能执行自己的任务',status_code=403)
    else: require_duty(db,user,w.activity_id,'coordinator','reviewer')
    if action in ('accept','return') and w.assignee_id==user.id:
        raise BusinessError('SELF_REVIEW','不能验收自己执行的任务',status_code=403)
    transitions={'start':({'assigned','returned'},'in_progress'),'submit':({'in_progress'},'submitted'),
        'exception':({'in_progress'},'exception'),'resolve':({'exception'},'in_progress'),
        'accept':({'submitted'},'accepted'),'return':({'submitted'},'returned'),
        'cancel':({'assigned','in_progress','returned','exception'},'cancelled')}
    allowed,target=transitions[action]
    if w.status not in allowed:raise BusinessError('INVALID_STATE','当前状态不能执行此操作')
    if action!='start' and not payload.note.strip():raise BusinessError('NOTE_REQUIRED','请填写结果或处理意见')
    if action=='submit':
        if set(payload.checked_steps)!=set(range(len(w.sop))):raise BusinessError('INCOMPLETE_SOP','请逐项完成 SOP 后提交')
        if w.require_photo and not db.query(WorkEvidence).filter_by(work_id=w.id).first():raise BusinessError('PHOTO_REQUIRED','请先上传现场照片')
        w.checked_steps=payload.checked_steps;w.result=payload.note.strip()
    if w.source_task_id:
        t=get_or_404(db,Task,w.source_task_id);e=get_or_404(db,Event,t.plan.event_id)
        if e.status=='EVENT_CLOSED' or e.status.startswith('REPORT_'):raise BusinessError('EVENT_CLOSED','事件已结束')
        if action=='start':
            if t.plan.current_version_id!=t.plan_version_id or t.plan.status!='confirmed':raise BusinessError('STALE_TASK','预案已修订，请负责人重新核对任务')
            completed={x.task_code for x in db.query(Task).filter_by(plan_id=t.plan_id,plan_version_id=t.plan_version_id,status='completed').all()}
            if set(t.dependencies_json or [])-completed:raise BusinessError('DEPENDENCY_PENDING','前置任务尚未完成')
        execution=db.query(TaskExecution).filter_by(task_id=t.id).first()
        if not execution: execution=TaskExecution(task_id=t.id);db.add(execution)
        if action=='start':t.status=execution.status='in_progress';execution.actual_start_time=datetime.now(timezone.utc)
        if action=='accept':t.status=execution.status='completed';execution.actual_end_time=datetime.now(timezone.utc)
        if action=='cancel':t.status=execution.status='cancelled'
        if action=='submit':
            execution.execution_result=w.result;execution.executor=user.username
            execution.evidence_json=[f'/api/workbench/photos/{p.id}' for p in db.query(WorkEvidence).filter_by(work_id=w.id).all()]
        if action=='exception':execution.issues=payload.note
    previous=w.status
    # Compare-and-swap protects concurrent operations, including duplicate approvals.
    changed=db.query(WorkItem).filter_by(id=w.id,revision=payload.revision).update({'revision':payload.revision+1,'status':target},synchronize_session=False)
    if changed!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','任务已更新',status_code=409)
    w.status=target;w.revision=payload.revision+1
    w.history=[*w.history,{'action':action,'from':previous,'to':target,'by':user.username,'user_id':user.id,'at':now(),'note':payload.note}]
    if action=='submit':
        from app.services.assistance import record, submission
        record(db,w.activity_id,'submission_summary',w.id,submission(db,w),event_key=str(w.revision))
    audit(db,user,'task.'+action,w)
    experience_id=queue_experience(db,w) if action=='accept' else None
    db.commit()
    if experience_id:background_tasks.add_task(extract_experience,db.get_bind(),experience_id)
    return ok(work_out(db,w))

@router.post('/tasks/{id}/photos')
async def upload_photo(id:str,file:UploadFile=File(...),user=Depends(current_user),db:Session=Depends(get_db)):
    w=check_work(db,user,id)
    require_duty(db,user,w.activity_id,'executor')
    if w.assignee_id!=user.id or w.status not in ('in_progress','returned','exception'):raise BusinessError('INVALID_STATE','只能为自己正在处理的任务上传照片',status_code=403)
    if db.query(WorkEvidence).filter_by(work_id=id).count()>=20:raise BusinessError('PHOTO_LIMIT','每项任务最多上传 20 张照片')
    content=await file.read(10*1024*1024+1)
    if len(content)>10*1024*1024:raise BusinessError('FILE_TOO_LARGE','照片不能超过 10 MB')
    if content.startswith(b'\xff\xd8\xff'):ext,mime='jpg','image/jpeg'
    elif content.startswith(b'\x89PNG\r\n\x1a\n'):ext,mime='png','image/png'
    elif content[:4]==b'RIFF' and content[8:12]==b'WEBP':ext,mime='webp','image/webp'
    else:raise BusinessError('INVALID_IMAGE','仅支持 JPEG、PNG、WebP 照片')
    revision=w.revision
    if db.query(WorkItem).filter_by(id=id,revision=revision).update({'revision':revision+1},synchronize_session=False)!=1:
        db.rollback();raise BusinessError('VERSION_CONFLICT','任务已更新，请重新上传',status_code=409)
    w.revision=revision+1
    directory=Path(get_settings().storage_dir)/'work-evidence';directory.mkdir(parents=True,exist_ok=True)
    path=directory/(secrets.token_hex(20)+'.'+ext)
    path.write_bytes(content)
    row=WorkEvidence(work_id=id,uploaded_by=user.id,path=str(path.resolve()),media_type=mime)
    db.add(row)
    try:
        db.flush()
        from app.services.assistance import record
        record(db,w.activity_id,'photo_linked',w.id,dict(evidence_id=row.id,uploaded_by=user.id,revision=w.revision,note='照片已关联当前活动与岗位任务，未判断照片内容或现场安全。'),event_key=row.id)
        audit(db,user,'photo.upload',row);db.commit()
    except Exception:
        db.rollback();path.unlink(missing_ok=True);raise
    return ok(work_out(db,w))

@router.get('/tasks/{id}/source-photo')
def task_source_photo(id: str, user=Depends(current_user), db: Session=Depends(get_db)):
    work = check_work(db, user, id)
    source = next((entry['perception_photo'] for entry in work.history if 'perception_photo' in entry), None)
    if not source:
        raise NotFoundError('任务没有关联原始线索照片')
    photo = get_or_404(db, WorkEvidence, source['photo_id'])
    original = get_or_404(db, WorkItem, photo.work_id)
    if original.activity_id != work.activity_id or original.id != source['work_id']:
        raise NotFoundError('来源照片不可用')
    return FileResponse(photo.path, media_type=photo.media_type, headers={'X-Content-Type-Options':'nosniff','Cache-Control':'private, no-store'})


@router.get('/photos/{id}')
def get_photo(id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    row=get_or_404(db,WorkEvidence,id);check_work(db,user,row.work_id)
    return FileResponse(row.path,media_type=row.media_type,headers={'X-Content-Type-Options':'nosniff','Cache-Control':'private, no-store'})

class ExperienceInput(BaseModel):
    work_id:str
    title:str=Field(min_length=1,max_length=300)
    content:str=Field(min_length=1,max_length=12000)
    scope:str=Field(min_length=1,max_length=3000)

@router.post('/experiences')
def create_experience(payload:ExperienceInput,user=Depends(current_user),db:Session=Depends(get_db)):
    raise BusinessError('AGENT_ONLY','经验由复兴小智在任务验收后自动提炼，无需人员提交',status_code=403)

@router.get('/experiences')
def list_experiences(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    q=db.query(Experience).filter_by(activity_id=activity_id)
    if 'knowledge' not in duties(db,user,activity_id):
        q=q.filter(Experience.status=='published')
    return ok([dict(id=e.id,work_id=e.work_id,title=e.title,content=e.content,scope=e.scope,status=e.status,revision=e.revision,author_id=e.author_id,author=names(db,e.author_id),history=e.history) for e in q.order_by(Experience.created_at.desc()).all()])

class ExperienceEdit(ExperienceDraft):
    revision:int

@router.put('/experiences/{id}')
def edit_experience(id:str,payload:ExperienceEdit,user=Depends(current_user),db:Session=Depends(get_db)):
    exp=get_or_404(db,Experience,id);require_duty(db,user,exp.activity_id,'knowledge')
    if exp.status!='candidate':raise BusinessError('INVALID_STATE','仅可修改待审核候选经验')
    values=payload.model_dump(exclude={'revision'})
    changed=db.query(Experience).filter_by(id=id,revision=payload.revision,status='candidate').update({**values,'revision':payload.revision+1},synchronize_session=False)
    if changed!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','经验已更新，请刷新',status_code=409)
    exp.history=[*exp.history,{'action':'edit','by':user.username,'user_id':user.id,'at':now(),'draft':values}]
    audit(db,user,'experience.edit',exp);db.commit();return ok({'id':id})

@router.post('/experiences/{id}/retry')
def retry_experience(id:str,background_tasks:BackgroundTasks,user=Depends(current_user),db:Session=Depends(get_db)):
    exp=get_or_404(db,Experience,id);require_duty(db,user,exp.activity_id,'knowledge')
    count=db.query(Experience).filter_by(id=id,status='generation_failed').update({'status':'queued'},synchronize_session=False)
    if not count:raise BusinessError('INVALID_STATE','仅可重试提炼失败的记录')
    exp.history=[*exp.history,{'action':'agent_retry','by':user.username,'user_id':user.id,'at':now()}]
    audit(db,user,'experience.retry',exp);db.commit()
    background_tasks.add_task(extract_experience,db.get_bind(),id);return ok({'id':id})

class ExperienceDecision(BaseModel):
    action:Literal['publish','reject','revoke']
    revision:int
    note:str=Field(min_length=1,max_length=3000)

    @field_validator('note')
    @classmethod
    def nonblank_note(cls,value):
        if not value.strip():raise ValueError('请填写审核依据')
        return value.strip()

@router.post('/experiences/{id}/decision')
def experience_decision(id:str,payload:ExperienceDecision,user=Depends(current_user),db:Session=Depends(get_db)):
    exp=get_or_404(db,Experience,id);require_duty(db,user,exp.activity_id,'knowledge')
    if exp.revision!=payload.revision:raise BusinessError('VERSION_CONFLICT','经验已更新',status_code=409)
    if payload.action=='publish' and exp.author_id==user.id:raise BusinessError('SELF_REVIEW','候选经验须由另一名有权限的人员审核发布',status_code=403)
    expected='published' if payload.action=='revoke' else 'candidate'
    if exp.status!=expected:raise BusinessError('INVALID_STATE','当前经验状态不支持此操作')
    target={'publish':'published','reject':'rejected','revoke':'revoked'}[payload.action]
    count=db.query(Experience).filter_by(id=id,revision=payload.revision).update({'revision':payload.revision+1,'status':target},synchronize_session=False)
    if count!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','经验已更新',status_code=409)
    exp.status=target;exp.revision+=1;exp.history=[*exp.history,{'action':payload.action,'by':user.username,'user_id':user.id,'at':now(),'note':payload.note}]
    audit(db,user,'experience.'+payload.action,exp);db.commit();return ok({'id':id,'status':target})

@router.post('/preparations/{version_id}/submit')
def submit_preparation(version_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    version=get_or_404(db,PreparationVersion,version_id);seat_action(db,user,version.activity_id,{'dispatch'});require_duty(db,user,version.activity_id,'coordinator')
    latest=db.query(PreparationVersion).filter_by(activity_id=version.activity_id).order_by(PreparationVersion.number.desc()).first()
    if latest.id!=version.id or version.snapshot.get('approval'):raise BusinessError('INVALID_VERSION','请提交最新的未确认方案版本')
    snapshot=version.snapshot
    if json.loads(snapshot['source'])!=snapshot['workingDraft'] or not snapshot['workingDraft'].get('personnel') or not snapshot['workingDraft'].get('risks'):
        raise BusinessError('INCOMPLETE_PREPARATION','请同步两份成果并补充人员和风险清单后再提交审核')
    record=PreparationReview(activity_id=version.activity_id,version_id=version.id,submitted_by=user.id)
    db.add(record)
    try:db.flush()
    except IntegrityError as exc:db.rollback();raise BusinessError('ALREADY_SUBMITTED','此版本已提交审核，请查看审核记录',status_code=409) from exc
    audit(db,user,'preparation.submit',record);db.commit();return ok({'id':record.id})

@router.get('/reviews')
def reviews(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','reviewer')
    return ok([dict(id=r.id,status=r.status,submitted_by=names(db,r.submitted_by),submitter_id=r.submitted_by,comment=r.comment,
        version=version_out(db.get(PreparationVersion,r.version_id))) for r in db.query(PreparationReview).filter_by(activity_id=activity_id).order_by(PreparationReview.created_at.desc()).all()])

class ReviewDecision(BaseModel):
    content_checked:bool=False
    action:Literal['approve','reject']
    note:str=Field(min_length=1,max_length=3000)

    @field_validator('note')
    @classmethod
    def nonblank_note(cls,value):
        if not value.strip():raise ValueError('请填写审核依据')
        return value.strip()

@router.post('/reviews/{id}/decision')
def decide_review(id:str,payload:ReviewDecision,user=Depends(current_user),db:Session=Depends(get_db)):
    record=get_or_404(db,PreparationReview,id);seat_action(db,user,record.activity_id,{'plan_review'});require_duty(db,user,record.activity_id,'reviewer')
    if record.submitted_by==user.id:raise BusinessError('SELF_REVIEW','方案须由另一名审核人员核对',status_code=403)
    if record.status!='pending':raise BusinessError('INVALID_STATE','此审核已处理')
    quality=None
    if payload.action=='approve':
        if not payload.content_checked:raise BusinessError('CONTENT_UNCHECKED','请确认已区分事实、推测与建议，并核对两份文档')
        quality=approval_checks(db,record.activity_id)
    count=db.query(PreparationReview).filter_by(id=id,status='pending').update({'status':'processing'},synchronize_session=False)
    if count!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','此审核已被处理',status_code=409)
    record.reviewer_id=user.id;record.comment=payload.note;record.status='approved' if payload.action=='approve' else 'rejected'
    audit(db,user,'preparation.'+payload.action,record)
    if payload.action=='approve':
        v=get_or_404(db,PreparationVersion,record.version_id);s=v.snapshot
        payload_save=PreparationSave(base_version_id=v.id,draft=s['workingDraft'],source=s['source'],body=s['body'],planBody=s['planBody'],generation={**(s.get('generation') or {}),'verification_snapshot':quality,'content_review':{'reviewer_id':user.id,'at':now(),'note':payload.note}},reviewer=user.username,comment=payload.note,confirmed=True)
        save_version(record.activity_id,payload_save,db)
    else:db.commit()
    return ok({'id':id,'status':record.status})
