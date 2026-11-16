import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.models.user import User
from app.models.workspace import LoginSession, ActivityMember

DUTIES = {'executor':'现场执行', 'coordinator':'协同调度', 'reviewer':'审核批准', 'knowledge':'经验管理'}
COOKIE = 'fuxing_session'

def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return f'scrypt${salt}${digest}'

def verify_password(password, encoded):
    try:
        algorithm, salt, digest = encoded.split('$')
        return algorithm == 'scrypt' and hmac.compare_digest(digest, hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex())
    except (ValueError, TypeError):
        return False

def current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE, '')
    session = db.get(LoginSession, hashlib.sha256(token.encode()).hexdigest()) if token else None
    if not session or session.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise BusinessError('LOGIN_REQUIRED', '请先登录复兴小智', status_code=401)
    user = db.get(User, session.user_id)
    if not user or user.status != 'active':
        raise BusinessError('LOGIN_REQUIRED', '账号已停用，请联系管理员', status_code=401)
    db.info["request_method"]=request.method
    db.info["actor_id"]=user.id
    return user

def duties(db, user, activity_id):
    if user.role == 'admin': return set(DUTIES)
    from app.services.teaching import scope_duties
    normal={m.duty for m in db.query(ActivityMember).filter_by(user_id=user.id, activity_id=activity_id).all()}
    return scope_duties(db,user,activity_id,normal)

def require_duty(db, user, activity_id, *allowed):
    from app.services.teaching import writable
    writable(db,user,activity_id)
    if not duties(db,user,activity_id).intersection(allowed):
        raise BusinessError('FORBIDDEN', '无权操作该活动或事项', status_code=403)

def require_admin(user):
    if user.role != 'admin':
        raise BusinessError('FORBIDDEN', '仅管理员可管理账号与授权', status_code=403)

def _event_activity(db, event_id):
    from app.models.event import Event
    event = db.get(Event, event_id) if event_id else None
    return event.activity_id if event else None

def _plan_activity(db, plan_id):
    from app.models.plan import Plan
    plan = db.get(Plan, plan_id) if plan_id else None
    return _event_activity(db, plan.event_id) if plan else None

def _task_activity(db, task_id):
    from app.models.task import Task
    task = db.get(Task, task_id) if task_id else None
    return _plan_activity(db, task.plan_id) if task else None

def _report_activity(db, report_id):
    from app.models.report import Report
    report = db.get(Report, report_id) if report_id else None
    return _event_activity(db, report.event_id) if report else None

def _require_incident_duty(db, user, activity_id, *allowed):
    from app.services.teaching import session_for
    # The legacy incident workflow is not part of the six-seat classroom.
    if user.role in ('teacher', 'student') or session_for(db, activity_id):
        raise BusinessError('FORBIDDEN', '教学活动请使用课堂岗位流程', status_code=403)
    require_duty(db, user, activity_id, *allowed)

async def legacy_access(request: Request, user=Depends(current_user), db: Session=Depends(get_db)):
    """Protect older business routes as well as the new workbench; never trust hidden menus."""
    path=request.url.path
    if '/preparations' in path and request.method=='POST' and (await request.json()).get('confirmed'):
        raise BusinessError('REVIEW_REQUIRED','请提交到审核台，由另一名审核人确认方案',status_code=403)
    if user.role=='admin':
        if request.path_params.get('activity_id'):
            from app.services.teaching import writable
            writable(db,user,request.path_params['activity_id'])
        return
    params = request.path_params
    read = request.method in ('GET', 'HEAD')
    activity_id = None
    incident = path.split('/')[2] in ('events', 'plans', 'tasks', 'reports') if path.startswith('/api/') else False
    if incident:
        # Disabled execution routes stay administrator-only, including their PUT route.
        if path.startswith('/api/tasks/') and path.rsplit('/', 1)[-1] in ('start', 'complete', 'fail', 'cancel', 'execution'):
            require_admin(user)
        if params.get('event_id'):
            activity_id = _event_activity(db, params['event_id'])
        elif params.get('plan_id'):
            activity_id = _plan_activity(db, params['plan_id'])
        elif params.get('task_id'):
            activity_id = _task_activity(db, params['task_id'])
        elif params.get('report_id'):
            activity_id = _report_activity(db, params['report_id'])
        elif path == '/api/events':
            activity_id = request.query_params.get('activity_id') if read else (await request.json()).get('activity_id')
        elif path in ('/api/plans', '/api/reports'):
            activity_id = _event_activity(db, request.query_params.get('event_id'))
        elif path == '/api/tasks':
            activity_id = _plan_activity(db, request.query_params.get('plan_id'))
        # No unscoped listing and no caller-supplied scope overriding an object's owner.
        if not activity_id:
            raise BusinessError('FORBIDDEN', '请指定已授权的活动或业务对象', status_code=403)
        allowed = ('coordinator', 'reviewer') if read else (('reviewer',) if path.endswith(('/confirm', '/confirm-tasks')) else ('coordinator',))
        _require_incident_duty(db, user, activity_id, *allowed)
        return
    # Forms need the shared professional role catalog; mutations remain admin-only.
    if path == '/api/roles' and read:
        event_id = request.query_params.get('event_id')
        activity_id = _event_activity(db, event_id) if event_id else request.query_params.get('activity_id')
        if activity_id:
            _require_incident_duty(db, user, activity_id, 'coordinator', 'reviewer')
            return
    if path=='/api/activities' and request.method=='GET': return
    if path.startswith('/api/activities/') and '/preparations' not in path and request.method in ('GET','PUT'):
        # 读取口径和 activity_center.py 的 authorized() 对齐：reviewer 也能看活动详情，
        # 但只有 coordinator 能改——读权限不能顺带给出写权限。
        require_duty(db,user,request.path_params.get('activity_id'),*(('coordinator','reviewer') if request.method=='GET' else ('coordinator',)))
        return
    if path.startswith('/api/risk-reports/'):
        data=await request.json()
        require_duty(db,user,data.get('activity_id'), 'coordinator')
        return
    if '/preparations' in path:
        activity_id=request.path_params.get('activity_id')
        require_duty(db,user,activity_id,'coordinator','reviewer')
        if request.method!='GET':
            data=await request.json()
            require_duty(db,user,activity_id, 'reviewer' if data.get('confirmed') else 'coordinator')
        return
    raise BusinessError('FORBIDDEN', '请通过岗位工作台处理已授权事项；后台管理仅限管理员', status_code=403)
