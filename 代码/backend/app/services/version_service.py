"""版本管理与基础校验服务。

- 预案/复盘报告版本规则（第四节·7）：完整重新生成/保存新版本/局部重新生成确认/最终确认 均产生新版本。
- 岗位任务基础校验（第五节·7）：MVP 仅做轻量规则校验，不做优化求解；
  存在严重问题时不允许确认任务清单（由调用方在校验结果非空时拒绝确认）。
"""
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.plan import PlanVersion
from app.models.report import ReportVersion
from app.schemas.report import TimelineEntry
from app.services.report_time import parse_report_time
from app.schemas.task import VAGUE_ACTION_KEYWORDS, TaskItem, TaskValidationIssue


def next_plan_version_number(db: Session, plan_id: str) -> int:
    current_max = db.query(func.max(PlanVersion.version_number)).filter(PlanVersion.plan_id == plan_id).scalar()
    return (current_max or 0) + 1


def next_report_version_number(db: Session, report_id: str) -> int:
    current_max = (
        db.query(func.max(ReportVersion.version_number)).filter(ReportVersion.report_id == report_id).scalar()
    )
    return (current_max or 0) + 1


def validate_task_list(
    tasks: list[TaskItem], *, known_role_ids: set[str], known_phase_codes: set[str] | None = None
) -> list[TaskValidationIssue]:
    """第五节·7 基础校验，返回问题列表；调用方在列表非空时应拒绝确认任务清单。"""
    issues: list[TaskValidationIssue] = []
    seen_ids: set[str] = set()

    for task in tasks:
        if not task.role_id:
            issues.append(TaskValidationIssue(task_id=task.task_id, rule="missing_role", message="任务缺少责任岗位"))
        elif task.role_id not in known_role_ids:
            issues.append(
                TaskValidationIssue(
                    task_id=task.task_id, rule="unknown_role", message=f"任务引用了不存在的岗位: {task.role_id}"
                )
            )

        if not task.completion_criteria.strip():
            issues.append(
                TaskValidationIssue(task_id=task.task_id, rule="missing_completion_criteria", message="任务缺少完成标准")
            )

        if not task.phase_code:
            issues.append(TaskValidationIssue(task_id=task.task_id, rule="missing_phase", message="任务缺少处置阶段"))
        elif known_phase_codes is not None and task.phase_code not in known_phase_codes:
            issues.append(
                TaskValidationIssue(
                    task_id=task.task_id, rule="unknown_phase", message=f"任务引用了预案中不存在的处置阶段: {task.phase_code}"
                )
            )

        if task.task_id in task.dependencies:
            issues.append(TaskValidationIssue(task_id=task.task_id, rule="self_dependency", message="任务依赖了自身"))

        if not task.action.strip() or not task.task_name.strip():
            issues.append(TaskValidationIssue(task_id=task.task_id, rule="empty_content", message="任务名称或动作内容为空"))

        if task.task_id in seen_ids:
            issues.append(TaskValidationIssue(task_id=task.task_id, rule="duplicate_id", message="任务ID重复"))
        seen_ids.add(task.task_id)

    ids = {task.task_id for task in tasks}
    for task in tasks:
        for dep in task.dependencies:
            if dep != task.task_id and dep not in ids:
                issues.append(TaskValidationIssue(task_id=task.task_id, rule="unknown_dependency", message=f"任务依赖了清单里不存在的任务: {dep}"))
    # 依赖成环时，环里的任务都在等对方先完成，谁也无法开始；用拓扑排序找出这些任务。
    remaining = {task.task_id: {d for d in task.dependencies if d in ids and d != task.task_id} for task in tasks}
    while True:
        ready = [tid for tid, deps in remaining.items() if not deps]
        if not ready:
            break
        for tid in ready:
            del remaining[tid]
        for deps in remaining.values():
            deps.difference_update(ready)
    for tid in remaining:
        issues.append(TaskValidationIssue(task_id=tid, rule="dependency_cycle", message="任务处在循环依赖中，永远无法开始"))

    return issues


def detect_vague_actions(tasks: list[TaskItem]) -> list[dict]:
    """第五节·3：模糊表达仅作生成后提醒，不拦截确认（设计见 schemas/task.py 的 VAGUE_ACTION_KEYWORDS）。"""
    warnings = []
    for task in tasks:
        text = f"{task.action} {task.completion_criteria} {task.exception_action}"
        hits = [kw for kw in VAGUE_ACTION_KEYWORDS if kw in text]
        if hits:
            warnings.append({"task_id": task.task_id, "keywords": hits})
    return warnings


def validate_report_timeline(
    timeline: list[TimelineEntry], *, window_start: datetime, window_end: datetime
) -> tuple[list[TimelineEntry], int]:
    """第七节·防御性校验：复盘报告由大模型生成，时间线不属于"由代码计算"的统计数字，
    但仍需防止模型编造真实事件窗口之外的时间点。只有能解析为绝对时间的条目才会被核对，
    无法解析（例如仅描述相对顺序的叙述性文字）的条目保留不动，避免误删正常内容。
    返回 (保留的条目, 被剔除的条目数)。
    """
    if window_start.tzinfo is None:
        window_start = window_start.replace(tzinfo=timezone.utc)
    if window_end.tzinfo is None:
        window_end = window_end.replace(tzinfo=timezone.utc)

    kept: list[TimelineEntry] = []
    dropped = 0
    for entry in timeline:
        parsed = parse_report_time(entry.time)
        if parsed is None:
            kept.append(entry)
            continue
        if window_start <= parsed <= window_end:
            kept.append(entry)
        else:
            dropped += 1
    return kept, dropped
