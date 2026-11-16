import unittest
from unittest.mock import patch
import httpx
import test_workbench as wb
from app.core.config import get_settings
from fastapi.testclient import TestClient
from app.main import app

SAMPLE=dict(people=2,counts={'人员':2},detections=[],suspected_falls=[],width=10,height=10,ms=5,model={})

class FakeClient:
 calls=[]
 def __init__(self,*a,**k):pass
 async def __aenter__(self):return self
 async def __aexit__(self,*a):return False
 async def post(self,url,content=None,headers=None):
  FakeClient.calls.append((url,len(content),headers));return httpx.Response(200,json=SAMPLE)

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
