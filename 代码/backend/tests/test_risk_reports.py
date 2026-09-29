import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.database import Base, get_db
from app.main import app
from app.core.auth import legacy_access, current_user
from app.models.user import User
from app.models.activity import Activity, Scene, Role, ActivityRole
from app.models.knowledge import KnowledgeDocument
from app.models.agent_run import AgentRun


def model_response(source="ACT-TEST"):
    return dict(overview="测试音乐节在公园举办，应在活动前核查通道。", resources="现有岗位见活动配置；广播与照明待核实。",
                response="建议由现场负责人核实风险后启动响应，组织分流并记录复核结果。",
                personnel=[dict(role="安保组", duty="检查入口与场内秩序"), dict(role="医疗保障组", duty="建议配置医疗联络岗位")],
                risks=[dict(name="入场拥堵", area="东侧入口", cause="集中入场可能导致拥堵", prevention="建议分时入场并检查通道",
                            response="聚集时由负责人组织分流", owner="安保组", deadline="活动开始前", source_ids=[source])],
                missing_information=["请核实备用通道通行条件"])


class FakeLLM:
    model_name = "fake-test-model"
    api_key = "test-only"

    def complete(self, prompt):
        return json.dumps(model_response(), ensure_ascii=False)


class RiskReportTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        now = datetime(2026, 10, 1, 12, tzinfo=timezone.utc)
        self.db.add(Activity(id="ACT-TEST", name="测试音乐节", type="音乐节", location="测试公园", start_time=now, end_time=now, expected_attendance=1500))
        self.db.add(Activity(id="ACT-OTHER", name="其他活动", type="展览", location="其他场地", start_time=now, end_time=now))
        self.db.add(Role(id="ROLE-TEST", role_code="security", role_name="安保组", responsibility_text="通道巡查"))
        self.db.flush()
        self.db.add(ActivityRole(id="AR-TEST", activity_id="ACT-TEST", role_id="ROLE-TEST", available_quantity=8))
        self.db.add(Scene(id="SCENE-TEST", activity_id="ACT-TEST", name="东侧入口", description="音乐节入场通道"))
        self.db.add(Scene(id="SCENE-OTHER", activity_id="ACT-OTHER", name="其他私有场地"))
        self.db.add(KnowledgeDocument(id="DOC-YES", title="音乐节通道管理", category="emergency_plan", parsed_text="公园音乐节入口分流", status="enabled"))
        self.db.add(KnowledgeDocument(id="DOC-NO", title="音乐节停用资料", category="emergency_plan", parsed_text="音乐节通道", status="disabled"))
        self.db.commit()
        def override_db():
            yield self.db
        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[legacy_access] = lambda: None
        app.dependency_overrides[current_user] = lambda: User(id='TEST-ADMIN',username='test-admin',role='admin')
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        self.engine.dispose()

    def test_context_uses_only_selected_activity_and_enabled_knowledge(self):
        response = self.client.post("/api/risk-reports/context", json={"activity_id": "ACT-TEST"})
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["facts"]["audience"], 1500)
        self.assertEqual(data["facts"]["personnel"][0]["count"], 8)
        ids = {s["id"] for s in data["sources"]}
        self.assertIn("DOC-YES", ids)
        self.assertNotIn("DOC-NO", ids)
        self.assertNotIn("SCENE-OTHER", ids)

    def test_generation_preserves_facts_and_audits_real_agent_path(self):
        with patch("app.agents.base.LLMService", return_value=FakeLLM()):
            response = self.client.post("/api/risk-reports/generate", json={"activity_id": "ACT-TEST"})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["data"]
        self.assertEqual(result["draft"]["audience"], 1500)
        self.assertEqual(result["draft"]["personnel"][0]["count"], 8)
        self.assertIsNone(result["draft"]["personnel"][1]["count"])
        self.assertTrue(result["draft"]["personnel"][1]["role"].startswith("建议"))
        self.assertEqual(result["draft"]["risks"][0]["level"], "待评估")
        self.assertIn("ACT-TEST", result["draft"]["risks"][0]["evidence"])
        record = self.db.query(AgentRun).one()
        self.assertEqual(record.status, "success")
        self.assertEqual(record.business_object_id, "ACT-TEST")

    def test_invalid_citations_fail_without_returning_fake_success(self):
        llm = FakeLLM()
        llm.complete = lambda prompt: json.dumps(model_response("invented-source"))
        with patch("app.agents.base.LLMService", return_value=llm):
            response = self.client.post("/api/risk-reports/generate", json={"activity_id": "ACT-TEST"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["code"], "INVALID_SOURCE")
        self.assertEqual(self.db.query(AgentRun).filter(AgentRun.status == "failed").count(), 2)

    def test_manual_factual_changes_are_preserved_on_regeneration(self):
        with patch("app.agents.base.LLMService", return_value=FakeLLM()):
            response = self.client.post("/api/risk-reports/generate", json={"activity_id": "ACT-TEST", "current_draft": {
                "name": "人工修订名称", "audience": 1200, "personnel": [{"role": "安保组", "count": 12, "leader": "测试负责人", "contact": "对讲一组", "duty": "入口巡查"}]}})
        draft = response.json()["data"]["draft"]
        self.assertEqual(draft["name"], "人工修订名称")
        self.assertEqual(draft["audience"], 1200)
        self.assertEqual(draft["personnel"][0]["count"], 12)
        self.assertEqual(draft["personnel"][0]["contact"], "对讲一组")

    def test_missing_activity_key_and_bad_manual_data_have_explicit_errors(self):
        self.assertEqual(self.client.post("/api/risk-reports/context", json={"activity_id": "missing"}).status_code, 404)
        self.assertEqual(self.client.post("/api/risk-reports/context", json={}).status_code, 422)
        self.assertEqual(self.client.post("/api/risk-reports/generate", json={"activity_id": "ACT-TEST", "current_draft": {"personnel": [{}]}}).status_code, 422)
        llm = FakeLLM();llm.api_key = ""
        with patch("app.agents.base.LLMService", return_value=llm):
            self.assertEqual(self.client.post("/api/risk-reports/generate", json={"activity_id": "ACT-TEST"}).status_code, 503)

    def test_demo_context_does_not_leak_real_activity_data(self):
        response = self.client.post("/api/risk-reports/context", json={"demo_activity": {"name": "教学示例"},
            "demo_sources": [{"id": "DEMO", "title": "教学场地", "kind": "demo", "content": "示例通道"}]})
        result = response.json()["data"]
        self.assertEqual(result["mode"], "demo")
        self.assertIsNone(result["facts"]["audience"])
        self.assertEqual(len(result["sources"]), 1)


if __name__ == "__main__":
    unittest.main()
