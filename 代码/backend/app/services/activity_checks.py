from datetime import datetime, timezone
from app.models.workspace import ActivityCheck
from app.core.exceptions import BusinessError

REQUIRED={'capacity':'场地容量与活动人数','access':'通道、出口与现场条件','staffing':'岗位人员与实际到岗安排','resources':'应急资源与通信联络'}

def effective(row):
    if row.status!='verified':return row.status
    try:
        if datetime.fromisoformat(row.valid_until.replace('Z','+00:00'))<=datetime.now(timezone.utc):return 'expired'
    except (ValueError,TypeError):return 'expired'
    return 'verified'

def approval_checks(db, activity_id):
    synchronize(db,activity_id)
    rows={r.key:r for r in db.query(ActivityCheck).filter_by(activity_id=activity_id).all() if r.status!='inactive'}
    expected={**{k:v['title'] for k,v in requirements(db,activity_id).items()},**{k:r.title for k,r in rows.items()}}
    missing=[title for key,title in expected.items() if key not in rows or effective(rows[key])!='verified']
    if missing:raise BusinessError('FACTS_UNVERIFIED','关键资料尚未核实或已过期：'+'、'.join(missing))
    return [dict(id=r.id,title=r.title,revision=r.revision,evidence=r.evidence,valid_until=r.valid_until,history=r.history) for r in rows.values()]

RULE_VERSION='activity-checks-v2'
GUIDANCE={
 'capacity':'核对预计人数、场地核定容量及人数控制依据；未填人数须先补齐。',
 'access':'核对出入口、疏散路径、现场通行条件及有效现场记录。',
 'staffing':'核对岗位清单、责任人、到岗时间与交接安排。',
 'resources':'核对物资、医疗与通信联络清单、可用状态及责任单位。',
 'weather':'核对官方预警接收渠道、天气影响、暂停/恢复条件及避险安排。',
 'temporary':'核对舞台、临时设施与用电资料，取得专业检查依据。',
 'crowd':'核对客流组织、分区容量、疏导岗位和人员转移安排。',
}
def requirements(db,activity_id):
    from app.models.activity import Activity,Scene
    a=db.get(Activity,activity_id)
    if not a:return {}
    text=' '.join(str(x or '') for x in [a.name,a.type,a.location,a.description])
    scenes=db.query(Scene).filter_by(activity_id=activity_id).all()
    text+=' '+' '.join((s.name or '')+' '+(s.description or '')+' '+str(s.metadata_json) for s in scenes)
    result={k:dict(title=v,reason='所有活动的基础核实要求',requirements=GUIDANCE[k]) for k,v in REQUIRED.items()}
    for key,title,words in [('weather','室外活动气象与避险条件',['室外','露天','公园','复兴岛']),('temporary','舞台临建与临时用电',['演出','演绎','音乐','舞台','临建'])]:
        hits=[w for w in words if w in text]
        if hits:result[key]=dict(title=title,reason='活动/场地资料包含：'+'、'.join(hits)+'（线索匹配，具体适用性须核对）',requirements=GUIDANCE[key])
    if a.expected_attendance is None or a.expected_attendance>=1000:
        result['crowd']=dict(title='客流规模与人员疏导',reason='预计人数未明确' if a.expected_attendance is None else '预计人数达到系统内部1000人核查阈值（非行政分级认定）',requirements=GUIDANCE['crowd'])
    return result

def detail(db,row):
    rule=requirements(db,row.activity_id).get(row.key,{})
    adjusted=next((h for h in reversed(row.history) if h.get('action')=='adjust_requirements'),{})
    from app.models.activity import Activity
    a=db.get(Activity,row.activity_id)
    available=f'活动：{a.name}；类型：{a.type}；地点：{a.location}；预计人数：{a.expected_attendance if a.expected_attendance is not None else "未填写"}。以上为登记资料，未经本项现场核验。'
    materials=next((h.get('materials') for h in reversed(row.history) if h.get('action')=='reference_materials'),None)
    return dict(materials=materials,custom_requirements=adjusted.get('requirements',''),available=available,rule_version=RULE_VERSION,trigger=('当前触发条件已退出；保留历史，不计入审批要求' if row.status=='inactive' else rule.get('reason','人工补充或人工保留项，仍需核实')),requirements='；补充说明：'.join(x for x in [rule.get('requirements'),adjusted.get('requirements')] if x) or '核对补充事项并提交可追溯依据。')

def digest(value):
    import hashlib,json
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()


def dependencies(db,a,key,scenes):
    """Explicit dependency groups; free text is not interpreted as verified facts."""
    from app.models.activity import ActivityRole
    from app.models.workspace import ActivityMember
    common=dict(location=a.location,start=str(a.start_time),end=str(a.end_time),time_basis=a.time_basis)
    fields={
        'capacity':('capacity','max_capacity'),
        'access':('key_channels','entrances'),
        'staffing':('available_roles',),
        'resources':('base_resources','key_facilities'),
        'temporary':('key_facilities',),
        'weather':('key_facilities','base_resources'),
        'crowd':('capacity','max_capacity','key_channels','entrances','available_roles'),
    }
    common['scenes']=[dict(id=x.id,status=x.status,fields={f:(x.metadata_json or {}).get(f) for f in fields.get(key,())}) for x in scenes]
    if key in ('capacity','crowd'):common['attendance']=a.expected_attendance
    if key in ('access','temporary','weather'):
        common['context']=[a.type,a.description,[(x.name,x.description,x.map_file_url) for x in scenes]]
    if key in ('access','capacity','crowd'):
        common['areas']=[(x.id,[(r.id,r.area_name,r.area_type,r.description,r.metadata_json) for r in sorted(x.areas,key=lambda r:r.id)]) for x in scenes]
    if key in ('staffing','resources','crowd'):
        common['roles']=[(r.role_id,r.available_quantity,r.resource_notes) for r in db.query(ActivityRole).filter_by(activity_id=a.id).order_by(ActivityRole.id)]
    if key=='staffing':
        common['members']=[(r.user_id,r.duty,r.job_title) for r in db.query(ActivityMember).filter_by(activity_id=a.id).order_by(ActivityMember.id)]
    if key not in GUIDANCE:
        # Custom requirements have no declared dependencies; retain conservative invalidation.
        common['custom_context']=[a.name,a.type,a.description,a.expected_attendance,[(x.name,x.description,x.metadata_json) for x in scenes]]
    return common


def synchronize(db,activity_id):
    """Reconcile individual dependencies, preserving evidence and explicit human requirements."""
    from sqlalchemy.exc import IntegrityError
    from app.models.activity import Activity,Scene
    a=db.get(Activity,activity_id)
    if not a:return
    rules=requirements(db,activity_id)
    scenes=db.query(Scene).filter_by(activity_id=activity_id).order_by(Scene.id).all()
    # Compare the old rule's exact fingerprint before adopting the new baseline.
    legacy=digest(['activity-checks-v1',a.name,a.type,a.location,a.expected_attendance,a.description,str(a.start_time),str(a.end_time),rules,[(x.id,x.name,x.description,x.metadata_json) for x in scenes]])
    rows={r.key:r for r in db.query(ActivityCheck).filter_by(activity_id=activity_id)}
    for key,rule in rules.items():
        if key not in rows:
            row=ActivityCheck(activity_id=activity_id,key=key,title=rule['title'],history=[]);db.add(row);rows[key]=row
    for row in rows.values():
        previous=next((h for h in reversed(row.history) if h.get('action')=='rule_sync'),None)
        adjusted=any(h.get('action')=='adjust_requirements' for h in row.history)
        active=row.key in rules or row.key not in GUIDANCE or adjusted
        inputs=dependencies(db,a,row.key,scenes)
        fingerprint=digest([RULE_VERSION,active,inputs])
        if previous and previous.get('fingerprint')==fingerprint:continue
        state=row.status or 'pending'
        note='建立分项核实依据基线'
        if not active:
            state='inactive';note='触发条件已退出；历史依据保留，不计入当前审批'
        elif state=='inactive':
            state='pending';note='触发条件再次出现，须重新补证和独立核验'
        elif previous and previous.get('rule_version')==RULE_VERSION:
            state='pending';note='本项关联资料变化，重新核实'
        elif previous and previous.get('fingerprint')!=legacy:
            state='pending';note='旧规则基线与当前资料不一致，重新核实后采用分项规则'
        history=[*row.history,dict(action='rule_sync',by='业务规则引擎',at=datetime.now(timezone.utc).isoformat(),note=note,rule_version=RULE_VERSION,fingerprint=fingerprint,active=active,before=dict(status=row.status,evidence=row.evidence,valid_until=row.valid_until),changed_fields=[k for k in inputs if previous and previous.get('dependencies',{}).get(k)!=inputs[k]],dependencies=inputs)]
        if row.id:
            count=db.query(ActivityCheck).filter_by(id=row.id,revision=row.revision).update(dict(status=state,history=history,revision=row.revision+1),synchronize_session=False)
            if count!=1:
                db.rollback();raise BusinessError('VERSION_CONFLICT','核实记录已更新，请刷新后重试',status_code=409)
        else:row.status=state;row.history=history
    try:db.commit()
    except IntegrityError:
        db.rollback();raise BusinessError('VERSION_CONFLICT','核实清单正在更新，请刷新后重试',status_code=409)


def synchronize_live(db,activity_id):
    # Preserve frozen classroom snapshots after the practice phase.
    from app.services.teaching import session_for
    classroom=session_for(db,activity_id)
    if not classroom or classroom.status=='published':synchronize(db,activity_id)
