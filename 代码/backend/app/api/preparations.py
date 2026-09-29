import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError
from app.core.response import ok
from app.models.activity import Activity
from app.models.preparation import PreparationVersion
from app.schemas.risk_report import RiskGenerateRequest

router = APIRouter(prefix="/api/activities/{activity_id}/preparations", tags=["preparations"])


class PreparationSave(BaseModel):
    base_version_id: str | None = None
    draft: dict
    source: str = Field(min_length=2, max_length=150000)
    body: str = Field(min_length=1, max_length=150000)
    planBody: str = Field(min_length=1, max_length=150000)
    generation: dict | None = None
    reviewer: str = Field(default="", max_length=100)
    comment: str = Field(default="", max_length=3000)
    confirmed: bool = False

    @model_validator(mode="after")
    def validate_snapshot(self):
        RiskGenerateRequest.validate_current_draft(self.draft)
        if len(json.dumps(self.draft, ensure_ascii=False)) > 150000:
            raise ValueError("方案资料过长")
        if self.generation and len(json.dumps(self.generation, ensure_ascii=False)) > 500000:
            raise ValueError("来源资料过长")
        try:
            source = json.loads(self.source)
        except ValueError as exc:
            raise ValueError("方案来源格式无效") from exc
        if not isinstance(source, dict) or not source.get("name"):
            raise ValueError("缺少活动名称")
        if not self.body.strip() or not self.planBody.strip():
            raise ValueError("须同时保存风险报告与活动预案")
        if self.confirmed:
            if not self.reviewer.strip():
                raise ValueError("请填写确认人")
            if source != self.draft:
                raise ValueError("资料已修改，请同步两份成果后再确认")
            if not self.draft.get("risks") or not self.draft.get("personnel"):
                raise ValueError("请补充风险清单和人员安排后再确认")
        return self


def require_activity(db, activity_id):
    if not db.get(Activity, activity_id):
        raise NotFoundError("活动不存在")


def version_out(version):
    return {**version.snapshot, "id": version.id, "number": version.number,
            "date": version.created_at.replace(tzinfo=timezone.utc).isoformat(), "contextKey": version.activity_id}


@router.get("")
def list_versions(activity_id: str, db: Session = Depends(get_db)):
    require_activity(db, activity_id)
    rows = db.query(PreparationVersion).filter_by(activity_id=activity_id).order_by(PreparationVersion.number.desc()).all()
    return ok([version_out(row) for row in rows])


@router.post("")
def save_version(activity_id: str, payload: PreparationSave, db: Session = Depends(get_db)):
    require_activity(db, activity_id)
    latest = db.query(PreparationVersion).filter_by(activity_id=activity_id).order_by(PreparationVersion.number.desc()).first()
    if payload.base_version_id != (latest.id if latest else None):
        raise BusinessError("VERSION_CONFLICT", "其他窗口已保存新版本。请保留当前内容，重新载入最新版本后合并。", status_code=409)
    approval = None
    if payload.confirmed:
        approval = dict(name=payload.reviewer.strip(), comment=payload.comment.strip(),
                        date=datetime.now(timezone.utc).isoformat(),
                        signature=json.dumps([payload.source, payload.body, payload.planBody], ensure_ascii=False, separators=(",", ":")))
    version = PreparationVersion(activity_id=activity_id, number=latest.number + 1 if latest else 1,
        snapshot=dict(author_id=db.info.get("actor_id"), title=payload.draft.get("name", "活动方案"), body=payload.body, planBody=payload.planBody,
                      source=payload.source, workingDraft=payload.draft, generation=payload.generation, approval=approval))
    db.add(version)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError("VERSION_CONFLICT", "已有新版本，请刷新后合并。", status_code=409) from exc
    db.refresh(version)
    return ok(version_out(version))
