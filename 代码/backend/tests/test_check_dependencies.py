import unittest
from sqlalchemy.orm import Session
from app.models.activity import Activity,Scene
from app.models.workspace import ActivityCheck
from app.services.activity_checks import synchronize,approval_checks,requirements,digest
import test_workbench as wb

class DependencyTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown

    def prepare(self,db):
        db.query(ActivityCheck).delete()
        a=db.get(Activity,'A');a.expected_attendance=1500
        db.add(Scene(id='CHECK-SCENE',activity_id='A',name='测试场地',description='现场说明',metadata_json={'entrances':['东门'],'base_resources':'物资1'}))
        db.commit();synchronize(db,'A')
        for r in db.query(ActivityCheck).filter_by(activity_id='A'):
            r.status='verified';r.evidence='原核验依据';r.valid_until='2099-01-01T00:00:00+00:00'
        db.commit()
        return a

    def rows(self,db):return {r.key:r for r in db.query(ActivityCheck).filter_by(activity_id='A')}

    def test_description_and_resources_only_invalidate_dependencies(self):
        with Session(self.engine) as db:
            self.prepare(db)
            db.get(Scene,'CHECK-SCENE').description='现场说明修订';db.commit();synchronize(db,'A')
            rows=self.rows(db)
            self.assertEqual(rows['access'].status,'pending')
            for key in ['capacity','staffing','resources','crowd']:self.assertEqual(rows[key].status,'verified',key)
            db.get(Scene,'CHECK-SCENE').metadata_json={'entrances':['东门'],'base_resources':'物资2'};db.commit();synchronize(db,'A')
            rows=self.rows(db);self.assertEqual(rows['resources'].status,'pending');self.assertEqual(rows['staffing'].status,'verified')
            self.assertEqual(rows['resources'].evidence,'原核验依据')
            versions={k:r.revision for k,r in rows.items()};synchronize(db,'A')
            self.assertEqual(versions,{k:r.revision for k,r in self.rows(db).items()})

    def test_retirement_reactivation_approval_and_stale_actions(self):
        with Session(self.engine) as db:
            a=self.prepare(db);crowd=self.rows(db)['crowd'];identifier=crowd.id;oldrev=crowd.revision
            a.expected_attendance=100;db.commit();synchronize(db,'A')
            rows=self.rows(db);self.assertEqual(rows['crowd'].status,'inactive')
            for row in rows.values():
                if row.status!='inactive':row.status='verified'
            db.commit();approved=approval_checks(db,'A');self.assertNotIn(identifier,[r['id'] for r in approved])
        response=self.clients['dispatch'].post('/api/activities/A/quality/checks/'+identifier,json={'revision':oldrev,'action':'reopen','note':'旧窗口'})
        self.assertEqual(response.json()['code'],'CHECK_INACTIVE')
        with Session(self.engine) as db:
            db.get(Activity,'A').expected_attendance=1800;db.commit();synchronize(db,'A')
            row=self.rows(db)['crowd'];self.assertEqual(row.id,identifier);self.assertEqual(row.status,'pending')
            self.assertEqual(row.evidence,'原核验依据');self.assertTrue(any(h.get('active') is False for h in row.history))

    def test_human_adjustment_is_not_retired(self):
        with Session(self.engine) as db:
            a=self.prepare(db);row=self.rows(db)['crowd']
            row.history=[*row.history,{'action':'adjust_requirements','requirements':'即使人数少也核对临水客流','note':'现场条件'}]
            a.expected_attendance=100;db.commit();synchronize(db,'A')
            self.assertEqual(self.rows(db)['crowd'].status,'pending')

    def test_legacy_baseline_preserves_only_unchanged_facts(self):
        with Session(self.engine) as db:
            a=self.prepare(db);scenes=db.query(Scene).filter_by(activity_id='A').order_by(Scene.id).all()
            old=digest(['activity-checks-v1',a.name,a.type,a.location,a.expected_attendance,a.description,str(a.start_time),str(a.end_time),requirements(db,'A'),[(x.id,x.name,x.description,x.metadata_json) for x in scenes]])
            for row in self.rows(db).values():row.history=[{'action':'rule_sync','rule_version':'activity-checks-v1','fingerprint':old}]
            db.commit();synchronize(db,'A');self.assertTrue(all(r.status=='verified' for r in self.rows(db).values()))
            row=self.rows(db)['staffing'];row.history=[{'action':'rule_sync','rule_version':'activity-checks-v1','fingerprint':'stale'}];db.commit();synchronize(db,'A')
            self.assertEqual(self.rows(db)['staffing'].status,'pending')
