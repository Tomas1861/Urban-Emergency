import unittest
from unittest.mock import patch
import httpx
import test_workbench as wb
from app.core.config import get_settings
from fastapi.testclient import TestClient
from app.main import app

SAMPLE=dict(people=2,counts={'人员':2},detections=[],suspected_falls=[],width=10,height=10,ms=5,model={})

ANALYSIS=dict(model='Qwen/Qwen3.8-27B',ms=28000,summary='配电箱门敞开',observations=['电缆浸在积水中'],risks=['触电'],verify=['是否带电'],roles=['设施保障','站长'])

class FakeDeepSeek:
 calls=[]
 def __init__(self,*a,**k):pass
 async def __aenter__(self):return self
 async def __aexit__(self,*a):return False
 async def post(self,url,json=None,headers=None):
  FakeDeepSeek.calls.append((url,json,headers))
  return httpx.Response(200,json={'model':'deepseek-flash','choices':[{'message':{'content':'{"summary":"配电箱门敞开","observations":["电缆浸水"],"risks":["触电"],"verify":["是否带电"],"roles":["设施保障","站长"]}'}}]})

class FakeClient:
 calls=[];status=200
 def __init__(self,*a,**k):pass
 async def __aenter__(self):return self
 async def __aexit__(self,*a):return False
 async def post(self,url,content=None,headers=None):
  FakeClient.calls.append((url,len(content),headers));return httpx.Response(FakeClient.status,json=ANALYSIS if url.endswith('/analyze') else SAMPLE)

class PerceptionTests(unittest.TestCase):
 setUp=wb.WorkbenchTests.setUp
 tearDown=wb.WorkbenchTests.tearDown
 def configure(self,url='http://perception.test',token='t0ken'):
  s=get_settings();old=(s.perception_url,s.perception_token)
  s.perception_url,s.perception_token=url,token
  self.addCleanup(lambda:(setattr(s,'perception_url',old[0]),setattr(s,'perception_token',old[1])))
 def test_requires_login_and_configuration(self):
  self.assertEqual(TestClient(app).get('/api/perception/status').status_code,401)
  admin=self.clients['admin'];self.configure('','')
  self.assertFalse(admin.get('/api/perception/status').json()['data']['available'])
  r=admin.post('/api/perception/detect',content=b'x',headers={'content-type':'image/jpeg'})
  self.assertEqual((r.status_code,r.json()['code']),(503,'PERCEPTION_NOT_CONFIGURED'))
 def test_forwards_image_with_token_and_rejects_bad_input(self):
  admin=self.clients['admin'];self.configure();FakeClient.calls=[]
  with patch('app.api.perception.httpx.AsyncClient',FakeClient):
   self.assertEqual(admin.post('/api/perception/detect',content=b'x',headers={'content-type':'text/plain'}).json()['code'],'INVALID_IMAGE')
   self.assertEqual(admin.post('/api/perception/detect',content=b'',headers={'content-type':'image/jpeg'}).json()['code'],'INVALID_IMAGE')
   r=admin.post('/api/perception/detect',content=b'jpegbytes',headers={'content-type':'image/jpeg'})
  self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['data']['people'],2)
  self.assertEqual(FakeClient.calls,[('http://perception.test/detect',9,{'Authorization':'Bearer t0ken'})])
  self.assertNotIn('t0ken',r.text)
 def test_unreachable_service_is_reported(self):
  admin=self.clients['admin'];self.configure('http://127.0.0.1:9')
  r=admin.post('/api/perception/detect',content=b'jpegbytes',headers={'content-type':'image/jpeg'})
  self.assertEqual((r.status_code,r.json()['code']),(503,'PERCEPTION_UNAVAILABLE'))
  self.assertFalse(admin.get('/api/perception/status').json()['data']['available'])
 def test_analyze_forwards_and_filters_roles(self):
  self.configure();FakeClient.calls=[];FakeClient.status=200
  with patch('app.api.perception.httpx.AsyncClient',FakeClient):
   r=self.clients['dispatch'].post('/api/perception/analyze?model=qwen',content=b'jpegbytes',headers={'content-type':'image/jpeg'})
  self.assertEqual(r.status_code,200,r.text);d=r.json()['data']
  self.assertEqual(d['summary'],'配电箱门敞开');self.assertEqual(d['roles'],['设施保障'])
  self.assertEqual(FakeClient.calls[0][0],'http://perception.test/analyze');self.assertNotIn('t0ken',r.text)
 def test_analyze_busy_and_unavailable(self):
  self.configure()
  try:
   with patch('app.api.perception.httpx.AsyncClient',FakeClient):
    FakeClient.status=429;r=self.clients['admin'].post('/api/perception/analyze?model=qwen',content=b'x',headers={'content-type':'image/png'})
    self.assertEqual((r.status_code,r.json()['code']),(429,'ANALYSIS_BUSY'))
    FakeClient.status=502;r=self.clients['admin'].post('/api/perception/analyze?model=qwen',content=b'x',headers={'content-type':'image/png'})
    self.assertEqual((r.status_code,r.json()['code']),(503,'ANALYSIS_UNAVAILABLE'))
  finally:FakeClient.status=200
 def test_analyze_closed_to_students(self):
  from sqlalchemy.orm import Session
  from app.models.user import User
  from app.core.auth import hash_password
  with Session(self.engine) as db:db.add(User(id='stu',username='stu',password_hash=hash_password(wb.PASSWORD),role='student'));db.commit()
  c=TestClient(app);c.post('/api/auth/login',json={'username':'stu','password':wb.PASSWORD});self.configure()
  r=c.post('/api/perception/analyze',content=b'x',headers={'content-type':'image/png'})
  self.assertEqual((r.status_code,r.json()['code']),(403,'FORBIDDEN'))
 def test_analyze_deepseek_direct(self):
  s=get_settings();old=s.deepseek_api_key;s.deepseek_api_key='ds-key';self.addCleanup(lambda:setattr(s,'deepseek_api_key',old));FakeDeepSeek.calls=[]
  with patch('app.api.perception.httpx.AsyncClient',FakeDeepSeek):
   r=self.clients['dispatch'].post('/api/perception/analyze',content=b'jpegbytes',headers={'content-type':'image/jpeg'})
  self.assertEqual(r.status_code,200,r.text);d=r.json()['data']
  self.assertEqual((d['provider'],d['summary'],d['roles']),('deepseek','配电箱门敞开',['设施保障']))
  url,body,headers=FakeDeepSeek.calls[0]
  self.assertTrue(url.endswith('/chat/completions'));self.assertEqual(headers['Authorization'],'Bearer ds-key')
  self.assertTrue(body['messages'][0]['content'][0]['image_url']['url'].startswith('data:image/jpeg;base64,'))
  self.assertNotIn('ds-key',r.text)
  self.assertEqual(self.clients['admin'].post('/api/perception/analyze?model=gpt',content=b'x',headers={'content-type':'image/png'}).json()['code'],'INVALID_INPUT')
 def test_status_lists_analyzers(self):
  s=get_settings();old=s.deepseek_api_key;s.deepseek_api_key='ds-key';self.addCleanup(lambda:setattr(s,'deepseek_api_key',old));self.configure('','')
  self.assertEqual(self.clients['admin'].get('/api/perception/status').json()['data']['analyzers'],['deepseek'])
