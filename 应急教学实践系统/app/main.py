import asyncio
import hashlib
import json
import os
import secrets
import sqlite3
import tempfile
from pathlib import Path

from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles

from .core import (db_context, initialize, transaction, current_user, require_roles,
    verify_password, password_hash, public_user, fail, new_id, audit, now, nonempty, connect, prune_requests)

ROOT=Path(__file__).resolve().parents[1]

def create_app(db_path=None, seed=True):
    app=FastAPI(title='应急案例教研',version='1.0.0')
    app.state.db_path=str(db_path or os.getenv('TEACHING_DB',ROOT/'data'/'teaching.sqlite3'))
    initialize(app.state.db_path)
    token=db_context.set(app.state.db_path)
    try:
        if seed:
            from .seed import seed_demo
            seed_demo()
    finally:
        db_context.reset(token)
    app.state.request_locks={}
    app.state.login_attempts={}

    @app.middleware('http')
    async def context_and_idempotency(request, call_next):
        ctx=db_context.set(app.state.db_path)
        try:
            length=int(request.headers.get('content-length','0'))
            if length>12*1024*1024:
                return JSONResponse({'detail':'单次请求不得超过12MB'},413)
            key=request.headers.get('idempotency-key')
            if key and request.method in ('POST','PUT','PATCH') and request.url.path.startswith('/api/') and request.url.path!='/api/auth/login':
                if len(key)>200:
                    return JSONResponse({'detail':'请求标识过长'},422)
                try:
                    user=current_user(request)
                except Exception as e:
                    return JSONResponse({'detail':getattr(e,'detail','请先登录')},getattr(e,'status_code',401))
                raw=await request.body()
                digest=hashlib.sha256(raw).hexdigest()
                lookup=(user['id'],request.url.path,key)
                if len(app.state.request_locks)>2000:
                    app.state.request_locks={k:v for k,v in app.state.request_locks.items() if v.locked()}
                lock=app.state.request_locks.setdefault(lookup,asyncio.Lock())
                async with lock:
                    with connect() as c:
                        previous=c.execute('SELECT * FROM requests WHERE user_id=? AND path=? AND key=?',lookup).fetchone()
                    if previous:
                        if previous['body_hash']!=digest:
                            return JSONResponse({'detail':'相同请求标识不能用于不同内容'},409)
                        return Response(previous['response'],status_code=previous['status'],media_type='application/json',headers={'X-Idempotent-Replay':'true'})
                    response=await call_next(request)
                    content=b''.join([chunk async for chunk in response.body_iterator])
                    if response.status_code<300 and 'application/json' in response.headers.get('content-type',''):
                        with transaction() as c:
                            c.execute('INSERT OR IGNORE INTO requests(user_id,path,key,body_hash,status,response,at) VALUES(?,?,?,?,?,?,?)',(*lookup,digest,response.status_code,content.decode(),now()))
                            prune_requests(c)
                    response=Response(content,status_code=response.status_code,headers=dict(response.headers))
            else:
                response=await call_next(request)
            response.headers['X-Content-Type-Options']='nosniff'
            response.headers['Referrer-Policy']='same-origin'
            response.headers['Cache-Control']='no-store'
            response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
            return response
        finally:
            db_context.reset(ctx)

    @app.get('/favicon.ico')
    def favicon():
        return Response(status_code=204)

    @app.get('/api/health')
    def health():
        return {'status':'ok','application':'应急案例教研','demo':seed,'version':'1.0.0','ai_configured':bool(os.getenv('AI_BASE_URL') and os.getenv('AI_MODEL'))}

    @app.post('/api/auth/login')
    async def login(request:Request,body:dict):
        import time
        username=str(body.get('username',''))[:100]
        password=str(body.get('password',''))[:1024]
        addr=request.client.host if request.client else 'local'
        key=(addr,username)
        attempts=[t for t in app.state.login_attempts.get(key,[]) if time.monotonic()-t<60]
        if len(attempts)>=10:
            fail(429,'登录失败次数过多，请一分钟后重试')
        with transaction() as c:
            row=c.execute('SELECT * FROM users WHERE username=? AND active=1',(username,)).fetchone()
            if not row or not verify_password(password,row['password_hash']):
                app.state.login_attempts[key]=attempts+[time.monotonic()]
                fail(401,'账号或密码错误')
            app.state.login_attempts.pop(key,None)
            tok=secrets.token_urlsafe(32)
            c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(tok.encode()).hexdigest(),row['id'],now()))
            return {'token':tok,'user':public_user(row)}

    @app.get('/api/auth/me')
    def me(user=Depends(current_user)):
        return user

    @app.post('/api/auth/logout')
    def logout(request:Request,user=Depends(current_user)):
        tok=request.headers['authorization'][7:]
        with transaction() as c:
            c.execute('DELETE FROM sessions WHERE token_hash=?',(hashlib.sha256(tok.encode()).hexdigest(),))
        return {'ok':True}

    @app.get('/api/users')
    def users(user=Depends(current_user)):
        with connect() as c:
            rows=c.execute('SELECT * FROM users WHERE active=1 ORDER BY username').fetchall()
        if user['role']=='student': rows=[r for r in rows if r['id']==user['id']]
        elif user['role']!='admin': rows=[r for r in rows if r['role'] in ('student','reviewer') or r['id']==user['id']]
        return [public_user(r) for r in rows]

    @app.get('/api/admin/users')
    def admin_users(user=Depends(current_user)):
        require_roles(user,'admin')
        with connect() as c:
            return [{**public_user(r),'active':bool(r['active'])} for r in c.execute('SELECT * FROM users ORDER BY username')]

    @app.post('/api/admin/users')
    def add_user(body:dict,user=Depends(current_user)):
        require_roles(user,'admin')
        username=nonempty(body.get('username'),'账号',80)
        name=nonempty(body.get('name'),'姓名',80)
        password=nonempty(body.get('password'),'密码',128)
        role=body.get('role')
        if role not in ('admin','teacher','reviewer','student') or len(password)<8:
            fail(422,'请选择有效角色并设置至少8位密码')
        with transaction() as c:
            if c.execute('SELECT 1 FROM users WHERE username=?',(username,)).fetchone():fail(409,'账号已存在')
            uid=new_id('u')
            c.execute('INSERT INTO users(id,username,name,role,password_hash) VALUES(?,?,?,?,?)',(uid,username,name,role,password_hash(password)))
            audit(c,user,'create_user',uid,role)
        return {'id':uid,'username':username,'name':name,'role':role}

    @app.put('/api/admin/users/{uid}')
    def update_user(uid:str,body:dict,user=Depends(current_user)):
        require_roles(user,'admin')
        with transaction() as c:
            row=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
            if not row:fail(404,'账号不存在')
            if 'name' in body:
                c.execute('UPDATE users SET name=? WHERE id=?',(nonempty(body['name'],'姓名',80),uid))
            if 'active' in body:
                if not isinstance(body['active'],bool):fail(422,'active必须是布尔值')
                if not body['active']:
                    if uid==user['id']:fail(409,'不能停用自己的账号')
                    if row['role']=='admin' and c.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND active=1 AND id<>?",(uid,)).fetchone()[0]==0:
                        fail(409,'至少需要保留一个可用的管理员账号')
                c.execute('UPDATE users SET active=? WHERE id=?',(int(body['active']),uid))
                if not body['active']:c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
                audit(c,user,'user.activate' if body['active'] else 'user.deactivate',uid)
            if 'password' in body:
                password=nonempty(body['password'],'密码',128)
                if len(password)<8:fail(422,'密码至少8位')
                c.execute('UPDATE users SET password_hash=? WHERE id=?',(password_hash(password),uid))
                c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
                audit(c,user,'user.reset_password',uid)
            row=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
        return {**public_user(row),'active':bool(row['active'])}

    @app.post('/api/auth/password')
    def change_password(request:Request,body:dict,user=Depends(current_user)):
        old=str(body.get('old_password',''))[:1024]
        new=nonempty(body.get('new_password'),'新密码',128)
        if len(new)<8:fail(422,'新密码至少8位')
        with transaction() as c:
            row=c.execute('SELECT * FROM users WHERE id=?',(user['id'],)).fetchone()
            if not verify_password(old,row['password_hash']):fail(401,'原密码错误')
            keep=hashlib.sha256(request.headers['authorization'][7:].encode()).hexdigest()
            c.execute('UPDATE users SET password_hash=? WHERE id=?',(password_hash(new),user['id']))
            c.execute('DELETE FROM sessions WHERE user_id=? AND token_hash<>?',(user['id'],keep))
            audit(c,user,'user.change_password',user['id'])
        return {'ok':True}

    @app.post('/api/admin/backup')
    def backup(user=Depends(current_user)):
        require_roles(user,'admin')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'backup.sqlite3'
            with connect() as source,sqlite3.connect(p) as target:
                source.backup(target)
                target.execute('PRAGMA journal_mode=DELETE')
                target.execute('DELETE FROM sessions')
                target.execute('DELETE FROM requests')
                target.commit()
            target.close()
            data=p.read_bytes()
        return Response(data,media_type='application/octet-stream',headers={'Content-Disposition':'attachment; filename=teaching-backup.sqlite3'})

    from .cases import router as cases_router
    from .classrooms import router as classrooms_router
    app.include_router(cases_router,prefix='/api')
    app.include_router(classrooms_router,prefix='/api')
    app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
    @app.get('/')
    def index():
        return FileResponse(ROOT/'static'/'index.html')
    return app

def production_app():
    return create_app(seed=os.getenv('DEMO_SEED','1')=='1')
