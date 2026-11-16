"""小智成效：只从已有业务记录统计，不含任何估算值或演示数据。

管理员可看全部；其他人需指定自己是协同调度/审核的活动，只统计该活动。
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import current_user, duties
from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.core.response import ok
from app.models.agent_run import AgentRun
from app.models.assistance import AssistanceRecord
from app.models.audit_log import AuditLog
from app.models.event import Event
from app.models.knowledge import RetrievalRecord
from app.models.plan import Plan, PlanVersion
from app.models.report import Report, ReportVersion
from app.models.task import Task
from app.models.workspace import Experience, PreparationReview, WorkItem

router = APIRouter(prefix="/api/insights", tags=["insights"])

AGENT_LABELS = {
    "event_analysis": "事件分析", "plan_generation": "方案生成", "task_generation": "任务分解",
    "report_generation": "复盘报告", "risk_report_generation": "活动风险报告", "teaching_coach": "教学辅导",
}
GATES = {
    "event.confirm": "事件确认", "plan.approve": "方案批准", "plan.reject": "方案退回", "tasks.confirm": "任务清单确认",
    "task.accept": "任务验收", "task.return": "任务退回补做", "report.approve": "报告批准", "report.reject": "报告退回",
    "preparation.approve": "事前方案批准", "preparation.reject": "事前方案退回",
    "experience.publish": "经验发布", "experience.reject": "经验退回", "experience.revoke": "经验撤回",
}
AUTO_KINDS = {"submission_summary": "验收材料摘要", "photo_linked": "照片关联任务", "activity_change": "活动资料变化整理",
              "site_change": "场地资料变化整理", "document_indexed": "新文档建立索引"}


def _scope(db: Session, activity_id: str):
    """活动范围内所有可能出现在 Agent 运行与审计记录里的对象编号。"""
    events = [e.id for e in db.query(Event).filter_by(activity_id=activity_id)]
    plans = [p for (p,) in db.query(Plan.id).filter(Plan.event_id.in_(events))] if events else []
    reports = [r for (r,) in db.query(Report.id).filter(Report.event_id.in_(events))] if events else []
    ids = {activity_id, *events, *plans, *reports}
    if plans:
        ids |= {v for (v,) in db.query(PlanVersion.id).filter(PlanVersion.plan_id.in_(plans))}
    if reports:
        ids |= {v for (v,) in db.query(ReportVersion.id).filter(ReportVersion.report_id.in_(reports))}
    ids |= {w for (w,) in db.query(WorkItem.id).filter_by(activity_id=activity_id)}
    ids |= {x for (x,) in db.query(Experience.id).filter_by(activity_id=activity_id)}
    ids |= {x for (x,) in db.query(PreparationReview.id).filter_by(activity_id=activity_id)}
    return ids, events


@router.get("/summary")
def summary(activity_id: str | None = Query(default=None), user=Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "admin":
        if not activity_id:
            raise BusinessError("FORBIDDEN", "请指定要查看的活动", status_code=403)
        if not duties(db, user, activity_id) & {"coordinator", "reviewer"}:
            raise BusinessError("FORBIDDEN", "仅协同调度、审核人员可查看小智成效", status_code=403)
    if activity_id:
        ids, event_ids = _scope(db, activity_id)
    else:
        ids, event_ids = None, [e for (e,) in db.query(Event.id)]
    inside = (lambda oid: oid in ids) if ids is not None else (lambda oid: True)

    runs = [r for r in db.query(AgentRun) if inside(r.business_object_id)] if ids is not None else db.query(AgentRun).all()
    agents = []
    actions = {"flag": 0, "repaired": 0, "dropped": 0, "unknown": 0}
    severities = {"info": 0, "warn": 0, "block": 0, "unknown": 0}
    checked_runs = 0
    checked_failed_runs = 0
    for run_type, label in AGENT_LABELS.items():
        rows = [r for r in runs if r.run_type == run_type]
        if not rows:
            continue
        ok_rows = [r for r in rows if r.status == "success"]
        secs = [r.duration_ms / 1000 for r in ok_rows if r.duration_ms]
        agents.append(dict(
            run_type=run_type, label=label, runs=len(rows), success=len(ok_rows), failed=len(rows) - len(ok_rows),
            avg_seconds=round(sum(secs) / len(secs), 1) if secs else None,
            last_at=max(r.created_at for r in rows).isoformat(),
        ))
    for r in runs:
        findings = [f for f in (r.grounding_json or []) if isinstance(f, dict)] if isinstance(r.grounding_json, list) else []
        # Empty historical [] cannot prove that a check ran. New checked-empty runs carry metadata.
        if not findings and not (r.input_json or {}).get('grounding_checked'):
            continue
        checked_runs += 1
        checked_failed_runs += r.status == 'failed'
        for f in findings:
            action = {'repair': 'repaired', 'block': 'flag'}.get(f.get('action'), f.get('action', 'flag'))
            severity = f.get('severity', 'block' if f.get('action') == 'block' else 'warn')
            actions[action if action in actions else 'unknown'] += 1
            severities[severity if severity in severities else 'unknown'] += 1

    logs = db.query(AuditLog).filter(AuditLog.action.in_(list(GATES))).all()
    gates = {}
    for l in logs:
        if inside(l.object_id):
            gates[l.action] = gates.get(l.action, 0) + 1

    tasks = db.query(Task).join(Plan, Task.plan_id == Plan.id).filter(Plan.event_id.in_(event_ids)).count() if event_ids else 0
    works = db.query(WorkItem)
    if activity_id:
        works = works.filter_by(activity_id=activity_id)
    work_status = {}
    adopted = 0
    for w in works:
        work_status[w.status] = work_status.get(w.status, 0) + 1
        adopted += sum(1 for h in (w.history or []) if h.get("action") == "experience_adopted")
    events = db.query(Event).filter(Event.id.in_(event_ids)).all() if event_ids else []
    reports = db.query(Report).filter(Report.event_id.in_(event_ids)).all() if event_ids else []

    exps = db.query(Experience)
    if activity_id:
        exps = exps.filter_by(activity_id=activity_id)
    exp_rows = exps.all()
    exp_status = {}
    for e in exp_rows:
        exp_status[e.status] = exp_status.get(e.status, 0) + 1
    exp_ids = {e.id for e in exp_rows}
    retrievals = []
    for r in db.query(RetrievalRecord).filter(RetrievalRecord.event_id.in_(event_ids)).order_by(RetrievalRecord.created_at) if event_ids else []:
        data = r.result_json or {}
        plans_hit = data.get("related_plans", [])
        retrievals.append(dict(
            event_id=r.event_id, at=r.created_at.isoformat(),
            hits=sum(len(v) for v in data.values() if isinstance(v, list)),
            from_experience=sum(1 for p in plans_hit if p.get("document_id") in exp_ids),
        ))

    auto = {}
    rows = db.query(AssistanceRecord)
    if activity_id:
        rows = rows.filter_by(activity_id=activity_id)
    for a in rows:
        auto[a.kind] = auto.get(a.kind, 0) + 1

    return ok(dict(
        scope=dict(activity_id=activity_id),
        chain=dict(
            events=len(events), events_closed=sum(1 for e in events if e.status in ("EVENT_CLOSED",) or e.status.startswith("REPORT_")),
            tasks=tasks, work_status=work_status, reports=len(reports),
            reports_confirmed=sum(1 for r in reports if r.status == "confirmed"),
            machine_seconds=None,
            timing_note='环节均值属于不同运行样本；尚无同一闭环的配对耗时，不汇总为全链用时或人工节时。',
        ),
        agents=agents,
        grounding=dict(checked_runs=checked_runs, checked_failed_runs=checked_failed_runs,
                       unknown_check_runs=len(runs)-checked_runs, total_findings=sum(actions.values()),
                       actions=actions, severities=severities,
                       repair=actions['repaired'], flag=actions['flag'], block=severities['block'], dropped=actions['dropped']),
        gates=[dict(action=k, label=GATES[k], count=v) for k, v in sorted(gates.items(), key=lambda kv: -kv[1])],
        evolution=dict(experiences=exp_status, retrievals=retrievals, adopted=adopted),
        automation=[dict(kind=k, label=AUTO_KINDS.get(k, k), count=v) for k, v in sorted(auto.items(), key=lambda kv: -kv[1])],
    ))
