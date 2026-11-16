import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.report_generator import ReportGeneratorAgent
from app.services.grounding_binding import bind_result
from app.core.database import get_db
from app.core.auth import current_user
from app.core.exceptions import BusinessError, NotFoundError
from app.core.response import ApiResponse, ok
from app.models.event import Event
from app.models.knowledge import KnowledgeDocument
from app.models.plan import Plan, PlanVersion
from app.models.report import Report, ReportVersion
from app.models.task import Task, TaskExecution
from app.models.workspace import WorkEvidence, WorkItem
from app.schemas.plan import PlanStructuredContent
from app.schemas.report import (
    ReportGenerateRequest,
    ReportOut,
    ReportStructuredContent,
    ReportVersionOut,
    RoleStatistics,
    TaskStatistics,
)
from app.services.export_service import ExportService, render_report_markdown
from app.services.version_service import next_report_version_number, validate_report_timeline
from app.services.report_time import database_utc_iso

router = APIRouter(prefix="/api/reports", tags=["reports"])
event_router = APIRouter(prefix="/api/events", tags=["reports"])


def _compute_task_statistics(tasks: list[Task], executions_by_task: dict[str, TaskExecution]) -> TaskStatistics:
    """第七节·3：由代码计算，禁止交给大模型计算。"""
    stats = TaskStatistics(total=len(tasks))
    durations = []
    for task in tasks:
        execution = executions_by_task.get(task.id)
        status = execution.status if execution else "not_started"
        if status == "completed":
            stats.completed += 1
            if execution.actual_start_time and execution.actual_end_time:
                elapsed_minutes = (execution.actual_end_time - execution.actual_start_time).total_seconds() / 60
                durations.append(elapsed_minutes)
                if task.deadline_minutes is not None and elapsed_minutes <= task.deadline_minutes:
                    stats.on_time += 1
                elif task.deadline_minutes is not None:
                    stats.delayed += 1
        elif status == "incomplete":
            stats.incomplete += 1
        elif status == "cancelled":
            stats.cancelled += 1
        if execution and (execution.temporary_adjustments or "").strip():
            stats.with_temporary_adjustment += 1

    if durations:
        stats.actual_response_minutes = sum(durations) / len(durations)
    deadlines = [t.deadline_minutes for t in tasks if t.deadline_minutes is not None]
    if deadlines:
        stats.planned_response_minutes = sum(deadlines) / len(deadlines)
    return stats


def _compute_role_statistics(tasks: list[Task], executions_by_task: dict[str, TaskExecution]) -> list[RoleStatistics]:
    by_role: dict[str, dict[str, int]] = {}
    for task in tasks:
        role_name = task.role.role_name if task.role else task.role_id
        bucket = by_role.setdefault(role_name, {"total": 0, "completed": 0})
        bucket["total"] += 1
        execution = executions_by_task.get(task.id)
        if execution and execution.status == "completed":
            bucket["completed"] += 1

    return [
        RoleStatistics(role_name=name, total=v["total"], completed=v["completed"],
                        completion_rate=(v["completed"] / v["total"]) if v["total"] else 0.0)
        for name, v in by_role.items()
    ]


@event_router.post("/{event_id}/generate-report", response_model=ApiResponse)
def generate_report(event_id: str, payload: ReportGenerateRequest, user=Depends(current_user), db: Session = Depends(get_db)):
    event = db.get(Event, event_id)
    if not event:
        raise NotFoundError(f"事件不存在: {event_id}")
    # REPORT_GENERATING 也允许重新调用：同 plans.generate_plan 的重试放行逻辑。
    if event.status not in ("EVENT_CLOSED", "REPORT_GENERATING"):
        raise BusinessError("INVALID_STATE", "事件需状态为已结束才能生成复盘报告（管理员可另行放开）")

    plan = db.query(Plan).filter(Plan.event_id == event_id).first()
    if not plan or not plan.current_version_id:
        raise BusinessError("NO_CONFIRMED_PLAN", "该事件尚无已确认预案，无法生成复盘报告")
    plan_version = db.get(PlanVersion, plan.current_version_id)
    plan_content = PlanStructuredContent.model_validate(plan_version.structured_content_json)

    tasks = db.query(Task).filter(Task.plan_id == plan.id).all()
    executions = db.query(TaskExecution).filter(TaskExecution.task_id.in_([t.id for t in tasks])).all()
    executions_by_task = {e.task_id: e for e in executions}

    task_statistics = _compute_task_statistics(tasks, executions_by_task)
    role_statistics = _compute_role_statistics(tasks, executions_by_task)

    works = {w.source_task_id: w for w in db.query(WorkItem).filter(WorkItem.source_task_id.in_([t.id for t in tasks]))}

    def _execution_record(task: Task) -> dict:
        execution = executions_by_task.get(task.id)
        work = works.get(task.id)
        record = {
            "task_code": task.task_code,
            "task_name": task.task_name,
            "role": task.role.role_name if task.role else task.role_id,
            "actual_start_time": database_utc_iso(execution.actual_start_time) if execution else None,
            "actual_end_time": database_utc_iso(execution.actual_end_time) if execution else None,
        }
        if work:
            record.update(
                executor_result=work.result,
                work_status=work.status,
                evidence_photo_count=db.query(WorkEvidence).filter_by(work_id=work.id).count(),
                # 提交、验收、退回、异常的原话——报告里"有效做法/问题"要以此为依据
                process=[{"action": h.get("action"), "at": h.get("at"), "note": h.get("note", "")}
                         for h in work.history if h.get("action") in ("submit", "accept", "return", "exception", "resolve", "cancel")],
            )
        return record

    version_history = [
        {"version": v.version_number, "source": v.source_type, "note": v.change_summary, "at": database_utc_iso(v.created_at)}
        for v in db.query(PlanVersion).filter(PlanVersion.plan_id == plan.id).order_by(PlanVersion.version_number)
    ]

    report = db.query(Report).filter(Report.event_id == event_id).first()
    agent = ReportGeneratorAgent(db)
    structured_report = agent.generate(
        event_id=event_id,
        event_json=str(event.structured_data_json),
        plan_json=plan_content.model_dump_json(),
        tasks_json=json.dumps([_execution_record(t) for t in tasks], ensure_ascii=False),
        task_statistics=task_statistics,
        role_statistics_json=str([r.model_dump() for r in role_statistics]),
        version_history_json=json.dumps(version_history, ensure_ascii=False),
        similar_cases_json="[]",
        supplementary_notes=payload.supplementary_notes or "",
    )
    structured_report.role_statistics = role_statistics

    # 第七节·防御性校验：timeline 不是系统计算的数字，但仍需剔除超出事件真实窗口的编造时间点。
    # 窗口起点取"事件录入时间"和"事件自身发生时间"中较早者：事件发生时刻（来自原文）本身就是合法的时间线起点，
    # 它常常早于录入时间；此前一律按录入时间截断，会把这一条正确的起点当成编造剔除。
    window_start = event.created_at if event.created_at.tzinfo else event.created_at.replace(tzinfo=timezone.utc)
    if event.occurred_at:
        occurred = event.occurred_at if event.occurred_at.tzinfo else event.occurred_at.replace(tzinfo=timezone(timedelta(hours=8)))
        window_start = min(window_start, occurred)
    structured_report.timeline, dropped_timeline_entries = validate_report_timeline(
        structured_report.timeline, window_start=window_start, window_end=datetime.now(timezone.utc)
    )
    if dropped_timeline_entries:
        structured_report.problems.append(
            f"系统已剔除 {dropped_timeline_entries} 条超出事件时间窗口的条目，请核对来源与时区后补充；未标时区的报告时间按北京时间处理"
        )

    if not report:
        report=Report(event_id=event_id,status='generating');db.add(report);db.flush()
    version = ReportVersion(
        created_by=user.id,
        report_id=report.id,
        version_number=next_report_version_number(db, report.id),
        structured_content_json=structured_report.model_dump(mode="json"),
        markdown_content=render_report_markdown(structured_report),
        statistics_json=task_statistics.model_dump(mode="json"),
        change_summary="AI 完整生成",
    )
    db.add(version)
    db.flush()

    bind_result(db, agent, "report_version", version.id, version.structured_content_json)
    report.title = structured_report.report_title
    report.current_version_id = version.id
    report.status = "draft"
    event.status = "REPORT_DRAFTED"
    db.commit()
    db.refresh(version)
    return ok(ReportVersionOut.model_validate(_version_out(version)).model_dump(mode="json"))


@router.get("", response_model=ApiResponse)
def find_report_by_event(event_id: str, db: Session = Depends(get_db)):
    """同 plans.find_plan_by_event：第十节未给出按事件查复盘报告的路径，这里补一个最小实现。"""
    report = db.query(Report).filter(Report.event_id == event_id).first()
    return ok(ReportOut.model_validate(report).model_dump(mode="json") if report else None)


@router.get("/{report_id}", response_model=ApiResponse)
def get_report(report_id: str, db: Session = Depends(get_db)):
    report = _get_or_404(db, report_id)
    return ok(ReportOut.model_validate(report).model_dump(mode="json"))


@router.get("/{report_id}/versions", response_model=ApiResponse)
def list_versions(report_id: str, db: Session = Depends(get_db)):
    _get_or_404(db, report_id)
    versions = db.query(ReportVersion).filter(ReportVersion.report_id == report_id).order_by(ReportVersion.version_number).all()
    return ok([ReportVersionOut.model_validate(_version_out(v)).model_dump(mode="json") for v in versions])


@router.post("/{report_id}/versions", response_model=ApiResponse)
def save_manual_version(report_id: str, content: ReportStructuredContent, change_summary: str = "", expected_version_id: str | None = None, user=Depends(current_user), db: Session = Depends(get_db)):
    report = _get_or_404(db, report_id)
    from app.api.plans import require_head
    require_head(report,expected_version_id)
    # Statistics are facts, not editable prose, including manual versions.
    plan=db.query(Plan).filter_by(event_id=report.event_id).first()
    tasks=db.query(Task).filter_by(plan_id=plan.id).all() if plan else []
    executions={x.task_id:x for x in db.query(TaskExecution).filter(TaskExecution.task_id.in_([t.id for t in tasks]))}
    content.task_statistics=_compute_task_statistics(tasks,executions)
    content.role_statistics=_compute_role_statistics(tasks,executions)
    version = ReportVersion(
        created_by=user.id,
        report_id=report_id,
        version_number=next_report_version_number(db, report_id),
        structured_content_json=content.model_dump(mode="json"),
        markdown_content=render_report_markdown(content),
        statistics_json=content.task_statistics.model_dump(mode="json"),
        change_summary=change_summary,
    )
    db.add(version)
    db.flush()
    report.title = content.report_title
    report.current_version_id = version.id
    report.status = "revising"
    report.confirmed_by = None
    report.confirmed_at = None
    db.commit()
    db.refresh(version)
    return ok(ReportVersionOut.model_validate(_version_out(version)).model_dump(mode="json"))


@router.post("/{report_id}/confirm", response_model=ApiResponse)
def confirm_report(report_id: str, confirmed_by: str | None = None, db: Session = Depends(get_db)):
    report = _get_or_404(db, report_id)
    raise BusinessError("REVIEW_REQUIRED", "请由另一位审核人员在岗位工作台审核当前版本，旧确认入口已停用", status_code=403)


@router.post("/{report_id}/save-as-case", response_model=ApiResponse)
def save_as_case(report_id: str, db: Session = Depends(get_db)):
    raise BusinessError("AGENT_REVIEW_REQUIRED", "经验由已验收任务自动提炼，并由经验审核员发布；不再允许报告直接写入可用案例", status_code=403)


@router.get("/{report_id}/export")
def export_report(report_id: str, format: str = "docx", db: Session = Depends(get_db)):
    if format not in ("docx", "pdf"):
        raise BusinessError("INVALID_FORMAT", "导出格式仅支持 docx 或 pdf")
    report = _get_or_404(db, report_id)
    if not report.current_version_id:
        raise BusinessError("NO_CURRENT_VERSION", "复盘报告尚无当前版本，无法导出")
    version = db.get(ReportVersion, report.current_version_id)

    export_service = ExportService()
    title = report.title or "复盘报告"
    # Re-render the selected immutable structured version, including legacy versions whose
    # stored Markdown omitted sections. Export never edits or approves that version.
    content = render_report_markdown(ReportStructuredContent.model_validate(version.structured_content_json)) if version.structured_content_json else (version.markdown_content or '')
    state = {'confirmed':'已审核确认','archived':'已归档','draft':'待审核初稿','revising':'修订中','generating':'生成中','pending':'待生成'}.get(report.status, report.status)
    reviewer = report.confirmed_by if report.status in ('confirmed','archived') and report.confirmed_by else '尚未审核确认'
    content = f'报告编号：{report.id}\n版本：V{version.version_number}（{version.id}）\n状态：{state}\n审核人编号：{reviewer}\n\n'+content
    if format == "pdf":
        file_path = export_service.export_markdown_to_pdf(title=title, markdown_content=content)
    else:
        file_path = export_service.export_markdown_to_docx(title=title, markdown_content=content)
    return FileResponse(file_path, filename=f"{report.title or 'report'}.{format}")


def _get_or_404(db: Session, report_id: str) -> Report:
    report = db.get(Report, report_id)
    if not report:
        raise NotFoundError(f"复盘报告不存在: {report_id}")
    return report


def _version_out(version: ReportVersion) -> dict:
    return {
        "id": version.id,
        "report_id": version.report_id,
        "version_number": version.version_number,
        "structured_content": version.structured_content_json or None,
        "markdown_content": version.markdown_content,
        "statistics": version.statistics_json or None,
        "change_summary": version.change_summary,
    }
