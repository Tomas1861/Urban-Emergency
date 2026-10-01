"""Activity evidence checks and corrective work, scoped to existing duties."""
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.auth import current_user, require_duty, duties
from app.core.response import ok
from app.core.exceptions import BusinessError
from app.models.workspace import ActivityCheck, ActivityFinding, WorkItem, ActivityMember
from app.models.user import User
from app.api.workspace import check_activity, get_or_404, names, now, work_out
from app.services.activity_checks import REQUIRED, effective, synchronize, detail, RULE_VERSION
from app.services.teaching import session_for, seat_action

router=APIRouter(prefix='/api/activities/{activity_id}/quality',tags=['activity-quality'])

def event(user,action,note):return dict(by=user.username,user_id=user.id,at=now(),action=action,note=note)
def check_out(db,r):return dict(id=r.id,key=r.key,title=r.title,owner_id=r.owner_id,owner=names(db,r.owner_id) if r.owner_id else '待分配',status=effective(r),evidence=r.evidence,valid_until=r.valid_until,revision=r.revision,history=r.history,**detail(db,r))
def finding_out(db,r):return dict(id=r.id,title=r.title,cause=r.cause,evidence=r.evidence,status=r.status,revision=r.revision,history=r.history,work=work_out(db,db.get(WorkItem,r.work_id)) if r.work_id else None)
def scoped(db,model,id,activity_id):
    r=get_or_404(db,model,id)
    if r.activity_id!=activity_id:raise BusinessError('FORBIDDEN','记录不属于当前活动',status_code=403)
    return r

def update(db,r,revision,values):
    count=db.query(type(r)).filter_by(id=r.id,revision=revision).update({**values,'revision':revision+1},synchronize_session=False)
    if count!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','记录已更新，请刷新',status_code=409)
    db.commit();db.refresh(r)

@router.get('')
def get_quality(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    classroom=session_for(db,activity_id)
    if not classroom or classroom.status=='published':synchronize(db,activity_id)
    ds=duties(db,user,activity_id)
    checks=db.query(ActivityCheck).filter_by(activity_id=activity_id).all()
    management=bool(ds.intersection({'coordinator','reviewer','knowledge'}))
    if not management:checks=[r for r in checks if r.owner_id==user.id]
    members=db.query(ActivityMember).filter_by(activity_id=activity_id).all() if management else []
    return ok(dict(checks=[check_out(db,r) for r in checks],findings=[finding_out(db,r) for r in db.query(ActivityFinding).filter_by(activity_id=activity_id).all()] if management else [],members=[dict(user_id=m.user_id,name=names(db,m.user_id),duty=m.duty) for m in members if db.get(User,m.user_id).status=='active']))

@router.post('/initialize')
def initialize(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    synchronize(db,activity_id)
    return ok({'initialized':True,'rule_version':RULE_VERSION})

class CheckAction(BaseModel):
    revision:int
    action:Literal['assign','submit','verify','return','reopen']
    note:str=Field(min_length=1,max_length=5000)
    owner_id:str|None=None
    valid_until:datetime|None=None
    @field_validator('note')
    @classmethod
    def nonblank(cls,v):
        if not v.strip():raise ValueError('请填写依据')
        return v.strip()

@router.post('/checks/{id}')
def check_action(activity_id:str,id:str,p:CheckAction,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    from app.services.teaching import seat_action
    if p.action in ('verify','return'):seat_action(db,user,activity_id,{'plan_review'})
    synchronize(db,activity_id)
    r=scoped(db,ActivityCheck,id,activity_id);v={}
    if r.status=='inactive':raise BusinessError('CHECK_INACTIVE','该条件项已退出当前清单；如仍需核实，请由调度调整要求并说明理由')
    if p.action=='assign':
        require_duty(db,user,activity_id,'coordinator')
        u=get_or_404(db,User,p.owner_id)
        if u.status!='active' or not duties(db,u,activity_id):raise BusinessError('INVALID_OWNER','请选择活动已授权人员')
        v=dict(owner_id=u.id,status='pending',evidence='',valid_until='')
    elif p.action=='submit':
        if r.owner_id!=user.id:raise BusinessError('FORBIDDEN','仅核实责任人可以提交依据',status_code=403)
        if r.status not in ('pending','returned'):raise BusinessError('INVALID_STATE','请先重新开启核实')
        if not p.valid_until or not p.valid_until.tzinfo or p.valid_until<=datetime.now(timezone.utc):raise BusinessError('INVALID_EXPIRY','请填写未来的依据有效期（含时区）')
        v=dict(status='submitted',evidence=p.note,valid_until=p.valid_until.isoformat())
    elif p.action in ('verify','return'):
        require_duty(db,user,activity_id,'reviewer')
        if r.owner_id==user.id:raise BusinessError('SELF_REVIEW','核实依据须由独立审核人员确认',status_code=403)
        if r.status!='submitted':raise BusinessError('INVALID_STATE','请先提交核实依据')
        if p.action=='verify' and datetime.fromisoformat(r.valid_until)<=datetime.now(timezone.utc):raise BusinessError('EXPIRED','依据已过期，请退回补充')
        v=dict(status='verified' if p.action=='verify' else 'returned')
    else:
        require_duty(db,user,activity_id,'coordinator','reviewer');v=dict(status='pending')
    v['history']=[*r.history,{**event(user,p.action,p.note),'before':{'owner_id':r.owner_id,'evidence':r.evidence,'valid_until':r.valid_until,'status':r.status},'after':v.copy()}]
    update(db,r,p.revision,v);return ok(check_out(db,r))

class FindingInput(BaseModel):
    title:str=Field(min_length=1,max_length=300)
    cause:str=Field(min_length=1,max_length=5000)
    evidence:str=Field(min_length=1,max_length=5000)
    @field_validator('title','cause','evidence')
    @classmethod
    def nonblank(cls,v):
        if not v.strip():raise ValueError('请填写问题、原因与来源；未知原因请明确标注')
        return v.strip()

@router.post('/findings')
def create_finding(activity_id:str,p:FindingInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','reviewer')
    r=ActivityFinding(activity_id=activity_id,created_by=user.id,**p.model_dump(),history=[event(user,'created',p.evidence)])
    db.add(r);db.commit();db.refresh(r);return ok(finding_out(db,r))

class CorrectiveInput(BaseModel):
    revision:int
    assignee_id:str
    sop:list[str]=Field(min_length=1,max_length=30)
    completion_criteria:str=Field(min_length=1,max_length=5000)
    due_at:datetime

@router.post('/findings/{id}/dispatch')
def dispatch_finding(activity_id:str,id:str,p:CorrectiveInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    seat_action(db,user,activity_id,{'dispatch'})
    preparation=[]
    if session_for(db,activity_id):
        from app.models.preparation import PreparationVersion
        from app.services.activity_checks import approval_checks
        version=db.query(PreparationVersion).filter_by(activity_id=activity_id).order_by(PreparationVersion.number.desc()).first()
        if not version or not version.snapshot.get('approval'):raise BusinessError('PREPARATION_REQUIRED','教学整改任务也须先完成当前预案审核')
        approval_checks(db,activity_id)
        preparation=[{**event(user,'preparation_linked','教学整改沿用当前已审核预案'),'version_id':version.id,'number':version.number,'snapshot':version.snapshot}]
    r=scoped(db,ActivityFinding,id,activity_id)
    if r.status!='open':raise BusinessError('INVALID_STATE','该问题已有整改任务或已关闭')
    u=get_or_404(db,User,p.assignee_id)
    if u.status!='active' or 'executor' not in duties(db,u,activity_id):raise BusinessError('INVALID_ASSIGNEE','请选择本活动执行人员')
    if not p.completion_criteria.strip() or any(not x.strip() or len(x)>3000 for x in p.sop):raise BusinessError('INVALID_SOP','步骤和验收标准不得为空')
    if not p.due_at.tzinfo or p.due_at<=datetime.now(timezone.utc):raise BusinessError('INVALID_DUE','请选择未来的整改期限')
    w=WorkItem(activity_id=activity_id,created_by=user.id,assignee_id=u.id,title='整改：'+r.title[:295],sop=p.sop,completion_criteria=p.completion_criteria,require_photo=True,due_at=p.due_at.isoformat(),history=[{**event(user,'assigned','来自活动复盘整改'),'finding_id':r.id,'cause':r.cause,'evidence':r.evidence}])
    w.history=[*w.history,*preparation]
    db.add(w);db.flush()
    update(db,r,p.revision,dict(work_id=w.id,status='rectifying',history=[*r.history,{**event(user,'dispatched',p.completion_criteria),'work_id':w.id}]))
    return ok(finding_out(db,r))

class FindingDecision(BaseModel):
    revision:int
    action:Literal['close','reopen']
    note:str=Field(min_length=1,max_length=5000)
    @field_validator('note')
    @classmethod
    def nonblank(cls,v):
        if not v.strip():raise ValueError('请填写复验依据')
        return v.strip()

@router.post('/findings/{id}/decision')
def decide_finding(activity_id:str,id:str,p:FindingDecision,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'reviewer')
    seat_action(db,user,activity_id,{'acceptance'})
    r=scoped(db,ActivityFinding,id,activity_id)
    if p.action=='close':
        w=db.get(WorkItem,r.work_id) if r.work_id else None
        if r.status!='rectifying' or not w or w.status!='accepted':raise BusinessError('NOT_ACCEPTED','整改任务必须先经独立验收')
        if user.id==w.assignee_id:raise BusinessError('SELF_REVIEW','整改执行人不能关闭自身整改问题',status_code=403)
        values=dict(status='closed')
    else:
        if r.status not in ('closed','rectifying'):raise BusinessError('INVALID_STATE','问题已处于待整改状态')
        w=db.get(WorkItem,r.work_id) if r.work_id else None
        if w and w.status not in ('accepted','cancelled'):raise BusinessError('ACTIVE_WORK','请先处理或取消原整改任务')
        values=dict(status='open',work_id=None)
    update(db,r,p.revision,{**values,'history':[*r.history,{**event(user,p.action,p.note),'work_id':r.work_id}]})
    return ok(finding_out(db,r))

class RequirementInput(BaseModel):
    title:str=Field(min_length=1,max_length=300)
    requirements:str=Field(min_length=1,max_length=3000)
    note:str=Field(min_length=1,max_length=2000)
    revision:int|None=None
    @field_validator('title','requirements','note')
    @classmethod
    def nonblank(cls,v):
        if not v.strip():raise ValueError('请填写核实要求及调整理由')
        return v.strip()

@router.post('/requirements')
def add_requirement(activity_id:str,p:RequirementInput,user=Depends(current_user),db:Session=Depends(get_db)):
    import uuid
    check_activity(db,user,activity_id,'coordinator')
    row=ActivityCheck(activity_id=activity_id,key='custom-'+uuid.uuid4().hex,title=p.title,history=[{**event(user,'adjust_requirements',p.note),'requirements':p.requirements}])
    db.add(row);db.commit();db.refresh(row);return ok(check_out(db,row))

@router.post('/requirements/{id}')
def adjust_requirement(activity_id:str,id:str,p:RequirementInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    synchronize(db,activity_id)
    row=scoped(db,ActivityCheck,id,activity_id)
    update(db,row,p.revision,dict(title=p.title,status='pending',history=[*row.history,{**event(user,'adjust_requirements',p.note),'requirements':p.requirements,'before_title':row.title}]))
    return ok(check_out(db,row))
