import json
import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.core.auth import legacy_access, current_user
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.activity import Activity, Role
from app.models.event import Event
from app.models.knowledge import KnowledgeDocument
from app.models.plan import Plan, PlanVersion
from app.models.task import Task, TaskExecution
from app.services.rag_service import RagService


class WorkflowPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        for activity_id in ("A", "B"):
            self.db.add(Activity(id=activity_id, name=activity_id, type="音乐节", location="公园",
                start_time=datetime.now(timezone.utc), end_time=datetime.now(timezone.utc)))
        self.db.add(Role(id="R", role_code="security", role_name="安保"))
        self.db.commit()
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[legacy_access] = lambda: None
        app.dependency_overrides[current_user] = lambda: User(id='TEST-ADMIN',username='test-admin',role='admin')
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        self.engine.dispose()

    def preparation(self, **changes):
        draft = {"name": "活动 A", "risks": [{"name": "入口拥挤"}], "personnel": [{"role": "安保"}]}
        return dict(draft=draft, source=json.dumps(draft, ensure_ascii=False),
                    body="风险报告", planBody="入口拥挤时分流", **changes)

    def test_versions_persist_isolate_and_detect_stale_writes(self):
        first = self.client.post("/api/activities/A/preparations", json=self.preparation()).json()["data"]
        self.assertEqual(first["number"], 1)
        self.assertIsNone(first["approval"])
        self.assertEqual(self.client.get("/api/activities/B/preparations").json()["data"], [])
        self.assertEqual(self.client.post("/api/activities/A/preparations", json=self.preparation()).status_code, 409)
        second = self.client.post("/api/activities/A/preparations", json=self.preparation(
            base_version_id=first["id"], confirmed=True, reviewer="核对员")).json()["data"]
        self.assertEqual(second["number"], 2)
        self.db.expire_all()
        versions = self.client.get("/api/activities/A/preparations").json()["data"]
        self.assertEqual(versions[0]["approval"]["name"], "核对员")
        self.assertIsNone(versions[1]["approval"])

    def test_confirmation_rejects_stale_documents_and_missing_reviewer(self):
        payload = self.preparation(confirmed=True)
        self.assertEqual(self.client.post("/api/activities/A/preparations", json=payload).status_code, 422)
        payload["reviewer"] = "核对员"
        payload["draft"]["name"] = "修改活动名称"
        self.assertEqual(self.client.post("/api/activities/A/preparations", json=payload).status_code, 422)
        self.assertEqual(self.client.get("/api/activities/A/preparations").json()["data"], [])

    def test_retrieval_uses_confirmed_same_activity_and_enabled_documents(self):
        self.client.post("/api/activities/A/preparations", json=self.preparation(confirmed=True, reviewer="核对员"))
        for status in ("enabled", "disabled"):
            self.db.add(KnowledgeDocument(title="入口拥挤", category="emergency_plan", parsed_text="入口人群分流", status=status))
        self.db.commit()
        own = RagService(self.db).search("入口拥挤", activity_id="A")
        other = RagService(self.db).search("入口拥挤", activity_id="B")
        self.assertEqual(len(own.related_plans), 2)
        self.assertEqual(len(other.related_plans), 1)
        self.assertIn("已确认事前预案", own.related_plans[0].document_title)
        # An unconfirmed revision does not rewrite the already confirmed snapshot.
        head = self.client.get("/api/activities/A/preparations").json()["data"][0]
        payload = self.preparation(base_version_id=head["id"])
        payload["planBody"] = "尚未确认的修改"
        self.client.post("/api/activities/A/preparations", json=payload)
        self.assertEqual(RagService(self.db).search("入口", activity_id="A").related_plans[0].summary, "入口拥挤时分流")

    def create_task(self, status="pending_confirm"):
        self.db.add(Event(id="E", activity_id="A", event_name="通道拥挤", status="PLAN_CONFIRMED"))
        self.db.add(Plan(id="P", event_id="E", current_version_id="V", status="confirmed"))
        self.db.flush()
        self.db.add(PlanVersion(id="V", plan_id="P", version_number=1, source_type="manual_edit"))
        self.db.add(AuditLog(user_id="TEST-AUTHOR",action="tasks.create",object_type="plans",object_id="P",after_json={"plan_version_id":"V","task_ids":["T"]}))
        self.db.add(Task(id="T", plan_id="P", plan_version_id="V", task_code="T1", task_name="分流",
            role_id="R", phase_code="P1", action_text="现场分流", completion_criteria="通道畅通", status=status))
        self.db.commit()

    def test_unconfirmed_task_cannot_execute_and_repeat_confirmation_preserves_progress(self):
        self.create_task()
        self.assertEqual(self.client.post("/api/tasks/T/start").json()["code"], "TASK_NOT_CONFIRMED")
        self.client.post("/api/plans/P/confirm-tasks")
        self.assertEqual(self.client.post("/api/tasks/T/start").json()["code"], "WORKBENCH_REQUIRED")
        self.assertEqual(self.client.post("/api/plans/P/confirm-tasks").json()["data"]["confirmed_task_count"], 0)
        self.db.expire_all()
        self.assertEqual(self.db.get(Task, "T").status, "not_started")
        self.assertEqual(self.client.post("/api/tasks/T/complete").json()["code"], "WORKBENCH_REQUIRED")
        self.assertEqual(self.client.put("/api/tasks/T/execution", json={"executor":"伪造身份"}).json()["code"], "WORKBENCH_REQUIRED")
        self.assertEqual(self.client.post("/api/events/E/close").json()["code"], "OPEN_TASKS")
        self.db.get(Event, "E").status = "EVENT_CLOSED"
        self.db.commit()
        self.assertEqual(self.client.post("/api/plans/P/confirm").json()["code"], "EVENT_CLOSED")
        self.assertEqual(self.client.post("/api/plans/P/confirm-tasks").json()["code"], "EVENT_CLOSED")

    def test_cross_activity_scene_is_rejected(self):
        from app.models.activity import Scene
        self.db.add(Scene(id="S", activity_id="B", name="其他活动场地"))
        self.db.commit()
        response = self.client.post("/api/events", json={"activity_id": "A", "scene_id": "S", "input_mode": "natural_language", "raw_text": "通道拥挤"})
        self.assertEqual(response.json()["code"], "INVALID_SCENE")
