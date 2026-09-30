"""Isolated acceptance using a read-only snapshot of the existing Fuxing activity.
FX_LIVE_ACCEPTANCE=1 enables real model calls only for the full-chain test.
Never connects this test session to the business database.
"""
import json
import os
import subprocess
import unittest
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from sqlalchemy.orm import Session
from app.models.activity import Activity, Scene
from app.models.audit_log import AuditLog
from app.models.event import Event
from app.models.plan import Plan, PlanVersion
from app.models.report import Report, ReportVersion
from app.models.knowledge import KnowledgeDocument
from app.models.workspace import ActivityMember, WorkItem, Experience
from app.services.risk_report_service import collect_context
from app.schemas.risk_report import RiskContextRequest
import test_workbench as wb
from test_risk_reports import FakeLLM, model_response

HERE=Path(__file__).resolve().parent

class ActivityAcceptanceTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    act=wb.WorkbenchTests.act
    photo=wb.WorkbenchTests.photo

    def data(self, response):
        self.assertEqual(response.status_code,200,response.text)
        return response.json()['data']

    def test_fuxing_activity_full_chain(self):
        live=os.environ.get('FX_LIVE_ACCEPTANCE')=='1'
        if live:self.llm.stop()
        fixture=json.loads((HERE/'fixtures/fuxing_activity.json').read_text())
        with Session(self.engine) as db:
            a=db.get(Activity,'A')
            for k,v in fixture['activity'].items():
                if k=='id':continue
                setattr(a,k,datetime.fromisoformat(v) if k in ('start_time','end_time') else v)
            for i,s in enumerate(fixture['scenes']):
                db.add(Scene(id=f'SCENE-{i}',activity_id='A',name=s['name'],description=s['description'],metadata_json=json.loads(s['metadata_json'] or '{}')))
            db.commit()
        # Isolated acceptance fixture: verify every derived item using test evidence only.
        from app.services.activity_checks import synchronize
        from app.models.workspace import ActivityCheck
        with Session(self.engine) as db:
            synchronize(db,'A')
            for check in db.query(ActivityCheck).filter_by(activity_id='A'):
                check.status='verified';check.owner_id='guard';check.evidence='隔离流程测试核验，非现场事实';check.valid_until='2099-01-01T00:00:00+00:00'
            db.commit()
        dispatch=self.clients['dispatch']; reviewer=self.clients['reviewer'];knowledge=self.clients['knowledge']
        context=self.data(dispatch.post('/api/risk-reports/context',json={'activity_id':'A'}))
        self.assertEqual(context['facts']['name'],fixture['activity']['name'])
        self.assertIsNone(context['facts']['audience'])
        fake=FakeLLM();fake.complete=lambda prompt:json.dumps(model_response('A'),ensure_ascii=False)
        with nullcontext() if live else patch('app.agents.base.LLMService',return_value=fake):
            generated=self.data(dispatch.post('/api/risk-reports/generate',json={'activity_id':'A','instructions':'用于软件隔离验收，输出候选草稿；资料日期为历史活动，未知人数保留未知，不生成现场已核实结论。'}))
        draft=generated['draft'];self.assertIsNone(draft['audience'])
        # Render both documents using the same functions as the actual frontend.
        js="""import {buildRiskReport} from './src/showcase/riskReport.js';
import {buildPreparationPlan} from './src/showcase/preparation.js';
let raw='';for await(const c of process.stdin)raw+=c;const g=JSON.parse(raw);
console.log(JSON.stringify({body:buildRiskReport(g.draft,{generation:g.generation}).body,planBody:buildPreparationPlan(g.draft,{generation:g.generation})}));"""
        result=subprocess.run(['node','--input-type=module','-e',js],input=json.dumps(generated),text=True,capture_output=True,cwd=HERE.parent.parent/'frontend',check=True)
        docs=json.loads(result.stdout)
        payload={'draft':draft,'source':json.dumps(draft,ensure_ascii=False),**docs,'generation':generated['generation']}
        v=self.data(dispatch.post('/api/activities/A/preparations',json=payload))
        self.assertEqual(self.clients['admin'].post('/api/activities/A/preparations',json={**payload,'base_version_id':v['id'],'confirmed':True,'reviewer':'冒名'}).status_code,403)
        r=self.data(dispatch.post(f"/api/workbench/preparations/{v['id']}/submit"))
        with Session(self.engine) as db:
            db.add(ActivityMember(activity_id='A',user_id='dispatch',duty='reviewer'));db.commit()
        self.assertEqual(dispatch.post(f"/api/workbench/reviews/{r['id']}/decision",json={'action':'approve','content_checked':True,'note':'自审'}).json()['code'],'SELF_REVIEW')
        self.data(reviewer.post(f"/api/workbench/reviews/{r['id']}/decision",json={'action':'approve','content_checked':True,'note':'软件验收模拟审核：核对同源双文档，人数未知保留；不是现场安全批准。'}))
        approved=self.data(dispatch.get('/api/activities/A/preparations'))[0]
        task_payload={'activity_id':'A','assignee_id':'guard','title':'【软件验收】入口巡查','sop':['核查入口通行条件','记录待核实事项并上传测试图片'],'completion_criteria':'两步均有记录，照片可查，由独立审核账号验收','require_photo':True,'preparation_version_id':approved['id']}
        self.assertEqual(dispatch.post('/api/workbench/tasks',json={**task_payload,'preparation_version_id':v['id']}).json()['code'],'INVALID_PREPARATION')
        w=self.data(dispatch.post('/api/workbench/tasks',json=task_payload))
        self.assertEqual(w['history'][-1]['snapshot']['approval']['name'],'reviewer')
        w=self.data(self.act('guard',w,'start'))
        self.assertEqual(self.act('guard',w,'submit',checked_steps=[0,1]).json()['code'],'PHOTO_REQUIRED')
        w=self.data(self.act('guard',w,'exception',note='验收模拟：缺少入口全景证据，等待补证'))
        w=self.data(self.act('dispatch',w,'resolve',note='验收模拟：要求重新拍照，未授权直接放行'))
        w=self.photo(w)
        self.assertEqual(self.clients['guard'].get(w['evidence'][0]['url']).status_code,200)
        w=self.data(self.act('guard',w,'submit',note='软件测试记录：已走完 SOP，附件为 1 像素测试图，不是现场证据。',checked_steps=[0,1]))
        w=self.data(self.act('reviewer',w,'return',note='软件测试：退回补充记录'))
        w=self.data(self.act('guard',w,'start'))
        w=self.data(self.act('guard',w,'submit',note='软件验收模拟：已补充说明；不构成真实现场安全结论。',checked_steps=[0,1]))
        w=self.data(self.act('reviewer',w,'accept',note='软件流程验收：已核对测试记录和附件可访问，仅确认系统流程。'))
        self.assertEqual(w['status'],'accepted')
        review_tasks=self.data(dispatch.get('/api/workbench/tasks?activity_id=A'))
        self.assertEqual(review_tasks[0]['history'][-1]['user_id'],'reviewer')
        e=self.data(knowledge.get('/api/workbench/experiences?activity_id=A'))[0]
        self.assertEqual(e['status'],'candidate',e)
        self.assertEqual(e['history'][0]['source']['work_id'],w['id'])
        self.assertEqual(self.data(dispatch.get('/api/workbench/experiences?activity_id=A')),[])
        decision={'action':'publish','revision':e['revision'],'note':'隔离软件验收：仅用于流程测试，不作为实际应急措施依据。'}
        self.assertEqual(dispatch.post(f"/api/workbench/experiences/{e['id']}/decision",json=decision).status_code,403)
        self.data(knowledge.put(f"/api/workbench/experiences/{e['id']}",json={'revision':e['revision'],'title':'【软件验收】证据补充与独立验收','content':e['content'],'scope':'仅用于本次软件验收；使用测试图片，未验证真实现场效果。'}))
        self.assertEqual(knowledge.post(f"/api/workbench/experiences/{e['id']}/decision",json=decision).status_code,409)
        self.data(knowledge.post(f"/api/workbench/experiences/{e['id']}/decision",json={**decision,'revision':e['revision']+1}))
        published=self.data(dispatch.get('/api/workbench/experiences?activity_id=A'))[0]
        new_context=self.data(dispatch.post('/api/risk-reports/context',json={'activity_id':'A'}))
        self.assertIn(e['id'],[s['id'] for s in new_context['sources']])
        adopted=self.data(dispatch.post('/api/workbench/tasks',json={**task_payload,'experience_id':e['id']}))
        self.assertTrue(any(h['action']=='experience_adopted' for h in adopted['history']))
        self.data(knowledge.post(f"/api/workbench/experiences/{e['id']}/decision",json={'action':'revoke','revision':published['revision'],'note':'软件验收结束，停止新采用。'}))
        self.assertEqual(dispatch.post('/api/workbench/tasks',json={**task_payload,'experience_id':e['id']}).json()['code'],'INVALID_EXPERIENCE')
        if live:
            dest=HERE.parents[2]/'文档/验收/复兴岛活动流程';dest.mkdir(parents=True,exist_ok=True)
            for name,key in [('风险报告-测试草稿.md','body'),('应急预案-测试草稿.md','planBody')]:
                (dest/name).write_text('> 隔离软件验收产物，未经真实现场核验，不用于报送或执行。\n\n'+docs[key])
            (dest/'运行记录.json').write_text(json.dumps({'source_activity_id':fixture['source_activity_id'],'mode':'isolated-real-model','model':generated['generation']['model'],'generated_at':generated['generation']['generated_at'],'preparation_version':approved['id'],'work_id':w['id'],'experience_id':e['id'],'task_history':w['history'],'experience_history':published['history'],'checks':['同源双文档','独立审核','方案快照关联','照片门槛','异常接力','退回补做','独立验收','Agent真实提炼','专人发布','下次检索','采用快照','撤回禁止新采用']},ensure_ascii=False,indent=2))

    def seed_documents(self):
        with Session(self.engine) as db:
            db.add(Event(id='E',activity_id='A',event_name='软件验收',status='PLAN_DRAFTED'));db.flush()
            db.add(Plan(id='P',event_id='E',title='待审方案',current_version_id='V',status='draft'));db.flush()
            db.add(PlanVersion(id='V',plan_id='P',version_number=1,source_type='manual_edit',created_by='admin',markdown_content='测试正文',structured_content_json={'title':'测试方案','event_summary':{'time':'待核实','location':'测试入口','description':'测试','impact':'待核实'},'reporting':{'report_to':'测试指挥','frequency':'按需'}}))
            db.add(Report(id='R',event_id='E',title='复盘',current_version_id='RV',status='draft'));db.flush()
            db.add(ReportVersion(id='RV',report_id='R',version_number=1,created_by='admin',markdown_content='测试复盘',structured_content_json={'report_title':'测试复盘','task_statistics':{},'recommendations':{},'case_summary':{}}))
            db.commit()

    def test_legacy_bypasses_are_closed_and_review_is_version_bound(self):
        self.seed_documents();admin=self.clients['admin'];reviewer=self.clients['reviewer']
        for url in ('/api/plans/P/confirm?confirmed_by=reviewer','/api/reports/R/confirm?confirmed_by=reviewer','/api/reports/R/save-as-case'):
            self.assertEqual(admin.post(url).status_code,403)
        with Session(self.engine) as db:self.assertEqual(db.query(KnowledgeDocument).count(),0)
        self.assertEqual(self.clients['guard'].get('/api/workbench/document-reviews?activity_id=A').status_code,403)
        self.assertEqual(reviewer.get('/api/workbench/document-reviews?activity_id=B').status_code,403)
        route='/api/workbench/document-reviews/plan/P/decision';p={'version_id':'V','action':'approve','content_checked':True,'note':'核对当前正文'}
        self.assertEqual(admin.post(route,json=p).json()['code'],'SELF_REVIEW')
        self.assertEqual(reviewer.post(route,json={**p,'version_id':'STALE'}).status_code,409)
        self.assertEqual(reviewer.post(route,json={**p,'note':'  '}).status_code,422)
        self.assertEqual(self.clients['dispatch'].post(route,json=p).status_code,403)
        self.data(reviewer.post(route,json=p));self.assertEqual(reviewer.post(route,json=p).status_code,409)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Plan,'P').confirmed_by,'reviewer')
            self.assertEqual(db.query(AuditLog).filter_by(object_id='V').one().user_id,'reviewer')
            db.get(Event,'E').status='REPORT_DRAFTED';db.commit()
        self.data(reviewer.post('/api/workbench/document-reviews/report/R/decision',json={**p,'version_id':'RV'}))
        with Session(self.engine) as db:self.assertEqual(db.get(Report,'R').confirmed_by,'reviewer')

    def test_saved_versions_record_author_and_invalidate_old_approval(self):
        self.seed_documents()
        with Session(self.engine) as db:
            content=db.get(PlanVersion,'V').structured_content_json
            db.get(Plan,'P').confirmed_by='reviewer';db.commit()
        v=self.data(self.clients['admin'].post('/api/plans/P/versions?expected_version_id=V',json=content))
        self.assertEqual(v['created_by'],'admin')
        with Session(self.engine) as db:
            self.assertIsNone(db.get(Plan,'P').confirmed_by)
        route='/api/workbench/document-reviews/plan/P/decision'
        payload={'version_id':v['id'],'action':'approve','content_checked':True,'note':'核对最新版本'}
        self.assertEqual(self.clients['admin'].post(route,json=payload).json()['code'],'SELF_REVIEW')
        self.data(self.clients['reviewer'].post(route,json=payload))
        with Session(self.engine) as db:
            content=db.get(ReportVersion,'RV').structured_content_json
            db.get(Event,'E').status='REPORT_DRAFTED';db.commit()
        v=self.data(self.clients['admin'].post('/api/reports/R/versions?expected_version_id=RV',json=content))
        with Session(self.engine) as db:self.assertEqual(db.get(ReportVersion,v['id']).created_by,'admin')
        self.data(self.clients['reviewer'].post('/api/workbench/document-reviews/report/R/decision',json={**payload,'version_id':v['id']}))

    def test_missing_author_and_rejected_versions_require_new_version(self):
        self.seed_documents();r=self.clients['reviewer'];url='/api/workbench/document-reviews/plan/P/decision'
        with Session(self.engine) as db:db.get(PlanVersion,'V').created_by=None;db.commit()
        p={'version_id':'V','action':'approve','content_checked':True,'note':'核对'}
        self.assertEqual(r.post(url,json=p).json()['code'],'AUTHOR_REQUIRED')
        with Session(self.engine) as db:db.get(PlanVersion,'V').created_by='admin';db.commit()
        self.data(r.post(url,json={**p,'action':'reject'}))
        self.assertEqual(r.post(url,json=p).status_code,409)

if __name__=='__main__':unittest.main()
