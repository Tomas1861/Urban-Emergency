import hashlib
import secrets
import time
from datetime import datetime, timedelta, timezone
from collections import defaultdict, deque
from threading import Lock
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import COOKIE, current_user, hash_password, verify_password, DUTIES
from app.core.response import ok
from app.core.exceptions import BusinessError
from app.models.user import User
from app.models.workspace import LoginSession, WorkspaceSetup, ActivityMember
from app.models.activity import Activity

router=APIRouter(prefix='/api/auth',tags=['auth'])
_attempts=defaultdict(deque)
_attempt_lock=Lock()
class Credentials(BaseModel):
    username: str = Field(min_length=2,max_length=64,pattern=r'^[\w.@-]+$')
    password: str = Field(min_length=5,max_length=128)

def identity(db,user):
    members=db.query(ActivityMember).filter_by(user_id=user.id).all()
    activities=db.query(Activity).all() if user.role=='admin' else db.query(Activity).filter(Activity.id.in_({m.activity_id for m in members})).all()
    return dict(id=user.id,username=user.username,admin=user.role=='admin',activities=[dict(id=a.id,name=a.name,
        duties=list(DUTIES) if user.role=='admin' else sorted({m.duty for m in members if m.activity_id==a.id}),
        job_titles=sorted({m.job_title for m in members if m.activity_id==a.id and m.job_title})) for a in activities])

def login_response(db,user,response):
    token=secrets.token_urlsafe(40)
    db.add(LoginSession(token_hash=hashlib.sha256(token.encode()).hexdigest(),user_id=user.id,expires_at=datetime.now(timezone.utc)+timedelta(hours=12)))
    db.commit()
    response.set_cookie(COOKIE,token,httponly=True,samesite='lax',max_age=43200,path='/api')
    return ok(identity(db,user))

@router.get('/setup-status')
def setup_status(db:Session=Depends(get_db)):
    return ok({'needs_setup':db.get(WorkspaceSetup,1) is None and db.query(User).count()==0})

@router.post('/setup')
def setup(payload:Credentials,request:Request,response:Response,db:Session=Depends(get_db)):
    if request.client.host not in ('127.0.0.1','::1','testclient'):
        raise BusinessError('LOCAL_SETUP_ONLY','首次初始化请在服务器本机完成',status_code=403)
    if db.get(WorkspaceSetup,1) or db.query(User).count():
        raise BusinessError('ALREADY_CONFIGURED','系统已初始化，请登录',status_code=409)
    db.add(WorkspaceSetup(id=1))
    user=User(username=payload.username,password_hash=hash_password(payload.password),role='admin')
    db.add(user)
    try: db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError('ALREADY_CONFIGURED','初始化已完成',status_code=409) from exc
    return login_response(db,user,response)

@router.post('/login')
def login(payload:Credentials,request:Request,response:Response,db:Session=Depends(get_db)):
    key=request.client.host
    with _attempt_lock:
        now=time.monotonic()
        # Bound the in-process limiter; deployment should also rate-limit at the proxy.
        for old in list(_attempts):
            if not _attempts[old] or _attempts[old][-1] < now-300: del _attempts[old]
        attempts=_attempts[key]
        while attempts and attempts[0]<now-300: attempts.popleft()
        if len(attempts)>=15: raise BusinessError('TOO_MANY_ATTEMPTS','尝试过于频繁，请稍后重试',status_code=429)
        attempts.append(now)
    user=db.query(User).filter_by(username=payload.username,status='active').first()
    if not user or not verify_password(payload.password,user.password_hash):
        raise BusinessError('LOGIN_FAILED','账号或密码不正确',status_code=401)
    return login_response(db,user,response)

@router.get('/me')
def me(user=Depends(current_user),db:Session=Depends(get_db)):
    return ok(identity(db,user))

@router.post('/logout')
def logout(request:Request,response:Response,db:Session=Depends(get_db)):
    token=request.cookies.get(COOKIE,'')
    db.query(LoginSession).filter_by(token_hash=hashlib.sha256(token.encode()).hexdigest()).delete()
    db.commit();response.delete_cookie(COOKIE,path='/api')
    return ok({'logged_out':True})
