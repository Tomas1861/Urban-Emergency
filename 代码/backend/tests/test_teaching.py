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
 def classroom(self,scenario='rain'):
  admin=self.clients['admin']
  self.call(admin,'POST','/api/teaching/teachers',dict(username='teacher1',password=wb.PASSWORD))
  teacher=TestClient(app);self.clients['teacher']=teacher
  self.call(teacher,'POST','/api/auth/login',dict(username='teacher1',password=wb.PASSWORD))
  s=self.call(teacher,'POST','/api/teaching',dict(title='测试班组',scenario=scenario));base='/api/teaching/'+s['id'];self.base=base
  students={}
  for i,seat in enumerate(SEATS):
   current=self.call(teacher,'GET',base)
   self.call(teacher,'POST',base+'/students',dict(username='s_'+seat,password=wb.PASSWORD,seat=seat,student_name='学生'+str(i+1),revision=current['revision']))
   c=TestClient(app);self.clients['s_'+seat]=c;students[seat]=c
   self.call(c,'POST','/api/auth/login',dict(username='s_'+seat,password=wb.PASSWORD))
  return teacher,s,students
 def batch_payload(self):
  from uuid import uuid4
  return dict(request_id=str(uuid4()),title='跨课程强降雨实践',scenario='rain',class_names=['应急一班','应急二班'],group_names=['第一组','第二组'],teaching=dict(course='风险管理',courses=['风险管理','应急指挥'],duration_minutes=90,objectives=['核实来源并说明决策依据'],independent_first=True,conditions=['missing']))

 def test_batch_classes_preserve_courses_isolation_and_retry(self):
  from app.models.activity import Activity
  c=self.clients['admin'];p=self.batch_payload()
  with Session(self.engine) as db:before=db.query(Activity).count()
  result=self.call(c,'POST','/api/teaching/batch',p)
  self.assertEqual(result['count'],4);self.assertEqual(len({s['activity_id'] for s in result['sessions']}),4)
  combinations=set()
  for item in result['sessions']:
   base='/api/teaching/'+item['id'];d=self.call(c,'GET',base);t=d['scenario']['teaching']
   self.assertEqual(d['status'],'draft');self.assertEqual(d['roster'],[])
   self.assertEqual(t['courses'],['风险管理','应急指挥']);self.assertEqual(t['course'],'风险管理')
   combinations.add((t['class_name'],t['group_name']))
   self.assertEqual(c.post(base+'/control',json=dict(action='publish',revision=d['revision'])).status_code,400)
  self.assertEqual(combinations,{(a,b) for a in p['class_names'] for b in p['group_names']})
  self.assertEqual(self.call(c,'POST','/api/teaching/batch',p),result)
  self.assertEqual(c.post('/api/teaching/batch',json={**p,'title':'变更后的请求'}).status_code,409)
  with Session(self.engine) as db:self.assertEqual(db.query(Activity).count(),before+4)
  # Editing one classroom never edits its sibling; old single-course clients preserve secondary courses.
  first='/api/teaching/'+result['sessions'][0]['id'];d=self.call(c,'GET',first);config={**d['scenario']['teaching'],'revision':d['revision'],'duration_minutes':120};config.pop('courses')
  self.call(c,'PUT',first+'/configuration',config)
  self.assertEqual(self.call(c,'GET',first)['scenario']['teaching']['courses'],p['teaching']['courses'])
  self.assertEqual(self.call(c,'GET','/api/teaching/'+result['sessions'][1]['id'])['scenario']['teaching']['duration_minutes'],90)
  config=self.call(c,'GET',first);self.call(c,'PUT',first+'/configuration',{**config['scenario']['teaching'],'revision':config['revision'],'courses':['灾害学','应急决策']})
  self.assertEqual(self.call(c,'GET',first)['scenario']['teaching']['course'],'灾害学')

 def test_batch_validation_and_teacher_option_scope(self):
  c=self.clients['admin'];p=self.batch_payload()
  for patch_value in [dict(class_names=[]),dict(group_names=['第一组',' 第一组 ']),dict(class_names=[' ']),dict(teaching={**p['teaching'],'courses':['风险管理',' 风险管理 ']}),dict(class_names=['班'+str(i) for i in range(5)],group_names=['组'+str(i) for i in range(5)])]:
   self.assertEqual(c.post('/api/teaching/batch',json={**p,**patch_value}).status_code,422)
  self.assertEqual(self.call(c,'GET','/api/teaching')['sessions'],[])
  self.call(c,'POST','/api/teaching/batch',p)
  self.call(c,'POST','/api/teaching/teachers',dict(username='batch_teacher',password=wb.PASSWORD))
  t=TestClient(app);self.clients['batch_teacher']=t;self.call(t,'POST','/api/auth/login',dict(username='batch_teacher',password=wb.PASSWORD))
  self.assertEqual(self.call(t,'GET','/api/teaching')['teaching_options'],dict(courses=[],classes=[],groups=[]))
  own=self.call(t,'POST','/api/teaching/batch',{**p,'class_names':['教师自有班']})
  self.assertEqual(own['count'],2)
  self.assertEqual(self.call(t,'GET','/api/teaching')['teaching_options']['classes'],['教师自有班'])
  self.assertEqual(c.get('/api/teaching/'+own['sessions'][0]['id']).status_code,200)
  other=self.call(c,'GET','/api/teaching')['sessions']
  protected=next(s for s in other if s['id'] not in {r['id'] for r in own['sessions']})
  self.assertEqual(t.get('/api/teaching/'+protected['id']).status_code,403)
  self.assertEqual(self.clients['guard'].post('/api/teaching/batch',json=p).status_code,403)

 def test_batch_failure_rolls_back_all_classes_and_activities(self):
  from app.models.activity import Activity
  from app.api.teaching import create_class
  c=self.clients['admin'];p=self.batch_payload()
  with Session(self.engine) as db:before=db.query(Activity).count()
  count=0
  def failing(*args,**kwargs):
   nonlocal count
   count+=1
   if count==2:raise RuntimeError('synthetic transaction failure')
   return create_class(*args,**kwargs)
  with patch('app.api.teaching.create_class',side_effect=failing):
   with self.assertRaises(RuntimeError):c.post('/api/teaching/batch',json=p)
  with Session(self.engine) as db:
   self.assertEqual(db.query(Activity).count(),before);self.assertEqual(db.query(TeachingSession).count(),0)
  self.assertEqual(self.call(c,'POST','/api/teaching/batch',p)['count'],4)
 def test_eight_scenarios_create_and_keep_frozen_materials_when_settings_change(self):
  from app.services.teaching import SCENARIOS
  admin=self.clients['admin'];catalog=self.call(admin,'GET','/api/teaching')['scenarios']
  self.assertEqual(set(catalog),{'rain','power','fire','crowd','typhoon','hazmat','health','pollution'})
  for key,sc in catalog.items():
   with self.subTest(scenario=key):
    config=dict(course=sc['courses'][0],class_name='情境验证班',group_name='第一组',objectives=sc['objectives'],duration_minutes=sc['duration_minutes'],independent_first=True,conditions=['missing'])
    created=self.call(admin,'POST','/api/teaching',dict(title=sc['title']+'课堂',scenario=key,teaching=config));base='/api/teaching/'+created['id']
    detail=self.call(admin,'GET',base)
    self.assertEqual(detail['status'],'draft');self.assertEqual(detail['scenario']['key'],key)
    self.assertEqual(set(detail['briefs']),set(SEATS));self.assertEqual(detail['scenario']['teaching'],config)
    self.assertIn(sc['execution']['cleaning'][0],detail['briefs']['cleaning']['task'])
    self.assertEqual(detail['scenario']['base_materials'],sc['materials'])
    frozen=detail['briefs']
    # A catalog update must never rewrite material already assigned to this class.
    with patch.dict(SCENARIOS[key],{'materials':'新版本情境，不能覆盖既有课堂'}):
     self.call(admin,'PUT',base+'/configuration',{**config,'conditions':['conflict'],'revision':detail['revision']})
    saved=self.call(admin,'GET',base)
    self.assertEqual(saved['briefs'],frozen)
    self.assertIn(sc['materials'],saved['scenario']['materials'])
    self.assertNotIn('新版本情境',saved['scenario']['materials'])
    activity=self.call(admin,'GET','/api/workbench/activity-center/'+created['activity_id'])
    self.assertIn(saved['scenario']['materials'],activity['description'])
  count=len(self.call(admin,'GET','/api/teaching')['sessions'])
  for payload in ({'title':'无效案例','scenario':'unknown'},{'title':'  ','scenario':'fire'}):
   self.assertEqual(admin.post('/api/teaching',json=payload).status_code,422)
  self.assertEqual(len(self.call(admin,'GET','/api/teaching')['sessions']),count)

 def test_new_scenario_reaches_student_brief_coach_and_rotated_next_round(self):
  t,s,students=self.classroom('hazmat');base=self.base;c=students['cleaning']
  detail=self.call(t,'GET',base)
  self.call(t,'POST',base+'/control',dict(action='publish',revision=detail['revision']))
  detail=self.call(c,'GET',base)
  self.assertIn('不开展物质清理或取样',detail['briefs']['cleaning']['task'])
  initial=self.call(c,'POST',base+'/learning/initial',{'content':'先记录模拟材料里的未知信息，再请求专业人员核验，不处理不明物质。'})
  llm=FakeLLM();llm.complete=lambda prompt:json.dumps(dict(observations=['物质信息待核实'],questions=['哪些信息需要专业核验？'],suggestions=['记录来源并移交专业人员核验'],source_ids=['scenario','brief','initial']))
  with patch('app.agents.base.LLMService',return_value=llm):
   result=self.call(c,'POST',base+'/learning/advice',{'revision':initial['revision']})
  self.assertEqual(result['advice']['sources']['brief'],detail['briefs']['cleaning'])
  self.assertEqual(result['advice']['sources']['scenario']['key'],'hazmat')
  # Next-round copying is checked independently of the existing workflow completion test.
  with Session(self.engine) as db:
   row=db.get(TeachingSession,s['id']);row.status='completed';db.commit()
  current=self.call(t,'GET',base)
  next_class=self.call(t,'POST',base+'/next-round',dict(revision=current['revision'],title='疑似泄漏第二轮',rotation=1,strategy='先核对来源再提出专业核验请求，并保留每次交接的依据'))
  next_detail=self.call(t,'GET','/api/teaching/'+next_class['id'])
  self.assertEqual(next_detail['scenario']['base_materials'],detail['scenario']['base_materials'])
  self.assertEqual(next_detail['briefs'],detail['briefs']);self.assertEqual(next_detail['status'],'draft')
  self.assertEqual(len(next_detail['roster']),6)

 def test_legacy_class_retains_original_materials_and_generic_briefs(self):
  from app.services.teaching import BRIEFS
  admin=self.clients['admin']
  created=self.call(admin,'POST','/api/teaching',dict(title='历史课堂',scenario='rain'));base='/api/teaching/'+created['id']
  with Session(self.engine) as db:
   row=db.get(TeachingSession,created['id'])
   row.scenario={k:v for k,v in row.scenario.items() if k not in ('briefs','base_materials')}
   row.scenario={**row.scenario,'materials':'历史课堂独有资料，必须保留。'};db.commit()
  current=self.call(admin,'GET',base)
  self.assertEqual(current['briefs'],BRIEFS)
  config=dict(course='历史课程',class_name='历史班级',group_name='第一组',objectives=['核实未知事项'],duration_minutes=90,independent_first=True,conditions=['limited'],revision=current['revision'])
  self.call(admin,'PUT',base+'/configuration',config)
  current=self.call(admin,'GET',base)
  self.assertTrue(current['scenario']['materials'].startswith('历史课堂独有资料，必须保留。'))
  self.assertEqual(current['briefs'],BRIEFS)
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

 def test_required_advice_does_not_block_when_model_fails(self):
  # T02：要求先独立判断的课堂，模型失败后留痕放行，不再卡住修订。
  t,s,students=self.classroom();base=self.base;d=students['dispatch']
  config=dict(course='风险评估与预案编制',class_name='本科应急管理班',group_name='第一组',duration_minutes=90,independent_first=True,objectives=['核对依据'])
  self.call(t,'PUT',base+'/configuration',{**config,'revision':self.call(t,'GET',base)['revision']})
  self.call(t,'POST',base+'/control',dict(action='publish',revision=self.call(t,'GET',base)['revision']))
  self.call(d,'POST',base+'/learning/initial',dict(content='先查证据是否充分，再选择适合本岗位的行动。'))
  payload=dict(revision=1,content='模型失败后按课堂资料自行补充核查，保留事实与未知。',reason='未取得小智建议，依据本课材料自我检查后修订。')
  self.assertEqual(d.put(base+'/learning/final',json=payload).json()['code'],'ADVICE_REQUIRED')
  llm=FakeLLM();llm.complete=lambda prompt:'不是JSON'
  with patch('app.agents.base.LLMService',return_value=llm):
   response=d.post(base+'/learning/advice',json=dict(revision=1))
  self.assertEqual(response.status_code,503);self.assertEqual(response.json()['code'],'MODEL_UNAVAILABLE')
  record=self.call(d,'GET',base+'/learning')[0]
  self.assertEqual(record['revision'],1);self.assertTrue(record['advice_unavailable']);self.assertFalse(record['advice'])
  saved=self.call(d,'PUT',base+'/learning/final',payload)
  self.assertIn('未取得小智建议',saved['history'][-1]['note'])

 def test_draft_class_hides_briefs_from_students(self):
  # T03
  t,s,students=self.classroom();base=self.base
  self.assertEqual(self.call(students['cleaning'],'GET',base)['briefs'],{})
  self.assertEqual(set(self.call(t,'GET',base)['briefs']),set(SEATS))
  self.call(t,'POST',base+'/control',dict(action='publish',revision=self.call(t,'GET',base)['revision']))
  self.assertEqual(set(self.call(students['cleaning'],'GET',base)['briefs']),set(SEATS))

 def test_new_class_reuses_own_students_only(self):
  # T04
  t,s,students=self.classroom()
  new=self.call(t,'POST','/api/teaching',dict(title='第二次课',scenario='power'));base='/api/teaching/'+new['id']
  rev=self.call(t,'GET',base)['revision']
  self.assertEqual(t.post(base+'/students',json=dict(username='brand_new',seat='dispatch',student_name='新生',revision=rev)).json()['code'],'PASSWORD_REQUIRED')
  self.assertEqual(t.post(base+'/students',json=dict(username='admin',seat='dispatch',student_name='冒用',revision=rev)).status_code,409)
  rev=self.call(t,'GET',base)['revision']
  r=self.call(t,'POST',base+'/students',dict(username='s_dispatch',seat='security',student_name='学生1',revision=rev))
  self.assertTrue(r['reused'])
  self.assertEqual(self.call(students['dispatch'],'GET',base)['roster'][0]['seat'],'security')
  rev=self.call(t,'GET',base)['revision']
  self.assertEqual(t.post(base+'/students',json=dict(username='s_dispatch',seat='cleaning',student_name='学生1',revision=rev)).status_code,409)
  admin=self.clients['admin'];self.call(admin,'POST','/api/teaching/teachers',dict(username='teacher2',password=wb.PASSWORD))
  t2=TestClient(app);self.clients['teacher2']=t2;self.call(t2,'POST','/api/auth/login',dict(username='teacher2',password=wb.PASSWORD))
  other=self.call(t2,'POST','/api/teaching',dict(title='别人的课',scenario='rain'))
  self.assertEqual(t2.post('/api/teaching/'+other['id']+'/students',json=dict(username='s_dispatch',seat='dispatch',student_name='学生1',revision=1)).status_code,409)
