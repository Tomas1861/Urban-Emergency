import json
from typing import Literal
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.auth import current_user
from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.core.response import ok
from app.api.workspace import check_activity, get_or_404
from app.models.agent_run import AgentRun
from app.models.risk_evaluation import RiskEvaluation
from app.models.preparation import PreparationVersion
from app.services.risk_validation import CONTRACT, checks, digest
from app.evaluation.risk_cases import CASES
from app.agents.risk_report_generator import RiskReportGenerator
from app.services.risk_report_service import blank_facts

router=APIRouter(prefix='/api/activities/{activity_id}/risk-validation',tags=['risk-validation'])

def case_by_id(id):
    c=next((c for c in CASES if c['id']==id),None)
    if not c: raise BusinessError('INVALID_CASE','测试案例不存在')
    return c

def run_out(r):
    meta=r.input_json or {}; context=meta.get('context')
    return dict(id=r.id,status=r.status,model=r.model_name,prompt_version=r.prompt_version,
        created_at=r.created_at,duration_ms=r.duration_ms,attempt=meta.get('attempt'),
        invocation_id=meta.get('invocation_id'),case_id=meta.get('case_id'),
        contract=meta.get('contract'),context=context,context_digest=meta.get('context_digest'),
        collection=meta.get('collection'),output=r.parsed_output_json,
        checks=checks(r.parsed_output_json,context['sources']) if r.status=='success' and context else [],
        error='调用或输出校验失败，请重试；不把失败计作有效成果。' if r.status=='failed' else None,
        legacy=not bool(context),human_review_required=True)

@router.get('')
def overview(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','reviewer')
    runs=db.query(AgentRun).filter_by(business_object_id=activity_id,run_type='risk_report_generation').order_by(AgentRun.created_at.desc()).limit(100).all()
    versions=db.query(PreparationVersion).filter_by(activity_id=activity_id).all()
    results=[]
    for r in runs:
        row=run_out(r)
        row['saved_versions']=[{'id':v.id,'number':v.number,'relation':'保存版本声明引用此调用，正文可能已被人工改写'} for v in versions if r.id in ((v.snapshot.get('generation') or {}).get('run_ids') or [])]
        results.append(row)
    records=db.query(RiskEvaluation).filter_by(activity_id=activity_id).order_by(RiskEvaluation.created_at.desc()).all()
    items=[dict(id=r.id,created_by=r.created_by,created_at=r.created_at,**r.payload,review=r.review) for r in records]
    paired=[]
    groups={}
    for item in items:
        if item['review']:groups.setdefault((item['batch'],item['case_id']),{})[item['arm']]=item
    for (batch,case),g in groups.items():
        if len(g)==3:
            paired.append(dict(batch=batch,case_id=case,minutes={k:v['minutes'] for k,v in g.items()},
                note='人工登记总用时；仅描述性对照，不证明因果效果'))
    return ok(dict(contract=CONTRACT,cases=CASES,runs=results,submissions=items,paired=paired,
        note='尚未形成专家金标准；无人工评价时不计算准确率。模型调用耗时不等于人工总用时。'))

@router.post('/cases/{case_id}/generate')
def generate_case(activity_id:str,case_id:str,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    case=case_by_id(case_id)
    ctx=dict(activity_id=activity_id,mode='evaluation',facts=blank_facts(),sources=[dict(id=case['id'],kind='synthetic-test',title=case['title'],content=case['input'])])
    agent=RiskReportGenerator(db,[case_id])
    if not agent.llm_service.api_key:raise BusinessError('MODEL_NOT_CONFIGURED','尚未配置模型',status_code=503)
    agent.trace_metadata=dict(contract=CONTRACT,context=ctx,context_digest=digest(ctx),case_id=case_id,case_digest=case['digest'],
        invocation_id=str(uuid4()),requested_by=user.id,collection={'method':'固定合成测试材料；不读取实际活动资料'})
    agent.run(business_object_type='activity',business_object_id=activity_id,prompt=agent.build_prompt(context=ctx),prompt_version=CONTRACT['prompt_version'])
    db.commit()
    return ok({'run_id':agent.run_ids[-1]})

class Submission(BaseModel):
    batch:str=Field(min_length=1,max_length=80)
    case_id:str
    arm:Literal['manual','chat','agent']
    output:str=Field(default='',max_length=100000)
    minutes:float=Field(gt=0,le=10080,allow_inf_nan=False)
    timing_note:str=Field(min_length=5,max_length=2000)
    run_id:str|None=None

@router.post('/submissions')
def submit(activity_id:str,payload:Submission,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    c=case_by_id(payload.case_id); data=payload.model_dump()
    if payload.arm=='agent':
        run=get_or_404(db,AgentRun,payload.run_id)
        if run.business_object_id!=activity_id or run.run_type!='risk_report_generation' or run.status!='success' or run.input_json.get('case_digest')!=c['digest']:
            raise BusinessError('INVALID_RUN','须选择本活动同案例同版本的成功测试调用')
        data['output']=json.dumps(run.parsed_output_json,ensure_ascii=False,indent=2)
    elif not payload.output.strip():raise BusinessError('EMPTY_OUTPUT','请填写实际对照成果')
    for r in db.query(RiskEvaluation).filter_by(activity_id=activity_id).all():
        if all(r.payload[k]==data[k] for k in ('batch','case_id','arm')):
            raise BusinessError('DUPLICATE_ARM','同批次同案例每组只登记一次；重新实验请新建批次',status_code=409)
    data['case_snapshot']=c;data['output_digest']=digest(data['output'])
    record=RiskEvaluation(activity_id=activity_id,created_by=user.id,payload=data,experiment_key=digest([activity_id,payload.batch,payload.case_id,payload.arm]))
    db.add(record)
    try: db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessError('DUPLICATE_ARM','此组已登记',status_code=409)
    return ok({'id':record.id})

class Rating(BaseModel):
    covered:list[int]=Field(max_length=30)
    checked_claims:int=Field(ge=1,le=10000)
    supported_claims:int=Field(ge=0,le=10000)
    critical_errors:int=Field(ge=0,le=1000)
    actionable:Literal[1,2,3,4,5]
    evidence:str=Field(min_length=10,max_length=6000)
    @model_validator(mode='after')
    def counts(self):
        if self.supported_claims>self.checked_claims:raise ValueError('有依据陈述数不能超过抽查陈述数')
        return self

@router.post('/submissions/{id}/review')
def rate(activity_id:str,id:str,payload:Rating,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'reviewer')
    r=get_or_404(db,RiskEvaluation,id)
    if r.activity_id!=activity_id:raise BusinessError('FORBIDDEN','记录不属于该活动',status_code=403)
    if r.created_by==user.id:raise BusinessError('SELF_REVIEW','成果登记人不能评价自己的成果',status_code=403)
    if r.review:raise BusinessError('ALREADY_REVIEWED','已评价；追加实验请新建批次',status_code=409)
    n=len(r.payload['case_snapshot']['criteria'])
    if len(set(payload.covered))!=len(payload.covered) or any(i<0 or i>=n for i in payload.covered):raise BusinessError('INVALID_CRITERIA','评价点编号无效')
    review={**payload.model_dump(),'reviewer_id':user.id,'at':datetime.now(timezone.utc).isoformat(),
        'coverage':len(payload.covered)/n,'supported_ratio':payload.supported_claims/payload.checked_claims,
        'meaning':'人工抽查依据支持率，非系统准确率；不构成业务批准'}
    changed=db.query(RiskEvaluation).filter(RiskEvaluation.id==id,RiskEvaluation.review==None).update({'review':review},synchronize_session=False)
    # JSON null is stored as JSON null by SQLAlchemy, so use a compare-and-swap on the loaded JSON value.
    if not changed:
        from sqlalchemy import cast, String
        changed=db.query(RiskEvaluation).filter(RiskEvaluation.id==id,cast(RiskEvaluation.review,String)=='null').update({'review':review},synchronize_session=False)
    if not changed:raise BusinessError('ALREADY_REVIEWED','评价已被其他人提交',status_code=409)
    db.commit();return ok(review)
