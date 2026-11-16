"""Activity preparation hub; all data remains scoped to the selected activity."""
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.auth import current_user, require_duty
from app.core.database import get_db
from app.core.response import ok
from app.core.exceptions import NotFoundError, BusinessError
from app.models.activity import Activity, Scene
from app.models.user import User
from app.models.workspace import ActivityMember, WorkItem, Experience, PreparationReview
from app.models.preparation import PreparationVersion
from app.models.audit_log import AuditLog

router=APIRouter(prefix='/api/workbench/activity-center',tags=['activity-center'])

def summary(db,a):
    members=db.query(ActivityMember).filter_by(activity_id=a.id).all()
    tasks=db.query(WorkItem).filter_by(activity_id=a.id).all()
    version=db.query(PreparationVersion).filter_by(activity_id=a.id).order_by(PreparationVersion.number.desc()).first()
    review=db.query(PreparationReview).filter_by(version_id=version.id).first() if version else None
    scenes=db.query(Scene).filter_by(activity_id=a.id).all()
    approval=(version.snapshot or {}).get('approval') if version else None
    from app.services.teaching import session_for
    teaching=session_for(db,a.id)
    from app.services.activity_time import local_time
    return dict(time_basis=a.time_basis,revision=a.revision,class_id=teaching.id if teaching else None,id=a.id,name=a.name,type=a.type,location=a.location,start_time=local_time(a,a.start_time),end_time=local_time(a,a.end_time),
        description=a.description or '',expected_attendance=a.expected_attendance,status=a.status,
        people=len({m.user_id for m in members}),coordinators=[db.get(User,m.user_id).username for m in members if m.duty=='coordinator'],
        scene_count=len(scenes),plan_status='approved' if approval else review.status if review else 'draft' if version else 'missing',
        plan_version=version.number if version else None,tasks=len(tasks),accepted=sum(t.status=='accepted' for t in tasks),
        exceptions=sum(t.status=='exception' for t in tasks),pending=sum(t.status=='submitted' for t in tasks),
        experience_published=db.query(Experience).filter_by(activity_id=a.id,status='published').count())

def authorized(db,user,id,write=False):
    a=db.get(Activity,id)
    if not a:raise NotFoundError('活动不存在')
    require_duty(db,user,id,*(['coordinator'] if write else ['coordinator','reviewer']))
    return a

@router.get('')
def list_center(scope:Literal['business','teaching']='business',db:Session=Depends(get_db),user=Depends(current_user)):
    q=db.query(Activity)
    if user.role!='admin':q=q.filter(Activity.id.in_(db.query(ActivityMember.activity_id).filter(ActivityMember.user_id==user.id,ActivityMember.duty.in_(['coordinator','reviewer']))))
    from app.services.teaching import visible_activities
    from app.models.teaching import TeachingSession
    # 真实活动和教学活动分两个子页面展示，而不是混在同一个列表里：
    # scope=business 只看业务活动，scope=teaching 只看教学活动，两边用同一套卡片样式。
    teaching_activity_ids={row[0] for row in db.query(TeachingSession.activity_id)}
    activities=visible_activities(db,user,q.order_by(Activity.created_at.desc()).all())
    if scope=='teaching':
        activities=[a for a in activities if a.id in teaching_activity_ids]
    else:
        activities=[a for a in activities if a.id not in teaching_activity_ids]
    return ok([summary(db,a) for a in activities])

@router.get('/{id}')
def detail(id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    a=authorized(db,user,id);result=summary(db,a)
    result['scenes']=[dict(id=s.id,name=s.name,description=s.description or '',metadata=s.metadata_json or {}) for s in db.query(Scene).filter_by(activity_id=id).all()]
    result['members']=[dict(id=m.id,user_id=m.user_id,username=db.get(User,m.user_id).username,job_title=m.job_title,duty=m.duty,status=db.get(User,m.user_id).status) for m in db.query(ActivityMember).filter_by(activity_id=id).all()]
    return ok(result)

class SiteInput(BaseModel):
    scene_id:str|None=None
    name:str=Field(min_length=1,max_length=200)
    description:str=Field(default='',max_length=5000)
    key_channels:list[str]=Field(default_factory=list,max_length=100)
    entrances:list[str]=Field(default_factory=list,max_length=100)
    key_facilities:list[str]=Field(default_factory=list,max_length=100)
    base_resources:str=Field(default='',max_length=10000)

@router.put('/{id}/site')
def save_site(id:str,payload:SiteInput,db:Session=Depends(get_db),user=Depends(current_user)):
    authorized(db,user,id,write=True)
    s=db.get(Scene,payload.scene_id) if payload.scene_id else None
    if payload.scene_id and (not s or s.activity_id!=id):raise BusinessError('FORBIDDEN','场地不属于当前活动',status_code=403)
    before=dict(name=s.name,description=s.description,metadata=s.metadata_json) if s else {}
    if not s:s=Scene(activity_id=id,name=payload.name);db.add(s)
    s.name=payload.name;s.description=payload.description
    s.metadata_json={**(s.metadata_json or {}),**payload.model_dump(exclude={'scene_id','name','description'})}
    db.flush()
    from app.services.assistance import record_change
    record_change(db,id,'site_change',s.id,before,dict(name=s.name,description=s.description,metadata=s.metadata_json))
    db.add(AuditLog(user_id=user.id,action='activity.site.update',object_type='scenes',object_id=s.id));db.commit()
    return ok({'id':s.id})
