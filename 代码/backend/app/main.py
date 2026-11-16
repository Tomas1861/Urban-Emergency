import logging
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401 确保所有模型在 create_all 前完成注册
from app.api import activities, executions, knowledge, plans, reports, roles, scenes, tasks
from app.api.events import router as events_router
from app.api.risk_reports import router as risk_reports_router
from app.api.preparations import router as preparations_router
from app.core.database import Base, engine
from app.core.auth import legacy_access, COOKIE
from app.api.auth import router as auth_router
from app.api.workspace import router as workspace_router
from app.core.exceptions import BusinessError
from app.core.response import fail

from app.core.config import get_settings
from urllib.parse import urlsplit

def allowed_origins():
    # Vite falls back to 5174/5175/... when 5173 is already taken by another dev server on
    # this machine; without these, every mutating request 403s as soon as a session cookie exists.
    defaults={"http://127.0.0.1:5173","http://localhost:5173","http://127.0.0.1:5174","http://localhost:5174",
        "http://127.0.0.1:5175","http://localhost:5175","http://127.0.0.1:8000","http://localhost:8000","http://127.0.0.1","http://localhost"}
    for value in get_settings().classroom_origins.split(','):
        value=value.strip().rstrip('/')
        if not value:continue
        parsed=urlsplit(value)
        if parsed.scheme not in ('http','https') or not parsed.hostname or '*' in value or parsed.path or parsed.query or parsed.fragment or parsed.username:
            raise ValueError('CLASSROOM_ORIGINS must contain exact http(s) origins')
        defaults.add(value)
    return sorted(defaults)

app = FastAPI(title="复兴小智 · 复兴岛应急管理协同平台", version="0.1.0")

# 前端为独立 Vite 开发服务器（默认 5173），本地演示环境下放开跨域。
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # MVP 阶段直接建表；正式迭代请改用 alembic upgrade head（见 migrations/）。
    Base.metadata.create_all(engine)
    from app.core.hardening_migration import migrate
    migrate(engine)
    from app.services.experience_service import recover_interrupted
    recover_interrupted(engine)


@app.exception_handler(BusinessError)
def handle_business_error(request: Request, exc: BusinessError):
    return JSONResponse(
        status_code=exc.status_code,
        content=fail(exc.code, exc.message, exc.data).model_dump(mode="json"),
    )


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok"}


app.include_router(activities.router, dependencies=[Depends(legacy_access)])
app.include_router(risk_reports_router, dependencies=[Depends(legacy_access)])
app.include_router(preparations_router, dependencies=[Depends(legacy_access)])
app.include_router(roles.router, dependencies=[Depends(legacy_access)])
app.include_router(scenes.router, dependencies=[Depends(legacy_access)])
app.include_router(events_router, dependencies=[Depends(legacy_access)])
app.include_router(knowledge.router, dependencies=[Depends(legacy_access)])
app.include_router(plans.router, dependencies=[Depends(legacy_access)])
app.include_router(plans.event_router, dependencies=[Depends(legacy_access)])
app.include_router(tasks.router, dependencies=[Depends(legacy_access)])
app.include_router(tasks.plan_router, dependencies=[Depends(legacy_access)])
app.include_router(executions.router, dependencies=[Depends(legacy_access)])
app.include_router(reports.router, dependencies=[Depends(legacy_access)])
app.include_router(reports.event_router, dependencies=[Depends(legacy_access)])

app.include_router(auth_router)
from app.api.insights import router as insights_router
app.include_router(insights_router)
app.include_router(workspace_router)
from app.api.activity_center import router as activity_center_router
app.include_router(activity_center_router)

@app.middleware("http")
async def check_request_origin(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin=request.headers.get("origin")
        # 真正的跨站 CSRF 请求，浏览器会自带 Origin 头（值是攻击者页面的来源）；
        # 不发 Origin 头的是非浏览器客户端（MCP、测试、脚本等），这类请求本来就不受
        # 浏览器 cookie 自动携带机制的攻击面影响，不能一律当作可疑来源拒绝——
        # 只在 Origin 头确实存在但不在白名单时才拒绝，不要求它必须存在。
        has_session=bool(request.cookies.get(COOKIE))
        if has_session and origin and origin not in allowed_origins():
            logging.getLogger("uvicorn.error").warning("Rejected request origin=%r path=%s", origin, request.url.path)
            return JSONResponse(status_code=403,content={"success":False,"code":"INVALID_ORIGIN","message":"请求来源未授权"})
    return await call_next(request)

from app.api.document_reviews import router as document_reviews_router
app.include_router(document_reviews_router)

from app.api.activity_quality import router as activity_quality_router
app.include_router(activity_quality_router)

from app.api.external_data import router as external_data_router
app.include_router(external_data_router)

from app.api.assistance import router as assistance_router
app.include_router(assistance_router)

from app.api.risk_validation import router as risk_validation_router
app.include_router(risk_validation_router)

from app.api.perception import router as perception_router
app.include_router(perception_router)

from app.api.teaching import router as teaching_router
app.include_router(teaching_router)


from sqlalchemy.orm.exc import StaleDataError
from sqlalchemy.exc import IntegrityError,OperationalError

@app.exception_handler(StaleDataError)
def stale_write(request,exc):
    return JSONResponse(status_code=409,content={'success':False,'code':'VERSION_CONFLICT','message':'记录已由其他操作更新，请刷新后核对合并'})

@app.exception_handler(IntegrityError)
def integrity_conflict(request,exc):
    return JSONResponse(status_code=409,content={'success':False,'code':'DATA_CONFLICT','message':'记录或版本发生冲突，请刷新后重试'})

@app.exception_handler(OperationalError)
def database_conflict(request,exc):
    if 'locked' in str(exc).lower():
        return JSONResponse(status_code=409,content={'success':False,'code':'VERSION_CONFLICT','message':'数据正在更新，请稍后刷新再试'})
    return JSONResponse(status_code=503,content={'success':False,'code':'DATABASE_UNAVAILABLE','message':'数据服务暂不可用，请稍后重试'})
