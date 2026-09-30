"""Independent, version-bound review for event plans and retrospective reports."""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator, ValidationError
from sqlalchemy.orm import Session

from app.core.auth import current_user, require_duty
from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError
from app.core.response import ok
from app.models.audit_log import AuditLog
from app.models.event import Event
from app.models.plan import Plan, PlanVersion
from app.models.report import Report, ReportVersion
from app.models.user import User
from app.schemas.plan import PlanStructuredContent
from app.schemas.report import ReportStructuredContent

router = APIRouter(prefix='/api/workbench/document-reviews', tags=['workbench'])
KINDS = {'plan': (Plan, PlanVersion), 'report': (Report, ReportVersion)}


@router.get('')
def list_reviews(activity_id: str, user=Depends(current_user), db: Session=Depends(get_db)):
    require_duty(db, user, activity_id, 'coordinator', 'reviewer')
    result = []
    for kind, (model, version_model) in KINDS.items():
        for row in db.query(model).join(Event, model.event_id == Event.id).filter(Event.activity_id == activity_id):
            version = db.get(version_model, row.current_version_id) if row.current_version_id else None
            if not version:
                continue
            author = db.get(User, version.created_by) if version.created_by else None
            history = db.query(AuditLog).filter_by(object_type=version_model.__tablename__, object_id=version.id).order_by(AuditLog.created_at).all()
            result.append(dict(kind=kind, id=row.id, event_id=row.event_id, title=row.title,
                status=row.status, version_id=version.id, number=version.version_number,
                author_id=version.created_by, author=author.username if author else '历史版本缺少编制身份，请编制人员另存新版本',
                body=version.markdown_content, content=version.structured_content_json,
                history=[dict(user_id=h.user_id, action=h.action, at=h.created_at, **h.after_json) for h in history]))
    return ok(result)


class Decision(BaseModel):
    version_id: str
    action: Literal['approve', 'reject']
    note: str = Field(min_length=1, max_length=3000)

    @field_validator('note')
    @classmethod
    def meaningful_note(cls, value):
        if not value.strip():
            raise ValueError('请填写审核依据')
        return value.strip()


@router.post('/{kind}/{id}/decision')
def decide(kind: Literal['plan', 'report'], id: str, payload: Decision,
           user=Depends(current_user), db: Session=Depends(get_db)):
    model, version_model = KINDS[kind]
    row = db.get(model, id)
    if not row:
        raise NotFoundError('文档不存在')
    event = db.get(Event, row.event_id)
    require_duty(db, user, event.activity_id, 'reviewer')
    if row.current_version_id != payload.version_id:
        raise BusinessError('VERSION_CONFLICT', '文档已修订，请重新读取当前版本', status_code=409)
    version = db.get(version_model, payload.version_id)
    if not version or not version.created_by:
        raise BusinessError('AUTHOR_REQUIRED', '历史版本缺少编制身份，请编制人员另存新版本后审核')
    if version.created_by == user.id:
        raise BusinessError('SELF_REVIEW', '不能审核本人编制或生成的版本', status_code=403)
    if payload.action == 'approve':
        try:
            schema = PlanStructuredContent if kind == 'plan' else ReportStructuredContent
            schema.model_validate(version.structured_content_json)
        except ValidationError:
            raise BusinessError('INCOMPLETE_DOCUMENT', '正文结构不完整，请编制人员修订后重新审核')
        if not (version.markdown_content or '').strip():
            raise BusinessError('INCOMPLETE_DOCUMENT', '缺少正文，请编制人员重新保存')
    if kind == 'plan' and (event.status == 'EVENT_CLOSED' or event.status.startswith('REPORT_')):
        raise BusinessError('EVENT_CLOSED', '事件已结束，不能重新确认处置方案')
    if kind == 'report' and event.status not in ('REPORT_DRAFTED', 'REPORT_CONFIRMED', 'EVENT_CLOSED'):
        raise BusinessError('INVALID_STATE', '事件结束并生成复盘报告后方可审核')
    target = 'confirmed' if payload.action == 'approve' else 'rejected'
    changed = db.query(model).filter(model.id == id, model.current_version_id == payload.version_id,
        model.status.in_(['draft', 'revising'])).update(dict(status=target,revision=model.revision+1,
        confirmed_by=user.id if target == 'confirmed' else None,
        confirmed_at=datetime.now(timezone.utc) if target == 'confirmed' else None), synchronize_session=False)
    if changed != 1:
        db.rollback()
        raise BusinessError('VERSION_CONFLICT', '当前版本已经处理，请刷新', status_code=409)
    if target == 'confirmed':
        event.status = 'PLAN_CONFIRMED' if kind == 'plan' else 'REPORT_CONFIRMED'
    db.add(AuditLog(user_id=user.id, action=f'{kind}.{payload.action}',
        object_type=version_model.__tablename__, object_id=version.id,
        after_json=dict(status=target, note=payload.note, document_id=id, version_id=version.id)))
    db.commit()
    return ok(dict(id=id, version_id=version.id, status=target, reviewer_id=user.id))
