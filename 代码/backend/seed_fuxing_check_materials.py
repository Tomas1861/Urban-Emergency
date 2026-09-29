"""Attach sourced reference snapshots without submitting or verifying checks."""
import json
from pathlib import Path
from datetime import datetime,timezone
from app.core.database import SessionLocal
from app.models.workspace import ActivityCheck
from app.services.activity_checks import synchronize
payload=json.loads((Path(__file__).parent/'data/fuxing_check_materials.json').read_text())
with SessionLocal() as db:
    synchronize(db,payload['activity_id'])
    for row in db.query(ActivityCheck).filter_by(activity_id=payload['activity_id']):
        if row.key not in payload['items']:continue
        materials={**payload['items'][row.key],'collected_at':payload['collected_at']}
        old=next((h.get('materials') for h in reversed(row.history) if h.get('action')=='reference_materials'),None)
        if old==materials:continue
        row.history=[*row.history,dict(action='reference_materials',by='公开资料整理',at=datetime.now(timezone.utc).isoformat(),note='补充来源资料与明确缺口；不代表责任人提交或独立核验。',materials=materials)]
        row.revision+=1
    db.commit()
    print('Reference materials attached; evidence, owners and approval states unchanged.')
