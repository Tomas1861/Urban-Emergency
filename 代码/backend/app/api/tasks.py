from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.task_generator import TaskGeneratorAgent
from app.services.grounding_binding import bind_result, task_content
from app.core.auth import current_user
from app.core.database import get_db
from app.core.exceptions import BusinessError, NotFoundError, ValidationFailedError
from app.core.response import ApiResponse, ok
from app.models.activity import Role
from app.models.audit_log import AuditLog
from app.models.plan import Plan, PlanVersion
from app.models.task import Task
from app.models.event import Event
from app.schemas.plan import PlanStructuredContent
from app.schemas.task import TaskGenerateRequest, TaskItem, TaskOut, TaskUpdate
from app.services.version_service import detect_vague_actions, validate_task_list

router = APIRouter(tags=["tasks"])

plan_router = APIRouter(prefix="/api/plans", tags=["tasks"])


def require_open_plan(db, plan, defer=False):
    event = db.get(Event, plan.event_id)
    if event and (event.status == "EVENT_CLOSED" or event.status.startswith("REPORT_")):
        raise BusinessError("EVENT_CLOSED", "事件已结束，任务清单已冻结")
    if not defer:
        if event:event.revision += 1
        plan.revision += 1


def record_task_edit(db, user, plan, action, task_ids):
    db.add(AuditLog(user_id=user.id, action=action, object_type="plans", object_id=plan.id,
                    after_json={"plan_version_id": plan.current_version_id, "task_ids": task_ids}))


def require_independent_task_review(db, user, plan, tasks):
    logs = db.query(AuditLog).filter(AuditLog.object_type == "plans", AuditLog.object_id == plan.id,
        AuditLog.action.in_(["tasks.generate", "tasks.create", "tasks.update", "tasks.delete"])).all()
    scoped = [r for r in logs if (r.after_json or {}).get("plan_version_id") == plan.current_version_id]
    # Old unbound generation records cannot establish provenance, but must still prevent known self-review.
    legacy = [r for r in logs if not (r.after_json or {}).get("plan_version_id")]
    authors = {r.user_id for r in scoped if r.user_id}
    if user.id in authors or any(r.user_id == user.id for r in legacy):
        raise BusinessError("SELF_REVIEW", "当前清单的生成、增改或删除参与人不能审核自己的清单，请交另一位审核人员", status_code=403)
    covered = {tid for r in scoped if r.user_id for tid in (r.after_json or {}).get("task_ids", [])}
    if any(t.id not in covered for t in tasks):
        raise BusinessError("TASK_AUTHOR_UNKNOWN", "部分历史任务缺少编制身份，请由编制人员逐项核对保存或重新生成，再交独立审核", status_code=409)


@plan_router.post("/{plan_id}/generate-tasks", response_model=ApiResponse)
def generate_tasks(plan_id: str, payload: TaskGenerateRequest, db: Session = Depends(get_db), user=Depends(current_user)):
    plan = db.get(Plan, plan_id)
    if not plan:
        raise NotFoundError(f"预案不存在: {plan_id}")
    require_open_plan(db, plan, defer=True)
    if plan.status != "confirmed":
        raise BusinessError("INVALID_STATE", "只有状态为已确认的预案才能生成岗位任务清单")
    if db.query(Task).filter(Task.plan_id == plan_id, Task.plan_version_id == plan.current_version_id,
                             Task.status != "pending_confirm").first():
        raise BusinessError("TASKS_ALREADY_CONFIRMED", "当前版本的任务已确认，请修订预案形成新版本后再编制任务")

    current_version = db.get(PlanVersion, plan.current_version_id)
    plan_content = PlanStructuredContent.model_validate(current_version.structured_content_json)

    roles = db.query(Role).filter(Role.status == "active").all()
    role_by_name = {r.role_name: r for r in roles}
    roles_json = str([r.role_name for r in roles])
    role_responsibility_json = str([{"role_name": r.role_name, "responsibility": r.responsibility_text} for r in roles])

    agent = TaskGeneratorAgent(db)
    generation = agent.generate(
        plan_id=plan_id,
        plan=plan_content,
        roles_json=roles_json,
        role_responsibility_json=role_responsibility_json,
        supplementary_requirements=payload.supplementary_requirements or "",
        role_names=set(role_by_name),
    )

    require_open_plan(db,plan)
    db.flush()
    # 清空旧的待确认任务，写入新一轮生成结果（MVP 简化：不保留历史任务版本）
    db.query(Task).filter(Task.plan_id == plan_id, Task.plan_version_id == plan.current_version_id,
                          Task.status == "pending_confirm").delete()

    created: list[Task] = []
    for idx, item in enumerate(generation.tasks):
        role = role_by_name.get(item.role_name)
        task = Task(
            plan_id=plan_id,
            plan_version_id=plan.current_version_id,
            task_code=item.task_id,
            task_name=item.task_name,
            role_id=role.id if role else item.role_id,
            phase_code=item.phase_code,
            location=item.location,
            action_text=item.action,
            trigger_condition=item.trigger_condition,
            planned_start_offset=item.planned_start_offset_minutes,
            deadline_minutes=item.deadline_minutes,
            required_people=item.required_people,
            required_resources_json=item.required_resources,
            collaborating_roles_json=item.collaborating_roles,
            dependencies_json=item.dependencies,
            completion_criteria=item.completion_criteria,
            feedback_requirement=item.feedback_requirement,
            exception_action=item.exception_action,
            source_plan_section=item.source_plan_section,
            sort_order=idx,
            status="pending_confirm",
        )
        db.add(task)
        created.append(task)

    db.flush()
    record_task_edit(db, user, plan, "tasks.generate", [t.id for t in created])
    bind_result(db, agent, "task_list", plan.current_version_id, task_content(created))
    db.commit()
    warnings = detect_vague_actions(generation.tasks)
    known_ids = {r.id for r in roles}
    unmatched_role_tasks = [t.task_code for t in created if t.role_id not in known_ids]
    return ok({
        "tasks": [TaskOut.model_validate(t).model_dump(mode="json") for t in created],
        "warnings": warnings,
        "unmatched_role_tasks": unmatched_role_tasks,
        "grounding": agent.grounding,
    })


@plan_router.get("/{plan_id}/tasks", response_model=ApiResponse)
def list_plan_tasks(plan_id: str, db: Session = Depends(get_db)):
    tasks = db.query(Task).filter(Task.plan_id == plan_id).order_by(Task.sort_order).all()
    return ok([TaskOut.model_validate(t).model_dump(mode="json") for t in tasks])


@plan_router.post("/{plan_id}/confirm-tasks", response_model=ApiResponse)
def confirm_tasks(plan_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    """第五节·7 基础校验：存在严重问题时不允许确认任务清单。"""
    plan = db.get(Plan, plan_id)
    if not plan:
        raise NotFoundError(f"预案不存在: {plan_id}")
    require_open_plan(db, plan)

    if plan.status != "confirmed":
        raise BusinessError("INVALID_STATE", "请先确认当前预案版本")
    tasks = db.query(Task).filter(Task.plan_id == plan_id, Task.plan_version_id == plan.current_version_id).all()
    if not tasks:
        raise BusinessError("NO_TASKS", "该预案尚无岗位任务，无法确认")
    if not any(t.status == "pending_confirm" for t in tasks):
        return ok({"plan_id": plan_id, "confirmed_task_count": 0})
    require_independent_task_review(db, user, plan, tasks)

    known_role_ids = {r.id for r in db.query(Role).all()}
    current_version = db.get(PlanVersion, plan.current_version_id)
    known_phase_codes = None
    if current_version.structured_content_json:
        plan_content = PlanStructuredContent.model_validate(current_version.structured_content_json)
        known_phase_codes = {p.phase_code for p in plan_content.phases}
    task_items = [_task_to_item(t) for t in tasks]
    issues = validate_task_list(task_items, known_role_ids=known_role_ids, known_phase_codes=known_phase_codes)
    if issues:
        raise ValidationFailedError("任务清单存在严重问题，无法确认", [f"{i.task_id}: {i.message}" for i in issues])

    plan.revision += 1
    db.flush()
    changed = 0
    for task in tasks:
        if task.status == "pending_confirm":
            task.status = "not_started"
            changed += 1
    db.add(AuditLog(user_id=user.id, action="tasks.confirm", object_type="plans", object_id=plan_id))
    db.commit()
    return ok({"plan_id": plan_id, "confirmed_task_count": changed})


@router.post("/api/tasks", response_model=ApiResponse)
def create_task(plan_id: str, item: TaskItem, db: Session = Depends(get_db), user=Depends(current_user)):
    plan = db.get(Plan, plan_id)
    if not plan:
        raise NotFoundError(f"预案不存在: {plan_id}")
    require_open_plan(db, plan)
    if plan.status != "confirmed" or not plan.current_version_id:
        raise BusinessError("INVALID_STATE", "请先确认当前预案版本再编制任务")
    role = db.query(Role).filter(Role.role_name == item.role_name).first()
    task = Task(
        plan_id=plan_id,
        plan_version_id=plan.current_version_id,
        task_code=item.task_id,
        task_name=item.task_name,
        role_id=role.id if role else item.role_id,
        phase_code=item.phase_code,
        location=item.location,
        action_text=item.action,
        trigger_condition=item.trigger_condition,
        planned_start_offset=item.planned_start_offset_minutes,
        deadline_minutes=item.deadline_minutes,
        required_people=item.required_people,
        required_resources_json=item.required_resources,
        collaborating_roles_json=item.collaborating_roles,
        dependencies_json=item.dependencies,
        completion_criteria=item.completion_criteria,
        feedback_requirement=item.feedback_requirement,
        exception_action=item.exception_action,
        source_plan_section=item.source_plan_section,
        status="pending_confirm",
    )
    db.add(task)
    db.flush()
    record_task_edit(db, user, plan, "tasks.create", [task.id])
    db.commit()
    db.refresh(task)
    return ok(TaskOut.model_validate(task).model_dump(mode="json"))


@router.put("/api/tasks/{task_id}", response_model=ApiResponse)
def update_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db), user=Depends(current_user)):
    task = db.get(Task, task_id)
    if not task:
        raise NotFoundError(f"任务不存在: {task_id}")
    require_open_plan(db, task.plan)
    if task.status != "pending_confirm":
        raise BusinessError("TASK_LOCKED", "已确认任务不可直接改写，请修订预案后生成新任务")

    updates = payload.model_dump(exclude_none=True)
    if "action" in updates:
        task.action_text = updates.pop("action")
    if "required_resources" in updates:
        task.required_resources_json = updates.pop("required_resources")
    if "dependencies" in updates:
        task.dependencies_json = updates.pop("dependencies")
    for field, value in updates.items():
        setattr(task, field, value)

    record_task_edit(db, user, task.plan, "tasks.update", [task.id])
    db.commit()
    db.refresh(task)
    return ok(TaskOut.model_validate(task).model_dump(mode="json"))


@router.delete("/api/tasks/{task_id}", response_model=ApiResponse)
def delete_task(task_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    task = db.get(Task, task_id)
    if not task:
        raise NotFoundError(f"任务不存在: {task_id}")
    require_open_plan(db, task.plan)
    if task.status != "pending_confirm":
        raise BusinessError("TASK_LOCKED", "已确认任务不可删除，请使用取消任务并保留执行记录")
    record_task_edit(db, user, task.plan, "tasks.delete", [task.id])
    db.delete(task)
    db.commit()
    return ok({"id": task_id, "deleted": True})


def _task_to_item(task: Task) -> TaskItem:
    return TaskItem(
        task_id=task.task_code,
        task_name=task.task_name,
        role_id=task.role_id,
        role_name=task.role.role_name if task.role else "",
        phase_code=task.phase_code or "",
        location=task.location or "",
        action=task.action_text,
        trigger_condition=task.trigger_condition or "",
        planned_start_offset_minutes=task.planned_start_offset or 0,
        deadline_minutes=task.deadline_minutes or 0,
        required_people=task.required_people or 0,
        required_resources=task.required_resources_json or [],
        collaborating_roles=task.collaborating_roles_json or [],
        dependencies=task.dependencies_json or [],
        completion_criteria=task.completion_criteria,
        feedback_requirement=task.feedback_requirement or "",
        exception_action=task.exception_action or "",
        source_plan_section=task.source_plan_section,
    )
