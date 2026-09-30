from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError, BusinessError
from app.core.response import ApiResponse, ok
from app.models.activity import Activity
from app.core.auth import current_user
from app.models.workspace import ActivityMember
from app.schemas.activity import ActivityCreate, ActivityOut, ActivityUpdate

router = APIRouter(prefix="/api/activities", tags=["activities"])


@router.post("", response_model=ApiResponse)
def create_activity(payload: ActivityCreate, db: Session = Depends(get_db)):
    activity = Activity(**payload.model_dump())
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return ok(ActivityOut.model_validate(activity).model_dump(mode="json"))


@router.get("", response_model=ApiResponse)
def list_activities(db: Session = Depends(get_db), user=Depends(current_user)):
    query = db.query(Activity)
    if user.role != "admin":
        query = query.filter(Activity.id.in_(db.query(ActivityMember.activity_id).filter_by(user_id=user.id)))
    from app.services.teaching import visible_activities
    activities = visible_activities(db,user,query.order_by(Activity.created_at.desc()).all())
    return ok([ActivityOut.model_validate(a).model_dump(mode="json") for a in activities])


@router.get("/{activity_id}", response_model=ApiResponse)
def get_activity(activity_id: str, db: Session = Depends(get_db)):
    activity = db.get(Activity, activity_id)
    if not activity:
        raise NotFoundError(f"活动不存在: {activity_id}")
    return ok(ActivityOut.model_validate(activity).model_dump(mode="json"))


@router.put("/{activity_id}", response_model=ApiResponse)
def update_activity(activity_id: str, payload: ActivityUpdate, db: Session = Depends(get_db)):
    activity = db.get(Activity, activity_id)
    if not activity:
        raise NotFoundError(f"活动不存在: {activity_id}")
    if payload.revision!=activity.revision:raise BusinessError('VERSION_CONFLICT','活动已更新，请刷新后合并修改',status_code=409)
    from app.services.assistance import record_change
    before=ActivityOut.model_validate(activity).model_dump(mode="json")
    for field, value in payload.model_dump(exclude={'revision'}).items():
        setattr(activity, field, value)
    activity.time_basis='utc'
    after=ActivityOut.model_validate(activity).model_dump(mode="json")
    record_change(db,activity_id,"activity_change",activity_id,before,after)
    db.commit()
    db.refresh(activity)
    return ok(ActivityOut.model_validate(activity).model_dump(mode="json"))
