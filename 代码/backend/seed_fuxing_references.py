"""Idempotent public-reference import; never publishes activity documents."""
import json
from pathlib import Path
from app.core.database import Base,engine,SessionLocal
import app.models
from app.services.reference_library import ReferenceDocument,index_document
from app.models.external_data import ExternalDocument,WeatherSite
from app.models.activity import Activity
Base.metadata.create_all(engine)
with SessionLocal() as db:
    rows=json.loads((Path(__file__).parent/'data/fuxing_references.json').read_text())
    for item in rows:
        row=db.get(ReferenceDocument,item['id'])
        if row:
            for k,v in item.items():setattr(row,k,v)
        else:db.add(ReferenceDocument(**item))
        index_document(db,item['id'],item['content'])
    for d in db.query(ExternalDocument).all():index_document(db,d.id,d.content)
    for a in db.query(Activity).all():
        if '复兴岛' in (a.name+' '+(a.location or '')) and not db.get(WeatherSite,a.id):
            db.add(WeatherSite(activity_id=a.id,latitude=31.286389,longitude=121.563056,label='复兴岛区域参考点（非现场测站；Wikidata Q10931727）'))
    db.commit()
    print(f'Imported {len(rows)} public references and indexed existing documents.')
