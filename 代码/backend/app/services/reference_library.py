"""Source-labelled reference corpus and activity-scoped lexical chunk retrieval."""
import hashlib, math, re
from collections import Counter
from sqlalchemy import String, Text, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class ReferenceDocument(Base):
    __tablename__='reference_documents'
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    title:Mapped[str]=mapped_column(String(300))
    source:Mapped[str]=mapped_column(String(2000))
    content:Mapped[str]=mapped_column(Text)
    metadata_json:Mapped[dict]=mapped_column(JSON)

class ReferenceChunk(Base):
    __tablename__='reference_chunks'
    id:Mapped[str]=mapped_column(String(64),primary_key=True)
    document_id:Mapped[str]=mapped_column(String(40),index=True)
    ordinal:Mapped[int]=mapped_column(Integer)
    content:Mapped[str]=mapped_column(Text)
    metadata_json:Mapped[dict]=mapped_column(JSON)

def chunks(text,size=320,overlap=60):
    start=0
    while start<len(text):
        end=min(start+size,len(text))
        yield start,end,text[start:end]
        if end==len(text):break
        start=end-overlap

def index_document(db,id,content):
    db.query(ReferenceChunk).filter_by(document_id=id).delete()
    for i,(start,end,part) in enumerate(chunks(content)):
        key=hashlib.sha256(f'{id}:{i}:{part}'.encode()).hexdigest()
        db.add(ReferenceChunk(id=key,document_id=id,ordinal=i,content=part,metadata_json={'start':start,'end':end,'digest':hashlib.sha256(content.encode()).hexdigest()}))

def tokens(text):
    parts=re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]+',text.lower())
    return [t for p in parts for t in ([p] if not re.match(r'[\u4e00-\u9fff]',p) or len(p)==1 else [p[i:i+2] for i in range(len(p)-1)])]

def search(db,activity_id,query,limit=8):
    from app.services.external_data import published
    refs={d.id:d for d in db.query(ReferenceDocument).all()}
    approved={d.id:d for d in published(db,activity_id)}
    visible={**refs,**approved}
    rows=db.query(ReferenceChunk).filter(ReferenceChunk.document_id.in_(list(visible))).all() if visible else []
    counts=[Counter(tokens(visible[r.document_id].title+' '+r.content)) for r in rows]
    terms=set(tokens(query));average=sum(sum(c.values()) for c in counts)/max(1,len(counts))
    results=[]
    for row,c in zip(rows,counts):
        score=0
        for t in terms:
            n=sum(t in other for other in counts);f=c[t]
            if f:score+=math.log(1+(len(rows)-n+.5)/(n+.5))*f*2.2/(f+1.2*(.25+.75*sum(c.values())/(average or 1)))
        if terms and score==0:continue
        d=visible[row.document_id];public=row.document_id in refs
        results.append(dict(chunk_id=row.id,document_id=d.id,title=d.title,source=d.source,content=row.content,score=round(score,4),version=1 if public else d.version,kind='公开资料摘要' if public else '活动已审核文档',metadata=row.metadata_json,source_metadata=d.metadata_json if public else {'valid_until':d.valid_until}))
    results.sort(key=lambda r:(-r['score'],r['document_id'],r['metadata']['start']))
    return {'items':results[:limit],'total':len(results),'method':'中文双字词 BM25','notice':'公开资料为可追溯摘要，不代表活动现场已核实或预案已获批准。'}
