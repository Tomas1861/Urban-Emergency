"""P1 regression cases use isolated databases, synthetic inputs and model substitutes."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from sqlalchemy.orm import Session
import test_workbench as wb
from test_grounding import event, plan, task
from app.models.activity import Role
from app.models.event import Event
from app.models.plan import Plan, PlanVersion
from app.models.knowledge import KnowledgeDocument, KnowledgeChunk
from app.models.workspace import ActivityMember
from app.models.audit_log import AuditLog
from app.models.agent_run import AgentRun
from app.services.grounding import check_event
from app.services.rag_service import RagService


class TimeEvidenceTests(unittest.TestCase):
    def test_relative_midnight_and_invalid_dates_stay_honest(self):
        now=datetime(2026,1,1,0,20,tzinfo=timezone(timedelta(hours=8)))
        out,_=check_event(event(), '昨天18:30东门停电', now=now)
        self.assertEqual(out.occurred_at.isoformat(), '2025-12-31T18:30:00+08:00')
        for text in ('2月30日18:30停电','2026年2月30日18:30停电','今天18:99停电','今天发生停电','18:30发生停电','昨天下午发生停电','昨晚发生停电'):
            out,findings=check_event(event(), text, now=now)
            self.assertIsNone(out.occurred_at,text)
            self.assertTrue(any('待核实' in x for x in out.missing_information))
        out,_=check_event(event(occurred_at=datetime(2025,12,31,10,30,tzinfo=timezone.utc)), '2025年12月31日18:30停电', now=now)
        self.assertEqual(out.occurred_at.hour,18)


class P1WorkflowTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown

    def seed(self):
        with Session(self.engine) as db:
            db.add(Role(id='R',role_code='security',role_name='保安'))
            db.add(Event(id='E',activity_id='A',event_name='事件',status='EVENT_CONFIRMED',structured_data_json=event().model_dump(mode='json')))
            db.add(Plan(id='P',event_id='E',status='confirmed',current_version_id='V'))
            db.add(PlanVersion(id='V',plan_id='P',version_number=1,source_type='manual_edit',structured_content_json=plan().model_dump(mode='json')))
            db.add(ActivityMember(activity_id='A',user_id='reviewer',duty='coordinator',job_title='兼岗编制'))
            db.commit()

    def create(self, who='dispatch', i=1):
        r=self.clients[who].post('/api/tasks?plan_id=P',json=task(i,role_id='R').model_dump())
        self.assertEqual(r.status_code,200,r.text)
        return r.json()['data']

    def test_manual_author_and_editor_cannot_review_but_independent_reviewer_can(self):
        self.seed();t=self.create('reviewer')
        self.assertEqual(t['source_plan_section'],'P1')
        inbox=self.clients['reviewer'].get('/api/activities/A/assistance').json()['data']['items']
        pending=next(i for i in inbox if i['id']=='tasklist:P')
        self.assertFalse(pending['can_handle']);self.assertEqual(pending['bucket'],'history')
        independent=self.clients['admin'].get('/api/activities/A/assistance').json()['data']['items']
        self.assertTrue(next(i for i in independent if i['id']=='tasklist:P')['can_handle'])
        r=self.clients['reviewer'].post('/api/plans/P/confirm-tasks')
        self.assertEqual(r.json()['code'],'SELF_REVIEW')
        self.assertEqual(self.clients['admin'].post('/api/plans/P/confirm-tasks').status_code,200)
        self.assertEqual(self.clients['admin'].post('/api/plans/P/confirm-tasks').json()['data']['confirmed_task_count'],0)

    def test_changes_and_deletion_preserve_all_contributors(self):
        self.seed();one=self.create();two=self.create(i=2)
        self.assertEqual(self.clients['reviewer'].put('/api/tasks/'+one['id'],json={'action':'核对通道与指挥交接'}).status_code,200)
        self.assertEqual(self.clients['reviewer'].delete('/api/tasks/'+two['id']).status_code,200)
        self.assertEqual(self.clients['reviewer'].post('/api/plans/P/confirm-tasks').json()['code'],'SELF_REVIEW')
        self.assertEqual(self.clients['admin'].post('/api/plans/P/confirm-tasks').status_code,200)

    def test_legacy_authorship_is_not_invented_and_previous_version_is_scoped(self):
        self.seed();t=self.create()
        with Session(self.engine) as db:
            db.query(AuditLog).filter_by(object_id='P').delete();db.commit()
        self.assertEqual(self.clients['reviewer'].post('/api/plans/P/confirm-tasks').json()['code'],'TASK_AUTHOR_UNKNOWN')
        self.clients['dispatch'].put('/api/tasks/'+t['id'],json={'action':'核对现场通道'})
        with Session(self.engine) as db:
            db.add(AuditLog(user_id='reviewer',action='tasks.create',object_type='plans',object_id='P',after_json={'plan_version_id':'OLDER','task_ids':['OLD']}));db.commit()
        self.assertEqual(self.clients['reviewer'].post('/api/plans/P/confirm-tasks').status_code,200)

    def test_winning_late_chunk_reaches_plan_and_case_context(self):
        with Session(self.engine) as db:
            target='备用电源启动后核验应急照明。'
            for id,cat in [('DOC-A','emergency_plan'),('DOC-B','historical_case')]:
                db.add(KnowledgeDocument(id=id,title='综合资料',category=cat,status='enabled',parsed_text='日常材料。'*3000+target))
                db.add(KnowledgeChunk(id=id+'-1',document_id=id,chunk_index=0,content='日常材料。'*3000))
                db.add(KnowledgeChunk(id=id+'-2',document_id=id,chunk_index=1,content=target))
            db.commit();r=RagService(db).search('备用电源应急照明')
            self.assertIn(target,r.related_plans[0].summary)
            self.assertIn('DOC-A-2',r.related_plans[0].citation_locator)
            self.assertIn(target,r.similar_cases[0].main_measures)
            self.assertIn('DOC-B-2',r.similar_cases[0].citation_locator)

    def test_plan_checks_follow_full_manual_and_section_versions(self):
        self.seed();c=self.clients['dispatch']
        with patch('app.services.llm_service.LLMService.complete',return_value=plan().model_dump_json()):
            r=c.post('/api/events/E/generate-plan',json={});self.assertEqual(r.status_code,200,r.text)
        version=r.json()['data']['id']
        read=lambda: c.get('/api/events/E/grounding').json()['data']['plan_generation']
        self.assertEqual(read()['state'],'checked');self.assertEqual(read()['target_id'],version)
        r=c.post('/api/plans/P/versions?expected_version_id='+version,json=plan(title='人工修改').model_dump())
        self.assertEqual(r.status_code,200,r.text);version=r.json()['data']['id']
        self.assertEqual(read()['state'],'stale');self.assertEqual(read()['findings'],[])
        with patch('app.services.llm_service.LLMService.complete',return_value=plan(title='局部标题').model_dump_json()):
            r=c.post('/api/plans/P/regenerate-section',json={'expected_version_id':version,'section':'title'})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(read()['state'],'checked');self.assertEqual(read()['target_id'],r.json()['data']['id'])

    def test_old_unbound_checks_are_not_reported_as_current(self):
        self.seed()
        with Session(self.engine) as db:
            db.add(AgentRun(run_type='plan_generation',business_object_type='event',business_object_id='E',status='success',grounding_json=[]));db.commit()
        result=self.clients['reviewer'].get('/api/events/E/grounding').json()['data']['plan_generation']
        self.assertEqual(result['state'],'stale')

    def test_event_checks_use_entry_day_and_manual_edit_invalidates_them(self):
        self.seed();c=self.clients['dispatch']
        with Session(self.engine) as db:
            e=db.get(Event,'E');e.status='EVENT_CREATED'
            e.created_at=datetime(2025,12,31,16,20,tzinfo=timezone.utc)
            e.structured_data_json={'raw_text':'昨天18:30东侧主通道受阻'};db.commit()
        with patch('app.services.llm_service.LLMService.complete',return_value=event().model_dump_json()):
            r=c.post('/api/events/E/analyze');self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['data']['structured_data']['occurred_at'],'2025-12-31T18:30:00+08:00')
        read=lambda: c.get('/api/events/E/grounding').json()['data']['event_analysis']
        self.assertEqual(read()['state'],'checked')
        r=c.put('/api/events/E',json={'occurred_at':'2025-12-31T19:00:00+08:00'})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(read()['state'],'stale')
        self.assertEqual(read()['findings'],[])

    def test_task_checks_change_on_spec_edits_but_not_confirmation(self):
        self.seed();c=self.clients['dispatch']
        generated=json.dumps({'tasks':[task(1,role_id='R').model_dump()]},ensure_ascii=False)
        with patch('app.services.llm_service.LLMService.complete',return_value=generated):
            r=c.post('/api/plans/P/generate-tasks',json={});self.assertEqual(r.status_code,200,r.text)
        tid=r.json()['data']['tasks'][0]['id']
        read=lambda: c.get('/api/events/E/grounding').json()['data']['task_generation']
        self.assertEqual(read()['state'],'checked')
        # Confirmation changes execution state, not the checked task specification.
        with Session(self.engine) as db:
            from app.models.task import Task
            t=db.get(Task,tid);t.status='not_started';db.commit()
        self.assertEqual(read()['state'],'checked')
        with Session(self.engine) as db:
            t=db.get(Task,tid);t.status='pending_confirm';db.commit()
        r=c.put('/api/tasks/'+tid,json={'action':'人工修订：增设隔离带'})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(read()['state'],'stale');self.assertEqual(read()['findings'],[])
