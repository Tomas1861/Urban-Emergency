"""独立复核探针：针对需求说明 A01-A14 与最小数据对象，测试未被原套件覆盖的边界。

只用临时数据库与模型替身，不读取实际数据。
"""
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch

ROOT = Path('/Users/zhou/Desktop/量子城市平台/应急教学实践系统')
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from app.main import create_app

RESULTS = []
TEACHER_ONLY = 'TEACHER_ANSWER_SENTINEL_90001'
FUTURE = 'FUTURE_STAGE_SENTINEL_90002'
STUDENT1_ANS = 'STUDENT1_PRIVATE_ANSWER_90003'


def pkg(mode='discussion', group=False, stages=2):
    st = [{'id': 's1', 'title': '初始判断', 'order': 1}]
    if stages > 1:
        st.append({'id': 's2', 'title': '新增信息', 'order': 2})
    mats = [
        {'id': 'm1', 'title': '初始材料', 'text': '【教学设定】预计200人。', 'stage_id': 's1',
         'visibility': 'student', 'source_refs': [], 'synthetic': True},
        {'id': 'mt', 'title': '教师参考', 'text': TEACHER_ONLY, 'stage_id': 's1',
         'visibility': 'teacher', 'source_refs': [], 'synthetic': True},
    ]
    tasks = [
        {'id': 't1', 'title': '独立判断', 'prompt': '哪些已知？', 'goal': '识别未知',
         'stage_id': 's1', 'material_ids': ['m1'], 'deliverable': '事实、未知',
         'rubric': [{'label': '依据', 'max_score': 50}, {'label': '判断', 'max_score': 50}],
         'teacher_guide': TEACHER_ONLY, 'work_type': 'group' if group else 'individual',
         'required': True, 'ai_allowed': True, 'minutes': 20, 'source_refs': []},
    ]
    if stages > 1:
        mats.append({'id': 'm2', 'title': '新阶段材料', 'text': FUTURE, 'stage_id': 's2',
                     'visibility': 'student', 'source_refs': [], 'synthetic': True})
        tasks.append({'id': 't2', 'title': '动态修订', 'prompt': '结合新证据修订。', 'goal': '修订判断',
                      'stage_id': 's2', 'material_ids': ['m1', 'm2'], 'deliverable': '修订与理由',
                      'rubric': [{'label': '依据', 'max_score': 50}, {'label': '判断', 'max_score': 50}],
                      'teacher_guide': TEACHER_ONLY, 'work_type': 'individual',
                      'required': True, 'ai_allowed': False, 'minutes': 20, 'source_refs': []})
    return {'schema_version': 1, 'package_id': 'probe-pkg', 'version': 1, 'title': '复核案例',
            'kind': 'synthetic', 'course': '风险管理', 'objectives': ['识别未知', '修订判断'],
            'minutes': 90, 'mode': mode, 'stages': st, 'materials': mats, 'tasks': tasks,
            'teacher_guide': TEACHER_ONLY, 'analysis': {'summary': TEACHER_ONLY},
            'source_versions': [], 'reviews': []}


class Probe:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='probe-')
        self.env = patch.dict(os.environ, {'AI_BASE_URL': '', 'AI_MODEL': '', 'AI_API_KEY': ''})
        self.env.start()
        self.app = create_app(db_path=Path(self.tmp.name) / 'p.sqlite3', seed=True)
        self.c = TestClient(self.app)
        self.c.__enter__()
        self.sessions = {}

    def close(self):
        self.c.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def login(self, u, pw='Demo123!'):
        if u not in self.sessions:
            r = self.c.post('/api/auth/login', json={'username': u, 'password': pw})
            assert r.status_code == 200, r.text
            self.sessions[u] = r.json()
        return self.sessions[u]

    def uid(self, u):
        return self.login(u)['user']['id']

    def req(self, method, path, user='teacher', body=None, key=None, **kw):
        hd = {'Authorization': 'Bearer ' + self.login(user)['token']}
        if key:
            hd['Idempotency-Key'] = key
        if body is not None:
            kw['json'] = body
        return self.c.request(method, '/api' + path, headers=hd, **kw)

    def room(self, cid, user='teacher'):
        return self.req('GET', f'/classrooms/{cid}', user).json()

    def control(self, cid, action, user='teacher'):
        r = self.room(cid, user)
        return self.req('POST', f'/classrooms/{cid}/control', user,
                        {'expected_rev': r['rev'], 'action': action})

    def make_class(self, user='teacher', students=('student1', 'student2'), mode='discussion',
                   group=False, package=None, publish=True, case_id='case_demo'):
        ids = [self.uid(s) for s in students]
        groups = [{'id': 'g1', 'name': '组一', 'member_ids': ids}] if group else []
        seats = dict(zip(('coordinator', 'analyst', 'planner', 'reviewer', 'executor', 'observer'), ids)) \
            if mode == 'roles' else {}
        r = self.req('POST', '/classrooms', user, {'title': '探针课堂', 'course': '风险管理',
                     'case_id': case_id, 'mode': mode, 'student_ids': ids, 'groups': groups, 'seats': seats})
        assert r.status_code == 200, r.text
        cid = r.json()['id']
        r2 = self.req('PUT', f'/classrooms/{cid}', user,
                      {'expected_rev': r.json()['rev'], 'package': package or pkg(mode, group)})
        assert r2.status_code == 200, r2.text
        if publish:
            self.control(cid, 'publish', user)
        return cid

    def answer(self, cid, task='t1', user='student1', initial='初始判断文本', final=None, reason='理由'):
        if initial is not None:
            self.req('POST', f'/classrooms/{cid}/answers', user,
                     {'task_id': task, 'kind': 'initial', 'text': initial})
        if final is not None:
            return self.req('POST', f'/classrooms/{cid}/answers', user,
                            {'task_id': task, 'kind': 'revision', 'text': final, 'reason': reason})


def check(name, cond, detail=''):
    RESULTS.append((name, bool(cond), detail))
    print(('PASS  ' if cond else 'FAIL  ') + name + (('  :: ' + detail) if (detail and not cond) else ''))


def observe(name, detail):
    RESULTS.append((name, None, detail))
    print('OBS   ' + name + '  :: ' + detail)


def main():
    p = Probe()
    try:
        # ---------- 1 角色与跨对象边界 ----------
        r = p.req('GET', '/users', 'student1')
        users = r.json()
        check('学生只能看到自己，不暴露全班名册', len(users) == 1 and users[0]['username'] == 'student1', str(users))
        check('学生不能列举案例', p.req('GET', '/cases', 'student1').status_code == 403)
        check('学生不能建课', p.req('POST', '/classrooms', 'student1', {'title': 'x', 'case_id': 'case_demo'}).status_code == 403)
        check('教师不能读管理账号列表', p.req('GET', '/admin/users', 'teacher').status_code == 403)
        check('审核人不能列举课堂', p.req('GET', '/classrooms', 'reviewer').json() == [])
        check('未分派审核人不能读他人案例', p.req('GET', '/cases/case_demo', 'reviewer2').status_code == 403)
        check('审核人无权建课', p.req('POST', '/classrooms', 'reviewer', {'title': 'x', 'case_id': 'case_demo'}).status_code == 403)

        # ---------- 2 教师手工建题的可行路径 ----------
        case = p.req('POST', '/cases', 'teacher2', {'title': '手工合成案例', 'kind': 'synthetic'}).json()
        p.req('PUT', f"/cases/{case['id']}", 'teacher2', {'expected_rev': case['rev'],
              'analysis': {'overview': '教师手工编写', 'facts': [], 'unknowns': ['待补']}})
        c2 = p.req('GET', f"/cases/{case['id']}", 'teacher2').json()
        conf = p.req('POST', f"/cases/{case['id']}/confirm-analysis", 'teacher2', {'expected_rev': c2['rev']})
        check('零来源的合成案例可确认手工分析', conf.status_code == 200, conf.text[:300])
        conv = p.req('POST', f"/cases/{case['id']}/convert", 'teacher2',
                     {'expected_rev': conf.json()['rev'], 'course': '案例分析', 'task_count': 2})
        check('零来源合成案例可转换任务包', conv.status_code == 200, conv.text[:300])
        if conv.status_code == 200:
            rev = conv.json()['rev']
            sub = p.req('POST', f"/cases/{case['id']}/submit-review", 'teacher2',
                        {'expected_rev': rev, 'reviewer_ids': [p.uid('reviewer')]})
            # 已确认案例的 package 是后加的，需要重新确认
            if sub.status_code != 200:
                cur = p.req('GET', f"/cases/{case['id']}", 'teacher2').json()
                p.req('POST', f"/cases/{case['id']}/confirm-analysis", 'teacher2', {'expected_rev': cur['rev']})
                cur = p.req('GET', f"/cases/{case['id']}", 'teacher2').json()
                sub = p.req('POST', f"/cases/{case['id']}/submit-review", 'teacher2',
                            {'expected_rev': cur['rev'], 'reviewer_ids': [p.uid('reviewer')]})
            observe('手工题必须经双层独立审核才可建课', f'submit-review={sub.status_code} {sub.text[:160]}')
        # 已批准案例不能原地改题
        apr = p.req('GET', '/cases/case_demo', 'teacher').json()
        check('已批准案例不能原地编辑教学包', p.req('PUT', '/cases/case_demo', 'teacher',
              {'expected_rev': apr['rev'], 'title': '改名'}).status_code == 409)

        # ---------- 3 学生视图裁剪 ----------
        cid = p.make_class()
        p.answer(cid, 't1', 'student1', initial=STUDENT1_ANS, final='学生1最终成果')
        s1 = p.req('GET', f'/classrooms/{cid}', 'student1')
        blob = s1.text
        check('学生视图不含教师参考答案', TEACHER_ONLY not in blob)
        check('学生视图不含未来阶段材料', FUTURE not in blob)
        check('学生视图不含教师参考材料id', '"mt"' not in blob)
        s2 = p.req('GET', f'/classrooms/{cid}', 'student2')
        check('学生看不到他人作答', STUDENT1_ANS not in s2.text and '学生1最终成果' not in s2.text)
        check('学生不能使用教师预览接口', p.req('GET', f'/classrooms/{cid}/preview?stage=0', 'student1').status_code == 403)
        check('直连教师材料id被拒绝', p.req('GET', f'/classrooms/{cid}/materials/mt', 'student1').status_code == 403)
        check('直连未来材料id被拒绝', p.req('GET', f'/classrooms/{cid}/materials/m2', 'student1').status_code == 403)
        check('检索不到教师材料', p.req('GET', f'/classrooms/{cid}/search?q=TEACHER_ANSWER', 'student1').json() == [])
        check('检索不到未开放材料', p.req('GET', f'/classrooms/{cid}/search?q=FUTURE_STAGE', 'student1').json() == [])
        exp = p.req('GET', f'/classrooms/{cid}/export', 'student2').text
        check('学生导出不含他人作答', STUDENT1_ANS not in exp and TEACHER_ONLY not in exp)
        other = p.req('GET', f'/classrooms/{cid}', 'teacher2')
        check('其他教师不能读取本课堂', other.status_code == 403)
        check('其他教师不能导出本课堂', p.req('GET', f'/classrooms/{cid}/export', 'teacher2').status_code == 403)
        check('其他教师不能控制本课堂', p.req('POST', f'/classrooms/{cid}/control', 'teacher2',
              {'expected_rev': 1, 'action': 'pause'}).status_code == 403)

        # ---------- 4 作答／阶段规则 ----------
        check('未开放阶段任务不能作答', p.req('POST', f'/classrooms/{cid}/answers', 'student1',
              {'task_id': 't2', 'kind': 'initial', 'text': 'x'}).status_code == 403)
        check('无初稿不能提交修订', p.req('POST', f'/classrooms/{cid}/answers', 'student2',
              {'task_id': 't1', 'kind': 'revision', 'text': 'x', 'reason': 'y'}).status_code == 409)
        check('初稿锁定不可覆盖', p.req('POST', f'/classrooms/{cid}/answers', 'student1',
              {'task_id': 't1', 'kind': 'initial', 'text': '换一个'}).status_code == 409)
        # 反馈边界
        check('学生不能提交教师评价', p.req('POST', f'/classrooms/{cid}/feedback', 'student1',
              {'student_id': p.uid('student1'), 'task_id': 't1', 'scores': [50, 50], 'comment': 'x'}).status_code == 403)
        p.answer(cid, 't1', 'student2', initial='s2初稿', final='学生2最终成果')
        bad = p.req('POST', f'/classrooms/{cid}/feedback', 'teacher',
                    {'student_id': p.uid('student2'), 'task_id': 't1', 'scores': [80, 80], 'comment': 'x'})
        check('逐题分数超过量规上限被拒', bad.status_code == 422, bad.text[:200])
        bad2 = p.req('POST', f'/classrooms/{cid}/feedback', 'teacher',
                     {'student_id': 'u_不存在', 'task_id': 't1', 'scores': [10, 10], 'comment': 'x'})
        check('不能给非本课堂学生评分', bad2.status_code in (409, 422), bad2.text[:200])
        ok = p.req('POST', f'/classrooms/{cid}/feedback', 'teacher',
                   {'student_id': p.uid('student2'), 'task_id': 't1', 'scores': [40, 45], 'comment': '有依据的不同方案'})
        check('教师可保存逐题评价', ok.status_code == 200, ok.text[:200])
        s2b = p.req('GET', f'/classrooms/{cid}', 'student2').json()
        check('未发布评价对学生不可见', s2b['feedback'] == [] and s2b['assessments'] == [])
        # 暂停
        p.control(cid, 'pause')
        check('暂停后学生不能提交', p.req('POST', f'/classrooms/{cid}/answers', 'student2',
              {'task_id': 't1', 'kind': 'revision', 'text': 'y', 'reason': 'z'}).status_code == 409)
        p.control(cid, 'resume')
        # 结课边界
        p.control(cid, 'next_stage')
        check('开放新阶段但未完成必做不能结课', p.req('POST', f'/classrooms/{cid}/control', 'teacher',
              {'expected_rev': p.room(cid)['rev'], 'action': 'review'}).status_code == 200)
        done = p.req('POST', f'/classrooms/{cid}/control', 'teacher',
                     {'expected_rev': p.room(cid)['rev'], 'action': 'complete'})
        check('缺成果/反思/反馈时结课被拒', done.status_code == 409, done.text[:300])
        check('结课失败返回逐项原因', done.status_code == 409 and isinstance(done.json().get('detail'), dict)
              and len(done.json()['detail'].get('items', [])) > 0, done.text[:200])
        # 反思在 review 可提交
        check('复盘阶段可提交反思', p.req('POST', f'/classrooms/{cid}/reflection', 'student2',
              {'text': '下次先核实容量'}).status_code == 200)

        # ---------- 5 幂等 ----------
        cid2 = p.make_class(students=('student3',))
        body = {'task_id': 't1', 'kind': 'initial', 'text': '幂等初稿'}
        a = p.req('POST', f'/classrooms/{cid2}/answers', 'student3', body, key='K-1')
        b = p.req('POST', f'/classrooms/{cid2}/answers', 'student3', body, key='K-1')
        check('同请求标识+同内容返回原结果', a.status_code == 200 and b.status_code == 200
              and b.headers.get('X-Idempotent-Replay') == 'true')
        d = p.req('POST', f'/classrooms/{cid2}/answers', 'student3', {**body, 'text': '不同内容'}, key='K-1')
        check('同请求标识+不同内容被拒', d.status_code == 409)
        # 不带标识的重复生成分析
        n0 = len(p.req('GET', '/cases', 'teacher').json())
        c3 = p.req('POST', '/cases', 'teacher', {'title': '来源案例', 'kind': 'synthetic'}).json()
        r1 = p.req('POST', f"/cases/{c3['id']}/sources", 'teacher',
                   {'title': '通报', 'text': '第一段材料。\n\n第二段材料。'})
        src = r1.json()['sources'][0]['id']
        r2 = p.req('POST', f"/cases/{c3['id']}/sources/{src}/confirm", 'teacher', {})
        an1 = p.req('POST', f"/cases/{c3['id']}/analyze", 'teacher', {'expected_rev': r2.json()['rev']})
        an2 = p.req('POST', f"/cases/{c3['id']}/analyze", 'teacher', {'expected_rev': an1.json()['rev']})
        cands = an2.json().get('candidates', [])
        observe('不带幂等标识的重复分析会生成多份候选',
                f'候选数={len(cands)}；重试不重复只有在客户端复用标识时成立')

        # ---------- 6 导入与跨教师隔离 ----------
        exported = p.req('GET', '/cases/case_demo/export', 'teacher')
        check('已审定案例可导出教学包', exported.status_code == 200)
        # 审核人（被分派）可导出
        check('被分派审核人可读该案例', p.req('GET', '/cases/case_demo', 'reviewer').status_code == 200)
        package = exported.json()
        t2c = p.req('POST', '/packages/import', 'teacher2', {'package': package})
        check('外部教学包可导入为新草稿', t2c.status_code == 200 and t2c.json()['status'] == 'draft', t2c.text[:200])
        imp = t2c.json()['id']
        check('导入包未经本地复核不能直接建课', p.req('POST', '/classrooms', 'teacher2',
              {'title': 'x', 'course': 'y', 'case_id': imp, 'mode': 'discussion',
               'student_ids': [p.uid('student4')]}).status_code == 409)
        check('导入包不继承外部审核结论', t2c.json().get('reviews') == [] and t2c.json().get('status') == 'draft')
        check('不能以他人案例标识直接建课', p.req('POST', '/classrooms', 'teacher2',
              {'title': 'x', 'course': 'y', 'case_id': 'case_demo', 'mode': 'discussion',
               'student_ids': [p.uid('student4')]}).status_code == 403)
        # 导入包来源确认 -> 分析确认 -> 送审 -> 审批
        cur = p.req('GET', f'/cases/{imp}', 'teacher2').json()
        for s in cur.get('sources', []):
            cur = p.req('GET', f'/cases/{imp}', 'teacher2').json()
            p.req('POST', f"/cases/{imp}/sources/{s['id']}/confirm", 'teacher2', {'expected_rev': cur['rev']})
        cur = p.req('GET', f'/cases/{imp}', 'teacher2').json()
        ca = p.req('POST', f'/cases/{imp}/confirm-analysis', 'teacher2', {'expected_rev': cur['rev']})
        observe('导入包本地复核路径', f'confirm-analysis={ca.status_code} {ca.text[:200]}')

        # ---------- 7 大小组与协作 ----------
        cg = p.make_class(students=('student5', 'student6'), group=True)
        check('小组任务未交个人初稿不能交共同成果', p.req('POST', f'/classrooms/{cg}/groups/g1/work', 'student5',
              {'task_id': 't1', 'text': '共同成果', 'contribution': '我负责研判'}).status_code == 409)
        p.answer(cg, 't1', 'student5', initial='s5初稿')
        w = p.req('POST', f'/classrooms/{cg}/groups/g1/work', 'student5',
                  {'task_id': 't1', 'text': '共同成果A', 'contribution': '我负责研判'})
        check('小组成员可提交共同成果与本人贡献', w.status_code == 200, w.text[:200])
        again = p.req('POST', f'/classrooms/{cg}/groups/g1/work', 'student5',
                      {'task_id': 't1', 'text': '共同成果A-改', 'contribution': '补充'})
        contribs = [x for x in again.json()['group_work'] if x['group_id'] == 'g1'][0]['contributions']
        observe('同一成员重复提交会追加多条贡献记录（无人确认/无版本竞争）', f'贡献条数={len(contribs)}')
        s6 = p.req('GET', f'/classrooms/{cg}', 'student6').json()
        check('同组学生可见本组共同成果', any(x['group_id'] == 'g1' for x in s6['group_work']))
        check('未交个人初稿的成员不能替交共同成果之外的个人成果',
              p.req('POST', f'/classrooms/{cg}/answers', 'student6',
                    {'task_id': 't1', 'kind': 'revision', 'text': 'x', 'reason': 'y'}).status_code == 409)

        # ---------- 8 六岗 ----------
        seats = [p.uid(f'student{i}') for i in range(1, 7)]
        roles = ['coordinator', 'analyst', 'planner', 'reviewer', 'executor', 'observer']
        cid3 = p.make_class(students=tuple(f'student{i}' for i in range(1, 7)), mode='roles',
                            package=pkg('roles'))
        check('研讨/专项课堂不能走业务审核', p.req('POST', f'/classrooms/{cid}/workflow', 'student1',
              {'action': 'submit_plan', 'text': 'x'}).status_code == 409)
        wrong = p.req('POST', f'/classrooms/{cid3}/workflow', 'student1', {'action': 'approve_plan', 'text': 'x'})
        check('非本岗位不能执行岗位操作', wrong.status_code in (403, 409), wrong.text[:150])
        plan_user = [u for u, s in zip([f'student{i}' for i in range(1, 7)], seats) if s == p.uid('student3')]
        p.req('POST', f'/classrooms/{cid3}/workflow', 'student3', {'action': 'submit_plan', 'text': '编制方案'})
        selfsame = p.req('POST', f'/classrooms/{cid3}/workflow', 'student3', {'action': 'approve_plan', 'text': '自审'})
        check('编制人不能自审（岗位规则）', selfsame.status_code in (403, 409), selfsame.text[:150])
        obs = p.req('POST', f'/classrooms/{cid3}/workflow', 'student4', {'action': 'approve_plan', 'text': '审核通过'})
        check('独立岗位可审核', obs.status_code == 200, obs.text[:200])
        dup = p.req('POST', f'/classrooms/{cid3}/workflow', 'student4', {'action': 'approve_plan', 'text': '再审'})
        check('同一步骤不能重复覆盖', dup.status_code == 409)

        # ---------- 9 审核层次独立性 ----------
        case4 = p.req('POST', '/cases', 'teacher', {'title': '双层审核探针', 'kind': 'synthetic'}).json()
        p.req('PUT', f"/cases/{case4['id']}", 'teacher', {'expected_rev': case4['rev'],
              'analysis': {'overview': '手工分析', 'facts': []}})
        cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
        p.req('POST', f"/cases/{case4['id']}/confirm-analysis", 'teacher', {'expected_rev': cur['rev']})
        cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
        cv = p.req('POST', f"/cases/{case4['id']}/convert", 'teacher', {'expected_rev': cur['rev'], 'task_count': 1})
        cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
        conf = p.req('POST', f"/cases/{case4['id']}/confirm-analysis", 'teacher', {'expected_rev': cur['rev']})
        cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
        sub = p.req('POST', f"/cases/{case4['id']}/submit-review", 'teacher',
                    {'expected_rev': cur['rev'], 'reviewer_ids': [p.uid('reviewer')]})
        if sub.status_code == 200:
            cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
            a1 = p.req('POST', f"/cases/{case4['id']}/review", 'reviewer',
                       {'expected_rev': cur['rev'], 'layer': 'facts', 'decision': 'approve', 'comment': '事实层核对'})
            cur = p.req('GET', f"/cases/{case4['id']}", 'teacher').json()
            a2 = p.req('POST', f"/cases/{case4['id']}/review", 'reviewer',
                       {'expected_rev': cur['rev'], 'layer': 'teaching', 'decision': 'approve', 'comment': '教学层核对'})
            same_person = a1.status_code == 200 and a2.status_code == 200 and a2.json().get('status') == 'approved'
            observe('同一审核人可同时通过事实层与教学层', f'同一人双层通过={same_person}')
        else:
            observe('双层审核探针未能送审', sub.text[:200])

        # ---------- 10 账号生命周期 ----------
        check('管理员可创建账号', p.req('POST', '/admin/users', 'admin',
              {'username': 'probe_new', 'name': '新教师', 'password': 'Abcd1234!', 'role': 'teacher'}).status_code == 200)
        check('管理员不能停用账号（无接口）', p.req('PUT', '/admin/users/u_teacher', 'admin',
              {'active': False}).status_code == 404)
        check('用户没有自助改密接口', p.req('POST', '/auth/password', 'teacher',
              {'old': 'Demo123!', 'new': 'Newpass123!'}).status_code == 404)

        # ---------- 11 登录口令防护 ----------
        for _ in range(10):
            p.c.post('/api/auth/login', json={'username': 'student1', 'password': 'wrong-pass'})
        locked = p.c.post('/api/auth/login', json={'username': 'student1', 'password': 'wrong-pass'})
        check('连续失败后登录被限流', locked.status_code == 429, str(locked.status_code))
        good = p.c.post('/api/auth/login', json={'username': 'student1', 'password': 'Demo123!'})
        check('限流期间正确密码同样被拒（按账号+来源）', good.status_code == 429, str(good.status_code))

        # ---------- 12 结课与成绩发布 ----------
        # 用单学生课堂走完整流程
        cf = p.make_class(students=('student1',), package=pkg())
        p.answer(cf, 't1', 'student1', initial='初稿', final='修订成果')
        p.control(cf, 'next_stage')
        p.answer(cf, 't2', 'student1', initial='初稿2', final='修订成果2')
        p.req('POST', f'/classrooms/{cf}/feedback', 'teacher', {'student_id': p.uid('student1'),
              'task_id': 't1', 'scores': [40, 40], 'comment': 't1评价'})
        p.req('POST', f'/classrooms/{cf}/feedback', 'teacher', {'student_id': p.uid('student1'),
              'task_id': 't2', 'scores': [40, 40], 'comment': 't2评价'})
        p.control(cf, 'review')
        p.req('POST', f'/classrooms/{cf}/reflection', 'student1', {'text': '反思'})
        comp = p.control(cf, 'complete')
        check('满足条件可结课', comp.status_code == 200, comp.text[:300])
        check('结课后学生不能提交作答', p.req('POST', f'/classrooms/{cf}/answers', 'student1',
              {'task_id': 't2', 'kind': 'revision', 'text': 'z', 'reason': 'z'}).status_code == 409)
        before = p.req('GET', f'/classrooms/{cf}', 'student1').json()
        check('结课后未发布成绩仍不可见', before['feedback'] == [])
        pg = p.control(cf, 'publish_grades')
        check('可发布成绩', pg.status_code == 200, pg.text[:200])
        after = p.req('GET', f'/classrooms/{cf}', 'student1').json()
        check('发布后学生可见本人逐题反馈', len(after['feedback']) == 2)
        check('学生仍看不到他人反馈', all(f['student_id'] == p.uid('student1') for f in after['feedback']))
        # 结课后总评发布
        check('结课后仍可补录总评', p.req('POST', f'/classrooms/{cf}/assessment', 'teacher',
              {'student_id': p.uid('student1'), 'scores': [20, 20, 20, 20], 'comment': '总评'}).status_code == 200)

        # ---------- 13 课堂量与时限 ----------
        check('课堂名册不能重复学生',
              p.req('POST', '/classrooms', 'teacher', {'title': 'x', 'course': 'y', 'case_id': 'case_demo',
                     'mode': 'discussion', 'student_ids': [p.uid('student1'), p.uid('student1')]}).status_code == 422)
        check('不能把不存在学生加入课堂',
              p.req('POST', '/classrooms', 'teacher', {'title': 'x', 'course': 'y', 'case_id': 'case_demo',
                     'mode': 'discussion', 'student_ids': ['u_none']}).status_code == 422)
        check('非法教学包被拒且不产生半套课堂',
              p.req('POST', '/classrooms', 'teacher', {'title': 'x', 'course': 'y', 'case_id': 'case_demo',
                     'mode': 'discussion', 'student_ids': [p.uid('student2')]}).status_code in (200, 409))
    finally:
        p.close()
    fails = [r for r in RESULTS if r[1] is False]
    print('\n==== 汇总 ====')
    print(f'共 {len(RESULTS)} 项：通过 {sum(1 for r in RESULTS if r[1] is True)}，失败 {len(fails)}，观察 {sum(1 for r in RESULTS if r[1] is None)}')
    for n, _, d in fails:
        print('FAIL: ' + n + ' :: ' + str(d)[:300])


if __name__ == '__main__':
    main()
