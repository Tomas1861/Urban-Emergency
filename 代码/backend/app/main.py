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
from app.core.auth import legacy_access
from app.api.auth import router as auth_router
from app.api.workspace import router as workspace_router
from app.core.exceptions import BusinessError
from app.core.response import fail

from app.core.config import get_settings
from urllib.parse import urlsplit

def allowed_origins():
    defaults={"http://127.0.0.1:5173","http://localhost:5173","http://127.0.0.1:8000","http://localhost:8000","http://127.0.0.1","http://localhost"}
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
app.include_router(workspace_router)
from app.api.activity_center import router as activity_center_router
app.include_router(activity_center_router)

@app.middleware("http")
async def check_request_origin(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin=request.headers.get("origin")
        if origin and origin not in allowed_origins():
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

from app.api.teaching import router as teaching_router
app.include_router(teaching_router)
