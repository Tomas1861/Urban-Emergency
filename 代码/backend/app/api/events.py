from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.event_analyzer import EventAnalyzerAgent
from app.services.grounding_binding import bind_result, checked_result, event_content, task_content
from app.core.auth import current_user
from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError
from app.core.response import ApiResponse, ok
from app.models.audit_log import AuditLog
from app.models.event import Event
from app.models.activity import Activity, Scene
from app.models.task import Task, TaskExecution
from app.models.plan import Plan
from app.schemas.event import EventConfirmUpdate, EventCreateRequest, EventOut, EventStructuredData
from app.schemas.execution import ExecutionSummary

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=ApiResponse)
def list_events(activity_id: str | None = None, db: Session = Depends(get_db)):
    """第十节接口清单未给出事件列表路径，但页面3"活动详情"需要展示事件列表，这里补一个最小实现。"""
    query = db.query(Event)
    if activity_id:
        query = query.filter(Event.activity_id == activity_id)
    events = query.order_by(Event.created_at.desc()).all()
    return ok([_to_event_out(e).model_dump(mode="json") for e in events])


@router.post("", response_model=ApiResponse)
def create_event(payload: EventCreateRequest, db: Session = Depends(get_db), user=Depends(current_user)):
    if not db.get(Activity, payload.activity_id):
        raise NotFoundError("活动不存在")
    if payload.scene_id:
        scene = db.get(Scene, payload.scene_id)
        if not scene or scene.activity_id != payload.activity_id:
            raise BusinessError("INVALID_SCENE", "场地不属于该活动")
    if payload.input_mode not in ("form", "natural_language"):
        raise BusinessError("INVALID_INPUT_MODE", "input_mode 必须为 form 或 natural_language")

    if payload.input_mode == "natural_language":
        if not payload.raw_text:
            raise BusinessError("MISSING_RAW_TEXT", "自然语言录入方式下 raw_text 不能为空")
        event = Event(
            activity_id=payload.activity_id,
            scene_id=payload.scene_id,
            event_name="待AI分析",
            structured_data_json={"raw_text": payload.raw_text},
            status="EVENT_CREATED",
            created_by=user.id,
        )
    else:
        if not payload.form:
            raise BusinessError("MISSING_FORM", "表单录入方式下 form 不能为空")
        form = payload.form
        structured = EventStructuredData(
            event_name=form.event_name,
            event_type=form.event_type,
            occurred_at=form.occurred_at,
            location=form.location,
            current_impact=form.current_impact,
            risk_level=form.risk_level,
            estimated_duration_minutes=form.estimated_duration_minutes,
            affected_areas=form.affected_areas,
            involved_roles=form.involved_roles,
            available_resources=form.available_resources,
            response_objectives=[],
            missing_information=[],
        )
        event = Event(
            activity_id=payload.activity_id,
            scene_id=payload.scene_id,
            event_name=form.event_name,
            event_type=form.event_type,
            occurred_at=form.occurred_at,
            location=form.location,
            description=form.description,
            current_impact=form.current_impact,
            risk_level=form.risk_level,
            estimated_duration=form.estimated_duration_minutes,
            structured_data_json=structured.model_dump(mode="json"),
            status="EVENT_ANALYZING",  # 表单录入无需AI分析，直接进入"待确认"
            created_by=user.id,
        )

    db.add(event)
    db.commit()
    db.refresh(event)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.get("/{event_id}", response_model=ApiResponse)
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = _get_or_404(db, event_id)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.put("/{event_id}", response_model=ApiResponse)
def update_event(event_id: str, payload: EventConfirmUpdate, db: Session = Depends(get_db)):
    """第二节·5：人工确认前可修改事件类型/风险等级/影响范围/参与岗位/资源情况/处置目标/信息缺口。"""
    event = _get_or_404(db, event_id)
    if event.status not in ("EVENT_CREATED", "EVENT_ANALYZING"):
        raise BusinessError("INVALID_STATE", "事件已经确认，不能直接覆盖已用于编制方案的研判记录")
    structured = dict(event.structured_data_json or {})
    for field, value in payload.model_dump(mode="json", exclude_none=True).items():
        structured[field] = value
    event.structured_data_json = structured
    if payload.occurred_at is not None:
        event.occurred_at = payload.occurred_at
    if payload.event_type:
        event.event_type = payload.event_type
    if payload.risk_level:
        event.risk_level = payload.risk_level
    db.commit()
    db.refresh(event)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.post("/{event_id}/analyze", response_model=ApiResponse)
def analyze_event(event_id: str, db: Session = Depends(get_db)):
    event = _get_or_404(db, event_id)
    if event.status not in ('EVENT_CREATED','EVENT_ANALYZING'):
        raise BusinessError('INVALID_STATE','已确认或关闭的事件不能重新分析',status_code=409)
    raw_text = (event.structured_data_json or {}).get("raw_text")
    if not raw_text:
        raise BusinessError("NO_RAW_TEXT", "该事件不是自然语言录入，无需调用事件分析Agent")

    agent = EventAnalyzerAgent(db)
    from datetime import timezone
    reference_time = event.created_at.replace(tzinfo=timezone.utc) if event.created_at.tzinfo is None else event.created_at
    structured = agent.analyze(event_id=event_id, raw_text=raw_text, reference_time=reference_time)

    event.event_name = structured.event_name
    event.event_type = structured.event_type
    event.occurred_at = structured.occurred_at
    event.location = structured.location
    event.risk_level = structured.risk_level
    event.current_impact = structured.current_impact
    event.estimated_duration = structured.estimated_duration_minutes
    event.structured_data_json = {**structured.model_dump(mode="json"),"raw_text":raw_text,"grounding":agent.grounding}
    event.status = "EVENT_ANALYZING"
    bind_result(db, agent, "event", event.id, event_content(event))
    db.commit()
    db.refresh(event)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.post("/{event_id}/confirm", response_model=ApiResponse)
def confirm_event(event_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    event = _get_or_404(db, event_id)
    if event.status != "EVENT_ANALYZING":
        raise BusinessError("INVALID_STATE", f"当前状态为 {event.status}，无法确认事件")
    if event.created_by and event.created_by == user.id:
        raise BusinessError("SELF_REVIEW", "事件须由录入人以外的审核人员确认", status_code=403)
    event.status = "EVENT_CONFIRMED"
    db.add(AuditLog(user_id=user.id, action="event.confirm", object_type="events", object_id=event.id))
    db.commit()
    db.refresh(event)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.post("/{event_id}/close", response_model=ApiResponse)
def close_event(event_id: str, db: Session = Depends(get_db)):
    """流程六·5：结束事件前提示未开始/执行中/未完成任务数量。"""
    event = _get_or_404(db, event_id)
    if event.status == "EVENT_CLOSED":
        return ok(_to_event_out(event).model_dump(mode="json"))
    if event.status != "PLAN_CONFIRMED":
        raise BusinessError("INVALID_STATE", "请先完成处置方案确认与任务处理，再结束事件")
    plan = db.query(Plan).filter_by(event_id=event_id).first()
    if not plan or plan.status != "confirmed":
        raise BusinessError("INVALID_STATE", "当前处置方案有未确认修订，不能结束事件")
    pending = db.query(Task).filter(Task.plan.has(event_id=event_id),
        Task.status.in_(["pending_confirm", "not_started", "in_progress"])).count()
    if pending:
        raise BusinessError("OPEN_TASKS", f"仍有 {pending} 项待确认、未开始或执行中的任务，请先处理")
    event.status = "EVENT_CLOSED"
    db.commit()
    db.refresh(event)
    return ok(_to_event_out(event).model_dump(mode="json"))


@router.get("/{event_id}/grounding", response_model=ApiResponse)
def event_grounding(event_id: str, db: Session = Depends(get_db)):
    """当前成果版本的输出与依据核查；历史核查不得替代当前版本结论。"""
    from app.models.plan import PlanVersion
    from app.models.report import Report, ReportVersion
    event = _get_or_404(db, event_id)
    plan = db.query(Plan).filter_by(event_id=event_id).first()
    pv = db.get(PlanVersion, plan.current_version_id) if plan and plan.current_version_id else None
    report = db.query(Report).filter_by(event_id=event_id).first()
    rv = db.get(ReportVersion, report.current_version_id) if report and report.current_version_id else None
    tasks = db.query(Task).filter_by(plan_id=plan.id, plan_version_id=plan.current_version_id).all() if plan else []
    return ok(dict(
        event_analysis=checked_result(db, "event_analysis", [event_id], "event", event.id, event_content(event)),
        plan_generation=checked_result(db, "plan_generation", [event_id, plan.id] if plan else [event_id],
            "plan_version", pv.id if pv else None, pv.structured_content_json if pv else None),
        task_generation=checked_result(db, "task_generation", [plan.id] if plan else [],
            "task_list", plan.current_version_id if plan and tasks else None, task_content(tasks)),
        report_generation=checked_result(db, "report_generation", [event_id], "report_version",
            rv.id if rv else None, rv.structured_content_json if rv else None),
    ))


@router.get("/{event_id}/execution-summary", response_model=ApiResponse)
def execution_summary(event_id: str, db: Session = Depends(get_db)):
    _get_or_404(db, event_id)
    tasks = db.query(Task).filter(Task.plan.has(event_id=event_id)).all()
    task_ids = [t.id for t in tasks]
    executions = db.query(TaskExecution).filter(TaskExecution.task_id.in_(task_ids)).all()
    latest_by_task = {e.task_id: e for e in executions}

    summary = ExecutionSummary(
        not_started_count=sum(1 for t in tasks if latest_by_task.get(t.id, None) is None
                               or latest_by_task[t.id].status == "not_started"),
        in_progress_count=sum(1 for e in latest_by_task.values() if e.status == "in_progress"),
        incomplete_count=sum(1 for e in latest_by_task.values() if e.status == "incomplete"),
        completed_count=sum(1 for e in latest_by_task.values() if e.status == "completed"),
        cancelled_count=sum(1 for e in latest_by_task.values() if e.status == "cancelled"),
    )
    return ok(summary.model_dump())


def _get_or_404(db: Session, event_id: str) -> Event:
    event = db.get(Event, event_id)
    if not event:
        raise NotFoundError(f"事件不存在: {event_id}")
    return event


def _to_event_out(event: Event) -> EventOut:
    structured = None
    stored = dict(event.structured_data_json or {})
    raw_text = stored.get("raw_text")
    grounding = stored.get("grounding") or []
    try:
        raw = dict(stored)
        raw.pop("raw_text", None)
        raw.pop("grounding", None)
        if raw.get("event_name"):
            structured = EventStructuredData.model_validate(raw)
    except Exception:
        structured = None

    return EventOut(
        id=event.id,
        activity_id=event.activity_id,
        scene_id=event.scene_id,
        event_name=event.event_name,
        event_type=event.event_type,
        occurred_at=event.occurred_at,
        location=event.location,
        risk_level=event.risk_level,
        current_impact=event.current_impact,
        raw_text=raw_text,
        grounding=grounding,
        structured_data=structured,
        status=event.status,
        created_at=event.created_at,
    )
