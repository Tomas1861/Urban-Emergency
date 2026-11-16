"""Role-scoped assistance inbox. No generic execute/approve endpoint."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import current_user, duties
from app.core.response import ok
from app.api.workspace import check_activity, names
from app.models.assistance import AssistanceRecord
from app.models.workspace import WorkItem, Experience, ActivityCheck, PreparationReview
from app.models.external_data import ExternalDocument
from app.models.event import Event
from app.models.plan import Plan
from app.models.activity import Role
from app.models.task import Task
from app.models.preparation import PreparationVersion
from app.core.exceptions import BusinessError
from app.services.assistance import submission
from app.services.activity_checks import effective, requirements, synchronize_live
from app.services.external_data import doc_valid

router=APIRouter(prefix='/api/activities/{activity_id}/assistance',tags=['assistance'])

@router.get('')
def inbox(activity_id:str,user=Depends(current_user),db:Session=Depends(get_db),event_id:str|None=Query(default=None)):
    check_activity(db,user,activity_id)
    synchronize_live(db,activity_id)
    ds=duties(db,user,activity_id)
    management=bool(ds & {'coordinator','reviewer','knowledge'})
    planning=bool(ds & {'coordinator','reviewer'})
    events={e.id:e for e in db.query(Event).filter_by(activity_id=activity_id)}
    if event_id and event_id not in events:
        raise BusinessError('INVALID_EVENT','事件不属于当前授权活动',status_code=403)
    event_by_work={w.id:eid for w,eid in db.query(WorkItem,Plan.event_id).join(Task,WorkItem.source_task_id==Task.id).join(Plan,Task.plan_id==Plan.id).filter(WorkItem.activity_id==activity_id) if eid in events}
    items=[]
    def add(id,title,mode,state,summary,source,path,owner,details=None,query=None,related_event=None,can_handle=False,bucket=None):
        if event_id and related_event!=event_id:return
        e=events.get(related_event)
        items.append(dict(id=id,title=title,mode=mode,state=state,summary=summary,source=source,
            bucket=bucket or ('action' if can_handle else 'history'),can_handle=can_handle,
            event_id=e.id if e else None,event_name=e.event_name if e else None,scope='event' if e else 'activity',
            owner=owner,details=details or {},next=dict(path=path,query={'activity':activity_id,**(query or {})})))
    work=db.query(WorkItem).filter_by(activity_id=activity_id)
    if not management:work=work.filter_by(assignee_id=user.id)
    works={w.id:w for w in work.all()}
    if event_id and not management and event_id not in {event_by_work.get(id) for id in works}:
        raise BusinessError('FORBIDDEN','无权查看该事件的协助事项',status_code=403)
    rows=db.query(AssistanceRecord).filter_by(activity_id=activity_id).order_by(AssistanceRecord.created_at.desc()).all()
    titles={'activity_change':'活动资料变化已整理','site_change':'场地资料变化已整理','document_indexed':'新文档已关联并建立索引','submission_summary':'验收材料摘要已整理','photo_linked':'岗位照片已关联任务'}
    seen_sources=set()
    for r in rows:
        if r.kind in ('activity_change','site_change') and not planning:continue
        if r.kind=='document_indexed' and not management:continue
        if r.kind in ('submission_summary','photo_linked'):
            w=works.get(r.source_id)
            if not w or not planning and w.assignee_id!=user.id:continue
        else:w=None
        payload=r.payload
        historical=(r.kind,r.source_id) in seen_sources
        seen_sources.add((r.kind,r.source_id))
        if r.kind=='document_indexed':
            doc=db.get(ExternalDocument,r.source_id)
            historical=not doc or doc.status in ('withdrawn','superseded') or db.query(ExternalDocument).filter(ExternalDocument.activity_id==activity_id,ExternalDocument.series==doc.series,ExternalDocument.version>doc.version).first() is not None
        summary=payload.get('note','')
        if w and payload.get('revision')!=w.revision:summary='历史整理记录（当时V'+str(payload.get('revision'))+'，当前V'+str(w.revision)+'）。'+summary
        if r.kind.endswith('_change'):
            summary=f"{len(payload['changes'])} 项字段变化。"+summary
        add(r.id,titles[r.kind],'auto','done',summary,
            f'{r.source_id} · {r.created_at.isoformat()}',
            '/workbench/'+('reviews' if planning else 'tasks') if w else '/showcase/library' if r.kind=='document_indexed' else '/showcase/activities',
            '复兴小智 · 规则整理',payload,{'task':w.id} if w else None,related_event=event_by_work.get(w.id) if w else None,
            bucket='history' if historical or w and payload.get('revision')!=w.revision else 'ready')

    checks=db.query(ActivityCheck).filter_by(activity_id=activity_id).all()
    for c in checks:
        if not planning and c.owner_id!=user.id:continue
        state=effective(c)
        if state in ('verified','inactive'):continue
        add('check:'+c.id,c.title,'review' if state=='submitted' and 'reviewer' in ds and c.owner_id!=user.id else 'decision',state,
            '资料已提交，须独立审核。' if state=='submitted' else '依据已过期，需重新核实。' if state=='expired' else '关键资料尚未核实；不能视为已确认事实。',
            f'{c.id} · V{c.revision}','/workbench/reviews' if 'reviewer' in ds else '/workbench/dispatch' if 'coordinator' in ds else '/workbench/tasks',
            '独立审核人员' if state=='submitted' else names(db,c.owner_id) if c.owner_id else '待调度分配责任人',
            dict(evidence=c.evidence,valid_until=c.valid_until),can_handle=(state=='submitted' and 'reviewer' in ds and c.owner_id!=user.id) or (state in ('pending','returned') and (c.owner_id==user.id or 'coordinator' in ds)) or (state=='expired' and planning))
    if planning:
        existing={c.key for c in checks}
        for key,r in requirements(db,activity_id).items():
            if key not in existing:add('missing:'+key,r['title'],'decision','pending',r['requirements'],'活动条件规则','/workbench/dispatch','活动调度人员',can_handle='coordinator' in ds)
    for w in works.values():
        if not planning and w.assignee_id!=user.id:continue
        if w.status=='submitted':
            add('accept:'+w.id,'待验收：'+w.title,'review' if planning and w.assignee_id!=user.id else 'decision','pending','小智已整理提交记录；请人工查验照片、结果和完成条件。',
                f'{w.id} · V{w.revision}','/workbench/reviews' if planning else '/workbench/tasks',
                '其他有权验收人员' if w.assignee_id==user.id else '调度或审核人员',submission(db,w),{'task':w.id},related_event=event_by_work.get(w.id),can_handle=planning and w.assignee_id!=user.id)
        if w.status=='exception':
            add('exception:'+w.id,'需要判断：'+w.title,'decision','exception','岗位上报异常，需核对现场情况并由有权人员决定后续安排。',f'{w.id} · V{w.revision}',
                '/workbench/dispatch' if 'coordinator' in ds else '/workbench/reviews' if 'reviewer' in ds else '/workbench/tasks','调度或审核人员',{'history':w.history},{'task':w.id},related_event=event_by_work.get(w.id),can_handle=planning)
    if planning:
        latest=db.query(PreparationVersion).filter_by(activity_id=activity_id).order_by(PreparationVersion.number.desc()).first()
        for r in db.query(PreparationReview).filter_by(activity_id=activity_id,status='pending'):
            if not latest or r.version_id!=latest.id:continue
            add('prep:'+r.id,'事前方案待审核','review' if 'reviewer' in ds and r.submitted_by!=user.id else 'decision','pending','请核对资料、风险措施与当前版本，不自动批准。',r.version_id,'/workbench/reviews','独立方案审核人员',can_handle='reviewer' in ds and r.submitted_by!=user.id)
    if planning:
        from app.api.document_reviews import list_reviews
        for d in list_reviews(activity_id,user,db).data:
            if d['status'] in ('draft','revising'):
                add('document-review:'+d['version_id'],('处置方案：' if d['kind']=='plan' else '复盘报告：')+d['title'],
                    'review' if 'reviewer' in ds and d['author_id'] and d['author_id']!=user.id else 'decision','pending',
                    '当前版本待独立审核；缺少编制身份时须另存新版本。',d['version_id'],'/workbench/reviews','独立文档审核人员',related_event=d['event_id'],can_handle='reviewer' in ds and bool(d['author_id']) and d['author_id']!=user.id)
    if planning:
        # confirm-tasks 需要 reviewer 职责；生成任务的协同调度自己看不到这一步，
        # 必须在待办里把它交给另一位审核人员，否则没有入口能发现待确认的任务清单。
        pending_plans=db.query(Plan).join(Event,Plan.event_id==Event.id).filter(Event.activity_id==activity_id,Plan.status=='confirmed')
        for p in pending_plans:
            pending=db.query(Task).filter(Task.plan_id==p.id,Task.plan_version_id==p.current_version_id,Task.status=='pending_confirm').all()
            if not pending:continue
            known_roles={r.id for r in db.query(Role).filter(Role.status=='active')}
            broken=[t.task_code for t in pending if t.role_id not in known_roles]
            if broken:
                add('tasklist:'+p.id,'岗位任务清单需先修正：'+(p.title or p.id),'decision','pending',
                    f'{len(broken)} 项任务（{"、".join(broken)}）的岗位不在岗位目录中，须由协同调度改派后才能提交审核确认。',
                    p.current_version_id,'/showcase/incidents/'+p.event_id+'/tasks','协同调度',
                    related_event=p.event_id,can_handle='coordinator' in ds)
                continue
            from app.api.tasks import require_independent_task_review
            can_review = 'reviewer' in ds
            summary = f'当前有 {len(pending)} 项岗位任务待确认，须由独立审核人员确认后才能调度到人。'
            owner = '独立任务审核人员'
            needs_author = False
            try:
                current_tasks = db.query(Task).filter_by(plan_id=p.id, plan_version_id=p.current_version_id).all()
                require_independent_task_review(db, user, p, current_tasks)
            except BusinessError as exc:
                can_review = False
                summary = exc.message
                needs_author = exc.code == 'TASK_AUTHOR_UNKNOWN'
                if needs_author:
                    owner = '任务编制人员'
            add('tasklist:'+p.id,'岗位任务清单：'+(p.title or p.id),'review' if can_review else 'decision','pending',
                summary, p.current_version_id,'/showcase/incidents/'+p.event_id+'/tasks',owner,
                related_event=p.event_id,can_handle=can_review or needs_author and 'coordinator' in ds)
    if management:
        docs=db.query(ExternalDocument).filter_by(activity_id=activity_id).all()
        heads={}
        for d in docs:heads[d.series]=max(heads.get(d.series,0),d.version)
        for d in docs:
            if d.version!=heads[d.series]:continue
            if d.status=='candidate' or d.status=='published' and not doc_valid(d):
                add('doc:'+d.id,d.title,'review' if d.status=='candidate' and ds & {'reviewer','knowledge'} and d.author_id!=user.id else 'decision','candidate' if d.status=='candidate' else 'expired',
                    '候选资料需独立审核发布。' if d.status=='candidate' else '资料已超过有效期，检索不可继续采用；请更新。',f'{d.id} · V{d.version}',
                    '/showcase/library','资料审核或经验管理人员',dict(source=d.source,valid_until=d.valid_until),{'tab':'records'},can_handle=(d.status=='candidate' and bool(ds & {'reviewer','knowledge'}) and d.author_id!=user.id) or (d.status=='published' and not doc_valid(d) and bool(ds & {'coordinator','knowledge'})))
    experiences=db.query(Experience).filter_by(activity_id=activity_id)
    if 'knowledge' not in ds:experiences=experiences.filter_by(status='published')
    for e in experiences.order_by(Experience.created_at.desc()):
        add('experience:'+e.id,e.title,'review' if e.status=='candidate' else 'auto',e.status,
            {'generation_failed':'自动提炼失败，来源已保存，可由经验管理人员重试。','candidate':'候选已生成，专人审核发布后才可复用。','queued':'等待小智提炼。','generating':'小智正在提炼候选。','published':'已经人工发布，可查看来源和适用条件。'}.get(e.status,'查看经验及操作记录。'),
            f'{e.id} · 来源任务 {e.work_id}','/workbench/experience','经验管理人员' if e.status in ('candidate','generation_failed') else '复兴小智 / 人工审核',
            dict(status=e.status,history=e.history),{'experience':e.id},related_event=event_by_work.get(e.work_id),
            can_handle='knowledge' in ds and (e.status=='generation_failed' or e.status=='candidate' and e.author_id!=user.id))
    # Keep pending actions complete; cap only non-action history after scope filtering.
    scoped_items=[];history_count=0
    from app.services.teaching import session_for
    from app.models.teaching import TeachingSeat
    classroom=session_for(db,activity_id)
    seat=db.query(TeachingSeat).filter_by(session_id=classroom.id,user_id=user.id).first() if classroom else None
    for item in items:
        if classroom:
            permitted=classroom.status=='published' and user.role!='teacher'
            if user.role!='admin':
                prefix=item['id'].split(':')[0]
                allowed={'accept':{'acceptance'},'exception':{'dispatch'},'prep':{'plan_review'},'check':{'dispatch','plan_review','security','cleaning'},'missing':{'dispatch'}}.get(prefix)
                if allowed is not None:permitted=permitted and bool(seat and seat.seat in allowed)
            if item['can_handle'] and not permitted:item.update(can_handle=False,bucket='history')
            if item['id'].startswith('accept:'):item['owner']='独立验收岗'
        related=events.get(item['event_id'])
        if related and (related.status=='EVENT_CLOSED' or related.status.startswith('REPORT_')) and item['id'].startswith(('accept:','exception:')):
            item.update(can_handle=False,bucket='history',summary='事件已结束，保留任务记录；如需更改请联系活动调度核查。')
        if item['bucket']!='action':
            history_count+=1
            if history_count>60:continue
        scoped_items.append(item)
    return ok(dict(items=scoped_items,event_id=event_id,event_name=events[event_id].event_name if event_id else None,
        checked_at=datetime.now(timezone.utc).isoformat(),policy_version='assistance-v2',
        boundary='小智整理与提示；审核、现场判断和执行均在原业务入口完成。',
        coverage='按当前角色及活动/事件关联汇总；未关联具体事件的任务保留在活动层，不猜测归属。非待办记录最多展示60条。'))
