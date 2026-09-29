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
    rows={r.key:r for r in db.query(ActivityCheck).filter_by(activity_id=activity_id).all()}
    expected={**{k:v['title'] for k,v in requirements(db,activity_id).items()},**{k:r.title for k,r in rows.items()}}
    missing=[title for key,title in expected.items() if key not in rows or effective(rows[key])!='verified']
    if missing:raise BusinessError('FACTS_UNVERIFIED','关键资料尚未核实或已过期：'+'、'.join(missing))
    return [dict(id=r.id,title=r.title,revision=r.revision,evidence=r.evidence,valid_until=r.valid_until,history=r.history) for r in rows.values()]

RULE_VERSION='activity-checks-v1'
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
    return dict(materials=materials,custom_requirements=adjusted.get('requirements',''),available=available,rule_version=RULE_VERSION,trigger=rule.get('reason','人工补充或历史保留项，仍需核实'),requirements='；补充说明：'.join(x for x in [rule.get('requirements'),adjusted.get('requirements')] if x) or '核对补充事项并提交可追溯依据。')

def synchronize(db,activity_id):
    """Derive missing checks; never manufacture evidence or a reviewer."""
    from sqlalchemy.exc import IntegrityError
    from app.models.activity import Activity,Scene
    import hashlib,json
    a=db.get(Activity,activity_id)
    if not a:return
    rules=requirements(db,activity_id)
    fingerprint=hashlib.sha256(json.dumps([RULE_VERSION,a.name,a.type,a.location,a.expected_attendance,a.description,str(a.start_time),str(a.end_time),rules,[(s.id,s.name,s.description,s.metadata_json) for s in db.query(Scene).filter_by(activity_id=activity_id).order_by(Scene.id)]],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    rows={r.key:r for r in db.query(ActivityCheck).filter_by(activity_id=activity_id)}
    for key,rule in rules.items():
        if key not in rows:
            row=ActivityCheck(activity_id=activity_id,key=key,title=rule['title'],history=[]);db.add(row);rows[key]=row
    for row in rows.values():
        previous=next((h for h in reversed(row.history) if h.get('action')=='rule_sync'),None)
        if previous and previous.get('fingerprint')==fingerprint:continue
        if previous:
            row.status='pending';row.revision+=1
        row.history=[*row.history,dict(action='rule_sync',by='业务规则引擎',at=datetime.now(timezone.utc).isoformat(),note='活动条件变化，重新核实' if previous else '按活动条件自动建立/关联核实要求',rule_version=RULE_VERSION,fingerprint=fingerprint)]
    try:db.commit()
    except IntegrityError:db.rollback()
