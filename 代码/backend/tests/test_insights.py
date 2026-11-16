"""小智成效统计：只统计已有记录，并按活动与职责限权。"""
import unittest
from sqlalchemy.orm import Session
from app.models.event import Event
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
import test_workbench as wb


class InsightsTests(unittest.TestCase):
    setUp = wb.WorkbenchTests.setUp
    tearDown = wb.WorkbenchTests.tearDown

    def seed(self):
        with Session(self.engine) as db:
            db.add(Event(id='EA', activity_id='A', event_name='甲', status='EVENT_CLOSED'))
            db.add(Event(id='EB', activity_id='B', event_name='乙', status='EVENT_ANALYZING'))
            db.add(AgentRun(run_type='event_analysis', business_object_type='event', business_object_id='EA', status='success', duration_ms=2000,
                            grounding_json=[{'action': 'repair'}, {'action': 'flag'}]))
            db.add(AgentRun(run_type='event_analysis', business_object_type='event', business_object_id='EB', status='failed', duration_ms=10))
            db.add(AuditLog(user_id='reviewer', action='event.confirm', object_type='events', object_id='EA'))
            db.add(AuditLog(user_id='reviewer', action='event.confirm', object_type='events', object_id='EB'))
            db.commit()

    def test_activity_scope_and_counts(self):
        self.seed()
        d = self.clients['reviewer'].get('/api/insights/summary?activity_id=A').json()['data']
        self.assertEqual(d['chain']['events'], 1)
        a = d['agents'][0]
        self.assertEqual((a['runs'], a['success'], a['failed'], a['avg_seconds']), (1, 1, 0, 2.0))
        self.assertEqual((d['grounding']['repair'], d['grounding']['flag']), (1, 1))
        self.assertEqual([g['count'] for g in d['gates'] if g['action'] == 'event.confirm'], [1])
        total = self.clients['admin'].get('/api/insights/summary').json()['data']
        self.assertEqual(total['chain']['events'], 2)
        self.assertEqual(total['agents'][0]['runs'], 2)

    def test_permissions(self):
        self.seed()
        self.assertEqual(self.clients['guard'].get('/api/insights/summary?activity_id=A').status_code, 403)
        self.assertEqual(self.clients['reviewer'].get('/api/insights/summary').status_code, 403)
        self.assertEqual(self.clients['reviewer'].get('/api/insights/summary?activity_id=B').status_code, 403)


if __name__ == '__main__':
    unittest.main()
