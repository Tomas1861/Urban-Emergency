"""Real auth dependency tests against an isolated DB; no model or production writes."""
import unittest
from sqlalchemy.orm import Session
from app.models.event import Event
from app.models.plan import Plan
from app.models.report import Report
from app.models.task import Task
from app.models.activity import Role
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.teaching import TeachingSession
from app.models.workspace import ActivityMember
import test_workbench as wb

class IncidentAccessTests(unittest.TestCase):
    setUp = wb.WorkbenchTests.setUp
    tearDown = wb.WorkbenchTests.tearDown

    def fixtures(self):
        with Session(self.engine) as db:
            db.add(Role(id='R', role_code='security', role_name='保安'))
            for a in ('A','B'):
                db.add(Event(id='E'+a,activity_id=a,event_name='测试事件',status='EVENT_ANALYZING'))
                db.add(Plan(id='P'+a,event_id='E'+a,status='draft'))
                db.add(Report(id='Q'+a,event_id='E'+a,status='draft'))
                db.add(Task(id='T'+a,plan_id='P'+a,plan_version_id='V'+a,task_code='T1',task_name='核查',role_id='R',phase_code='P1',action_text='核查',completion_criteria='提交依据'))
            db.commit()

    def test_scoped_reads_and_write_roles(self):
        self.fixtures()
        for who in ('dispatch','reviewer'):
            c=self.clients[who]
            for path in ('/api/events?activity_id=A','/api/events/EA','/api/plans?event_id=EA','/api/plans/PA/versions','/api/plans/PA/tasks','/api/reports?event_id=EA','/api/reports/QA/versions','/api/roles?event_id=EA'):
                self.assertEqual(c.get(path).status_code,200,(who,path))
            for path in ('/api/events','/api/events?activity_id=B','/api/events/EB?activity_id=A','/api/plans?event_id=EB','/api/plans/PB/tasks?activity_id=A','/api/reports/QB/versions','/api/roles?event_id=EB&activity_id=A','/api/roles','/api/scenes','/api/knowledge/documents'):
                self.assertEqual(c.get(path).status_code,403,(who,path))
        payload={'activity_id':'A','input_mode':'natural_language','raw_text':'隔离测试，待核查'}
        self.assertEqual(self.clients['dispatch'].post('/api/events',json=payload).status_code,200)
        for who in ('reviewer','guard','knowledge'):
            self.assertEqual(self.clients[who].post('/api/events',json=payload).status_code,403)
        self.assertEqual(self.clients['dispatch'].post('/api/events/EA/confirm').status_code,403)
        self.assertEqual(self.clients['reviewer'].post('/api/events/EA/confirm').status_code,200)
        self.assertEqual(self.clients['reviewer'].delete('/api/tasks/TA').status_code,403)
        self.assertEqual(self.clients['dispatch'].delete('/api/tasks/TB?activity_id=A').status_code,403)
        for who in ('guard','cleaner','knowledge'):
            self.assertEqual(self.clients[who].get('/api/events/EA').status_code,403)

    def test_event_and_task_list_cannot_be_confirmed_by_their_author(self):
        self.fixtures()
        with Session(self.engine) as db:
            db.get(Event,'EA').created_by='reviewer'
            plan=db.get(Plan,'PA');plan.status='confirmed';plan.current_version_id='VA'
            db.add(AuditLog(user_id='reviewer',action='tasks.generate',object_type='plans',object_id='PA'))
            db.commit()
        r=self.clients['reviewer'].post('/api/events/EA/confirm')
        self.assertEqual((r.status_code,r.json()['code']),(403,'SELF_REVIEW'))
        r=self.clients['reviewer'].post('/api/plans/PA/confirm-tasks')
        self.assertEqual((r.status_code,r.json()['code']),(403,'SELF_REVIEW'))
        with Session(self.engine) as db:
            self.assertEqual(db.get(Event,'EA').status,'EVENT_ANALYZING')
            db.get(Event,'EA').created_by='dispatch';db.commit()
        self.assertEqual(self.clients['reviewer'].post('/api/events/EA/confirm').status_code,200)

    def test_legacy_approval_execution_and_publication_stay_closed(self):
        self.fixtures()
        for path in ('/api/plans/PA/confirm','/api/reports/QA/confirm'):
            r=self.clients['reviewer'].post(path)
            self.assertEqual(r.status_code,403);self.assertEqual(r.json()['code'],'REVIEW_REQUIRED')
        self.assertEqual(self.clients['dispatch'].post('/api/reports/QA/save-as-case').json()['code'],'AGENT_REVIEW_REQUIRED')
        for who in ('dispatch','reviewer','guard'):
            for action in ('start','complete','fail','cancel'):
                self.assertEqual(self.clients[who].post('/api/tasks/TA/'+action).status_code,403)
            self.assertEqual(self.clients[who].put('/api/tasks/TA/execution',json={}).status_code,403)
        # Existing administrator error order and no side effects are preserved.
        self.assertEqual(self.clients['admin'].post('/api/tasks/TA/start').json()['code'],'TASK_NOT_CONFIRMED')
        with Session(self.engine) as db:db.get(Task,'TA').status='not_started';db.commit()
        for action in ('start','complete','fail','cancel'):
            self.assertEqual(self.clients['admin'].post('/api/tasks/TA/'+action).json()['code'],'WORKBENCH_REQUIRED')
        self.assertEqual(self.clients['admin'].put('/api/tasks/TA/execution',json={}).json()['code'],'WORKBENCH_REQUIRED')
        with Session(self.engine) as db:self.assertEqual(db.get(Task,'TA').status,'not_started')

    def test_classroom_and_student_excluded_even_with_membership(self):
        self.fixtures()
        # A user acquiring a student/teacher identity must not keep legacy access.
        for role in ('student','teacher'):
            with Session(self.engine) as db:db.get(User,'dispatch').role=role;db.commit()
            self.assertEqual(self.clients['dispatch'].get('/api/events/EA').status_code,403)
            self.assertEqual(self.clients['dispatch'].get('/api/roles?activity_id=A').status_code,403)
        with Session(self.engine) as db:
            db.get(User,'dispatch').role='user'
            db.add(TeachingSession(id='CLASS',activity_id='A',teacher_id='admin',title='隔离教学',scenario={'key':'rain'},status='published'))
            db.commit()
        self.assertEqual(self.clients['dispatch'].get('/api/events/EA').status_code,403)
