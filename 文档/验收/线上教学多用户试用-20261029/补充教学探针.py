"""Synthetic teacher/student probes. In-memory DB; no live credentials or model calls."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / '代码/backend'), str(ROOT / '代码/backend/tests')]
import test_teaching as teaching
import test_workbench as wb
from app.core.config import get_settings

results = []
fixture = teaching.TeachingTests(methodName='test_full_classroom_and_isolation')
fixture.setUp()
try:
    teacher, created, students = fixture.classroom('power')
    base = fixture.base
    detail = fixture.call(teacher, 'GET', base)
    config = dict(revision=detail['revision'], course='应急决策测试课', class_name='测试一班',
                  group_name='第一组', duration_minutes=90, objectives=['先独立判断并保留证据'],
                  independent_first=True, conditions=[])
    fixture.call(teacher, 'PUT', base + '/configuration', config)
    draft = fixture.call(students['dispatch'], 'GET', base)
    results.append(dict(id='draft_projection', state=draft['status'],
                        scenario_materials=draft['scenario'].get('materials'),
                        dispatch_brief=draft['briefs'].get('dispatch'),
                        all_brief_roles=list(draft['briefs'])))

    detail = fixture.call(teacher, 'GET', base)
    fixture.call(teacher, 'POST', base + '/control', dict(action='publish', revision=detail['revision']))
    learner = students['dispatch']
    initial = fixture.call(learner, 'POST', base + '/learning/initial',
                           dict(content='【合成测试】先核查停电范围、现场证据与通信条件，不把未知当作安全。'))
    with patch('app.agents.teaching_coach.TeachingCoach') as coach:
        coach.return_value.llm_service.api_key = ''
        advice = learner.post(base + '/learning/advice', json={'revision': initial['revision']})
    final_payload = dict(revision=initial['revision'], content='【合成测试】继续维持现场限制，核对电源与通行条件后再作判断。',
                         reason='【合成测试】未使用模型建议，依据原始材料完成独立核对和自我修订。')
    final = learner.put(base + '/learning/final', json=final_payload)
    detail = fixture.call(teacher, 'GET', base)
    config_after = teacher.put(base + '/configuration', json={**config, 'revision': detail['revision'], 'independent_first': False})
    assert (advice.status_code, final.status_code, config_after.status_code) == (503, 409, 409)
    assert advice.json()['code'] == 'MODEL_NOT_CONFIGURED'
    assert final.json()['code'] == 'ADVICE_REQUIRED'
    results.append(dict(id='model_unavailable_blocks_revision', advice_status=advice.status_code,
                        advice_code=advice.json()['code'], final_status=final.status_code,
                        final_code=final.json()['code'], change_published_config_status=config_after.status_code,
                        actual_model_requests=0))

    # A fresh classroom can choose optional assistance before publishing.
    own = fixture.call(teacher, 'POST', '/api/teaching', dict(title='【测试】第二门课程', scenario='rain'))
    own_base = '/api/teaching/' + own['id']
    detail = fixture.call(teacher, 'GET', own_base)
    reused = teacher.post(own_base + '/students', json=dict(username='s_dispatch', password=wb.PASSWORD,
                          seat='dispatch', student_name='同一名测试学生', revision=detail['revision']))
    assert reused.status_code == 409 and reused.json()['code'] == 'DUPLICATE_STUDENT'
    results.append(dict(id='existing_student_reuse', status=reused.status_code,
                        code=reused.json()['code'], message=reused.json()['message'],
                        new_class_roster_after_attempt=len(fixture.call(teacher, 'GET', own_base)['roster'])))

    # Another teacher must not read the first teacher's classroom or learner records.
    from fastapi.testclient import TestClient
    from app.main import app
    fixture.call(fixture.clients['admin'], 'POST', '/api/teaching/teachers', dict(username='other_teacher', password=wb.PASSWORD))
    other = TestClient(app); fixture.clients['other_teacher'] = other
    fixture.call(other, 'POST', '/api/auth/login', dict(username='other_teacher', password=wb.PASSWORD))
    codes = [other.get(base).status_code, other.get(base + '/learning').status_code,
             students['security'].get(base + '/ai-evaluations').status_code]
    assert codes == [403, 403, 403]
    assert len(fixture.call(students['security'], 'GET', base + '/learning')) == 0
    results.append(dict(id='second_teacher_and_student_privacy', teacher_class_status=codes[0],
                        teacher_learning_status=codes[1], student_teacher_evaluation_status=codes[2],
                        other_students_learning_visible=0))
finally:
    fixture.tearDown()
    fixture.doCleanups()

output = Path(__file__).with_name('补充教学探针结果.json')
output.write_text(json.dumps({'date':'2026-10-29','scope':'local in-memory synthetic classroom',
                             'real_model_calls':0,'results':results}, ensure_ascii=False, indent=2))
print(output.read_text())
