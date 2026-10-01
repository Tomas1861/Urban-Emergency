import hashlib,uuid
from datetime import datetime,timezone
from io import BytesIO
from typing import Literal
from fastapi import APIRouter,Depends,UploadFile,File,Form,Query
from pydantic import BaseModel,Field,field_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.auth import current_user,require_duty,duties
from app.core.response import ok
from app.core.exceptions import BusinessError
from app.api.workspace import check_activity,get_or_404,now
from app.models.external_data import WeatherSite,ExternalDocument
from app.services.external_data import weather,published,doc_valid
router=APIRouter(prefix='/api/activities/{activity_id}/external',tags=['external-data'])
class SiteInput(BaseModel):
    latitude:float=Field(ge=-90,le=90)
    longitude:float=Field(ge=-180,le=180)
    label:str=Field(min_length=1,max_length=200)
@router.put('/weather/site')
def set_site(activity_id:str,p:SiteInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator')
    row=db.get(WeatherSite,activity_id)
    if row:
        for k,v in p.model_dump().items():setattr(row,k,v)
    else:db.add(WeatherSite(activity_id=activity_id,**p.model_dump()))
    db.commit();return ok(weather(db,activity_id))
@router.get('/weather')
def get_weather(activity_id:str,refresh:bool=False,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    return ok(weather(db,activity_id,refresh))
class DocInput(BaseModel):
    title:str=Field(min_length=1,max_length=300)
    source:str=Field(min_length=1,max_length=2000)
    content:str=Field(min_length=1,max_length=200000)
    valid_until:datetime
    previous_id:str|None=None
    @field_validator('title','source','content')
    @classmethod
    def strip(cls,v):
        if not v.strip():raise ValueError('标题、来源和正文不得为空')
        return v.strip()
def doc_out(d):return dict(id=d.id,title=d.title,source=d.source,content=d.content,version=d.version,series=d.series,author_id=d.author_id,status=d.status,expired=not doc_valid(d),valid_until=d.valid_until,digest=d.digest,history=d.history)
def save_doc(db,user,activity_id,p):
    if not p.valid_until.tzinfo or p.valid_until<=datetime.now(timezone.utc):raise BusinessError('INVALID_EXPIRY','有效期须为未来时间且包含时区')
    series=uuid.uuid4().hex;version=1
    if p.previous_id:
        old=get_or_404(db,ExternalDocument,p.previous_id)
        if old.activity_id!=activity_id:raise BusinessError('FORBIDDEN','文档不属于当前活动',status_code=403)
        head=db.query(ExternalDocument).filter_by(activity_id=activity_id,series=old.series).order_by(ExternalDocument.version.desc()).first()
        if head.id!=old.id:raise BusinessError('VERSION_CONFLICT','请基于最新版本修订',status_code=409)
        series=old.series;version=old.version+1
    d=ExternalDocument(activity_id=activity_id,series=series,version=version,title=p.title,source=p.source,content=p.content,digest=hashlib.sha256(p.content.encode()).hexdigest(),author_id=user.id,valid_until=p.valid_until.isoformat(),history=[dict(action='import',user_id=user.id,at=now())])
    db.add(d)
    from app.services.reference_library import index_document
    try:
        db.flush()
        index_document(db,d.id,d.content)
        from app.services.assistance import record
        record(db,activity_id,"document_indexed",d.id,dict(title=d.title,version=d.version,source=d.source,digest=d.digest,previous_id=p.previous_id,note="已关联活动并建立分块索引；内容尚待人工审核发布。"),event_key=str(d.version))
        db.commit()
    except IntegrityError:db.rollback();raise BusinessError('VERSION_CONFLICT','已有新版本，请刷新',status_code=409)
    db.refresh(d);return ok(doc_out(d))
@router.post('/documents')
def import_text(activity_id:str,p:DocInput,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','knowledge');return save_doc(db,user,activity_id,p)
@router.post('/documents/upload')
async def upload(activity_id:str,title:str=Form(...),source:str=Form(...),valid_until:str=Form(...),previous_id:str|None=Form(None),file:UploadFile=File(...),user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'coordinator','knowledge')
    raw=await file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024:raise BusinessError('FILE_TOO_LARGE','文件上限5MB')
    ext=(file.filename or '').lower().rsplit('.',1)[-1]
    try:
        if ext in ('txt','md'):text=raw.decode('utf-8-sig')
        elif ext=='pdf':
            from pypdf import PdfReader
            reader=PdfReader(BytesIO(raw))
            if len(reader.pages)>100:raise ValueError('pages')
            text='\n'.join(p.extract_text() or '' for p in reader.pages)
        else:raise ValueError('type')
        p=DocInput(title=title,source=source,content=text,valid_until=valid_until,previous_id=previous_id or None)
    except Exception:raise BusinessError('PARSE_FAILED','仅支持UTF-8 TXT/MD或有文字层PDF（最多100页）；扫描件须先OCR，正文上限20万字') from None
    return save_doc(db,user,activity_id,p)
@router.get('/documents')
def documents(activity_id:str,query:str=Query('',max_length=200),include_candidates:bool=False,offset:int=Query(0,ge=0),limit:int=Query(20,ge=1,le=100),user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    from sqlalchemy import func
    from sqlalchemy.orm import load_only
    q=db.query(ExternalDocument).filter_by(activity_id=activity_id)
    if include_candidates:require_duty(db,user,activity_id,'coordinator','reviewer','knowledge')
    else:
        # Read only expiry metadata before selecting a page, never all document bodies.
        candidates=q.filter_by(status='published').options(load_only(ExternalDocument.id,ExternalDocument.valid_until)).all()
        q=q.filter(ExternalDocument.id.in_([d.id for d in candidates if doc_valid(d)]))
    if query:
        if db.bind.dialect.name=='sqlite':
            db.connection().connection.driver_connection.create_function('fx_casefold',1,lambda v:(v or '').casefold(),deterministic=True)
            q=q.filter(func.fx_casefold(ExternalDocument.title+' '+ExternalDocument.content).contains(query.casefold(),autoescape=True))
        else:q=q.filter((ExternalDocument.title+' '+ExternalDocument.content).ilike('%'+query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%',escape='\\'))
    total=q.count()
    rows=q.order_by(ExternalDocument.created_at.desc(),ExternalDocument.id).offset(offset).limit(limit).all()
    return ok(dict(items=[doc_out(d) for d in rows],total=total))

class Decision(BaseModel):
    action:Literal['publish','withdraw']
    note:str=Field(min_length=1,max_length=3000)
    @field_validator('note')
    @classmethod
    def strip(cls,v):
        if not v.strip():raise ValueError('请填写依据')
        return v.strip()
@router.post('/documents/{id}/decision')
def decision(activity_id:str,id:str,p:Decision,user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id,'reviewer','knowledge');d=get_or_404(db,ExternalDocument,id)
    if d.activity_id!=activity_id:raise BusinessError('FORBIDDEN','文档不属于当前活动',status_code=403)
    if p.action=='publish':
        if d.author_id==user.id:raise BusinessError('SELF_REVIEW','导入者不能审核发布自己导入的文档',status_code=403)
        if not doc_valid(d):raise BusinessError('EXPIRED','文档已过期')
        head=db.query(ExternalDocument).filter_by(activity_id=activity_id,series=d.series).order_by(ExternalDocument.version.desc()).first()
        if head.id!=id:raise BusinessError('VERSION_CONFLICT','请审核最新版本',status_code=409)
    expected='candidate' if p.action=='publish' else 'published';target='published' if p.action=='publish' else 'withdrawn'
    changed=db.query(ExternalDocument).filter_by(id=id,status=expected).update({'status':target},synchronize_session=False)
    if changed!=1:db.rollback();raise BusinessError('VERSION_CONFLICT','状态已变化，请刷新',status_code=409)
    if target=='published':
        for old in db.query(ExternalDocument).filter(ExternalDocument.activity_id==activity_id,ExternalDocument.series==d.series,ExternalDocument.id!=id,ExternalDocument.status=='published').all():old.status='superseded';old.history=[*old.history,dict(action='superseded',by=id,at=now())]
    d.status=target;d.history=[*d.history,dict(action=p.action,note=p.note,user_id=user.id,at=now())];db.commit();return ok(doc_out(d))

@router.get('/knowledge/search')
def search_knowledge(activity_id:str,query:str=Query('',max_length=200),limit:int=Query(8,ge=1,le=30),user=Depends(current_user),db:Session=Depends(get_db)):
    check_activity(db,user,activity_id)
    from app.services.reference_library import search
    return ok(search(db,activity_id,query,limit))
