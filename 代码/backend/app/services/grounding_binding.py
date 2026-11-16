"""Bind deterministic checks to the exact persisted result, never to an arbitrary latest run."""
import hashlib
import json
from copy import deepcopy
from app.models.agent_run import AgentRun


def fingerprint(content):
    return hashlib.sha256(json.dumps(content, ensure_ascii=False, sort_keys=True, default=str, separators=(',', ':')).encode()).hexdigest()


def bind_result(db, agent, target_type, target_id, content):
    ids = getattr(agent, 'run_ids', [])
    run = db.get(AgentRun, ids[-1]) if ids else None
    if run is None:
        return  # Test doubles and legacy outputs are explicitly shown as unchecked.
    run.input_json = {**(run.input_json or {}), 'result_binding': {
        'target_type': target_type, 'target_id': target_id, 'fingerprint': fingerprint(content)}}
    sync_audit(db, run)


def sync_audit(db, run):
    for snapshot in db.info.get('agent_audit', []):
        if snapshot['id'] == run.id:
            snapshot.update({c.name: deepcopy(getattr(run, c.name)) for c in AgentRun.__table__.columns})


def checked_result(db, run_type, object_ids, target_type, target_id, content):
    if not target_id:
        return None
    rows = db.query(AgentRun).filter(AgentRun.run_type == run_type,
        AgentRun.business_object_id.in_(object_ids), AgentRun.status == 'success').order_by(AgentRun.created_at.desc()).all()
    wanted = {'target_type': target_type, 'target_id': target_id, 'fingerprint': fingerprint(content)}
    for row in rows:
        if (row.input_json or {}).get('result_binding') == wanted:
            return dict(state='checked', run_id=row.id, at=row.created_at.isoformat(), model=row.model_name,
                        target_id=target_id, findings=row.grounding_json or [])
    return dict(state='stale' if rows else 'unchecked', target_id=target_id, findings=[],
                message='当前版本尚无对应依据核查；人工修改或旧核查记录不能沿用为当前结论。')


def task_content(tasks):
    # Execution status changes do not alter the authored task specification.
    exclude = {'status'}
    return [{c.name: getattr(t, c.name) for c in t.__table__.columns if c.name not in exclude}
            for t in sorted(tasks, key=lambda t: t.id)]


def event_content(event):
    return {k: v for k, v in (event.structured_data_json or {}).items() if k != 'grounding'}
