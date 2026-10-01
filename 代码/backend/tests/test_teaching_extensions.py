import unittest
from sqlalchemy.orm import Session
from app.models.teaching import TeachingSession,TeachingLearning,TeachingSeat
from app.core.config import get_settings
import test_teaching as teaching
import test_workbench as wb
class ExtensionTests(unittest.TestCase):
 setUp=wb.WorkbenchTests.setUp
 tearDown=wb.WorkbenchTests.tearDown
 call=teaching.TeachingTests.call
 classroom=teaching.TeachingTests.classroom
 def test_controls_and_difficulty(self):
  t,s,users=self.classroom();b=self.base;d=users['dispatch']
  def control(action):
   x=self.call(t,'GET',b);return self.call(t,'POST',b+'/control',dict(action=action,revision=x['revision'],summary='教师调整课堂安排与材料准备'))
  x=self.call(t,'GET',b)
  self.call(t,'PUT',b+'/configuration',dict(revision=x['revision'],course='应急预案编制',class_name='教学班',group_name='第一组',duration_minutes=90,objectives=['核实依据'],conditions=['missing','conflict','limited']))
  self.assertIn('冲突信息',self.call(t,'GET',b)['scenario']['materials'])
  control('publish');control('pause')
  self.assertEqual(d.post(b+'/learning/initial',json={'content':'先核对现场资料的来源和时间'}).status_code,403)
  self.assertEqual(d.post('/api/activities/'+s['activity_id']+'/quality/findings',json=dict(title='模拟问题',cause='来源未知',evidence='教师模拟资料')).status_code,409)
  x=self.call(t,'GET',b);p=dict(title='通道封闭',content='【教学模拟】东侧通道封闭，需要核对替代路线',revision=x['revision'])
  self.assertEqual(d.post(b+'/changes',json=p).status_code,403)
  self.call(t,'POST',b+'/changes',p);self.assertEqual(t.post(b+'/changes',json=p).status_code,409)
  self.assertEqual(len(self.call(d,'GET',b)['scenario']['changes']),1)
  control('resume');self.call(d,'POST',b+'/learning/initial',dict(content='先核实新情境下的通道与岗位安排'))
  control('stop');x=self.call(t,'GET',b);self.assertEqual(x['status'],'debrief');self.assertFalse(all(r['done'] for r in x['progress']))
 def test_round_rotation_and_isolation(self):
  t,s,users=self.classroom();b=self.base
  with Session(self.engine) as db:db.get(TeachingSession,s['id']).status='completed';db.commit()
  old=self.call(t,'GET',b);p=dict(revision=old['revision'],title='第二轮模拟实践',rotation=1,strategy='先核实信息来源再安排有限保障力量')
  new=self.call(t,'POST',b+'/next-round',p);target='/api/teaching/'+new['id'];current=self.call(t,'GET',target)
  a={r['user_id']:r['seat'] for r in old['roster']};c={r['user_id']:r['seat'] for r in current['roster']}
  self.assertEqual(set(a),set(c));self.assertTrue(all(a[k]!=c[k] for k in a));self.assertNotEqual(s['activity_id'],new['activity_id']);self.assertEqual(current['status'],'draft')
  self.assertEqual(t.post(b+'/next-round',json=p).status_code,409)
  self.assertEqual(users['dispatch'].get(target+'/comparison').status_code,403)
  rows=self.call(t,'GET',target+'/comparison')['rows'];self.assertEqual(len(rows),6);self.assertTrue(all(not r['after']['actions'] for r in rows))
 def test_ai_assessment_snapshot_and_privacy(self):
  t,s,users=self.classroom();b=self.base
  with Session(self.engine) as db:
   db.get(TeachingSession,s['id']).status='debrief';uid=db.query(TeachingSeat).filter_by(session_id=s['id'],seat='dispatch').one().user_id
   db.add(TeachingLearning(session_id=s['id'],user_id=uid,initial='需要确认通道',advice={'content':{'suggestions':['核对来源']}},final='先核实来源再分派任务',reason='缺少证据',history=[]));db.commit()
  p=dict(learning_revision=1,initial_quality=2,final_quality=3,suggestion_quality=3,errors='未发现明确错误',missed='遗漏替代路线',human_boundary='现场通道条件仍需人工核实并判断',rationale='修订稿补充来源核查但替代路线仍需补证')
  self.call(t,'POST',b+'/ai-evaluations/'+uid,p)
  self.assertEqual(self.call(t,'GET',b+'/ai-evaluations')[0]['content']['snapshot']['initial'],'需要确认通道')
  self.assertEqual(users['dispatch'].post(b+'/ai-evaluations/'+uid,json=p).status_code,403)
  self.assertEqual(users['security'].get(b+'/ai-evaluations').status_code,403)
  self.assertEqual(t.post(b+'/ai-evaluations/'+uid,json={**p,'learning_revision':2}).status_code,409)
 def test_deployment_flags(self):
  s=get_settings();old=(s.auth_cookie_secure,s.setup_enabled)
  try:
   s.auth_cookie_secure=True;s.setup_enabled=False
   r=self.clients['admin'].post('/api/auth/login',json={'username':'admin','password':wb.PASSWORD});self.assertEqual(r.status_code,200);self.assertIn('Secure',r.headers['set-cookie'])
   self.assertEqual(self.clients['admin'].post('/api/auth/setup',json={'username':'test','password':'abc12345'}).json()['code'],'SETUP_DISABLED')
  finally:s.auth_cookie_secure,s.setup_enabled=old
 def test_document_search_pagination_and_expiry(self):
  from app.models.external_data import ExternalDocument
  with Session(self.engine) as db:
   for i,expiry in enumerate(['2099-01-01T00:00:00Z','2099-01-01T00:00:00Z','2000-01-01T00:00:00Z']):
    db.add(ExternalDocument(activity_id='A',series='SERIES'+str(i),version=1,title='测试'+str(i),source='合成材料',content='Straße 100% 模拟预案',digest='x',author_id='dispatch',valid_until=expiry,status='published',history=[]))
   db.commit()
  result=self.call(self.clients['dispatch'],'GET','/api/activities/A/external/documents?query=STRASSE&limit=1&offset=1')
  self.assertEqual(result['total'],2);self.assertEqual(len(result['items']),1)
  result=self.call(self.clients['dispatch'],'GET','/api/activities/A/external/documents?query=100%25&limit=10')
  self.assertEqual(result['total'],2)
 def test_interrupted_experience_is_visible_and_retryable(self):
  from app.models.workspace import Experience
  from app.services.experience_service import recover_interrupted
  work=wb.WorkbenchTests.create_task(self)
  with Session(self.engine) as db:
   db.add(Experience(id='INTERRUPTED',activity_id='A',work_id=work['id'],author_id='knowledge',title='模拟任务',content='',scope='',status='generating',history=[]));db.commit()
  recover_interrupted(self.engine)
  with Session(self.engine) as db:
   r=db.get(Experience,'INTERRUPTED');self.assertEqual(r.status,'generation_failed');self.assertEqual(r.history[-1]['action'],'agent_failed')
