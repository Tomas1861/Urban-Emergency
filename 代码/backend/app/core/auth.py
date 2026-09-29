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
    if path=='/api/activities' and request.method=='GET': return
    if path.startswith('/api/activities/') and '/preparations' not in path and request.method in ('GET','PUT'):
        require_duty(db,user,request.path_params.get('activity_id'),'coordinator')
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
