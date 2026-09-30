import unittest,json
from datetime import datetime,timezone,timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.models.workspace import ActivityMember,WorkItem
from app.models.user import User
from app.api.auth import _attempts
from app.services.teaching import SEATS
import test_workbench as wb
from app.models.teaching import TeachingSession
from app.core.config import get_settings
from app.main import allowed_origins
from unittest.mock import patch
from test_risk_reports import model_response,FakeLLM
from app.models.knowledge import KnowledgeDocument

class TeachingTests(unittest.TestCase):
 setUp=wb.WorkbenchTests.setUp
 tearDown=wb.WorkbenchTests.tearDown
 def call(self,c,method,url,p=None):
  r=c.request(method,url,json=p);self.assertEqual(r.status_code,200,r.text);return r.json()['data']
 def classroom(self):
  admin=self.clients['admin']
  self.call(admin,'POST','/api/teaching/teachers',dict(username='teacher1',password=wb.PASSWORD))
  teacher=TestClient(app);self.clients['teacher']=teacher
  self.call(teacher,'POST','/api/auth/login',dict(username='teacher1',password=wb.PASSWORD))
  s=self.call(teacher,'POST','/api/teaching',dict(title='测试班组',scenario='rain'));base='/api/teaching/'+s['id'];self.base=base
  students={}
  for i,seat in enumerate(SEATS):
   current=self.call(teacher,'GET',base)
   self.call(teacher,'POST',base+'/students',dict(username='s_'+seat,password=wb.PASSWORD,seat=seat,student_name='学生'+str(i+1),revision=current['revision']))
   c=TestClient(app);self.clients['s_'+seat]=c;students[seat]=c
   self.call(c,'POST','/api/auth/login',dict(username='s_'+seat,password=wb.PASSWORD))
  return teacher,s,students
 def test_class_scoping_state_and_alternate_dispatch(self):
  t,s,students=self.classroom();base=self.base;a=s['activity_id'];d=students['dispatch']
  other=self.call(t,'POST','/api/teaching',dict(title='第二小组',scenario='power'))
  self.assertEqual(d.get('/api/teaching/'+other['id']).status_code,403)
  self.assertEqual(d.get('/api/workbench/activity-center/'+other['activity_id']).status_code,403)
  self.assertEqual(self.call(d,'GET',base)['scenario']['materials'],'')
  self.assertEqual(t.post('/api/teaching/'+other['id']+'/control',json=dict(action='publish',revision=1)).json()['code'],'INCOMPLETE_ROSTER')
  self.assertEqual(t.post(base+'/control',json=dict(action='publish',revision=1)).status_code,409)
  detail=self.call(t,'GET',base);self.call(t,'POST',base+'/control',dict(action='publish',revision=detail['revision']))
  with Session(self.engine) as db:
   db.add(KnowledgeDocument(id='PRIVATE-REAL',title='复兴岛通道真实内部资料',category='emergency_plan',parsed_text='真实活动内部材料，不得进入教学模型上下文',status='enabled'));db.commit()
  context=self.call(d,'POST','/api/risk-reports/context',dict(activity_id=a))
  self.assertNotIn('PRIVATE-REAL',{x['id'] for x in context['sources']})
  llm=FakeLLM();llm.complete=lambda prompt:json.dumps(model_response(a))
  with patch('app.agents.base.LLMService',return_value=llm):
   generated=self.call(d,'POST','/api/risk-reports/generate',dict(activity_id=a))
  self.assertEqual(generated['draft']['audience'],200)
  self.assertTrue(any(x['action'].startswith('调用小智') for x in self.call(d,'GET',base)['actions']))
  detail=self.call(t,'GET',base)
  self.assertEqual(t.post(base+'/control',json=dict(action='debrief',revision=detail['revision'])).json()['code'],'INCOMPLETE_FLOW')
  self.assertEqual(d.post(base+'/control',json=dict(action='debrief',revision=detail['revision'])).status_code,403)
  self.assertEqual(t.post(base+'/students',json=dict(username='late',password=wb.PASSWORD,seat='dispatch',student_name='临时',revision=detail['revision'])).status_code,409)
  self.assertEqual(self.clients['admin'].post('/api/workbench/members',json=dict(activity_id=a,user_id='guard',duty='executor')).status_code,403)
  f=self.call(d,'POST',f'/api/activities/{a}/quality/findings',dict(title='模拟整改',cause='证据待补',evidence='教师模拟材料'))
  guard=self.call(students['security'],'GET','/api/auth/me')['id']
  response=d.post(f"/api/activities/{a}/quality/findings/{f['id']}/dispatch",json=dict(revision=f['revision'],assignee_id=guard,sop=['模拟核查'],completion_criteria='留存模拟依据',due_at='2099-01-01T00:00:00Z'))
  self.assertEqual(response.json()['code'],'PREPARATION_REQUIRED')
  self.call(self.clients['admin'],'POST','/api/teaching/teachers',dict(username='teacher2',password=wb.PASSWORD))
  outsider=TestClient(app);self.clients['teacher2']=outsider
  self.call(outsider,'POST','/api/auth/login',dict(username='teacher2',password=wb.PASSWORD))
  self.assertEqual(outsider.get(base).status_code,403)
  self.assertEqual(outsider.get('/api/workbench/tasks?activity_id='+a).status_code,403)
 def test_exact_classroom_origins(self):
  settings=get_settings();old=settings.classroom_origins
  try:
   settings.classroom_origins='http://192.168.1.20:5173'
   self.assertIn(settings.classroom_origins,allowed_origins())
   self.assertEqual(self.clients['admin'].post('/api/auth/logout',headers={'Origin':settings.classroom_origins}).status_code,200)
   self.assertEqual(self.clients['guard'].post('/api/auth/logout',headers={'Origin':'http://192.168.1.21:5173'}).status_code,403)
   settings.classroom_origins='http://*.example.com'
   with self.assertRaises(ValueError):allowed_origins()
  finally:settings.classroom_origins=old
 def test_shared_classroom_proxy_logins_still_throttle_bad_accounts(self):
  _attempts.clear()
  for i in range(24):
   name=('dispatch','guard','cleaner','reviewer','knowledge','admin')[i%6]
   self.call(self.clients[name],'POST','/api/auth/login',dict(username=name,password=wb.PASSWORD))
  for i in range(15):self.assertEqual(self.clients['guard'].post('/api/auth/login',json=dict(username='missing',password=wb.PASSWORD)).status_code,401)
  self.assertEqual(self.clients['guard'].post('/api/auth/login',json=dict(username='missing',password=wb.PASSWORD)).status_code,429)
  self.call(self.clients['guard'],'POST','/api/auth/login',dict(username='guard',password=wb.PASSWORD))
 def test_full_classroom_and_isolation(self):
  t,s,students=self.classroom();a=s['activity_id'];base=self.base;d=students['dispatch'];review=students['plan_review'];accept=students['acceptance'];know=students['knowledge']
  config=dict(course='风险评估与预案编制',class_name='本科应急管理班',group_name='第一组',duration_minutes=90,independent_first=True,objectives=['核对依据','独立判断'])
  rev=self.call(t,'GET',base)['revision']
  self.call(t,'PUT',base+'/configuration',{**config,'revision':rev})
  self.assertEqual(t.put(base+'/configuration',json={**config,'revision':rev}).status_code,409)

  self.assertEqual(d.get('/api/workbench/tasks',params={'activity_id':a}).status_code,403)
  detail=self.call(t,'GET',base);self.call(t,'POST',base+'/control',dict(action='publish',revision=detail['revision']))
  self.assertEqual(t.put(base+'/configuration',json={**config,'revision':999}).status_code,409)
  self.assertEqual(d.post('/api/risk-reports/generate',json=dict(activity_id=a)).json()['code'],'INITIAL_JUDGMENT_REQUIRED')
  coaching=dict(observations=['场地排水能力待核实'],questions=['如何核实通道条件？'],suggestions=['补充现场证据再决定措施'],source_ids=['scenario','initial'])
  llm=FakeLLM();llm.complete=lambda prompt:json.dumps(coaching)
  for seat,c in students.items():
   self.assertEqual(c.post(base+'/learning/advice',json=dict(revision=1)).status_code,409)
   r=self.call(c,'POST',base+'/learning/initial',dict(content='先核对模拟证据，区分未知与事实，按岗位职责提出行动。'))
   self.assertEqual(c.post(base+'/learning/initial',json=dict(content='试图覆盖原始独立判断，不应允许覆盖。')).status_code,409)
   self.assertEqual(c.put(base+'/learning/final',json=dict(revision=1,content='先核对模拟证据，再作岗位决定。',reason='不能跳过小智建议直接提交成果。')).json()['code'],'ADVICE_REQUIRED')
   with patch('app.agents.base.LLMService',return_value=llm):
    r=self.call(c,'POST',base+'/learning/advice',dict(revision=r['revision']))
   payload=dict(revision=r['revision'],content='修订：保留待核实事项，补齐证据并交由有权人员确认。',reason='采纳补证建议，否决无依据的安全结论，按职责升级报告。')
   self.call(c,'PUT',base+'/learning/final',payload)
   self.assertEqual(c.put(base+'/learning/final',json=payload).status_code,409)
   own=self.call(c,'GET',base+'/learning');self.assertEqual(len(own),1)
   self.assertTrue(own[0]['advice']['run_ids'])
  self.assertEqual(len(self.call(t,'GET',base+'/learning')),6)
  self.assertEqual(t.post(base+'/learning/initial',json=dict(content='教师不能代替学生提交个人判断。')).status_code,403)
  # Forged real activity membership cannot escape dedicated student identity.
  uid=self.call(d,'GET','/api/auth/me')['id']
  with Session(self.engine) as db:db.add(ActivityMember(activity_id='A',user_id=uid,duty='coordinator'));db.commit()
  self.assertEqual(d.get('/api/workbench/tasks?activity_id=A').status_code,403)
  self.assertEqual(len(self.call(d,'GET','/api/activities')),1)
  self.assertEqual(self.clients['dispatch'].get('/api/workbench/tasks?activity_id='+a).status_code,403)
  self.assertEqual(d.post('/api/teaching',json={'title':'越权','scenario':'rain'}).status_code,403)
  self.assertEqual(t.post('/api/workbench/tasks',json=dict(activity_id=a,assignee_id=uid,title='教师代做',sop=['模拟'],completion_criteria='测试')).status_code,403)
  # Students verify simulated materials through independent workflow.
  q='/api/activities/'+a+'/quality'
  for c in self.call(d,'GET',q)['checks']:
   c=self.call(d,'POST',q+'/checks/'+c['id'],dict(action='assign',revision=c['revision'],owner_id=uid,note='教学核实分配'))
   c=self.call(d,'POST',q+'/checks/'+c['id'],dict(action='submit',revision=c['revision'],valid_until=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),note='模拟证据：教师材料与课堂现场核查记录，非真实核验'))
   self.assertEqual(accept.post(q+'/checks/'+c['id'],json=dict(action='verify',revision=c['revision'],note='越岗审核')).status_code,403)
   self.call(review,'POST',q+'/checks/'+c['id'],dict(action='verify',revision=c['revision'],note='独立核对模拟资料'))
  draft={'name':'教学方案','personnel':[{'role':'保安'}],'risks':[{'name':'潜在积水'}]}
  p=self.call(d,'POST',f'/api/activities/{a}/preparations',dict(draft=draft,source=json.dumps(draft),body='模拟风险报告',planBody='模拟活动预案'))
  r=self.call(d,'POST',f"/api/workbench/preparations/{p['id']}/submit")
  self.assertEqual(accept.post(f"/api/workbench/reviews/{r['id']}/decision",json=dict(action='approve',note='越岗审核',content_checked=True)).status_code,403)
  self.call(review,'POST',f"/api/workbench/reviews/{r['id']}/decision",dict(action='approve',note='核对课堂模拟成果，同意用于教学',content_checked=True))
  approved=self.call(d,'GET',f'/api/activities/{a}/preparations')[0]
  for seat in ('security','cleaning'):
   c=students[seat];person=self.call(c,'GET','/api/auth/me')['id']
   payload=dict(activity_id=a,assignee_id=person,title='教学'+seat,sop=['模拟检查'],completion_criteria='提交模拟证据',require_photo=True)
   self.assertEqual(d.post('/api/workbench/tasks',json=payload).status_code,400)
   w=self.call(d,'POST','/api/workbench/tasks',{**payload,'preparation_version_id':approved['id']})
   w=self.call(c,'POST',f"/api/workbench/tasks/{w['id']}/action",dict(action='start',revision=w['revision']))
   upload=c.post(f"/api/workbench/tasks/{w['id']}/photos",files={'file':('模拟.png',wb.PNG,'image/png')});self.assertEqual(upload.status_code,200);w=upload.json()['data']
   w=self.call(c,'POST',f"/api/workbench/tasks/{w['id']}/action",dict(action='submit',revision=w['revision'],note='已完成课堂模拟检查',checked_steps=[0]))
   self.assertEqual(review.post(f"/api/workbench/tasks/{w['id']}/action",json=dict(action='accept',revision=w['revision'],note='越岗验收')).status_code,403)
   self.call(accept,'POST',f"/api/workbench/tasks/{w['id']}/action",dict(action='accept',revision=w['revision'],note='独立核对模拟照片与步骤'))
  exps=self.call(know,'GET','/api/workbench/experiences?activity_id='+a)
  for e in exps:self.call(know,'POST',f"/api/workbench/experiences/{e['id']}/decision",dict(action='publish',revision=e['revision'],note='已核对来源，仅用于课堂模拟复用'))
  detail=self.call(t,'GET',base);self.assertTrue(all(x['done'] for x in detail['progress']))
  self.call(t,'POST',base+'/control',dict(action='debrief',revision=detail['revision']))
  self.assertEqual(d.post(f'/api/activities/{a}/preparations',json=dict(draft=draft,source=json.dumps(draft),body='尝试修改',planBody='尝试修改')).status_code,409)
  for seat,c in students.items():
   self.call(c,'POST',base+'/reflections',dict(content='本轮根据模拟证据履职，下轮完善交接并核查小智建议。'))
   me=self.call(c,'GET','/api/auth/me')['id'];detail=self.call(t,'GET',base)
   evidence=[x['id'] for x in detail['actions'] if x['user_id']==me]
   self.assertTrue(evidence)
   self.assertTrue(any(x.startswith('learning:') for x in evidence))
   invalid=dict(scores=dict(evidence=20,judgment=19,collaboration=21,reflection=20),feedback='不能引用其他学生或不存在的记录作为依据。',evidence_ids=['work:another-student:0'])
   self.assertEqual(t.put(base+'/grades/'+me,json=invalid).json()['code'],'INVALID_EVIDENCE')
   self.assertEqual(c.put(base+'/grades/'+me,json=invalid).status_code,403)
   self.call(t,'PUT',base+'/grades/'+me,dict(scores=dict(evidence=20,judgment=19,collaboration=21,reflection=20),feedback='根据本人的操作与反思评分，建议进一步明确证据来源。',evidence_ids=evidence))
   self.assertEqual(t.put(base+'/grades/'+me,json={**invalid,'evidence_ids':evidence,'revision':0}).status_code,409)
   self.assertEqual(self.call(c,'GET',base)['grades'],[])
  detail=self.call(t,'GET',base)
  self.call(t,'POST',base+'/control',dict(action='complete',revision=detail['revision'],summary='课堂总结：证据先行、职责分离；改进风险依据和交接说明。'))
  for c in students.values():
   self.assertEqual(c.post(base+'/learning/advice',json=dict(revision=3)).status_code,403)
   result=self.call(c,'GET',base);self.assertEqual(len(result['grades']),1);me=self.call(c,'GET','/api/auth/me')['id'];self.assertTrue(all(x['user_id']==me for x in result['actions']))
  with Session(self.engine) as db:self.assertEqual(db.query(WorkItem).filter_by(activity_id='A').count(),0)

 def test_coach_failure_and_foreign_class(self):
  t,s,students=self.classroom();base=self.base;d=students['dispatch']
  detail=self.call(t,'GET',base);self.call(t,'POST',base+'/control',dict(action='publish',revision=detail['revision']))
  other=self.call(t,'POST','/api/teaching',dict(title='另一个班组',scenario='power'))
  self.assertEqual(d.get('/api/teaching/'+other['id']+'/learning').status_code,403)
  self.call(d,'POST',base+'/learning/initial',dict(content='先查证据是否充分，再选择适合本岗位的行动。'))
  llm=FakeLLM();llm.complete=lambda prompt:json.dumps(dict(observations=['待核实'],questions=['证据在哪里'],suggestions=['补证'],source_ids=['invented']))
  with patch('app.agents.base.LLMService',return_value=llm):
   response=d.post(base+'/learning/advice',json=dict(revision=1))
  self.assertNotEqual(response.status_code,200)
  record=self.call(d,'GET',base+'/learning')[0]
  self.assertEqual(record['revision'],1);self.assertEqual(record['advice'],{})
  # Optional-assistance classes can proceed with human reasoning after a model failure.
  self.call(d,'PUT',base+'/learning/final',dict(revision=1,content='模型失败后按课堂资料自行补充核查，保留事实与未知。',reason='没有采用不可验证的模型建议，依据本课材料独立修订。'))
