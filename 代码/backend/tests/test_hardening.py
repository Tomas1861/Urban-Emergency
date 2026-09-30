import unittest,json
from datetime import datetime,timezone
from unittest.mock import patch
from types import SimpleNamespace
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from app.models.activity import Activity
from app.models.event import Event
from app.models.plan import Plan,PlanVersion
from app.models.report import ReportVersion
from app.models.agent_run import AgentRun
from app.agents.base import BaseAgent
from app.agents.plan_generator import PlanGeneratorAgent
from app.schemas.plan import PlanStructuredContent
from app.schemas.event import EventStructuredData
from app.core.database import persist_agent_audit
from app.services.external_data import doc_valid,forecast_covers
from pydantic import BaseModel
import test_workbench as wb
import test_activity_acceptance as acceptance

class SmallOutput(BaseModel):
 value:str
class SmallAgent(BaseAgent):
 run_type='test';output_schema=SmallOutput
class Fake:
 model_name='isolated-model'
 def complete(self,prompt):return '{"value":"ok"}'

class HardeningTests(unittest.TestCase):
 setUp=wb.WorkbenchTests.setUp
 tearDown=wb.WorkbenchTests.tearDown
 seed_documents=acceptance.ActivityAcceptanceTests.seed_documents
 def test_agent_does_not_commit_business_and_audit_survives_rollback(self):
  with Session(self.engine) as db:
   db.get(Activity,'A').name='must rollback'
   agent=SmallAgent(db,Fake());agent.run(business_object_type='activity',business_object_id='A',prompt='test')
   snapshots=db.info.pop('agent_audit');db.rollback()
   self.assertNotEqual(db.get(Activity,'A').name,'must rollback')
  persist_agent_audit(self.engine,snapshots)
  with Session(self.engine) as db:self.assertEqual(db.get(AgentRun,agent.run_ids[0]).status,'success')
 def test_failed_agent_does_not_commit_business(self):
  fake=Fake();fake.complete=lambda p:'bad-json'
  with Session(self.engine) as db:
   db.get(Activity,'A').name='must rollback'
   with self.assertRaises(Exception):SmallAgent(db,fake).run(business_object_type='activity',business_object_id='A',prompt='test')
   snapshots=db.info.pop('agent_audit');db.rollback()
   self.assertNotEqual(db.get(Activity,'A').name,'must rollback')
  persist_agent_audit(self.engine,snapshots)
  with Session(self.engine) as db:self.assertEqual(db.query(AgentRun).filter_by(status='failed').count(),2)
 def test_closed_event_cannot_analyze_and_late_result_conflicts(self):
  with Session(self.engine) as db:
   db.add(Event(id='E',activity_id='A',event_name='test',status='EVENT_CLOSED',structured_data_json={'raw_text':'模拟事件'}));db.commit()
  c=self.clients['admin'];self.assertEqual(c.post('/api/events/E/analyze').status_code,409)
  with Session(self.engine) as db:db.get(Event,'E').status='EVENT_CREATED';db.commit()
  output=EventStructuredData(event_name='model',event_type='test',occurred_at=datetime.now(timezone.utc),location='模拟',current_impact='待核实')
  def close(**kwargs):
   with Session(self.engine) as other:other.get(Event,'E').status='EVENT_CLOSED';other.commit()
   return output
  with patch('app.agents.event_analyzer.EventAnalyzerAgent.analyze',side_effect=close):
   self.assertEqual(c.post('/api/events/E/analyze').status_code,409)
  with Session(self.engine) as db:self.assertEqual(db.get(Event,'E').status,'EVENT_CLOSED')
 def test_activity_stale_revision_and_timezone(self):
  c=self.clients['admin'];a=c.get('/api/activities/A').json()['data']
  payload={k:a[k] for k in ('name','type','location','start_time','end_time','revision')}
  payload.update(start_time='2030-01-01T10:00:00+08:00',end_time='2030-01-01T11:00:00+08:00')
  self.assertEqual(c.put('/api/activities/A',json=payload).status_code,200)
  self.assertEqual(c.put('/api/activities/A',json=payload).status_code,409)
  self.assertEqual(c.get('/api/activities/A').json()['data']['start_time'][:13],'2030-01-01T02')
 def test_document_head_citations_stats_and_unique_versions(self):
  self.seed_documents();c=self.clients['admin']
  with Session(self.engine) as db:
   plan=db.get(PlanVersion,'V').structured_content_json
   report=db.get(ReportVersion,'RV').structured_content_json
  self.assertEqual(c.post('/api/plans/P/versions',json=plan).status_code,409)
  invalid={**plan,'citations':[dict(document_id='invented',document_title='伪造') ]}
  self.assertEqual(c.post('/api/plans/P/versions?expected_version_id=V',json=invalid).json()['code'],'INVALID_SOURCE')
  self.assertEqual(c.post('/api/plans/P/versions?expected_version_id=V',json=plan).status_code,200)
  self.assertEqual(c.post('/api/plans/P/versions?expected_version_id=V',json=plan).status_code,409)
  report['task_statistics']['total']=999
  report['role_statistics']=[dict(role_name='伪造',total=999,completed=999,completion_rate=1)]
  response=c.post('/api/reports/R/versions?expected_version_id=RV',json=report)
  self.assertEqual(response.status_code,200,response.text)
  content=response.json()['data']['structured_content'];self.assertNotEqual(content['task_statistics']['total'],999)
  self.assertFalse(any(x['role_name']=='伪造' for x in content['role_statistics']))
  with Session(self.engine) as db:
   db.add(PlanVersion(plan_id='P',version_number=1,source_type='manual_edit'))
   with self.assertRaises(IntegrityError):db.commit()
 def test_model_citation_validation(self):
  self.seed_documents()
  with Session(self.engine) as db:
   content=db.get(PlanVersion,'V').structured_content_json
   content={**content,'citations':[dict(document_id='wrong',document_title='不存在')]}
   a=PlanGeneratorAgent(db,Fake());a.allowed={'real':'真实材料'}
   parsed,code,_=a._parse_and_validate(json.dumps(content));self.assertIsNone(parsed);self.assertEqual(code,'INVALID_SOURCE')
 def test_time_formats_fail_closed_and_compare_instants(self):
  self.assertFalse(doc_valid(SimpleNamespace(valid_until='2030-01-01')))
  self.assertFalse(doc_valid(SimpleNamespace(valid_until='broken')))
  self.assertTrue(doc_valid(SimpleNamespace(valid_until='2099-01-01T00:00:00+08:00')))
  a=SimpleNamespace(time_basis='utc',start_time=datetime(2030,1,1,2),end_time=datetime(2030,1,1,3))
  self.assertTrue(forecast_covers(a,['2030-01-01T10:00','2030-01-01T11:00'],'Asia/Shanghai'))
  self.assertFalse(forecast_covers(a,['2030-01-01T02:00','2030-01-01T03:00'],'Asia/Shanghai'))
  a.time_basis='legacy';self.assertFalse(forecast_covers(a,['2030-01-01T00:00','2030-01-02T00:00'],'Asia/Shanghai'))

 def test_late_task_generation_cannot_overwrite_new_plan(self):
  self.seed_documents()
  with Session(self.engine) as db:db.get(Plan,'P').status='confirmed';db.commit()
  from app.schemas.task import TaskGenerationOutput
  def revise(**kwargs):
   with Session(self.engine) as other:
    p=other.get(Plan,'P');p.status='revising';other.commit()
   return TaskGenerationOutput(tasks=[])
  with patch('app.agents.task_generator.TaskGeneratorAgent.generate',side_effect=revise):
   response=self.clients['admin'].post('/api/plans/P/generate-tasks',json={})
  self.assertEqual(response.status_code,409,response.text)
  with Session(self.engine) as db:self.assertEqual(db.get(Plan,'P').status,'revising')
 def test_existing_database_migration_is_idempotent_and_rejects_duplicates(self):
  from sqlalchemy import create_engine,text,inspect
  from app.core.hardening_migration import migrate
  engine=create_engine('sqlite://')
  with engine.begin() as db:
   for table in ('activities','events','plans','reports'):db.execute(text(f'CREATE TABLE {table} (id TEXT PRIMARY KEY)'))
   for table,parent in [('plan_versions','plan_id'),('report_versions','report_id')]:db.execute(text(f'CREATE TABLE {table} (id TEXT PRIMARY KEY,{parent} TEXT,version_number INTEGER)'))
   db.execute(text("INSERT INTO activities (id) VALUES ('historical')"))
  migrate(engine);migrate(engine)
  with engine.begin() as db:
   self.assertEqual(db.execute(text("SELECT revision,time_basis FROM activities")).one(),(1,'legacy'))
   db.execute(text("DROP INDEX ux_plan_versions_number"))
   db.execute(text("INSERT INTO plan_versions VALUES ('a','p',1),('b','p',1)"))
  with self.assertRaises(RuntimeError):migrate(engine)
  with engine.connect() as db:self.assertEqual(db.execute(text('SELECT COUNT(*) FROM plan_versions')).scalar(),2)
  engine.dispose()
