"""Allowlisted, deterministic assistance. Source writes and records share a transaction."""
import hashlib
import json
from uuid import uuid4
from app.models.assistance import AssistanceRecord
from app.models.workspace import WorkEvidence

ALLOWED = {'activity_change', 'site_change', 'document_indexed', 'submission_summary', 'photo_linked'}

def record(db, activity_id, kind, source_id, payload, event_key=None):
    if kind not in ALLOWED:
        raise ValueError('自动协助仅允许整理、差异提示和摘要；不能审批、派单或发布')
    # An explicit source version deduplicates retries. Distinct edits stay distinct.
    key = event_key or uuid4().hex
    id = hashlib.sha256(f'{activity_id}:{kind}:{source_id}:{key}'.encode()).hexdigest()
    if not db.get(AssistanceRecord, id):
        db.add(AssistanceRecord(id=id, activity_id=activity_id, kind=kind, source_id=source_id, payload=payload))

def changes(before, after):
    return [{'field':k, 'before':before.get(k), 'after':v} for k,v in after.items() if before.get(k)!=v]

def record_change(db, activity_id, kind, source_id, before, after):
    diff=changes(before,after)
    if diff:
        record(db,activity_id,kind,source_id,{'changes':diff,'note':'资料发生变化，请核对相关核实项与方案；尚未判断方案失效，也未修改已审核内容。'})

def submission(db,w):
    photos=db.query(WorkEvidence).filter_by(work_id=w.id).order_by(WorkEvidence.created_at).all()
    return dict(title=w.title,revision=w.revision,result=w.result,
        checked_steps=w.checked_steps,sop=w.sop,completion_criteria=w.completion_criteria,
        evidence=[dict(id=p.id,uploaded_by=p.uploaded_by,created_at=p.created_at.isoformat()) for p in photos],
        history=[h for h in w.history if h.get('action') in ('exception','resolve','return','submit')],
        note='按已提交记录自动整理，SOP勾选是执行人声明；未识别照片内容，不代表通过验收。')
