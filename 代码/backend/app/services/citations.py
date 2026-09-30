from app.core.exceptions import BusinessError
from app.models.knowledge import RetrievalRecord,KnowledgeDocument

def check_citations(content,allowed):
    if any(c.document_id not in allowed or c.document_title!=allowed[c.document_id] for c in content.citations):
        raise BusinessError('INVALID_SOURCE','引用必须来自本次选中且可用的知识来源，标题须一致',status_code=400)

def allowed_citations(db,event_id):
    record=db.query(RetrievalRecord).filter_by(event_id=event_id).order_by(RetrievalRecord.created_at.desc()).first()
    if not record:return {}
    from app.models.event import Event
    from app.models.preparation import PreparationVersion
    from app.models.workspace import Experience
    event=db.get(Event,event_id)
    ids=set(record.selected_chunk_ids or [])
    result={}
    for kind in ('related_plans','similar_cases'):
        for item in (record.result_json or {}).get(kind,[]):
            id=item.get('document_id')
            if id in ids:
                doc=db.get(KnowledgeDocument,id)
                prep=db.get(PreparationVersion,id)
                exp=db.get(Experience,id)
                valid=(doc and doc.status=='enabled') or (prep and event and prep.activity_id==event.activity_id and prep.snapshot.get('approval')) or (exp and event and exp.activity_id==event.activity_id and exp.status=='published')
                if valid:result[id]=item.get('document_title',item.get('case_name',''))
    return result
