"""Independent SQLite store, optimistic writes and request-local authentication."""
import contextvars
import hashlib
import hmac
import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException, Request

db_context = contextvars.ContextVar('teaching_db')

def now():
    return datetime.now(timezone.utc).isoformat()

def new_id(prefix='id'):
    return f'{prefix}_{secrets.token_hex(8)}'

def fail(status, message):
    raise HTTPException(status, message)

def require_roles(user, *roles):
    if user['role'] not in roles:
        fail(403, '当前身份没有此操作权限')

class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()

def connect(path=None):
    c = sqlite3.connect(str(path or db_context.get()), timeout=20, factory=ClosingConnection)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('PRAGMA busy_timeout=20000')
    return c

@contextmanager
def transaction():
    c = connect()
    try:
        c.execute('BEGIN IMMEDIATE')
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise
    finally:
        c.close()

def initialize(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript('''
        CREATE TABLE IF NOT EXISTS schema_version(version INTEGER NOT NULL);
        INSERT INTO schema_version SELECT 1 WHERE NOT EXISTS(SELECT 1 FROM schema_version);
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
          name TEXT NOT NULL, role TEXT NOT NULL, password_hash TEXT NOT NULL, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS docs(kind TEXT NOT NULL,id TEXT PRIMARY KEY,owner TEXT NOT NULL,rev INTEGER NOT NULL,data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS docs_kind ON docs(kind);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,at TEXT,user_id TEXT,action TEXT,target TEXT,detail TEXT);
        CREATE TABLE IF NOT EXISTS requests(user_id TEXT,path TEXT,key TEXT,body_hash TEXT,status INTEGER,response TEXT,
          PRIMARY KEY(user_id,path,key));
        ''')
        if 'at' not in [r['name'] for r in c.execute('PRAGMA table_info(requests)')]:
            c.execute('ALTER TABLE requests ADD COLUMN at TEXT')
        c.execute("CREATE INDEX IF NOT EXISTS requests_at ON requests(at)")

def get_doc(c, kind, doc_id):
    row = c.execute('SELECT * FROM docs WHERE kind=? AND id=?', (kind, doc_id)).fetchone()
    if not row:
        fail(404, '记录不存在')
    result = json.loads(row['data'])
    result.update(id=row['id'], owner=row['owner'], rev=row['rev'])
    return result

def list_docs(c, kind):
    return [dict(json.loads(r['data']), id=r['id'], owner=r['owner'], rev=r['rev'])
            for r in c.execute('SELECT * FROM docs WHERE kind=? ORDER BY rowid DESC', (kind,))]

def save_doc(c, kind, doc, expected_rev=None):
    doc.setdefault('id', new_id(kind))
    current = c.execute('SELECT rev FROM docs WHERE id=?', (doc['id'],)).fetchone()
    if current:
        if expected_rev is not None and current['rev'] != expected_rev:
            fail(409, '内容已更新，请刷新后比较并保存，未覆盖已有内容')
        doc['rev'] = current['rev'] + 1
        doc['updated_at'] = now()
        c.execute('UPDATE docs SET data=?,rev=? WHERE id=?',
                  (json.dumps(doc, ensure_ascii=False), doc['rev'], doc['id']))
    else:
        doc['rev'] = 1
        doc.setdefault('created_at', now())
        c.execute('INSERT INTO docs VALUES(?,?,?,?,?)',
                  (kind, doc['id'], doc['owner'], doc['rev'], json.dumps(doc, ensure_ascii=False)))
    return doc

def audit(c, user, action, target, detail=''):
    c.execute('INSERT INTO audit(at,user_id,action,target,detail) VALUES(?,?,?,?,?)',
              (now(), user['id'], action, target, json.dumps(detail, ensure_ascii=False)))

def password_hash(password):
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return salt + ':' + digest

def verify_password(password, stored):
    salt, expected = stored.split(':', 1)
    actual = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return hmac.compare_digest(actual, expected)

def public_user(row):
    return {k: row[k] for k in ('id','username','name','role')}

def current_user(request: Request):
    header = request.headers.get('authorization','')
    if not header.startswith('Bearer '):
        fail(401, '请先登录')
    hashed = hashlib.sha256(header[7:].encode()).hexdigest()
    with connect() as c:
        row = c.execute('SELECT u.*,s.created FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token_hash=? AND u.active=1', (hashed,)).fetchone()
    if not row:
        fail(401, '登录已失效，请重新登录')
    if (datetime.now(timezone.utc)-datetime.fromisoformat(row['created'])).total_seconds()>43200:
        fail(401, '登录超过12小时，请重新登录')
    return public_user(row)

def check_rev(doc, body):
    if body.get('expected_rev') != doc['rev']:
        fail(409, '版本已变化，请刷新后重试')

def nonempty(value, label, maximum=100000):
    if not isinstance(value,str) or not value.strip() or len(value)>maximum:
        fail(422, f'{label}不能为空，且最多{maximum}字')
    return value.strip()


IDEMPOTENCY_TTL_HOURS = 2
IDEMPOTENCY_MAX_ROWS = 2000

def prune_requests(c):
    """Replay protection only needs to cover client retries; drop old or excess cached responses."""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=IDEMPOTENCY_TTL_HOURS)).isoformat()
    c.execute('DELETE FROM requests WHERE at IS NULL OR at<?', (cutoff,))
    c.execute('DELETE FROM requests WHERE rowid NOT IN (SELECT rowid FROM requests ORDER BY at DESC LIMIT ?)', (IDEMPOTENCY_MAX_ROWS,))
