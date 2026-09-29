"""Real model, synthetic development cases, isolated DB; no actual activity data."""
import argparse,json,sys,time
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app import models
from app.core.database import Base
from app.agents.risk_report_generator import RiskReportGenerator
from app.evaluation.risk_cases import CASES
from app.services.risk_report_service import blank_facts
from app.services.risk_validation import CONTRACT,checks,digest
p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args()
engine=create_engine('sqlite://');Base.metadata.create_all(engine)
report={'created_at':datetime.now(timezone.utc).isoformat(),'contract':CONTRACT,'mode':'real-model-synthetic-development','results':[], 'limits':'结构和引用范围检查不代表语义正确性。人工基线与专家评分未完成；留出集未运行。'}
for case in [c for c in CASES if c['split']=='development']:
    context=dict(activity_id='isolated-evaluation',mode='evaluation',facts=blank_facts(),sources=[dict(id=case['id'],title=case['title'],kind='synthetic-test',content=case['input'])])
    item={'case':case,'context_digest':digest(context)};started=time.monotonic()
    with Session(engine) as db:
        agent=RiskReportGenerator(db,[case['id']]);item['model']=agent.llm_service.model_name
        try:
            output=agent.run(business_object_type='evaluation',business_object_id=case['id'],prompt=agent.build_prompt(context=context),prompt_version=CONTRACT['prompt_version'])
            item.update(status='success',output=output.model_dump(),checks=checks(output.model_dump(),context['sources']))
        except Exception as e:item.update(status='failed',error_type=type(e).__name__)
        item['attempts']=len(getattr(agent,'run_ids',[]));item['wall_seconds']=round(time.monotonic()-started,3)
    report['results'].append(item)
    Path(args.output).parent.mkdir(parents=True,exist_ok=True);Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(case['id'],item['status'],item['wall_seconds'],flush=True)
