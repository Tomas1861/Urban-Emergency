import unittest,json
from datetime import datetime,timedelta,timezone
from sqlalchemy.orm import Session
from app.models.workspace import ActivityCheck,ActivityMember
import test_workbench as wb

class QualityTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    act=wb.WorkbenchTests.act
    photo=wb.WorkbenchTests.photo
    def data(self,r):
        self.assertEqual(r.status_code,200,r.text);return r.json()['data']
    def test_check_lifecycle_and_expiry(self):
        base='/api/activities/A/quality'
        with Session(self.engine) as db:db.query(ActivityCheck).delete();db.commit()
        self.data(self.clients['dispatch'].post(base+'/initialize'))
        row=self.data(self.clients['dispatch'].get(base))['checks'][0]
        def action(who,r,action,**args):return self.clients[who].post(base+'/checks/'+r['id'],json=dict(revision=r['revision'],action=action,note='测试证据Q1',**args))
        r=self.data(action('dispatch',row,'assign',owner_id='guard'))
        self.assertEqual(action('cleaner',r,'submit').status_code,403)
        r=self.data(action('guard',r,'submit',valid_until=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat()))
        with Session(self.engine) as db:db.add(ActivityMember(activity_id='A',user_id='guard',duty='reviewer'));db.commit()
        self.assertEqual(action('guard',r,'verify').json()['code'],'SELF_REVIEW')
        v=self.data(action('reviewer',r,'verify'));self.assertEqual(v['status'],'verified')
        self.assertEqual(action('dispatch',row,'assign',owner_id='guard').status_code,409)
        self.assertEqual(self.clients['dispatch'].get('/api/activities/B/quality').status_code,403)
        with Session(self.engine) as db:db.get(ActivityCheck,r['id']).valid_until='2000-01-01T00:00:00+00:00';db.commit()
        self.assertEqual(self.data(self.clients['reviewer'].get(base))['checks'][0]['status'],'expired')
        self.assertEqual(self.data(action('reviewer',v,'reopen'))['status'],'pending')
    def test_approval_gates(self):
        d=self.clients['dispatch'];r=self.clients['reviewer'];draft={'name':'测试','personnel':[{'role':'保安'}],'risks':[{'name':'风险'}]}
        v=self.data(d.post('/api/activities/A/preparations',json=dict(draft=draft,source=json.dumps(draft),body='报告',planBody='预案')))
        review=self.data(d.post('/api/workbench/preparations/'+v['id']+'/submit'));url='/api/workbench/reviews/'+review['id']+'/decision'
        self.assertEqual(r.post(url,json={'action':'approve','note':'核对'}).json()['code'],'CONTENT_UNCHECKED')
        with Session(self.engine) as db:db.query(ActivityCheck).delete();db.commit()
        self.assertEqual(r.post(url,json={'action':'approve','note':'核对','content_checked':True}).json()['code'],'FACTS_UNVERIFIED')
        self.data(r.post(url,json={'action':'reject','note':'待核实'}))
    def test_corrective_closure_and_reopen(self):
        base='/api/activities/A/quality';d=self.clients['dispatch'];r=self.clients['reviewer']
        f=self.data(d.post(base+'/findings',json={'title':'证据不足','cause':'范围待验证','evidence':'Q1'}));url=base+'/findings/'+f['id']
        p={'revision':f['revision'],'assignee_id':'guard','sop':['补充全景','核对依据'],'completion_criteria':'照片可查','due_at':(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()}
        f=self.data(d.post(url+'/dispatch',json=p));w=f['work'];decision={'revision':f['revision'],'action':'close','note':'复验Q2'}
        self.assertEqual(r.post(url+'/decision',json=decision).json()['code'],'NOT_ACCEPTED')
        w=self.data(self.act('guard',w,'start'));w=self.photo(w);w=self.data(self.act('guard',w,'submit',checked_steps=[0,1]));self.data(self.act('reviewer',w,'accept'))
        with Session(self.engine) as db:db.add(ActivityMember(activity_id='A',user_id='guard',duty='reviewer'));db.commit()
        self.assertEqual(self.clients['guard'].post(url+'/decision',json=decision).json()['code'],'SELF_REVIEW')
        f=self.data(r.post(url+'/decision',json=decision));self.assertEqual(f['status'],'closed')
        f=self.data(r.post(url+'/decision',json={'revision':f['revision'],'action':'reopen','note':'仍有遗漏'}));self.assertEqual(f['status'],'open');self.assertIsNone(f['work'])
        self.assertTrue(any(h.get('work_id')==w['id'] for h in f['history']))
    def test_rule_generation_change_and_adjustment(self):
        from app.models.activity import Activity
        from app.services.activity_checks import approval_checks
        from app.core.exceptions import BusinessError
        base='/api/activities/A/quality';d=self.clients['dispatch'];g=self.clients['guard']
        with Session(self.engine) as db:
            db.query(ActivityCheck).delete();db.get(Activity,'A').location='复兴岛公园';db.commit()
        items=self.data(d.get(base))['checks'];keys={r['key'] for r in items}
        self.assertTrue({'capacity','weather','temporary','crowd'}<=keys)
        self.assertTrue(all(r['status']=='pending' and r['trigger'] and r['requirements'] for r in items))
        self.assertEqual(len(self.data(d.get(base))['checks']),len(items))
        row=items[0];p={'title':row['title'],'requirements':'需要现场照片和容量材料','note':'针对场地补充','revision':row['revision']}
        self.assertEqual(g.post(base+'/requirements/'+row['id'],json=p).status_code,403)
        changed=self.data(d.post(base+'/requirements/'+row['id'],json=p));self.assertIn(p['requirements'],changed['requirements'])
        self.assertEqual(d.post(base+'/requirements/'+row['id'],json=p).status_code,409)
        with Session(self.engine) as db:
            for r in db.query(ActivityCheck).filter_by(activity_id='A'):r.status='verified';r.valid_until='2099-01-01T00:00:00+00:00'
            db.commit();approval_checks(db,'A')
            db.get(Activity,'A').expected_attendance=2000;db.commit()
            with self.assertRaises(BusinessError):approval_checks(db,'A')
        updated={r['key']:r['status'] for r in self.data(d.get(base))['checks']}
        self.assertEqual(updated['capacity'],'pending');self.assertEqual(updated['crowd'],'pending')
        self.assertEqual(updated['staffing'],'verified');self.assertEqual(updated['resources'],'verified')
        new=self.data(d.post(base+'/requirements',json={'title':'补充临水核查','requirements':'提供临水边界核查记录','note':'现场特有条件'}));self.assertEqual(new['status'],'pending')
