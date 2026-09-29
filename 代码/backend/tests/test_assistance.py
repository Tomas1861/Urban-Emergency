import unittest
from sqlalchemy.orm import Session
import test_workbench as wb
from app.models.assistance import AssistanceRecord
from app.models.workspace import WorkItem
from app.services.assistance import record

class AssistanceTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    create_task=wb.WorkbenchTests.create_task
    act=wb.WorkbenchTests.act
    photo=wb.WorkbenchTests.photo
    def inbox(self,who='dispatch'):
        r=self.clients[who].get('/api/activities/A/assistance')
        self.assertEqual(r.status_code,200,r.text)
        return r.json()['data']['items']
    def test_summary_role_scope_and_no_automatic_acceptance(self):
        w=self.create_task();w=self.act('guard',w,'start').json()['data'];w=self.photo(w)
        w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data']
        rows=self.inbox('reviewer');summary=next(x for x in rows if x['id']=='accept:'+w['id'])
        self.assertEqual(len(summary['details']['evidence']),1)
        self.assertIn('未识别照片',summary['details']['note'])
        self.assertEqual(summary['next']['query']['task'],w['id'])
        self.assertFalse(any(x['id']=='accept:'+w['id'] for x in self.inbox('cleaner')))
        self.assertFalse(any(x['id']=='accept:'+w['id'] for x in self.inbox('knowledge')))
        self.assertEqual(next(x for x in self.inbox('guard') if x['id']=='accept:'+w['id'])['mode'],'decision')
        self.assertEqual(self.clients['guard'].get('/api/activities/B/assistance').status_code,403)
        with Session(self.engine) as db:
            self.assertEqual(db.get(WorkItem,w['id']).status,'submitted')
            self.assertEqual(db.query(AssistanceRecord).filter_by(kind='submission_summary').count(),1)
        self.inbox();self.inbox()
        self.assertEqual(self.act('guard',w,'submit',checked_steps=[0,1]).status_code,400)
        w=self.act('reviewer',w,'return').json()['data'];w=self.act('guard',w,'start').json()['data']
        w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data']
        with Session(self.engine) as db:self.assertEqual(db.query(AssistanceRecord).filter_by(kind='submission_summary').count(),2)
    def test_document_record_dedupe_policy_and_transaction(self):
        d=self.clients['dispatch'].post('/api/activities/A/external/documents',json={'title':'材料','source':'测试来源','content':'出口资料仅为测试','valid_until':'2099-01-01T00:00:00+00:00'})
        self.assertEqual(d.status_code,200,d.text);id=d.json()['data']['id']
        rows=self.inbox('knowledge');self.assertTrue(any(x['source'].startswith(id) and x['mode']=='auto' for x in rows))
        self.assertFalse(any(x['source'].startswith(id) for x in self.inbox('guard')))
        with Session(self.engine) as db:
            record(db,'A','document_indexed',id,{},event_key='1');db.commit()
            self.assertEqual(db.query(AssistanceRecord).count(),1)
            with self.assertRaises(ValueError):record(db,'A','approve',id,{})
            record(db,'A','activity_change','A',{'changes':[]});db.rollback()
            self.assertEqual(db.query(AssistanceRecord).count(),1)
    def test_site_change_records_only_actual_diff(self):
        p={'name':'现场','key_channels':['东侧通道'],'entrances':[],'key_facilities':[]}
        d=self.clients['dispatch'];r=d.put('/api/workbench/activity-center/A/site',json=p)
        self.assertEqual(r.status_code,200,r.text);p['scene_id']=r.json()['data']['id']
        self.assertEqual(d.put('/api/workbench/activity-center/A/site',json=p).status_code,200)
        with Session(self.engine) as db:self.assertEqual(db.query(AssistanceRecord).filter_by(kind='site_change').count(),1)
        p['key_channels']=['西侧通道'];d.put('/api/workbench/activity-center/A/site',json=p)
        rows=self.inbox();self.assertEqual(len([x for x in rows if x['title']=='场地资料变化已整理']),2)
        self.assertFalse(any(x['title']=='场地资料变化已整理' for x in self.inbox('knowledge')))
    def test_event_scope_waiting_others_and_live_completion(self):
        from app.models.event import Event
        from app.models.plan import Plan,PlanVersion
        from app.models.task import Task
        from app.models.activity import Role
        w=self.create_task()
        with Session(self.engine) as db:
            db.add_all([Event(id='E1',activity_id='A',event_name='入口故障'),Event(id='E2',activity_id='A',event_name='设备故障'),Event(id='E3',activity_id='B',event_name='其他活动事件')])
            db.add(Role(id='R',role_code='guard-test',role_name='保安'));db.flush()
            db.add(Plan(id='P',event_id='E1',current_version_id='V',status='confirmed'));db.flush()
            db.add(PlanVersion(id='V',plan_id='P',version_number=1,source_type='manual_edit'));db.flush()
            db.add(Task(id='T',plan_id='P',plan_version_id='V',task_code='T1',task_name='核查',role_id='R',action_text='核查通道',completion_criteria='现场核查',status='not_started'));db.flush()
            db.get(WorkItem,w['id']).source_task_id='T';db.commit()
        w=self.act('guard',w,'start').json()['data'];w=self.photo(w);w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data']
        url='/api/activities/A/assistance?event_id='
        r=self.clients['reviewer'].get(url+'E1');self.assertEqual(r.status_code,200,r.text)
        rows=r.json()['data']['items'];self.assertTrue(rows);self.assertTrue(all(x['event_id']=='E1' for x in rows))
        current=next(x for x in rows if x['id']=='accept:'+w['id']);self.assertTrue(current['can_handle']);self.assertEqual(current['bucket'],'action')
        own=self.clients['guard'].get(url+'E1').json()['data']['items']
        self.assertEqual(next(x for x in own if x['id']=='accept:'+w['id'])['bucket'],'history')
        self.assertEqual(self.clients['reviewer'].get(url+'E2').json()['data']['items'],[])
        self.assertEqual(self.clients['reviewer'].get(url+'E3').status_code,403)
        self.assertEqual(self.clients['cleaner'].get(url+'E1').status_code,403)
        self.assertEqual(self.act('reviewer',w,'accept').status_code,200)
        rows=self.clients['reviewer'].get(url+'E1').json()['data']['items']
        self.assertFalse(any(x['id']=='accept:'+w['id'] for x in rows))
        candidates=self.clients['knowledge'].get(url+'E1').json()['data']['items']
        self.assertTrue(any(x['state']=='candidate' and x['bucket']=='action' for x in candidates))
        self.assertTrue(any(x['event_id'] is None for x in self.inbox('dispatch')) or not any(x['id'].startswith('check:') for x in self.inbox('dispatch')))
