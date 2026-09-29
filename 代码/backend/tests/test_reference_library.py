import unittest
from sqlalchemy.orm import Session
import test_workbench as wb
from app.services.reference_library import ReferenceDocument,index_document,chunks,search
class ReferenceTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    def test_chunk_coverage(self):
        text='地面排水检查雨后积水'*120
        parts=list(chunks(text));self.assertEqual(parts[0][0],0);self.assertEqual(parts[-1][1],len(text))
        for start,end,part in parts:self.assertEqual(text[start:end],part);self.assertLessEqual(len(part),320)
        for a,b in zip(parts,parts[1:]):self.assertEqual(a[1]-b[0],60)
    def test_public_reference_and_scope(self):
        with Session(self.engine) as db:
            db.add(ReferenceDocument(id='PUB',title='复兴岛极端天气',source='https://example.org',content='暴雨天气期间排水检查',metadata_json={'content_type':'摘要'}));index_document(db,'PUB','暴雨天气期间排水检查');db.commit()
            self.assertEqual(search(db,'A','排水')['items'][0]['document_id'],'PUB');self.assertEqual(search(db,'A','不存在词语XYZ')['items'],[])
        g=self.clients['guard'];self.assertEqual(g.get('/api/activities/B/external/knowledge/search').status_code,403)
        self.assertEqual(g.get('/api/activities/A/external/knowledge/search?query=排水').json()['data']['total'],1)
    def test_approval_and_withdrawal_filter_chunks(self):
        base='/api/activities/A/external';d=self.clients['dispatch'];r=self.clients['reviewer'];g=self.clients['guard']
        one=d.post(base+'/documents',json={'title':'排水材料','source':'隔离测试','content':'排水检查','valid_until':'2099-01-01T00:00:00Z'}).json()['data']
        self.assertEqual(g.get(base+'/knowledge/search?query=排水').json()['data']['total'],0)
        r.post(base+'/documents/'+one['id']+'/decision',json={'action':'publish','note':'核验'})
        self.assertEqual(g.get(base+'/knowledge/search?query=排水').json()['data']['total'],1)
        r.post(base+'/documents/'+one['id']+'/decision',json={'action':'withdraw','note':'停止采用'})
        self.assertEqual(g.get(base+'/knowledge/search?query=排水').json()['data']['total'],0)
