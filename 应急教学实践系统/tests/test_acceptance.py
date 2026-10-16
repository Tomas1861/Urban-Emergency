"""Black-box acceptance of the independent application (A01–A14).

Each test uses a fresh temporary SQLite database. No existing business database,
credentials, or configured model endpoint is read. Browser checks are separate.
"""
import copy
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import create_app


TEACHER_SECRET = "TEACHER_ONLY_SENTINEL_62738"
FUTURE_SECRET = "FUTURE_STAGE_SENTINEL_41982"
OTHER_ANSWER = "OTHER_STUDENT_PRIVATE_62831"


def teaching_package(mode="discussion", group=False):
    rubric = [{"label": "依据与未知", "max_score": 25},
              {"label": "论证与可行性", "max_score": 25}]
    return {
        "schema_version": 1, "package_id": "acceptance-package", "version": 1,
        "title": "隔离验收案例", "kind": "synthetic", "course": "风险管理",
        "objectives": ["识别事实与未知", "基于新增证据修订"],
        "minutes": 90, "mode": mode,
        "stages": [{"id": "s1", "title": "初始判断", "order": 1},
                   {"id": "s2", "title": "新增信息", "order": 2}],
        "materials": [
            {"id": "m1", "title": "初始材料", "text": "【教学设定】预计200人，实到人数未知。", "stage_id": "s1", "visibility": "student", "source_refs": [], "synthetic": True},
            {"id": "m2", "title": "新阶段材料", "text": FUTURE_SECRET, "stage_id": "s2", "visibility": "student", "source_refs": [], "synthetic": True},
            {"id": "mt", "title": "教师参考答案", "text": TEACHER_SECRET, "stage_id": "s1", "visibility": "teacher", "source_refs": [], "synthetic": True},
        ],
        "tasks": [
            {"id": "t1", "title": "独立判断", "prompt": "哪些已知？哪些待核实？", "goal": "识别事实与未知", "stage_id": "s1", "material_ids": ["m1"], "deliverable": "事实、出处、未知、补证", "rubric": rubric, "teacher_guide": TEACHER_SECRET, "work_type": "group" if group else "individual", "required": True, "ai_allowed": True, "minutes": 20, "source_refs": []},
            {"id": "t2", "title": "动态修订", "prompt": "结合新增证据修订措施并说明理由。", "goal": "基于新增证据修订", "stage_id": "s2", "material_ids": ["m1", "m2"], "deliverable": "修订措施与理由", "rubric": rubric, "teacher_guide": TEACHER_SECRET, "work_type": "individual", "required": True, "ai_allowed": False, "minutes": 20, "source_refs": []},
        ],
        "teacher_guide": TEACHER_SECRET, "analysis": {"summary": TEACHER_SECRET},
        "source_versions": [], "reviews": [],
    }


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="teaching-acceptance-")
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {"AI_BASE_URL": "", "AI_MODEL": "", "AI_API_KEY": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.db_path = Path(self.tmp.name) / "test.sqlite3"
        self.app = create_app(db_path=self.db_path, seed=True)
        self.client = TestClient(self.app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.sessions = {}

    def login(self, username):
        if username not in self.sessions:
            res = self.client.post("/api/auth/login", json={"username": username, "password": "Demo123!"})
            self.assertEqual(res.status_code, 200, res.text)
            self.sessions[username] = res.json()
        return self.sessions[username]

    def uid(self, username):
        return self.login(username)["user"]["id"]

    def request(self, method, path, username="teacher", body=None, status=(200, 201), key=None, **kwargs):
        headers = {"Authorization": "Bearer " + self.login(username)["token"]}
        if key:
            headers["Idempotency-Key"] = key
        if body is not None:
            kwargs["json"] = body
        res = self.client.request(method, "/api" + path, headers=headers, **kwargs)
        allowed = (status,) if isinstance(status, int) else status
        self.assertIn(res.status_code, allowed, f"{username} {method} {path}: {res.status_code} {res.text[:2000]}")
        return res

    def get_class(self, cid, username="teacher"):
        return self.request("GET", f"/classrooms/{cid}", username).json()

    def control(self, cid, action, status=(200, 201)):
        room = self.get_class(cid)
        return self.request("POST", f"/classrooms/{cid}/control", body={"expected_rev": room["rev"], "action": action}, status=status)

    def create_class(self, mode="discussion", students=("student1",), group=False, publish=True):
        ids = [self.uid(x) for x in students]
        groups = [{"id": "g1", "name": "第一组", "member_ids": ids}] if group else []
        seats = dict(zip(("coordinator", "analyst", "planner", "reviewer", "executor", "observer"), ids)) if mode == "roles" else {}
        res = self.request("POST", "/classrooms", body={"title": "验收课堂", "course": "风险管理", "case_id": "case_demo", "mode": mode, "student_ids": ids, "groups": groups, "seats": seats})
        room = res.json()
        package = teaching_package(mode, group)
        self.request("PUT", f"/classrooms/{room['id']}", body={"expected_rev": room["rev"], "package": package})
        if publish:
            self.control(room["id"], "publish")
        return room["id"]

    def submit_pair(self, cid, task="t1", username="student1", final="我选择先核实容量，再条件性调整活动。"):
        self.request("POST", f"/classrooms/{cid}/answers", username,
                     {"task_id": task, "kind": "initial", "text": "当前事实有限，人数与容量待核实。"})
        self.request("POST", f"/classrooms/{cid}/answers", username,
                     {"task_id": task, "kind": "revision", "text": final, "reason": "根据证据与资源约束说明替代方案。"})

    def feedback(self, cid, task="t1", username="student1", scores=None):
        return self.request("POST", f"/classrooms/{cid}/feedback", body={"student_id": self.uid(username), "task_id": task, "scores": scores or [22, 23], "comment": "方案不同于教师示例，但有材料依据，接受。"})

    def finish_learning(self, cid, students=("student1",)):
        for username in students:
            self.submit_pair(cid, "t1", username)
            self.feedback(cid, "t1", username)
        self.control(cid, "next_stage")
        for username in students:
            self.submit_pair(cid, "t2", username)
            self.feedback(cid, "t2", username)
        self.control(cid, "review")
        for username in students:
            self.request("POST", f"/classrooms/{cid}/reflection", username, {"text": "初稿混淆预计与实到人数；下一次先补充现场信息。"})

    def new_case(self):
        return self.request("POST", "/cases", body={"title": "特殊事件教学研究", "kind": "real", "purpose": "事实与未知训练"}).json()

    def case(self, case_id, username="teacher"):
        return self.request("GET", f"/cases/{case_id}", username).json()

    def case_action(self, case_id, action, body=None, username="teacher", status=(200, 201), key=None):
        current = self.case(case_id, username)
        payload = {"expected_rev": current["rev"], **(body or {})}
        return self.request("POST", f"/cases/{case_id}/{action}", username, payload, status=status, key=key)

    def case_ready_for_review(self):
        case = self.new_case()
        cid = case["id"]
        self.case_action(cid, "sources", {"title": "通报摘录", "text": "资料一称约200人，资料二称约260人，两者统计时间不一致。事发时间尚未公布，原因正在调查。", "category": "official", "verification": "unverified"})
        current = self.case(cid)
        source_id = current["sources"][0]["id"]
        self.case_action(cid, f"sources/{source_id}/confirm")
        self.case_action(cid, "analyze")
        candidate_id = self.case(cid)["candidates"][-1]["id"]
        self.case_action(cid, f"candidates/{candidate_id}/adopt")
        self.case_action(cid, "confirm-analysis")
        self.case_action(cid, "convert", {"course": "案例分析", "objectives": ["识别未知", "比较处置方案"], "minutes": 90, "mode": "discussion", "task_count": 3})
        return cid

    def approve_case(self, cid, owner="teacher"):
        self.case_action(cid, "submit-review", {"reviewer_ids": [self.uid("reviewer"), self.uid("reviewer2")]}, owner)
        self.case_action(cid, "review", {"layer": "facts", "decision": "approve", "comment": "事实与未知分层明确，核对来源定位。"}, "reviewer")
        self.case_action(cid, "review", {"layer": "teaching", "decision": "approve", "comment": "目标、实践成果、量规对应。"}, "reviewer2")
        return self.case(cid, owner)

    def assert_no_private(self, value, future=True):
        serialized = json.dumps(value, ensure_ascii=False)
        self.assertNotIn(TEACHER_SECRET, serialized)
        self.assertNotIn(OTHER_ANSWER, serialized)
        if future:
            self.assertNotIn(FUTURE_SECRET, serialized)

    def test_a01_discussion_teacher_student_feedback_reflection_complete(self):
        """One-person discussion ends without six seats or four-dimension total."""
        cid = self.create_class()
        self.finish_learning(cid)
        self.control(cid, "complete")
        self.control(cid, "publish_grades")
        room = self.get_class(cid, "student1")
        self.assertEqual(room["status"], "completed")
        self.assertTrue(room["feedback"])
        self.assert_no_private(self.request("GET", f"/classrooms/{cid}/export", "student1").json(), future=False)

    def test_focused_practice_can_complete_without_roles(self):
        cid = self.create_class(mode="focused")
        self.finish_learning(cid)
        self.control(cid, "complete")
        self.assertEqual(self.get_class(cid)["status"], "completed")

    def test_a02_two_classrooms_have_independent_frozen_snapshots(self):
        first = self.create_class()
        second = self.create_class(publish=False)
        original = self.get_class(first)
        room = self.get_class(second)
        package = teaching_package()
        package["tasks"][0]["prompt"] = "第二课堂独立题干"
        self.request("PUT", f"/classrooms/{second}", body={"expected_rev": room["rev"], "package": package, "course": "第二门课"})
        self.control(second, "publish")
        self.assertNotEqual(self.get_class(first)["tasks"][0]["prompt"], self.get_class(second)["tasks"][0]["prompt"])
        self.assertEqual(original["tasks"], self.get_class(first)["tasks"])
        self.request("PUT", f"/classrooms/{first}", body={"expected_rev": self.get_class(first)["rev"], "package": package}, status=(409, 422))

    def test_a06_student_scope_across_view_material_search_hint_export(self):
        cid = self.create_class(students=("student1", "student2"))
        self.submit_pair(cid, username="student2", final=OTHER_ANSWER)
        self.submit_pair(cid)
        for path in (f"/classrooms/{cid}", f"/classrooms/{cid}/export", f"/classrooms/{cid}/search?q=SENTINEL"):
            self.assert_no_private(self.request("GET", path, "student1").json())
        self.request("GET", f"/classrooms/{cid}/materials/mt", "student1", status=(403, 404))
        self.request("GET", f"/classrooms/{cid}/materials/m2", "student1", status=(403, 404))
        hint = self.request("POST", f"/classrooms/{cid}/hints", "student1", {"task_id": "t1"}).json()
        self.assert_no_private(hint)
        self.assertNotIn("mt", hint["context_material_ids"])
        self.assertNotIn("m2", hint["context_material_ids"])
        self.request("GET", "/cases/case_demo", "student1", status=(403, 404))
        self.request("GET", "/cases/case_demo/export", "student1", status=(403, 404))
        self.request("GET", f"/classrooms/{cid}", "student3", status=(403, 404))
        self.request("GET", f"/classrooms/{cid}/export", "student3", status=(403, 404))

    def test_draft_and_teacher_preview_are_not_student_accessible(self):
        cid = self.create_class(publish=False)
        preview = self.request("GET", f"/classrooms/{cid}/preview?stage=0").json()
        self.assert_no_private(preview)
        self.request("GET", f"/classrooms/{cid}/preview?stage=1", "student1", status=(403, 404))
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "尚未发布"}, status=(403, 409))

    def test_a07_stage_transition_preserves_initial_and_material_snapshot(self):
        cid = self.create_class()
        self.submit_pair(cid)
        before = copy.deepcopy(self.get_class(cid, "student1")["answers"])
        self.control(cid, "next_stage")
        self.submit_pair(cid, "t2")
        room = self.get_class(cid, "student1")
        self.assertIn(FUTURE_SECRET, json.dumps(room, ensure_ascii=False))
        earlier = [a for a in room["answers"] if a["task_id"] == "t1"]
        previous = [a for a in before if a["task_id"] == "t1"]
        self.assertEqual(previous, earlier)
        self.assertNotIn(FUTURE_SECRET, json.dumps(earlier, ensure_ascii=False))
        self.assertIn("预计200人", json.dumps(earlier, ensure_ascii=False))

    def test_late_submission_records_actual_open_stage_and_available_information(self):
        cid = self.create_class()
        self.control(cid, "next_stage")
        self.submit_pair(cid, "t1")
        answer = self.get_class(cid, "student1")["answers"][0]
        for version in (answer["initial"], answer["final"]):
            context = version
            self.assertEqual(1, context["submitted_stage_index"])
            self.assertEqual({"s1", "s2"}, set(context["available_stage_ids"]))
            self.assertIn(FUTURE_SECRET, json.dumps(context["available_material_snapshot"], ensure_ascii=False))
            self.assertNotIn(TEACHER_SECRET, json.dumps(context, ensure_ascii=False))
            self.assertNotIn(FUTURE_SECRET, json.dumps(version["material_snapshot"], ensure_ascii=False))

    def test_a08_initial_locked_ai_optional_and_ai_disabled_task(self):
        cid = self.create_class()
        self.request("POST", f"/classrooms/{cid}/hints", "student1", {"task_id": "t1"}, status=(403, 409))
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "revision", "text": "先改后交"}, status=(409, 422))
        self.submit_pair(cid)
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "覆盖已锁初稿"}, status=409)
        self.control(cid, "next_stage")
        self.submit_pair(cid, "t2")
        self.request("POST", f"/classrooms/{cid}/hints", "student1", {"task_id": "t2"}, status=(403, 409))

    def test_a09_submission_idempotency_and_key_mismatch(self):
        cid = self.create_class()
        payload = {"task_id": "t1", "kind": "initial", "text": "同一次网络重试的初稿"}
        one = self.request("POST", f"/classrooms/{cid}/answers", "student1", payload, key="initial-retry")
        two = self.request("POST", f"/classrooms/{cid}/answers", "student1", payload, key="initial-retry")
        self.assertEqual(one.json(), two.json())
        self.request("POST", f"/classrooms/{cid}/answers", "student1", dict(payload, text="不同内容"), key="initial-retry", status=409)
        answers = self.get_class(cid)["answers"]
        self.assertEqual(1, len([a for a in answers if a["task_id"] == "t1"]))

    def test_a10_teacher_accepts_evidence_based_alternative_answer(self):
        cid = self.create_class()
        self.submit_pair(cid, final="我选择先暂停并分批疏导；可替代继续方案，依据是通道容量未知。")
        self.feedback(cid)
        room = self.get_class(cid)
        self.assertIn("接受", json.dumps(room["feedback"], ensure_ascii=False))
        self.assertEqual([], self.get_class(cid, "student1")["feedback"])
        self.control(cid, "review")
        self.control(cid, "publish_grades")
        self.assertTrue(self.get_class(cid, "student1")["feedback"])

    def test_feedback_rubric_bounds_and_student_grade_write_forbidden(self):
        cid = self.create_class()
        self.submit_pair(cid)
        body = {"student_id": self.uid("student1"), "task_id": "t1", "scores": [26, 20], "comment": "超范围"}
        self.request("POST", f"/classrooms/{cid}/feedback", body=body, status=422)
        body["scores"] = [20, 20]
        self.request("POST", f"/classrooms/{cid}/feedback", "student1", body, status=403)
        self.request("POST", f"/classrooms/{cid}/assessment", body={"student_id": self.uid("student1"), "scores": [25, 25, 25, 26], "comment": "超范围"}, status=422)

    def test_a11_corrections_are_explicit_and_do_not_rewrite_evidence(self):
        cid = self.create_class()
        self.submit_pair(cid)
        before = self.get_class(cid, "student1")["answers"]
        self.request("POST", f"/classrooms/{cid}/corrections", body={"title": "人数更正", "text": "补充核实：预计人数并非实到人数。", "stage_id": "s1"})
        room = self.get_class(cid, "student1")
        self.assertEqual(before, room["answers"])
        self.assertTrue(room["corrections"])

    def test_a13_group_submission_does_not_forge_individual_evidence(self):
        cid = self.create_class(students=("student1", "student2"), group=True)
        self.request("POST", f"/classrooms/{cid}/groups/g1/work", "student1", {"task_id": "t1", "text": "小组共同结论", "contribution": "我负责核对人数依据"}, status=409)
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "我的独立判断"})
        self.request("POST", f"/classrooms/{cid}/groups/g1/work", "student1", {"task_id": "t1", "text": "小组共同结论", "contribution": "我负责核对人数依据"})
        room = self.get_class(cid)
        self.assertEqual([self.uid("student1")], [a["user_id"] for a in room["answers"]])
        self.assertTrue(room["group_work"])
        self.request("POST", f"/classrooms/{cid}/groups/g1/work", "student3", {"task_id": "t1", "text": "越组写入", "contribution": "未经授权"}, status=(403, 404))
        self.control(cid, "review")
        self.control(cid, "complete", status=(409, 422))

    def test_group_practice_completes_with_each_members_contribution(self):
        students = ("student1", "student2")
        cid = self.create_class(students=students, group=True)
        for student in students:
            self.submit_pair(cid, "t1", student)
            self.request("POST", f"/classrooms/{cid}/groups/g1/work", student, {"task_id": "t1", "text": "共同成果：先核实后决策", "contribution": student + "核查一个独立证据"})
            self.feedback(cid, "t1", student)
        self.control(cid, "next_stage")
        for student in students:
            self.submit_pair(cid, "t2", student)
            self.feedback(cid, "t2", student)
        self.control(cid, "review")
        for student in students:
            self.request("POST", f"/classrooms/{cid}/reflection", student, {"text": "依据个人记录反思自己对小组判断的贡献。"})
        self.control(cid, "complete")
        group = self.get_class(cid)["group_work"][0]
        self.assertEqual(set(self.uid(s) for s in students), set(c["user_id"] for c in group["contributions"]))

    def test_a14_pause_reopen_complete_and_published_grades_rules(self):
        cid = self.create_class()
        self.control(cid, "pause")
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "暂停时不能提交"}, status=409)
        self.control(cid, "resume")
        self.control(cid, "complete", status=(409, 422))
        self.finish_learning(cid)
        self.control(cid, "reopen")
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t2", "kind": "revision", "text": "补交后必须重新评价", "reason": "补充证据"})
        self.control(cid, "review")
        self.control(cid, "complete", status=(409, 422))
        self.feedback(cid, "t2")
        self.control(cid, "complete")
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t2", "kind": "revision", "text": "结课后提交", "reason": "不允许"}, status=409)

    def test_optimistic_concurrent_classroom_edits_keep_one_winner(self):
        cid = self.create_class(publish=False)
        rev = self.get_class(cid)["rev"]
        token = self.login("teacher")["token"]
        def edit(title):
            return self.client.put(f"/api/classrooms/{cid}", headers={"Authorization": "Bearer " + token}, json={"expected_rev": rev, "title": title})
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(edit, ["并发甲", "并发乙"]))
        self.assertEqual([200, 409], sorted(r.status_code for r in responses))
        winner = next(r.json()["title"] for r in responses if r.status_code == 200)
        self.assertEqual(winner, self.get_class(cid)["title"])

    def test_six_parallel_student_clients_keep_independent_evidence(self):
        students = tuple(f"student{i}" for i in range(1, 7))
        cid = self.create_class(students=students)
        tokens = {name: self.login(name)["token"] for name in students}
        def write(name):
            return self.client.post(f"/api/classrooms/{cid}/answers", headers={"Authorization": "Bearer " + tokens[name]}, json={"task_id": "t1", "kind": "initial", "text": f"{name}的独立分析，不替他人作答"})
        with ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(write, students))
        self.assertEqual([200] * 6, [response.status_code for response in responses])
        room = self.get_class(cid)
        self.assertEqual(set(self.uid(s) for s in students), set(a["user_id"] for a in room["answers"]))
        for student in students:
            own = self.get_class(cid, student)["answers"]
            self.assertEqual(1, len(own))
            self.assertEqual(self.uid(student), own[0]["user_id"])

    def test_a03_source_text_upload_preview_confirmation_and_invalid_file(self):
        cid = self.new_case()["id"]
        self.request("POST", f"/cases/{cid}/upload", files={"file": ("材料.txt", "第一段材料。\n\n第二段：原因待查。".encode(), "text/plain")})
        source = self.case(cid)["sources"][-1]
        self.assertFalse(source["confirmed"])
        self.assertTrue(source["segments"])
        self.assertTrue(source["segments"][0]["locator"])
        original = self.request("GET", f"/cases/{cid}/sources/{source['id']}/download")
        self.assertEqual("第一段材料。\n\n第二段：原因待查。".encode(), original.content)
        self.assertIn("attachment", original.headers["content-disposition"])
        self.request("GET", f"/cases/{cid}/sources/{source['id']}/download", "student1", status=(403, 404))
        self.request("GET", f"/cases/{cid}/sources/{source['id']}/download", "teacher2", status=(403, 404))
        self.case_action(cid, f"sources/{source['id']}/confirm")
        self.assertTrue(self.case(cid)["sources"][-1]["confirmed"])
        self.request("POST", f"/cases/{cid}/upload", files={"file": ("bad.exe", b"MZnot-a-document", "application/octet-stream")}, status=(415, 422))

    def test_a03_docx_tables_and_image_only_pdf_have_clear_parse_previews(self):
        from docx import Document
        from pypdf import PdfWriter
        cid = self.new_case()["id"]
        doc = Document()
        doc.add_paragraph("正文事实：事件时间尚未明确。")
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "事项"
        table.cell(0, 1).text = "状态"
        table.cell(1, 0).text = "现场人数"
        table.cell(1, 1).text = "待核实"
        stream = io.BytesIO()
        doc.save(stream)
        self.request("POST", f"/cases/{cid}/upload", files={"file": ("表格材料.docx", stream.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
        source = self.case(cid)["sources"][-1]
        text = json.dumps(source["segments"], ensure_ascii=False)
        self.assertIn("正文事实", text)
        self.assertIn("现场人数", text)
        self.assertTrue(any("表" in part["locator"] for part in source["segments"]))
        self.assertTrue(source["warnings"])
        pdf = PdfWriter()
        pdf.add_blank_page(width=300, height=300)
        stream = io.BytesIO()
        pdf.write(stream)
        self.request("POST", f"/cases/{cid}/upload", files={"file": ("无文字页.pdf", stream.getvalue(), "application/pdf")})
        blank = self.case(cid)["sources"][-1]
        self.assertFalse(blank["segments"])
        self.assertIn("OCR", json.dumps(blank["warnings"], ensure_ascii=False))
        self.case_action(cid, f"sources/{blank['id']}/confirm", status=(409, 422))

    def test_private_approved_case_cannot_be_opened_by_building_classroom(self):
        self.request("POST", "/classrooms", "teacher2", {"title": "越权复制", "course": "风险管理", "case_id": "case_demo", "mode": "discussion", "student_ids": [self.uid("student1")], "groups": [], "seats": {}}, status=(403, 404))

    def test_a04_a05_private_analysis_conversion_review_export_import(self):
        cid = self.case_ready_for_review()
        case = self.case(cid)
        self.assertNotEqual("approved", case["status"])
        analysis = json.dumps(case["analysis"], ensure_ascii=False)
        self.assertTrue(any(word in analysis for word in ("待", "未知", "调查", "核实")))
        self.assertTrue(case["package"]["objectives"])
        self.assertTrue(case["package"]["tasks"][0]["rubric"])
        self.request("GET", f"/cases/{cid}", "teacher2", status=(403, 404))
        self.request("GET", f"/cases/{cid}/export", status=(403, 409))
        approved = self.approve_case(cid)
        self.assertEqual("approved", approved["status"])
        package = self.request("GET", f"/cases/{cid}/export").json()
        preview = self.request("POST", "/packages/preview", "teacher2", {"package": package}).json()
        self.assertTrue(preview["valid"])
        imported = self.request("POST", "/packages/import", "teacher2", {"package": package}, key="same-import").json()
        repeated = self.request("POST", "/packages/import", "teacher2", {"package": package}, key="same-import").json()
        self.assertEqual(imported["id"], repeated["id"])
        self.assertNotEqual("approved", imported["status"], "外部审核身份不能直接成为本地发布批准")
        self.request("POST", "/classrooms", "teacher2", {"title": "未复核不允许发布", "course": "案例", "case_id": imported["id"], "mode": "discussion", "student_ids": [self.uid("student1")], "groups": [], "seats": {}}, status=(403, 409, 422))
        imported_id = imported["id"]
        for source in self.case(imported_id, "teacher2")["sources"]:
            self.case_action(imported_id, f"sources/{source['id']}/confirm", username="teacher2")
        self.case_action(imported_id, "confirm-analysis", username="teacher2")
        self.approve_case(imported_id, owner="teacher2")
        room = self.request("POST", "/classrooms", "teacher2", {"title": "特殊案例完整实践", "course": "案例分析", "case_id": imported_id, "mode": "discussion", "student_ids": [self.uid("student2")], "groups": [], "seats": {}}).json()
        rid = room["id"]
        def owner_control(action):
            current = self.get_class(rid, "teacher2")
            return self.request("POST", f"/classrooms/{rid}/control", "teacher2", {"expected_rev": current["rev"], "action": action})
        owner_control("publish")
        for index, stage in enumerate(package["stages"]):
            if index:
                owner_control("next_stage")
            for task in [t for t in package["tasks"] if t["stage_id"] == stage["id"]]:
                self.submit_pair(rid, task["id"], "student2")
                self.request("POST", f"/classrooms/{rid}/feedback", "teacher2", {"student_id": self.uid("student2"), "task_id": task["id"], "scores": [item["max_score"] * 0.8 for item in task["rubric"]], "comment": "依材料与未知项评价，替代方案有证据。"})
        owner_control("review")
        self.request("POST", f"/classrooms/{rid}/reflection", "student2", {"text": "保留了统计口径冲突，不推断未证实原因。"})
        owner_control("complete")
        owner_control("publish_grades")
        self.assertEqual("completed", self.get_class(rid, "student2")["status"])

    def test_a08_analysis_candidate_does_not_overwrite_teacher_edit(self):
        cid = self.case_ready_for_review()
        current = self.case(cid)
        edited = copy.deepcopy(current["analysis"])
        edited["overview"] = "教师手工修订必须保留"
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": current["rev"], "analysis": edited})
        self.case_action(cid, "analyze", {"section": "overview"})
        case = self.case(cid)
        self.assertEqual("教师手工修订必须保留", case["analysis"]["overview"])
        self.assertGreaterEqual(len(case["candidates"]), 2)
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": current["rev"], "analysis": {"summary": "过时编辑"}}, status=409)

    def test_a08_model_timeout_uses_explicit_fallback_and_keeps_manual_content(self):
        cid = self.case_ready_for_review()
        before = self.case(cid)["analysis"]
        with patch.dict(os.environ, {"AI_BASE_URL": "https://model.test/v1", "AI_MODEL": "isolated-test-model", "AI_API_KEY": "test-key-not-real"}):
            with patch("urllib.request.urlopen", side_effect=TimeoutError("simulated timeout")) as network:
                self.case_action(cid, "analyze")
                self.assertEqual(1, network.call_count)
        after = self.case(cid)
        self.assertEqual(before, after["analysis"])
        latest = json.dumps(after["candidates"][-1], ensure_ascii=False)
        self.assertIn("TimeoutError", latest)
        self.assertNotIn("test-key-not-real", latest)

    def test_student_model_context_is_projected_and_timeout_never_blocks_revision(self):
        cid = self.create_class()
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "先核实人数与出口容量"})
        response_bytes = json.dumps({"choices": [{"message": {"content": "你目前有哪些证据？哪些信息还需核实？"}}]}, ensure_ascii=False).encode()
        with patch.dict(os.environ, {"AI_BASE_URL": "https://model.test/v1", "AI_MODEL": "isolated-test-model", "AI_API_KEY": "test-key-not-real"}):
            with patch("urllib.request.urlopen", return_value=io.BytesIO(response_bytes)) as network:
                hint = self.request("POST", f"/classrooms/{cid}/hints", "student1", {"task_id": "t1"}).json()
                self.assertEqual("llm", hint["provider"])
                payload = json.loads(network.call_args.args[0].data)
                self.assert_no_private(payload)
                self.assertIn("预计200人", json.dumps(payload, ensure_ascii=False))
            with patch("urllib.request.urlopen", side_effect=TimeoutError("simulated")):
                fallback = self.request("POST", f"/classrooms/{cid}/hints", "student1", {"task_id": "t1"}).json()
                self.assertIn("TimeoutError", json.dumps(fallback, ensure_ascii=False))
                self.assertNotEqual("llm", fallback["provider"])
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "revision", "text": "AI失败后仍可独立提交合理判断", "reason": "依据初始材料完成"})

    def test_a08_edit_during_generation_saves_stale_candidate_without_overwrite(self):
        from app.analysis import rule_analysis
        cid = self.case_ready_for_review()
        base = self.case(cid)
        started, release = threading.Event(), threading.Event()
        token = self.login("teacher")["token"]
        def delayed(snapshot, section=None):
            started.set()
            if not release.wait(5):
                raise TimeoutError("test synchronization timeout")
            return rule_analysis(snapshot)
        def generate():
            return self.client.post(f"/api/cases/{cid}/analyze", headers={"Authorization": "Bearer " + token}, json={"expected_rev": base["rev"]})
        with patch("app.cases.generate_analysis", side_effect=delayed):
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(generate)
                self.assertTrue(started.wait(3), "生成必须在读取来源后启动")
                try:
                    edited = copy.deepcopy(base["analysis"])
                    edited["overview"] = "生成期间教师保存的版本"
                    self.request("PUT", f"/cases/{cid}", body={"expected_rev": base["rev"], "analysis": edited})
                finally:
                    release.set()
                response = pending.result(timeout=5)
        self.assertEqual(200, response.status_code, response.text)
        current = self.case(cid)
        self.assertEqual("生成期间教师保存的版本", current["analysis"]["overview"])
        candidate = current["candidates"][-1]
        self.assertTrue(candidate["stale"])
        self.case_action(cid, f"candidates/{candidate['id']}/adopt", status=409)

    def test_a09_import_without_request_key_is_semantically_deduplicated(self):
        cid = self.case_ready_for_review()
        self.approve_case(cid)
        package = self.request("GET", f"/cases/{cid}/export").json()
        first = self.request("POST", "/packages/import", "teacher2", {"package": package}).json()
        second = self.request("POST", "/packages/import", "teacher2", {"package": package}).json()
        self.assertEqual(first["id"], second["id"])
        changed = copy.deepcopy(package)
        changed["course"] = "同一版本却不同内容"
        self.request("POST", "/packages/import", "teacher2", {"package": changed}, status=409)

    def test_a09_invalid_package_is_atomic_and_rejects_broken_references(self):
        package = teaching_package()
        package["tasks"][0]["material_ids"] = ["nonexistent"]
        before = self.request("GET", "/cases").json()
        preview = self.request("POST", "/packages/preview", body={"package": package}).json()
        self.assertFalse(preview["valid"])
        self.assertTrue(preview["errors"])
        self.request("POST", "/packages/import", body={"package": package}, status=422)
        self.assertEqual(before, self.request("GET", "/cases").json())
        package = teaching_package()
        package["materials"][1]["id"] = "m1"
        self.assertFalse(self.request("POST", "/packages/preview", body={"package": package}).json()["valid"])

    def test_malformed_package_and_roster_return_validation_errors_not_server_errors(self):
        token = self.login("teacher")["token"]
        headers = {"Authorization": "Bearer " + token}
        packages = []
        for change in (lambda p: p["tasks"][0].update(stage_id=[]),
                       lambda p: p["materials"][0].update(id=[]),
                       lambda p: p["tasks"][0].update(source_refs=[{"source_id": [], "version": 1, "locator": "段1"}]),
                       lambda p: p.update(stages=[None]),
                       lambda p: p.update(tasks=["not a task"])):
            package = teaching_package()
            change(package)
            packages.append(package)
        with TestClient(self.app, raise_server_exceptions=False) as safe:
            for index, package in enumerate(packages):
                with self.subTest(package=index):
                    response = safe.post("/api/packages/preview", headers=headers, json={"package": package})
                    self.assertIn(response.status_code, (200, 422), response.text)
                    if response.status_code == 200:
                        self.assertFalse(response.json()["valid"])
            base = {"title": "参数验证课堂", "course": "风险管理", "case_id": "case_demo", "mode": "discussion", "student_ids": [self.uid("student1")], "groups": [], "seats": {}}
            for index, change in enumerate(({"student_ids": [{}]}, {"groups": [{"id": "g", "name": "组", "member_ids": [{}]}]}, {"seats": {"coordinator": []}})):
                with self.subTest(roster=index):
                    response = safe.post("/api/classrooms", headers=headers, json={**base, **change})
                    self.assertEqual(422, response.status_code, response.text)

    def test_a11_source_revision_preserves_versions_and_marks_dependency(self):
        cid = self.case_ready_for_review()
        before = self.case(cid)
        source = before["sources"][0]
        self.request("PUT", f"/cases/{cid}/sources/{source['id']}", body={"expected_rev": before["rev"], "text": "更正：统计口径仍不一致，具体原因待查。"})
        after = self.case(cid)
        self.assertTrue(after["impacts"])
        self.assertTrue(after["impacts"][-1]["analysis_ids"])
        self.assertTrue(after["impacts"][-1]["task_ids"])
        self.assertIn("200", json.dumps(after["sources"], ensure_ascii=False), "来源旧版本必须保留")
        self.assertFalse(after.get("analysis_confirmed", False))

    def test_stale_source_candidate_cannot_be_adopted_after_material_revision(self):
        cid = self.case_ready_for_review()
        self.case_action(cid, "analyze")
        before = self.case(cid)
        candidate_id = before["candidates"][-1]["id"]
        sid = before["sources"][0]["id"]
        self.request("PUT", f"/cases/{cid}/sources/{sid}", body={"expected_rev": before["rev"], "text": "原有数字暂不可靠，等待新资料。"})
        self.case_action(cid, f"sources/{sid}/confirm")
        self.case_action(cid, f"candidates/{candidate_id}/adopt", {"confirm_compare": True}, status=409)

    def test_candidate_created_before_later_teacher_edit_requires_explicit_comparison(self):
        cid = self.case_ready_for_review()
        self.case_action(cid, "analyze")
        before = self.case(cid)
        candidate_id = before["candidates"][-1]["id"]
        edited = copy.deepcopy(before["analysis"])
        edited["overview"] = "候选返回之后才保存的教师编辑"
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": before["rev"], "analysis": edited})
        self.case_action(cid, f"candidates/{candidate_id}/adopt", status=409)
        self.assertEqual(edited, self.case(cid)["analysis"])
        self.case_action(cid, f"candidates/{candidate_id}/adopt", {"confirm_compare": True})
        history = self.case(cid)["analysis_history"]
        self.assertTrue(any(item["analysis"] == edited for item in history))

    def test_case_author_cannot_review_self_and_approved_case_requires_fork(self):
        cid = self.case_ready_for_review()
        self.case_action(cid, "submit-review", {"reviewer_ids": [self.uid("teacher")]}, status=(403, 422))
        self.approve_case(cid)
        case = self.case(cid)
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": case["rev"], "title": "篡改已批准版本"}, status=(403, 409))
        self.case_action(cid, "sources", {"title": "越过冻结新增", "text": "不得直接改动批准内容。", "category": "official", "verification": "unverified"}, status=(403, 409))
        fork = self.case_action(cid, "fork").json()
        self.assertNotEqual(cid, fork["id"])
        self.assertNotEqual("approved", fork["status"])
        self.assertEqual("approved", self.case(cid)["status"])

    def test_review_rejection_resubmission_requires_fresh_two_layer_approval(self):
        cid = self.case_ready_for_review()
        self.case_action(cid, "submit-review", {"reviewer_ids": [self.uid("reviewer")]})
        self.request("GET", f"/cases/{cid}", "reviewer2", status=(403, 404))
        self.case_action(cid, "review", {"layer": "facts", "decision": "approve", "comment": "事实层通过。"}, "reviewer")
        self.case_action(cid, "review", {"layer": "teaching", "decision": "reject", "comment": "请修改题目成果要求。"}, "reviewer")
        rejected = self.case(cid)
        self.assertNotEqual("approved", rejected["status"])
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": rejected["rev"], "title": "退回后修订"})
        self.case_action(cid, "confirm-analysis")
        self.case_action(cid, "convert", {"course": "案例分析", "objectives": ["识别未知", "比较方案"], "minutes": 90, "mode": "discussion", "task_count": 3})
        self.case_action(cid, "submit-review", {"reviewer_ids": [self.uid("reviewer")]})
        self.case_action(cid, "review", {"layer": "teaching", "decision": "approve", "comment": "新版本教学通过。"}, "reviewer")
        self.assertNotEqual("approved", self.case(cid)["status"], "上一轮事实审批不得沿用到新版本")
        self.case_action(cid, "review", {"layer": "facts", "decision": "approve", "comment": "新版本事实复核通过。"}, "reviewer")
        self.assertEqual("approved", self.case(cid)["status"])

    def test_a12_six_role_workflow_independent_review_rotation(self):
        students = tuple(f"student{i}" for i in range(1, 7))
        cid = self.create_class(mode="roles", students=students)
        actions = [("submit_plan", "student3"), ("approve_plan", "student4"),
                   ("submit_execution", "student5"), ("accept_execution", "student6"),
                   ("submit_experience", "student1"), ("approve_experience", "student2")]
        self.request("POST", f"/classrooms/{cid}/workflow", "student3", {"action": "approve_plan", "text": "自己审批不应成功"}, status=(403, 409))
        for action, username in actions:
            self.request("POST", f"/classrooms/{cid}/workflow", username, {"action": action, "text": "按证据记录此步骤，教学模拟。"})
        self.request("POST", f"/classrooms/{cid}/workflow", "student5", {"action": "accept_execution", "text": "自己验收"}, status=(403, 409))
        self.finish_learning(cid, students)
        self.control(cid, "complete")
        rotated = self.request("POST", f"/classrooms/{cid}/rotate", body={"title": "轮岗第二轮"}).json()
        self.assertNotEqual(cid, rotated["id"])
        self.assertEqual("draft", rotated["status"])
        self.assertEqual([], rotated["answers"])
        self.assertEqual([], rotated["feedback"])
        self.assertNotEqual(self.get_class(cid)["seats"], rotated["seats"])
        self.assertTrue(self.request("GET", f"/classrooms/{cid}/export").json())

    def test_roles_requires_six_distinct_seats_and_discussion_forbids_workflow(self):
        cid = self.create_class(mode="roles", students=("student1",), publish=False)
        self.control(cid, "publish", status=(409, 422))
        other = self.create_class()
        self.request("POST", f"/classrooms/{other}/workflow", "student1", {"action": "submit_plan", "text": "短课不能伪造审批"}, status=(403, 409))

    def test_accounts_logout_roles_and_backup_restore_preserve_work(self):
        cid = self.create_class()
        self.submit_pair(cid)
        self.request("POST", "/admin/backup", "teacher", status=403)
        backup = self.request("POST", "/admin/backup", "admin")
        self.assertTrue(backup.content.startswith(b"SQLite format 3\x00"))
        restored_path = Path(self.tmp.name) / "restored.sqlite3"
        restored_path.write_bytes(backup.content)
        with sqlite3.connect(restored_path) as db:
            self.assertEqual("ok", db.execute("PRAGMA integrity_check").fetchone()[0])
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0])
        restored_app = create_app(db_path=restored_path, seed=False)
        with TestClient(restored_app) as restored:
            old_token = self.login("teacher")["token"]
            self.assertEqual(401, restored.get("/api/auth/me", headers={"Authorization": "Bearer " + old_token}).status_code)
            login = restored.post("/api/auth/login", json={"username": "teacher", "password": "Demo123!"}).json()
            response = restored.get(f"/api/classrooms/{cid}", headers={"Authorization": "Bearer " + login["token"]})
            self.assertEqual(200, response.status_code)
            self.assertEqual(self.get_class(cid)["answers"], response.json()["answers"])
        self.request("POST", "/auth/logout", "student1")
        self.request("GET", "/auth/me", "student1", status=401)
        self.assertEqual(401, self.client.get("/api/classrooms").status_code)

    def test_admin_creates_student_without_exposing_passwords_or_full_roster(self):
        body = {"username": "new-student", "name": "新学生", "password": "TestOnly234!", "role": "student"}
        self.request("POST", "/admin/users", "teacher", body, status=403)
        created = self.request("POST", "/admin/users", "admin", body).json()
        self.assertEqual("new-student", created["username"])
        self.assertNotIn("password", json.dumps(created))
        self.request("POST", "/admin/users", "admin", body, status=409)
        response = self.client.post("/api/auth/login", json={"username": "new-student", "password": "TestOnly234!"})
        self.assertEqual(200, response.status_code)
        roster = self.request("GET", "/users", "student1").json()
        self.assertEqual([self.uid("student1")], [row["id"] for row in roster])
        self.assertNotIn("password_hash", self.request("GET", "/admin/users", "admin").text)
        self.request("GET", "/cases", "admin", status=403)
        self.request("GET", "/cases/case_demo", "admin", status=403)
        self.request("GET", "/cases/case_demo/export", "admin", status=403)

    # ---- 复核修复回归 ----
    def test_fix_all_analysis_sections_reject_fabricated_source_refs(self):
        cid = self.new_case()["id"]
        self.case_action(cid, "sources", {"title": "通报摘录", "text": "统计口径不一致，原因待查。", "category": "official", "verification": "unverified"})
        src = self.case(cid)["sources"][0]
        self.case_action(cid, f"sources/{src['id']}/confirm")
        case = self.case(cid)
        fake = [{"source_id": "src_不存在", "version": 9, "locator": "段99"}]
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": case["rev"], "analysis": {"facts": [], "risks": [{"text": "x", "source_refs": fake}]}})
        res = self.case_action(cid, "confirm-analysis", status=(409, 422))
        self.assertIn("risks", json.dumps(res.json(), ensure_ascii=False))
        # a valid locator in a non-facts section is accepted
        good = [{"source_id": src["id"], "version": src["version"], "locator": src["segments"][0]["locator"]}]
        case = self.case(cid)
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": case["rev"], "analysis": {"facts": [], "risks": [{"text": "x", "source_refs": good}]}})
        self.case_action(cid, "confirm-analysis")

    def test_fix_package_with_fabricated_analysis_ref_is_invalid(self):
        package = teaching_package()
        package["analysis"] = {"lessons": [{"text": "x", "source_refs": [{"source_id": "nope", "version": 1, "locator": "段1"}]}]}
        preview = self.request("POST", "/packages/preview", body={"package": package}).json()
        self.assertFalse(preview["valid"])
        self.request("POST", "/packages/import", body={"package": package}, status=422)

    def test_fix_package_size_limit_counts_utf8_bytes(self):
        package = teaching_package()
        package["materials"][0]["text"] = "汉" * 760000  # ~760K chars, ~2.2MB in UTF-8
        self.request("POST", "/packages/import", body={"package": package}, status=422)

    def test_fix_revised_source_download_is_explicit_about_versions(self):
        cid = self.new_case()["id"]
        self.request("POST", f"/cases/{cid}/upload", files={"file": ("材料.txt", "原始正文。".encode(), "text/plain")})
        case = self.case(cid); sid = case["sources"][0]["id"]
        self.request("PUT", f"/cases/{cid}/sources/{sid}", body={"expected_rev": case["rev"], "text": "修订后的正文。"})
        orig = self.request("GET", f"/cases/{cid}/sources/{sid}/download")
        cur = self.request("GET", f"/cases/{cid}/sources/{sid}/download?current=true")
        self.assertIn("原始正文", orig.content.decode())
        self.assertIn("修订后的正文", cur.content.decode())
        self.assertEqual("2", cur.headers["X-Source-Version"])
        self.assertEqual(2, self.case(cid)["sources"][0]["original_file"]["superseded_by_version"])

    def test_fix_idempotency_cache_is_pruned_by_age_and_count(self):
        from app import core
        cid = self.create_class()
        for i in range(3):
            self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "同一初稿"}, key=f"k{i}")
        with sqlite3.connect(self.db_path) as c:
            self.assertGreaterEqual(c.execute("SELECT COUNT(*) FROM requests WHERE at IS NOT NULL").fetchone()[0], 3)
            c.execute("UPDATE requests SET at='2000-01-01T00:00:00+00:00'")
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "同一初稿"}, key="fresh")
        with sqlite3.connect(self.db_path) as c:
            self.assertEqual(1, c.execute("SELECT COUNT(*) FROM requests").fetchone()[0])

    def test_fix_admin_can_deactivate_reset_password_and_users_can_change_own(self):
        uid = self.uid("student2")
        self.request("PUT", f"/admin/users/{uid}", "admin", {"active": False})
        res = self.client.post("/api/auth/login", json={"username": "student2", "password": "Demo123!"})
        self.assertEqual(401, res.status_code)
        self.request("GET", "/classrooms", "student2", status=401)  # existing session revoked
        self.request("PUT", f"/admin/users/{uid}", "admin", {"active": True, "password": "NewPass123!"})
        self.assertEqual(200, self.client.post("/api/auth/login", json={"username": "student2", "password": "NewPass123!"}).status_code)
        admin = self.uid("admin")
        self.request("PUT", f"/admin/users/{admin}", "admin", {"active": False}, status=409)
        self.request("PUT", f"/admin/users/{uid}", "teacher", {"active": False}, status=403)
        self.request("POST", "/auth/password", "student3", {"old_password": "bad", "new_password": "Another123!"}, status=401)
        self.request("POST", "/auth/password", "student3", {"old_password": "Demo123!", "new_password": "Another123!"})
        self.assertEqual(200, self.client.post("/api/auth/login", json={"username": "student3", "password": "Another123!"}).status_code)

    def test_fix_archive_hides_case_and_classroom_without_deleting(self):
        cid = self.new_case()["id"]
        self.request("POST", f"/cases/{cid}/archive", body={})
        self.assertNotIn(cid, [c["id"] for c in self.request("GET", "/cases").json()])
        self.assertIn(cid, [c["id"] for c in self.request("GET", "/cases?archived=true").json()])
        self.request("POST", f"/cases/{cid}/archive", "teacher2", {}, status=403)
        room = self.create_class(publish=False)
        self.request("POST", f"/classrooms/{room}/archive", body={})
        self.assertNotIn(room, [c["id"] for c in self.request("GET", "/classrooms").json()])
        self.request("POST", f"/classrooms/{room}/archive", body={"archived": False})
        self.assertIn(room, [c["id"] for c in self.request("GET", "/classrooms").json()])
        live = self.create_class()
        self.request("POST", f"/classrooms/{live}/archive", body={}, status=409)

    def test_fix_task_correction_after_publish_keeps_answers_and_hides_teacher_guide(self):
        cid = self.create_class()
        self.request("POST", f"/classrooms/{cid}/answers", "student1", {"task_id": "t1", "kind": "initial", "text": "原题下的初稿"})
        room = self.get_class(cid)
        body = {"expected_rev": room["rev"], "task_id": "t1", "reason": "题干笔误", "changes": {"prompt": "更正后的题干", "minutes": 25, "teacher_guide": "NEW_GUIDE_SECRET"}}
        self.request("POST", f"/classrooms/{cid}/task-corrections", "student1", body, status=403)
        self.request("POST", f"/classrooms/{cid}/task-corrections", "teacher", body)
        student = self.get_class(cid, "student1")
        t1 = next(t for t in student["tasks"] if t["id"] == "t1")
        self.assertEqual("更正后的题干", t1["prompt"]); self.assertEqual(25, t1["minutes"])
        self.assertNotIn("NEW_GUIDE_SECRET", json.dumps(student, ensure_ascii=False))
        self.assertEqual("原题下的初稿", student["answers"][0]["initial"]["text"])
        teacher = self.get_class(cid)
        self.assertEqual("题干笔误", teacher["task_corrections"][0]["reason"])
        self.assertIn("哪些已知", teacher["task_corrections"][0]["before"]["prompt"])
        # future-stage task, scoring changes and stale rev are rejected
        r = self.get_class(cid)
        for changes, st in (({"prompt": "x"}, 422), ({"rubric": [{"label": "a", "max_score": 99}, {"label": "b", "max_score": 25}]}, 422), ({"title": "y"}, 422)):
            task_id = "t2" if changes == {"prompt": "x"} else "t1"
            self.request("POST", f"/classrooms/{cid}/task-corrections", "teacher", {"expected_rev": r["rev"], "task_id": task_id, "reason": "r", "changes": changes}, status=st)
        self.request("POST", f"/classrooms/{cid}/task-corrections", "teacher", {**body, "expected_rev": 1}, status=409)
        # label-only rubric correction keeps score bounds valid
        r = self.get_class(cid)
        self.request("POST", f"/classrooms/{cid}/task-corrections", "teacher", {"expected_rev": r["rev"], "task_id": "t1", "reason": "措辞", "changes": {"rubric": [{"label": "依据与未知（更正）", "max_score": 25}, {"label": "论证与可行性", "max_score": 25}]}})

    def test_fix_fact_level_check_status_is_separate_validated_and_requires_reconfirm(self):
        cid = self.case_ready_for_review()
        fact = self.case(cid)["analysis"]["facts"][0]
        url = f"facts/{fact['id']}/status"
        self.case_action(cid, url, {"status": "bogus"}, status=422)
        self.case_action(cid, url, {"status": "cross_checked"}, status=422)
        self.case_action(cid, url, {"status": "conflicting"}, status=422)
        self.case_action(cid, "facts/不存在/status", {"status": "unverified"}, status=404)
        self.request("POST", f"/cases/{cid}/{url}", "teacher2", {"expected_rev": self.case(cid)["rev"], "status": "unverified"}, status=(403, 404))
        case = self.case_action(cid, url, {"status": "cross_checked", "check_note": "与第二份通报核对一致"}).json()
        got = next(f for f in case["analysis"]["facts"] if f["id"] == fact["id"])
        self.assertEqual("cross_checked", got["status"])
        self.assertEqual(fact["verification"], got["verification"], "来源核实状态不应被事实级状态覆盖")
        self.assertFalse(case["analysis_confirmed"])
        case = self.case_action(cid, url, {"status": "conflicting", "check_note": "两份通报人数不一致"}).json()
        got = next(f for f in case["analysis"]["facts"] if f["id"] == fact["id"])
        self.assertEqual(1, len(got["conflict_ids"]))
        conflict = next(x for x in case["analysis"]["conflicts"] if x["id"] == got["conflict_ids"][0])
        self.assertIn(fact["id"], conflict["fact_ids"])
        self.case_action(cid, "confirm-analysis")
        case = self.case_action(cid, url, {"status": "unverified"}).json()
        conflict = next(x for x in case["analysis"]["conflicts"] if x["id"] == got["conflict_ids"][0])
        self.assertNotIn(fact["id"], conflict["fact_ids"])
        # hand-edited invalid status cannot be confirmed
        case = self.case(cid)
        analysis = case["analysis"]; analysis["facts"][0]["status"] = "conflicting"; analysis["facts"][0]["conflict_ids"] = ["nope"]
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": case["rev"], "analysis": analysis})
        self.case_action(cid, "confirm-analysis", status=422)

    def test_fix_source_impact_lists_non_fact_sections_and_tasks_can_be_acknowledged(self):
        cid = self.case_ready_for_review()
        case = self.case(cid); src = case["sources"][0]
        ref = [{"source_id": src["id"], "version": src["version"], "locator": src["segments"][0]["locator"]}]
        analysis = case["analysis"]; analysis["risks"] = [{"id": "risk_1", "text": "依赖该来源的风险判断", "source_refs": ref}]
        self.request("PUT", f"/cases/{cid}", body={"expected_rev": case["rev"], "analysis": analysis})
        case = self.case(cid)
        self.request("PUT", f"/cases/{cid}/sources/{src['id']}", body={"expected_rev": case["rev"], "text": "更正后的通报：人数口径仍待核实。"})
        impact = self.case(cid)["impacts"][-1]
        self.assertEqual("risks", impact["analysis_items"][0]["section"])
        self.assertTrue(impact["analysis_ids"])
        self.case_action(cid, "impacts/acknowledge", {"scope": "bogus"}, status=422)
        self.assertTrue(self.case(cid)["package_needs_review"])
        case = self.case_action(cid, "impacts/acknowledge", {"scope": "tasks"}).json()
        self.assertFalse(case["package_needs_review"])
        self.request("POST", f"/cases/{cid}/impacts/acknowledge", "teacher2", {"expected_rev": self.case(cid)["rev"], "scope": "tasks"}, status=(403, 404))

    def test_fix_group_contribution_upsert_confirmation_and_work_rev(self):
        cid = self.create_class(students=("student1", "student2", "student3"), group=True)
        for st in ("student1", "student2"):
            self.request("POST", f"/classrooms/{cid}/answers", st, {"task_id": "t1", "kind": "initial", "text": "个人初稿"})
        url = f"/classrooms/{cid}/groups/g1/work"
        work = lambda st, **kw: self.request("POST", url, st, {"task_id": "t1", "text": "共同成果", "contribution": "我核实了容量", **kw})
        work("student1", expected_work_rev=0)
        work("student1", expected_work_rev=1)  # same author saving again must not duplicate
        group_work = self.get_class(cid)["group_work"][0]
        self.assertEqual(1, len(group_work["contributions"]))
        self.assertEqual(1, group_work["rev"]); self.assertEqual(1, len(group_work["history"]))
        mine = group_work["contributions"][0]; self.assertEqual(1, mine["version"])
        # stale shared-text save is rejected, not silently overwritten
        self.request("POST", url, "student2", {"task_id": "t1", "text": "另一版共同成果", "contribution": "我核实了通道", "expected_work_rev": 0}, status=409)
        # author cannot confirm own; wrong version / non-member rejected; member and teacher can
        confirm = lambda who, uid, ver, status=(200, 201): self.request("POST", f"/classrooms/{cid}/groups/g1/contributions/{uid}/confirm", who, {"task_id": "t1", "version": ver}, status=status)
        confirm("student1", self.uid("student1"), 1, 422)
        self.request("POST", f"/classrooms/{cid}/groups/g1/contributions/{self.uid('student2')}/confirm", "student1", {"task_id": "t1", "version": 1}, status=404)
        confirm("student2", self.uid("student1"), 7, 409)
        confirm("student4", self.uid("student1"), 1, 403)  # not in this classroom
        confirm("student2", self.uid("student1"), 1)
        confirm("student2", self.uid("student1"), 1)  # idempotent
        confirm("teacher", self.uid("student1"), 1)
        confirmations = self.get_class(cid)["group_work"][0]["contributions"][0]["confirmations"]
        self.assertEqual({"member", "teacher"}, {x["role"] for x in confirmations}); self.assertEqual(2, len(confirmations))
        # editing the contribution bumps the version and clears confirmations
        self.request("POST", url, "student1", {"task_id": "t1", "text": "共同成果", "contribution": "补充：还核实了出口数量", "expected_work_rev": 1})
        mine = self.get_class(cid)["group_work"][0]["contributions"][0]
        self.assertEqual(2, mine["version"]); self.assertEqual([], mine["confirmations"]); self.assertEqual(1, len(mine["history"]))

    def test_fix_generate_double_click_returns_same_candidate_unless_forced(self):
        cid = self.new_case()["id"]
        self.case_action(cid, "sources", {"title": "通报摘录", "text": "统计口径不一致，原因待查。", "category": "official", "verification": "unverified"})
        sid = self.case(cid)["sources"][0]["id"]
        self.case_action(cid, f"sources/{sid}/confirm")
        self.case_action(cid, "analyze"); self.case_action(cid, "analyze")
        self.assertEqual(1, len(self.case(cid)["candidates"]))
        self.case_action(cid, "analyze", {"force_new": True})
        self.assertEqual(2, len(self.case(cid)["candidates"]))
        self.case_action(cid, "analyze", {"section": "risks"}); self.case_action(cid, "analyze", {"section": "risks"})
        self.assertEqual(3, len(self.case(cid)["candidates"]))

    def test_fix_annotations_are_private_to_author_and_stay_out_of_exports(self):
        cid = self.case_ready_for_review()
        self.case_action(cid, "annotations", {"target": "section:facts", "text": "PRIVATE_NOTE_SENTINEL"})
        case = self.case(cid)
        self.assertTrue(case["analysis_confirmed"] or case["status"] == "confirmed", "批注不应使已确认分析失效")
        aid = case["annotations"][0]["id"]
        self.approve_case(cid)
        self.assertNotIn("PRIVATE_NOTE_SENTINEL", json.dumps(self.case(cid, "reviewer")))
        self.assertNotIn("PRIVATE_NOTE_SENTINEL", json.dumps(self.request("GET", f"/cases/{cid}/export").json()))
        self.request("DELETE", f"/cases/{cid}/annotations/{aid}", "reviewer", status=403)
        self.request("DELETE", f"/cases/{cid}/annotations/{aid}")
        self.assertEqual([], self.case(cid)["annotations"])
        self.request("DELETE", f"/cases/{cid}/annotations/{aid}", status=404)

    def test_fix_favicon_has_no_404(self):
        self.assertEqual(204, self.client.get("/favicon.ico").status_code)


if __name__ == "__main__":
    unittest.main(verbosity=2)
