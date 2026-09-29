from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError
from app.core.response import ApiResponse, ok
from app.models.task import TASK_TRANSITIONS, Task, TaskExecution
from app.models.event import Event
from app.models.workspace import WorkItem
from app.schemas.execution import TaskExecutionOut, TaskExecutionUpdate

router = APIRouter(prefix="/api/tasks", tags=["executions"])


def _get_task_and_execution(db: Session, task_id: str) -> tuple[Task, TaskExecution]:
    task = db.get(Task, task_id)
    if not task:
        raise NotFoundError(f"任务不存在: {task_id}")
    if db.query(WorkItem).filter_by(source_task_id=task_id).first():
        raise BusinessError("WORKBENCH_REQUIRED", "此任务已分派到岗位，请通过岗位工作台执行和验收")
    if task.status == "pending_confirm":
        raise BusinessError("TASK_NOT_CONFIRMED", "任务尚未确认，不能执行或填写执行反馈")
    event = db.get(Event, task.plan.event_id)
    if event and event.status in ("EVENT_CLOSED", "REPORT_GENERATING", "REPORT_DRAFTED", "REPORT_CONFIRMED"):
        raise BusinessError("EVENT_CLOSED", "事件已结束，执行记录已冻结")
    raise BusinessError("WORKBENCH_REQUIRED", "请先将任务分派到岗位，由执行人提交证据并经独立验收；旧执行入口已停用", status_code=403)



def _transition(db: Session, task_id: str, target_status: str, **execution_fields) -> TaskExecutionOut:
    task, execution = _get_task_and_execution(db, task_id)
    if target_status == "in_progress":
        if task.plan.status != "confirmed" or task.plan_version_id != task.plan.current_version_id:
            raise BusinessError("STALE_TASK", "任务对应的预案版本不是当前已确认版本，请先核对修订安排")
        completed = {t.task_code for t in db.query(Task).filter_by(plan_id=task.plan_id,
            plan_version_id=task.plan_version_id, status="completed").all()}
        if set(task.dependencies_json or []) - completed:
            raise BusinessError("DEPENDENCY_PENDING", "前置任务尚未完成，不能启动此任务")

    current = execution.status
    allowed = TASK_TRANSITIONS.get(current, set())
    if target_status not in allowed:
        raise BusinessError(
            "INVALID_TRANSITION", f"任务当前状态为 {current}，不允许直接转换为 {target_status}"
        )

    execution.status = target_status
    task.status = target_status
    for field, value in execution_fields.items():
        setattr(execution, field, value)
    db.commit()
    db.refresh(execution)
    return _to_out(execution)


@router.post("/{task_id}/start", response_model=ApiResponse)
def start_task(task_id: str, db: Session = Depends(get_db)):
    out = _transition(db, task_id, "in_progress", actual_start_time=datetime.now(timezone.utc))
    return ok(out.model_dump(mode="json"))


@router.post("/{task_id}/complete", response_model=ApiResponse)
def complete_task(task_id: str, db: Session = Depends(get_db)):
    out = _transition(db, task_id, "completed", actual_end_time=datetime.now(timezone.utc))
    return ok(out.model_dump(mode="json"))


@router.post("/{task_id}/fail", response_model=ApiResponse)
def fail_task(task_id: str, db: Session = Depends(get_db)):
    """对应第四节任务状态中的"未完成"。"""
    out = _transition(db, task_id, "incomplete", actual_end_time=datetime.now(timezone.utc))
    return ok(out.model_dump(mode="json"))


@router.post("/{task_id}/cancel", response_model=ApiResponse)
def cancel_task(task_id: str, db: Session = Depends(get_db)):
    out = _transition(db, task_id, "cancelled")
    return ok(out.model_dump(mode="json"))


@router.put("/{task_id}/execution", response_model=ApiResponse)
def update_execution(task_id: str, payload: TaskExecutionUpdate, db: Session = Depends(get_db)):
    _, execution = _get_task_and_execution(db, task_id)
    updates = payload.model_dump(exclude_none=True, exclude_unset=True)
    if "evidence" in updates:
        execution.evidence_json = updates.pop("evidence")
    for field, value in updates.items():
        setattr(execution, field, value)
    db.commit()
    db.refresh(execution)
    return ok(_to_out(execution).model_dump(mode="json"))


def _to_out(execution: TaskExecution) -> TaskExecutionOut:
    return TaskExecutionOut(
        execution_id=execution.id,
        task_id=execution.task_id,
        status=execution.status,
        actual_start_time=execution.actual_start_time,
        actual_end_time=execution.actual_end_time,
        executor=execution.executor,
        execution_result=execution.execution_result,
        issues=execution.issues,
        temporary_adjustments=execution.temporary_adjustments,
        evidence=execution.evidence_json or [],
        remarks=execution.remarks,
    )
