import unittest
from unittest.mock import patch
from datetime import datetime,timedelta,timezone
from sqlalchemy.orm import Session
from app.models.external_data import WeatherSnapshot
import test_workbench as wb
class ExternalTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    def data(self,r):self.assertEqual(r.status_code,200,r.text);return r.json()['data']
    def test_weather_cache_failure_and_scope(self):
        d=self.clients['dispatch'];g=self.clients['guard'];base='/api/activities/A/external/weather'
        self.assertEqual(self.data(g.get(base))['status'],'unconfigured')
        self.assertEqual(g.put(base+'/site',json={'latitude':31,'longitude':121,'label':'测试'}).status_code,403)
        self.data(d.put(base+'/site',json={'latitude':31,'longitude':121,'label':'测试'}))
        with patch('app.services.external_data.fetch_weather',return_value={'hourly':{'time':['2026-09-18T00:00']}}) as fetch:
            self.assertEqual(self.data(g.get(base+'?refresh=true'))['status'],'fresh');self.data(g.get(base+'?refresh=true'));self.assertEqual(fetch.call_count,1)
        with Session(self.engine) as db:
            row=db.query(WeatherSnapshot).one();row.fetched_at=datetime.now(timezone.utc)-timedelta(hours=2);db.commit()
        with patch('app.services.external_data.fetch_weather',side_effect=ValueError('offline')):
            w=self.data(g.get(base+'?refresh=true'));self.assertEqual(w['status'],'stale');self.assertTrue(w['error'])
        self.data(d.put(base+'/site',json={'latitude':32,'longitude':121,'label':'其他点位'}));self.assertEqual(self.data(g.get(base))['status'],'missing')
        self.assertEqual(g.get('/api/activities/B/external/weather').status_code,403)
    def test_document_versions_review_and_withdrawal(self):
        d=self.clients['dispatch'];r=self.clients['reviewer'];g=self.clients['guard'];base='/api/activities/A/external/documents'
        p={'title':'测试规范','source':'测试材料Q1','content':'测试入口管理','valid_until':'2099-01-01T00:00:00Z'}
        one=self.data(d.post(base,json=p));self.assertEqual(self.data(g.get(base))['items'],[])
        self.assertEqual(g.post(base,json=p).status_code,403)
        self.data(r.post(base+'/'+one['id']+'/decision',json={'action':'publish','note':'核验'}))
        from app.services.external_data import external_sources
        with Session(self.engine) as db:self.assertIn(one['id'],[s['id'] for s in external_sources(db,'A')])
        two=self.data(d.post(base,json={**p,'previous_id':one['id'],'content':'新版本'}))
        self.assertEqual(self.data(g.get(base))['items'][0]['id'],one['id'])
        self.data(r.post(base+'/'+two['id']+'/decision',json={'action':'publish','note':'核验新版本'}))
        self.assertEqual([x['id'] for x in self.data(g.get(base))['items']],[two['id']])
        self.data(r.post(base+'/'+two['id']+'/decision',json={'action':'withdraw','note':'停止采用'}));self.assertEqual(self.data(g.get(base))['items'],[])
        self.assertEqual(g.get(base+'?include_candidates=true').status_code,403)
        self.assertEqual(d.post(base,json={**p,'previous_id':one['id']}).status_code,409)
    def test_upload_and_self_review(self):
        a=self.clients['admin'];base='/api/activities/A/external/documents';p={'title':'文件','source':'测试材料','valid_until':'2099-01-01T00:00:00Z'}
        doc=self.data(a.post(base+'/upload',data=p,files={'file':('test.txt','测试正文'.encode(),'text/plain')}))
        self.assertEqual(a.post(base+'/'+doc['id']+'/decision',json={'action':'publish','note':'自审'}).json()['code'],'SELF_REVIEW')
        self.assertEqual(a.post(base+'/upload',data=p,files={'file':('test.exe',b'x','text/plain')}).json()['code'],'PARSE_FAILED')
