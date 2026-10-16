"""复核探针第2轮：针对可疑实现细节的定向验证。"""
import base64
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path('/Users/zhou/Desktop/量子城市平台/应急教学实践系统')
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from app.main import create_app

TMP = tempfile.mkdtemp(prefix='probe2-')
env = patch.dict(os.environ, {'AI_BASE_URL': '', 'AI_MODEL': '', 'AI_API_KEY': ''})
env.start()
app = create_app(db_path=Path(TMP) / 'p.sqlite3', seed=True)
c = TestClient(app)
c.__enter__()
S = {}


def login(u):
    if u not in S:
        S[u] = c.post('/api/auth/login', json={'username': u, 'password': 'Demo123!'}).json()
    return S[u]


def req(m, p, u='teacher', body=None, key=None, **kw):
    hd = {'Authorization': 'Bearer ' + login(u)['token']}
    if key:
        hd['Idempotency-Key'] = key
    if body is not None:
        kw['json'] = body
    return c.request(m, '/api' + p, headers=hd, **kw)


def show(name, r, note=''):
    print(f'--- {name}: HTTP {r.status_code} {note}')
    return r


print('== 1 favicon / 静态资源 ==')
print('favicon:', c.get('/favicon.ico').status_code, '| robots:', c.get('/robots.txt').status_code)

print('\n== 2 上传来源被修订后，附件下载与版本元数据 ==')
case = req('POST', '/cases', 'teacher', {'title': '附件一致性', 'kind': 'real'}).json()
files = {'file': ('通报.txt', io.BytesIO('第一行材料。\n\n第二行材料。'.encode()), 'text/plain')}
up = req('POST', f"/cases/{case['id']}/upload", 'teacher', files=files)
src = up.json()
print('上传后 version=', src['version'], 'original_file.source_version=', src['original_file']['source_version'],
      'segments=', len(src['segments']))
rev = req('PUT', f"/cases/{case['id']}/sources/{src['id']}", 'teacher',
          {'expected_rev': up.json()['case_rev'], 'text': '修订后的正文。'})
print('修订后 version=', rev.json()['sources'][0]['version'],
      'original_file.source_version=', rev.json()['sources'][0]['original_file']['source_version'],
      'history=', len(rev.json()['sources'][0]['history']),
      'confirmed=', rev.json()['sources'][0]['confirmed'])
dl = req('GET', f"/cases/{case['id']}/sources/{src['id']}/download", 'teacher')
print('下载内容=', dl.content.decode('utf-8', 'replace')[:40].replace('\n', '|'),
      '=> 下载的是否为修订后正文:', dl.content.decode('utf-8', 'replace').startswith('修订后'))
print('影响记录 impact keys=', list(rev.json()['sources'][0].get('impact', {}).keys()))

print('\n== 3 分析校验只覆盖 facts，不校验其他章节的引用 ==')
case2 = req('POST', '/cases', 'teacher', {'title': '引用校验范围', 'kind': 'real'}).json()
r1 = req('POST', f"/cases/{case2['id']}/sources", 'teacher', {'title': '官方通报', 'text': '甲材料。'})
sid = r1.json()['sources'][0]['id']
r2 = req('POST', f"/cases/{case2['id']}/sources/{sid}/confirm", 'teacher', {})
bad_analysis = {
    'overview': '概况',
    'facts': [{'id': 'f1', 'text': '甲材料。', 'classification': 'material_record',
               'source_refs': [{'source_id': sid, 'version': 1, 'locator': '段1'}]}],
    'risks': [{'text': '风险推断', 'classification': 'analysis_inference',
               'source_refs': [{'source_id': 'src_不存在', 'version': 9, 'locator': '段99'}]}],
    'lessons': [{'text': '经验', 'source_refs': [{'source_id': sid, 'version': 1, 'locator': '不存在的段'}]}],
    'timeline': [{'source_id': 'src_不存在', 'event_at': '编造时间'}],
}
req('PUT', f"/cases/{case2['id']}", 'teacher', {'expected_rev': r2.json()['rev'], 'analysis': bad_analysis})
cur = req('GET', f"/cases/{case2['id']}", 'teacher').json()
conf = req('POST', f"/cases/{case2['id']}/confirm-analysis", 'teacher', {'expected_rev': cur['rev']})
print('确认分析 HTTP=', conf.status_code, conf.text[:200])
if conf.status_code == 200:
    cv = req('POST', f"/cases/{case2['id']}/convert", 'teacher', {'expected_rev': conf.json()['rev'], 'task_count': 1})
    print('转换后教学包含虚构引用:', 'src_不存在' in json.dumps(cv.json().get('package', {}), ensure_ascii=False))

print('\n== 4 事实条目核对状态是否独立于来源核实状态 ==')
print('分析 facts 输出字段=', sorted(set(k for f in cur['analysis']['facts'] for k in f)))

print('\n== 5 幂等缓存表规模（前端每次写请求都带 Idempotency-Key） ==')
import sqlite3
conn = sqlite3.connect(Path(TMP) / 'p.sqlite3')
# 模拟前端行为：带请求标识的连续写请求
room2 = req('POST', '/classrooms', 'teacher', {'title': '幂等规模', 'course': 'x', 'case_id': 'case_demo',
            'mode': 'discussion', 'student_ids': []}, key='k-create').json()
for i in range(15):
    req('POST', f"/classrooms/{room2['id']}/control", 'teacher',
        {'expected_rev': req('GET', f"/classrooms/{room2['id']}", 'teacher').json()['rev'],
         'action': 'pause' if i % 2 == 0 else 'resume'}, key=f'k-{i}')

n, size = conn.execute('SELECT COUNT(*), COALESCE(SUM(LENGTH(response)),0) FROM requests').fetchone()
print(f'requests 行数={n}，累计响应字节={size}')
rows = conn.execute('SELECT path, LENGTH(response) FROM requests ORDER BY LENGTH(response) DESC LIMIT 5').fetchall()
for p, l in rows:
    print('  ', p, l)

print('\n== 6 会话表增长（无过期清理） ==')
print('sessions 行数=', conn.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],
      '（登录次数=', len(S), '，另有脚本内多次登录）')

print('\n== 7 题目与量规在发布后不可更正 ==')
students = [u for u in req('GET', '/users', 'teacher').json() if u['role'] == 'student']
room = req('POST', '/classrooms', 'teacher', {'title': '冻结探针', 'course': 'x', 'case_id': 'case_demo',
           'mode': 'discussion', 'student_ids': [students[0]['id']]}).json()
pub = req('POST', f"/classrooms/{room['id']}/control", 'teacher',
          {'expected_rev': room['rev'], 'action': 'publish'})
print('发布 HTTP=', pub.status_code)
edit = req('PUT', f"/classrooms/{room['id']}", 'teacher', {'expected_rev': pub.json()['rev'], 'title': '改题'})
print('发布后改课堂 HTTP=', edit.status_code, edit.json().get('detail'))
corr = req('POST', f"/classrooms/{room['id']}/corrections", 'teacher',
           {'expected_rev': req('GET', f"/classrooms/{room['id']}", 'teacher').json()['rev'],
            'title': '题干笔误更正', 'text': '第三题时限定为 20 分钟', 'stage_id': 's1'})
print('更正只能作为材料追加 HTTP=', corr.status_code,
      '更正条目字段=', sorted(corr.json()['corrections'][0].keys()))

print('\n== 8 学生总评/逐题评价在发布后再修订作答的连锁状态 ==')
print('（由第1轮探针覆盖：修订会撤销已发布状态，发布成绩要求成果版本一致）')

print('\n== 9 案例包导入的大小与结构边界 ==')
big = dict(json.loads(json.dumps(req('GET', '/cases/case_demo/export', 'teacher').json())))
big['materials'][0]['text'] = '甲' * (700 * 1024)
pv = req('POST', '/packages/preview', 'teacher', {'package': big})
imp = req('POST', '/packages/import', 'teacher2', {'package': big})
print('超2MB教学包 preview=', pv.status_code, 'import=', imp.status_code, imp.text[:160])

print('\n== 10 删除/归档能力 ==')
for m, p in (('DELETE', '/cases/' + case['id']), ('DELETE', '/classrooms/' + room['id']),
             ('DELETE', '/admin/users/u_student1')):
    r = req(m, p, 'admin')
    print(f'{m} {p} -> {r.status_code}')

c.__exit__(None, None, None)
env.stop()
