"""复核探针3：量化带 Idempotency-Key 写请求在 requests 表中的缓存规模。

复现前端行为：每个非 GET 请求都带请求标识（static/core.js:23-27）。
只使用临时 SQLite 与演示种子，不读取实际数据。
"""
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / '应急教学实践系统'))
from fastapi.testclient import TestClient
from app.main import create_app

env = patch.dict(os.environ, {'AI_BASE_URL': '', 'AI_MODEL': '', 'AI_API_KEY': ''})
env.start()
tmp = tempfile.mkdtemp(prefix='probe3-')
db = Path(tmp) / 'p.sqlite3'
app = create_app(db_path=db, seed=True)
c = TestClient(app)
c.__enter__()


def login(u):
    return c.post('/api/auth/login', json={'username': u, 'password': 'Demo123!'}).json()['token']


T = login('teacher')
TH = {'Authorization': 'Bearer ' + T, 'Content-Type': 'application/json'}
users = c.get('/api/users', headers={'Authorization': 'Bearer ' + T}).json()
studs = [u['id'] for u in users if u['role'] == 'student']

room = c.post('/api/classrooms', headers={**TH, 'Idempotency-Key': 'k-create'},
              json={'title': '幂等规模', 'course': 'x', 'case_id': 'case_demo',
                    'mode': 'discussion', 'student_ids': studs}).json()
c.post(f"/api/classrooms/{room['id']}/control", headers={**TH, 'Idempotency-Key': 'k-pub'},
       json={'expected_rev': room['rev'], 'action': 'publish'})

# 12 次课堂控制（暂停/继续交替，均成功）
for i in range(12):
    cur = c.get(f"/api/classrooms/{room['id']}", headers={'Authorization': 'Bearer ' + T}).json()
    c.post(f"/api/classrooms/{room['id']}/control", headers={**TH, 'Idempotency-Key': f'k{i}'},
           json={'expected_rev': cur['rev'], 'action': 'pause' if i % 2 == 0 else 'resume'})

# 12 次学生作答（首次初稿 + 11 次修订），与前端一样带请求标识
SH = {'Authorization': 'Bearer ' + login('student1'), 'Content-Type': 'application/json'}
for i in range(12):
    cur = c.get(f"/api/classrooms/{room['id']}",
                headers={'Authorization': 'Bearer ' + login('student1')}).json()
    task = cur['tasks'][0]
    c.post(f"/api/classrooms/{room['id']}/answers",
           headers={**SH, 'Idempotency-Key': f'a{i}'},
           json={'task_id': task['id'], 'kind': 'initial' if i == 0 else 'revision',
                 'text': f'第{i}次作答' + '甲' * 200, 'reason': '理由' + '乙' * 100})

conn = sqlite3.connect(db)
n, size = conn.execute('SELECT COUNT(*), COALESCE(SUM(LENGTH(response)),0) FROM requests').fetchone()
print(f'requests 行数={n} 累计响应字节={size/1024:.0f}KB')
for path, length in conn.execute('SELECT path, LENGTH(response) FROM requests ORDER BY LENGTH(response) DESC LIMIT 4'):
    print(f'   {path}  {length/1024:.1f}KB')
print('docs 表字节=', round(conn.execute('SELECT COALESCE(SUM(LENGTH(data)),0) FROM docs').fetchone()[0] / 1024, 1), 'KB')
print('说明：requests 表无 at 列、无 TTL、无上限；仅 POST /admin/backup 或 manage.py backup 时会整表清空。')
c.__exit__(None, None, None)
env.stop()
