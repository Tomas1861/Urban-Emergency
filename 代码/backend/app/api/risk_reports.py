from datetime import datetime, timezone
import time
from uuid import uuid4
from app.core.auth import current_user
from app.services.risk_validation import CONTRACT, digest, checks
from app.services.grounding import as_checks

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.risk_report_generator import RiskReportGenerator
from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.core.response import ok
from app.schemas.risk_report import RiskContextRequest, RiskGenerateRequest
from app.services.risk_report_service import collect_context, assemble_draft

router = APIRouter(prefix="/api/risk-reports", tags=["risk-reports"])


@router.post("/context")
def context(payload: RiskContextRequest, db: Session = Depends(get_db)):
    return ok(collect_context(db, payload))


@router.post("/generate")
def generate(payload: RiskGenerateRequest, db: Session = Depends(get_db), user=Depends(current_user)):
    from app.services.teaching import require_initial
    require_initial(db,user,payload.activity_id)
    started = time.monotonic()
    context = collect_context(db, payload)
    agent = RiskReportGenerator(db, [s["id"] for s in context["sources"]], sources=context["sources"])
    if not agent.llm_service.api_key:
        raise BusinessError("MODEL_NOT_CONFIGURED", "大模型尚未配置，请在后端配置模型后重试。已有草稿不会改变。", status_code=503)
    agent.trace_metadata = dict(contract=CONTRACT, context=context, context_digest=digest(context),
        requested_by=getattr(user, 'id', None), invocation_id=str(uuid4()),
        collection={'method':'数据库资料筛选与缓存读取（非MCP调用）','source_count':len(context['sources'])})
    output = agent.run(business_object_type="activity", business_object_id=context["activity_id"],
                       prompt=agent.build_prompt(context=context, instructions=payload.instructions, current_draft=payload.current_draft),
                       prompt_version=CONTRACT["prompt_version"], max_retries=1)
    db.commit()
    return ok(dict(draft=assemble_draft(context, output, payload.current_draft),
                   generation=dict(run_ids=agent.run_ids, contract_version=CONTRACT["version"], context_digest=digest(context),
                                   duration_ms=int((time.monotonic()-started)*1000), checks=checks(output.model_dump(),context["sources"])+as_checks(agent.grounding), model=agent.llm_service.model_name, activity_id=context["activity_id"], mode=context["mode"],
                                   generated_at=datetime.now(timezone.utc).isoformat(), sources=context["sources"],
                                   missing_information=output.missing_information, instructions=payload.instructions)))
