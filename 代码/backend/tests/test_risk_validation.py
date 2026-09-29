import json,unittest
from unittest.mock import patch
from sqlalchemy.orm import Session
import test_workbench as wb
from app.models.agent_run import AgentRun
from app.models.risk_evaluation import RiskEvaluation
from app.agents.risk_report_generator import RiskReportGenerator
from app.core.exceptions import AgentGenerationError
from app.evaluation.risk_cases import CASES
from app.services.risk_validation import CONTRACT
OUTPUT={'overview':'人数待核实','resources':'建议核实资源','response':'人工决定启动','personnel':[{'role':'建议配置：保安','duty':'核查'}],'risks':[{'name':'潜在拥堵','area':'入口','cause':'若人员聚集','prevention':'核实容量','response':'交人工研判','owner':'建议保安','deadline':'活动前','source_ids':['C01']}],'missing_information':['容量待核实']}
class RiskValidationTests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    base='/api/activities/A/risk-validation'
    def test_scope_review_and_pairs(self):
        d=self.clients['dispatch'];v=self.clients['reviewer']
        self.assertEqual(self.clients['guard'].get(self.base).status_code,403)
        self.assertEqual(d.get(self.base.replace('/A/','/B/')).status_code,403)
        self.assertEqual(len(d.get(self.base).json()['data']['cases']),12)
        with Session(self.engine) as db:
            db.add(AgentRun(id='R',run_type='risk_report_generation',business_object_type='activity',business_object_id='A',status='success',input_json={'case_digest':CASES[0]['digest']},parsed_output_json=OUTPUT));db.commit()
        ids=[]
        for arm in ['manual','chat','agent']:
            p=dict(batch='一次',case_id='C01',arm=arm,output='实际测试成果',minutes=10,timing_note='隔离测试人工计时示例',run_id='R' if arm=='agent' else None)
            r=d.post(self.base+'/submissions',json=p);self.assertEqual(r.status_code,200,r.text);ids.append(r.json()['data']['id'])
            self.assertEqual(d.post(self.base+'/submissions',json=p).status_code,409)
        rating=dict(covered=[0,1],checked_claims=4,supported_claims=3,critical_errors=0,actionable=3,evidence='核对第1至4句，第三句缺少材料支持。')
        self.assertEqual(self.clients['admin'].post(self.base.replace('/A/','/B/')+'/submissions/'+ids[0]+'/review',json=rating).status_code,403)
        with Session(self.engine) as db:
            from app.models.workspace import ActivityMember
            db.add(ActivityMember(activity_id='A',user_id='dispatch',duty='reviewer',job_title='审核'));db.commit()
        self.assertEqual(d.post(self.base+'/submissions/'+ids[0]+'/review',json=rating).status_code,403)
        self.assertEqual(v.post(self.base+'/submissions/'+ids[0]+'/review',json={**rating,'supported_claims':5}).status_code,422)
        for id in ids:
            self.assertEqual(v.post(self.base+'/submissions/'+id+'/review',json=rating).status_code,200)
            self.assertEqual(v.post(self.base+'/submissions/'+id+'/review',json=rating).status_code,409)
        data=v.get(self.base).json()['data'];self.assertEqual(len(data['paired']),1)
        self.assertEqual(data['submissions'][0]['review']['supported_ratio'],.75)
    def test_generation_and_bound_snapshot(self):
        from app.services.llm_service import LLMService
        d=self.clients['dispatch']
        def init(llm):llm.api_key='isolated';llm.model_name='test-double'
        with patch.object(LLMService,'__init__',init),patch.object(LLMService,'complete',return_value=json.dumps(OUTPUT)):
            r=d.post(self.base+'/cases/C01/generate');self.assertEqual(r.status_code,200,r.text)
        run=d.get(self.base).json()['data']['runs'][0]
        self.assertEqual(run['contract']['version'],CONTRACT['version']);self.assertEqual(run['case_id'],'C01')
        self.assertTrue(all(c['passed'] for c in run['checks']));self.assertNotIn('prompt',run)
        p=dict(batch='试验',case_id='C02',arm='agent',run_id=run['id'],minutes=1,timing_note='真实独立计时说明')
        self.assertEqual(d.post(self.base+'/submissions',json=p).status_code,400)
        p['case_id']='C01';p['output']='伪造覆盖'
        r=d.post(self.base+'/submissions',json=p);self.assertEqual(r.status_code,200,r.text)
        with Session(self.engine) as db:self.assertNotEqual(db.get(RiskEvaluation,r.json()['data']['id']).payload['output'],'伪造覆盖')
    def test_empty_gap_list_is_flagged_not_scored_as_accuracy(self):
        from app.services.risk_validation import checks
        values=checks({**OUTPUT,'missing_information':[]},[{'id':'C01'}])
        self.assertFalse(next(c for c in values if c['name']=='缺口清单一致性提示')['passed'])
    def test_failed_retry_persists(self):
        class Fake:
            model_name='test-double'
            def complete(self,prompt):return json.dumps(OUTPUT)
        with Session(self.engine) as db:
            agent=RiskReportGenerator(db,['OTHER'],Fake());agent.trace_metadata={'contract':CONTRACT,'invocation_id':'same'}
            with self.assertRaises(AgentGenerationError):agent.run(business_object_type='activity',business_object_id='A',prompt='isolated')
            rows=db.query(AgentRun).all();self.assertEqual(len(rows),2);self.assertTrue(all(r.status=='failed' for r in rows));self.assertEqual(len(agent.run_ids),2)
