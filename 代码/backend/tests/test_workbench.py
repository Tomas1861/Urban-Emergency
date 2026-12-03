import base64,json,tempfile,unittest
from unittest.mock import patch
from datetime import datetime,timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.core.database import Base,get_db
from app.core.config import get_settings
from app.core.auth import hash_password
from app.main import app
from app.api.auth import _attempts
from app.models.user import User
from app.models.activity import Activity
from app.models.workspace import ActivityMember,WorkItem,ActivityCheck
PASSWORD='local-test-password'
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aHfkAAAAASUVORK5CYII=')
class WorkbenchTests(unittest.TestCase):
 def setUp(self):
  self.llm=patch('app.services.experience_service.LLMService.complete',return_value=json.dumps({'title':'雨后核查','content':'检查地面与排水','scope':'仅用于雨后入口巡查'}))
  self.llm.start();self.addCleanup(self.llm.stop)
  _attempts.clear()
  self.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
  Base.metadata.create_all(self.engine)
  self.temp=tempfile.TemporaryDirectory();self.storage=get_settings().storage_dir;get_settings().storage_dir=self.temp.name
  def database():
   with Session(self.engine) as db:yield db
  app.dependency_overrides[get_db]=database;self.clients={}
  with Session(self.engine) as db:
   for a in ('A','B'):db.add(Activity(id=a,name='测试活动'+a,type='演出',location='测试场地',start_time=datetime.now(timezone.utc),end_time=datetime.now(timezone.utc)))
   for name in ('admin','dispatch','guard','cleaner','reviewer','knowledge'):db.add(User(id=name,username=name,password_hash=hash_password(PASSWORD),role='admin' if name=='admin' else 'user'))
   from app.services.activity_checks import requirements
   db.flush()
   for key,title in {k:v["title"] for k,v in requirements(db,"A").items()}.items():db.add(ActivityCheck(activity_id='A',key=key,title=title,owner_id='guard',status='verified',evidence='隔离测试已核实样例，非现场事实',valid_until='2099-01-01T00:00:00+00:00',history=[{'action':'verify','by':'reviewer','user_id':'reviewer','at':'2026-09-17T00:00:00+00:00','note':'测试夹具'}]))
   db.flush()
   for name,duty in [('dispatch','coordinator'),('guard','executor'),('cleaner','executor'),('reviewer','reviewer'),('knowledge','knowledge')]:db.add(ActivityMember(activity_id='A',user_id=name,duty=duty,job_title=name))
   db.commit()
  for name in ('admin','dispatch','guard','cleaner','reviewer','knowledge'):
   c=TestClient(app);r=c.post('/api/auth/login',json={'username':name,'password':PASSWORD});self.assertEqual(r.status_code,200,r.text);self.clients[name]=c
 def tearDown(self):
  app.dependency_overrides.clear();get_settings().storage_dir=self.storage;self.temp.cleanup();self.engine.dispose()
  for c in self.clients.values():c.close()
 def create_task(self):
  r=self.clients['dispatch'].post('/api/workbench/tasks',json={'activity_id':'A','assignee_id':'guard','title':'东侧通道巡查','sop':['核查通道','拍照留证'],'completion_criteria':'通道畅通','require_photo':True})
  self.assertEqual(r.status_code,200,r.text);return r.json()['data']
 def act(self,user,w,action,**extra):
  return self.clients[user].post('/api/workbench/tasks/'+w['id']+'/action',json={'revision':w['revision'],'action':action,'note':'现场核查记录',**extra})
 def photo(self,w):
  r=self.clients['guard'].post('/api/workbench/tasks/'+w['id']+'/photos',files={'file':('现场.png',PNG,'image/png')});self.assertEqual(r.status_code,200,r.text);return r.json()['data']
 def accepted_task(self):
  w=self.create_task();w=self.act('guard',w,'start').json()['data'];w=self.photo(w);w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data'];return self.act('reviewer',w,'accept').json()['data']
 def test_auth_activity_and_assignment_boundaries(self):
  anonymous=TestClient(app)
  self.assertEqual(anonymous.get('/api/activities').status_code,401)
  self.assertEqual(anonymous.get('/api/workbench/tasks?activity_id=A').status_code,401)
  self.assertEqual(self.clients['guard'].get('/api/workbench/tasks?activity_id=B').status_code,403)
  self.assertEqual(self.clients['guard'].get('/api/knowledge/documents').status_code,403)
  self.assertEqual(self.clients['guard'].get('/api/workbench/accounts').status_code,403)
  self.assertEqual(len(self.clients['guard'].get('/api/activities').json()['data']),1)
  w=self.create_task();self.assertEqual(self.clients['cleaner'].get('/api/workbench/tasks?activity_id=A').json()['data'],[])
  self.assertEqual(self.act('cleaner',w,'start').status_code,403);self.assertEqual(self.act('reviewer',w,'start').status_code,403)
  self.clients['guard'].post('/api/auth/logout');self.assertEqual(self.clients['guard'].get('/api/auth/me').status_code,401)
 def test_sop_photo_submission_acceptance_and_stale_actions(self):
  original=self.create_task();w=self.act('guard',original,'start').json()['data']
  self.assertEqual(self.act('guard',original,'start').status_code,409)
  self.assertEqual(self.act('guard',w,'submit',checked_steps=[0]).json()['code'],'INCOMPLETE_SOP')
  self.assertEqual(self.act('guard',w,'submit',checked_steps=[0,1]).json()['code'],'PHOTO_REQUIRED')
  r=self.clients['guard'].post('/api/workbench/tasks/'+w['id']+'/photos',files={'file':('x.svg',b'<svg/>','image/svg+xml')});self.assertEqual(r.json()['code'],'INVALID_IMAGE')
  w=self.photo(w);photo=w['evidence'][0]['url']
  self.assertEqual(self.clients['guard'].get(photo).status_code,200);self.assertEqual(self.clients['cleaner'].get(photo).status_code,403);self.assertEqual(TestClient(app).get(photo).status_code,401)
  w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data'];self.assertEqual(w['status'],'submitted')
  self.assertEqual(self.act('guard',w,'accept').status_code,403)
  done=self.act('reviewer',w,'accept').json()['data'];self.assertEqual(done['status'],'accepted');self.assertEqual(done['history'][-1]['user_id'],'reviewer');self.assertEqual(self.act('reviewer',w,'accept').status_code,409)
 def test_dispatch_from_work_photo_retains_source_and_is_retryable(self):
  original=self.photo(self.act('guard',self.create_task(),'start').json()['data'])
  photo=original['evidence'][0]
  request={'activity_id':'A','assignee_id':'cleaner','title':'核查入口','sop':['现场复拍'],
           'completion_criteria':'核对新照片','perception_photo':{'photo_id':photo['id'],
           'model_observation':'需核对局部地面','request_id':'5106a981-ad0a-46bf-91be-a75fd8327a43'}}
  api='/api/workbench/tasks'
  dispatch=self.clients['dispatch']
  response=dispatch.post(api,json=request)
  self.assertEqual(response.status_code,200,response.text)
  work=response.json()['data']
  self.assertEqual(work['history'][0]['perception_photo']['work_id'],original['id'])
  self.assertEqual(work['evidence'],[])
  self.assertEqual(dispatch.post(api,json=request).json()['data']['id'],work['id'])
  self.assertEqual(dispatch.post(api,json={**request,'title':'另一要求'}).status_code,409)
  linked=f"{api}/{work['id']}/source-photo"
  self.assertEqual(self.clients['cleaner'].get(linked).content,PNG)
  self.assertEqual(self.clients['guard'].get(linked).status_code,403)
  self.assertEqual(self.clients['cleaner'].get(photo['url']).status_code,403)
  with Session(self.engine) as db:
   db.add(ActivityMember(activity_id='B',user_id='cleaner',duty='executor'));db.commit()
  response=self.clients['admin'].post(api,json={**request,'activity_id':'B'})
  self.assertEqual(response.json()['code'],'INVALID_SOURCE_PHOTO')
  running=self.act('cleaner',work,'start').json()['data']
  self.assertEqual(self.act('cleaner',running,'submit',checked_steps=[0]).json()['code'],'PHOTO_REQUIRED')
 def test_exception_and_resolution(self):
  w=self.create_task();w=self.act('guard',w,'start').json()['data'];w=self.act('guard',w,'exception',note='通道积水').json()['data'];self.assertEqual(w['status'],'exception')
  self.assertEqual(self.act('guard',w,'resolve').status_code,403)
  w=self.act('dispatch',w,'resolve',note='安排清理后重新核查').json()['data'];self.assertEqual(w['status'],'in_progress')
 def test_experience_requires_review_and_revocation_preserves_adoption(self):
  w=self.accepted_task()
  r=self.clients['guard'].post('/api/workbench/experiences',json={'work_id':w['id'],'title':'手工','content':'内容','scope':'范围'})
  self.assertEqual(r.status_code,403)
  self.assertEqual(self.clients['guard'].get('/api/workbench/experiences?activity_id=A').json()['data'],[])
  candidates=self.clients['knowledge'].get('/api/workbench/experiences?activity_id=A').json()['data']
  self.assertEqual(len(candidates),1);exp=candidates[0];id=exp['id'];self.assertEqual(exp['status'],'candidate')
  self.assertEqual(exp['author_id'],'SYSTEM_EXPERIENCE_AGENT')
  decision={'action':'publish','revision':exp['revision'],'note':'已核对来源证据与适用条件'}
  self.assertEqual(self.clients['guard'].post(f'/api/workbench/experiences/{id}/decision',json=decision).status_code,403)
  self.assertEqual(self.clients['knowledge'].post(f'/api/workbench/experiences/{id}/decision',json=decision).status_code,200)
  payload={'activity_id':'A','assignee_id':'guard','title':'再次检查','sop':['检查排水'],'completion_criteria':'无堵塞','experience_id':id}
  adopted=self.clients['dispatch'].post('/api/workbench/tasks',json=payload).json()['data'];self.assertEqual(adopted['history'][-1]['content'],'检查地面与排水')
  self.assertEqual(self.clients['knowledge'].post(f'/api/workbench/experiences/{id}/decision',json={'action':'revoke','revision':exp['revision']+1,'note':'适用条件发生变化'}).status_code,200)
  self.assertEqual(self.clients['dispatch'].post('/api/workbench/tasks',json=payload).json()['code'],'INVALID_EXPERIENCE')
  with Session(self.engine) as db:self.assertEqual(db.get(WorkItem,adopted['id']).history[-1]['content'],'检查地面与排水')
 def test_agent_failure_retry_and_review_edit(self):
  with patch('app.services.experience_service.LLMService.complete',side_effect=RuntimeError('offline')):
   w=self.accepted_task()
  e=self.clients['knowledge'].get('/api/workbench/experiences?activity_id=A').json()['data'][0]
  self.assertEqual(e['status'],'generation_failed')
  self.assertEqual(self.clients['guard'].post(f"/api/workbench/experiences/{e['id']}/retry").status_code,403)
  self.assertEqual(self.clients['knowledge'].post(f"/api/workbench/experiences/{e['id']}/retry").status_code,200)
  e=self.clients['knowledge'].get('/api/workbench/experiences?activity_id=A').json()['data'][0]
  self.assertEqual(e['status'],'candidate')
  edit={'title':'核验后的标题','content':'人工核对结果','scope':'本活动入口','revision':e['revision']}
  url=f"/api/workbench/experiences/{e['id']}"
  self.assertEqual(self.clients['guard'].put(url,json=edit).status_code,403)
  self.assertEqual(self.clients['knowledge'].put(url,json=edit).status_code,200)
  self.assertEqual(self.clients['knowledge'].put(url,json=edit).status_code,409)
  result=self.clients['knowledge'].get('/api/workbench/experiences?activity_id=A').json()['data'][0]
  self.assertEqual(result['content'],'人工核对结果')
  self.assertEqual(result['history'][1]['note'],'自动提炼失败，请经验审核人员重试；来源资料已保留。')

 def test_activity_center_scope_and_site_edit(self):
  c=self.clients['dispatch'];base='/api/workbench/activity-center'
  self.assertEqual([a['id'] for a in c.get(base).json()['data']],['A'])
  self.assertEqual(c.get(base+'/B').status_code,403)
  self.assertEqual(self.clients['guard'].get(base+'/A').status_code,403)
  self.assertEqual(self.clients['reviewer'].get(base+'/A').status_code,200)
  payload={'name':'主场地','entrances':['入口一'],'key_channels':['通道一'],'key_facilities':['灯具'],'base_resources':'待核实'}
  self.assertEqual(self.clients['reviewer'].put(base+'/A/site',json=payload).status_code,403)
  scene=c.put(base+'/A/site',json=payload);self.assertEqual(scene.status_code,200,scene.text)
  result=c.get(base+'/A').json()['data'];self.assertEqual(result['scenes'][0]['metadata']['entrances'],['入口一'])
  self.assertEqual(result['people'],5);self.assertEqual(result['plan_status'],'missing')
  b=self.clients['admin'].put(base+'/B/site',json=payload).json()['data']['id']
  self.assertEqual(c.put(base+'/A/site',json={**payload,'scene_id':b}).status_code,403)
  data={'name':'新标题','type':'演出','location':'场地','start_time':'2026-10-01T10:00:00','end_time':'2026-10-01T12:00:00','expected_attendance':120,'description':'更新说明'}
  self.assertEqual(c.put('/api/activities/A',json={**data,'revision':c.get('/api/activities/A').json()['data']['revision']}).status_code,200)
  self.assertEqual(c.put('/api/activities/B',json=data).status_code,403)
  self.assertEqual(self.clients['reviewer'].put('/api/activities/A',json=data).status_code,403)
  self.assertEqual(c.put('/api/activities/A',json={**data,'end_time':data['start_time']}).status_code,422)
  self.assertEqual(c.get(base+'/A').json()['data']['expected_attendance'],120)

 def test_plan_approval_binds_authenticated_reviewer(self):
  draft={'name':'测试活动','risks':[{'name':'拥挤'}],'personnel':[{'role':'保安'}]};payload={'draft':draft,'source':json.dumps(draft,ensure_ascii=False),'body':'风险报告正文','planBody':'活动预案正文'}
  v=self.clients['dispatch'].post('/api/activities/A/preparations',json=payload).json()['data']
  self.assertEqual(self.clients['dispatch'].post('/api/activities/A/preparations',json={**payload,'base_version_id':v['id'],'confirmed':True,'reviewer':'冒用审核人'}).status_code,403)
  r=self.clients['dispatch'].post(f"/api/workbench/preparations/{v['id']}/submit").json()['data'];self.assertEqual(self.clients['guard'].get('/api/workbench/reviews?activity_id=A').status_code,403)
  response=self.clients['reviewer'].post(f"/api/workbench/reviews/{r['id']}/decision",json={'action':'approve','content_checked':True,'note':'核对两份成果一致'});self.assertEqual(response.status_code,200,response.text)
  versions=self.clients['reviewer'].get('/api/activities/A/preparations').json()['data'];self.assertEqual(versions[0]['approval']['name'],'reviewer');self.assertIsNone(versions[1]['approval'])
 def test_disabled_account_and_csrf(self):
  self.assertEqual(self.clients['admin'].post('/api/workbench/accounts/guard/disable').status_code,200);self.assertEqual(self.clients['guard'].get('/api/auth/me').status_code,401)
  self.assertEqual(self.clients['admin'].post('/api/auth/logout',headers={'Origin':'https://untrusted.example'}).status_code,403)
 def test_self_approval_is_rejected_even_with_multiple_duties(self):
  with Session(self.engine) as db:
   db.add(ActivityMember(activity_id='A',user_id='guard',duty='reviewer'));db.commit()
  w=self.create_task();w=self.act('guard',w,'start').json()['data'];w=self.photo(w);w=self.act('guard',w,'submit',checked_steps=[0,1]).json()['data']
  self.assertEqual(self.act('guard',w,'accept').json()['code'],'SELF_REVIEW')
 def test_stale_plan_review_preserves_pending_record(self):
  draft={'name':'活动','risks':[{'name':'拥挤'}],'personnel':[{'role':'保安'}]};p={'draft':draft,'source':json.dumps(draft),'body':'报告','planBody':'预案'}
  v=self.clients['dispatch'].post('/api/activities/A/preparations',json=p).json()['data'];r=self.clients['dispatch'].post(f"/api/workbench/preparations/{v['id']}/submit").json()['data']
  self.clients['dispatch'].post('/api/activities/A/preparations',json={**p,'base_version_id':v['id'],'body':'修订报告'})
  response=self.clients['reviewer'].post(f"/api/workbench/reviews/{r['id']}/decision",json={'action':'approve','content_checked':True,'note':'核对完毕'})
  self.assertEqual(response.status_code,409)
  self.assertEqual(self.clients['reviewer'].get('/api/workbench/reviews?activity_id=A').json()['data'][0]['status'],'pending')
 def test_generated_task_dispatch_and_acceptance_write_back(self):
  from app.models.activity import Role
  from app.models.event import Event
  from app.models.plan import Plan,PlanVersion
  from app.models.task import Task,TaskExecution
  with Session(self.engine) as db:
   db.add(Role(id='R',role_code='SEC',role_name='保安'));db.add(Event(id='E',activity_id='A',event_name='通道拥挤',status='PLAN_CONFIRMED'));db.flush()
   db.add(Plan(id='P',event_id='E',current_version_id='V',status='confirmed'));db.flush()
   db.add(PlanVersion(id='V',plan_id='P',version_number=1,source_type='manual_edit'));db.flush()
   db.add(Task(id='T',plan_id='P',plan_version_id='V',task_code='TASK1',task_name='原方案任务',role_id='R',action_text='按方案组织疏导',completion_criteria='通道畅通',status='not_started'));db.commit()
  r=self.clients['dispatch'].post('/api/workbench/tasks',json={'activity_id':'A','assignee_id':'guard','title':'不能覆盖原任务','sop':['不能覆盖原步骤'],'completion_criteria':'不能覆盖标准','source_task_id':'T','require_photo':True})
  self.assertEqual(r.status_code,200,r.text);w=r.json()['data'];self.assertEqual(w['title'],'原方案任务')
  self.assertEqual(self.clients['admin'].post('/api/tasks/T/start').json()['code'],'WORKBENCH_REQUIRED')
  w=self.act('guard',w,'start').json()['data'];w=self.photo(w);w=self.act('guard',w,'submit',checked_steps=[0]).json()['data']
  with Session(self.engine) as db:self.assertEqual(db.get(Task,'T').status,'in_progress')
  self.act('reviewer',w,'accept')
  with Session(self.engine) as db:
   self.assertEqual(db.get(Task,'T').status,'completed');self.assertTrue(db.query(TaskExecution).filter_by(task_id='T').one().evidence_json)
