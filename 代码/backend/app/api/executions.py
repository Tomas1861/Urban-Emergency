from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError
from app.models.task import Task
from app.models.event import Event
from app.models.workspace import WorkItem
from app.schemas.execution import TaskExecutionUpdate
from app.core.response import ApiResponse

router = APIRouter(prefix="/api/tasks", tags=["executions"])


def _deprecated(db: Session, task_id: str):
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


@router.post("/{task_id}/start", response_model=ApiResponse)
def start_task(task_id: str, db: Session = Depends(get_db)):
    _deprecated(db, task_id)


@router.post("/{task_id}/complete", response_model=ApiResponse)
def complete_task(task_id: str, db: Session = Depends(get_db)):
    _deprecated(db, task_id)


@router.post("/{task_id}/fail", response_model=ApiResponse)
def fail_task(task_id: str, db: Session = Depends(get_db)):
    _deprecated(db, task_id)


@router.post("/{task_id}/cancel", response_model=ApiResponse)
def cancel_task(task_id: str, db: Session = Depends(get_db)):
    _deprecated(db, task_id)


@router.put("/{task_id}/execution", response_model=ApiResponse)
def update_execution(task_id: str, payload: TaskExecutionUpdate, db: Session = Depends(get_db)):
    _deprecated(db, task_id)
