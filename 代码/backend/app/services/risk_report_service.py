from app.services.activity_time import local_time
import json

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.activity import Activity
from app.models.knowledge import KnowledgeDocument
from app.models.workspace import Experience, ActivityMember, ActivityCheck
from app.services.activity_checks import effective, synchronize_live
from app.models.user import User


def blank_facts():
    return dict(name="", recipient="上海市杨浦区应急管理局", organizer="", location="", start="", end="", audience=None,
                description="", commander="", contact="", compiler="", reviewer="", resources="", response="", attachments="", personnel=[], risks=[])


def collect_context(db: Session, payload):
    facts = blank_facts()
    sources = []
    if not payload.activity_id:
        # 展示资料由展示工作台提供，与真实活动数据库隔离。
        for key in ("name", "location", "description"):
            facts[key] = str(payload.demo_activity.get(key, ""))[:4000]
        sources = [s.model_dump() for s in payload.demo_sources]
        return dict(activity_id="demo", mode="demo", facts=facts, sources=sources,
                    notice="教学示例资料；演出中模拟状态只用于识别潜在风险，人数和日期不作为真实活动事实。")

    activity = db.get(Activity, payload.activity_id)
    if activity is None:
        raise NotFoundError("所选活动不存在，请刷新活动列表")
    synchronize_live(db,activity.id)
    facts.update(name=activity.name, location=activity.location, description=activity.description or "",
                 start=local_time(activity,activity.start_time)[:16], end=local_time(activity,activity.end_time)[:16], time_zone='Asia/Shanghai' if activity.time_basis=='utc' else '历史时区待核对', audience=activity.expected_attendance)
    sources.append(dict(id=activity.id, kind="activity", title=activity.name, content=json.dumps({"type": activity.type, **{k: facts[k] for k in ("name", "location", "description", "start", "end", "audience")}}, ensure_ascii=False)))
    for scene in activity.scenes:
        sources.append(dict(id=scene.id, kind="scene", title=scene.name, content=json.dumps({"description": scene.description, "metadata": scene.metadata_json,
            "areas": [{"name": a.area_name, "type": a.area_type, "description": a.description, "metadata": a.metadata_json} for a in scene.areas]}, ensure_ascii=False)[:12000]))
    for assignment in activity.activity_roles:
        role = assignment.role
        if not role or role.status != "active":
            continue
        facts["personnel"].append(dict(role=role.role_name, count=assignment.available_quantity, leader="", contact="", duty=role.responsibility_text or ""))
        sources.append(dict(id=assignment.id, kind="personnel", title=role.role_name,
            content=json.dumps({"role": role.role_name, "count": assignment.available_quantity, "duty": role.responsibility_text, "notes": assignment.resource_notes}, ensure_ascii=False)))
    # 当前知识库没有向量检索：按活动及场地文本重合度筛选已启用文档，排除无关内容。
    query = " ".join(s["content"] for s in sources)
    terms = {query[i:i+2] for i in range(len(query)-1) if all('\u4e00' <= c <= '\u9fff' for c in query[i:i+2])}
    ranked = []
    from app.services.teaching import session_for
    documents=[] if session_for(db,activity.id) else db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "enabled").all()
    for document in documents:
        text = document.title + " " + (document.parsed_text or "")
        score = sum(term in text for term in terms)
        if score:
            ranked.append((score, document))
    for _, document in sorted(ranked, key=lambda item: (-item[0], item[1].id))[:5]:
        sources.append(dict(id=document.id, kind="knowledge", title=document.title,
            content=f"版本 {document.version}；类别 {document.category}\n{(document.parsed_text or '')[:6000]}"))
    members = db.query(ActivityMember).filter_by(activity_id=activity.id).all()
    if members:
        directory = [{"account": db.get(User,m.user_id).username, "job_title":m.job_title,"duty":m.duty}
                     for m in members if db.get(User,m.user_id) and db.get(User,m.user_id).status=="active"]
        sources.append(dict(id="MEMBERS-"+activity.id,kind="membership",title="当前活动岗位授权目录",
            content="账号授权不等同于现场到岗或实际保障人数。"+json.dumps(directory,ensure_ascii=False)[:12000]))
    for item in db.query(ActivityCheck).filter_by(activity_id=activity.id).all():
        if item.status=='inactive':continue
        sources.append(dict(id=item.id,kind='verification',title=item.title,content=json.dumps({'status':effective(item),'evidence':item.evidence,'valid_until':item.valid_until,'revision':item.revision},ensure_ascii=False)))
    for exp in db.query(Experience).filter_by(activity_id=activity.id,status="published").order_by(Experience.created_at.desc()).limit(5):
        sources.append(dict(id=exp.id,kind="reviewed-experience",title=exp.title,
            content=f"已审核经验 V{exp.revision}；来源任务 {exp.work_id}；适用范围：{exp.scope}\n{exp.content}"[:12000]))
    from app.services.external_data import external_sources
    sources.extend(external_sources(db,activity.id))
    return dict(activity_id=activity.id, mode="activity", facts=facts, sources=sources, notice="来自所选活动及其关联场地、岗位授权与已审核经验；知识库采用文本匹配筛选已启用资料。")


def assemble_draft(context, output, current_draft=None):
    draft = dict(context["facts"])
    # 用户明确修订过的基础事实优先保留，模型不能重写这些字段。
    # 注意：只有当 current_draft 里这个字段确实填了值才覆盖——首次生成时 current_draft 是
    # 前端未编辑过的空草稿（所有字段都是空字符串），如果只判断 key 是否存在，会用这些空值
    # 把上面 collect_context 已经从真实活动记录正确取到的 name/location 等事实覆盖成空，
    # 导致前端 buildRiskReport() 的"请填写活动名称"校验误报——明明系统知道活动名称。
    if current_draft:
        for key in ("name", "recipient", "organizer", "location", "start", "end", "audience", "commander", "contact", "compiler", "reviewer", "attachments"):
            if current_draft.get(key):
                draft[key] = current_draft[key]
    draft.update(description=output.overview, resources=output.resources, response=output.response)
    existing = (current_draft or {}).get("personnel", context["facts"]["personnel"])
    duties = {p.role: p.duty for p in output.personnel}
    draft["personnel"] = [{**p, "duty": duties.get(p["role"], p.get("duty", ""))} for p in existing]
    existing_names = {p["role"] for p in existing}
    for person in output.personnel:
        if person.role not in existing_names:
            draft["personnel"].append(dict(role=person.role if "建议" in person.role else "建议配置："+person.role, count=None, leader="", contact="", duty=person.duty))
    titles = {s["id"]: s["title"] for s in context["sources"]}
    draft["risks"] = []
    for i, risk in enumerate(output.risks):
        draft["risks"].append({**risk.model_dump(), "id": f"agent-risk-{i}", "level": "待评估", "residual": "待复核",
                              "evidence": "编制参考：" + "；".join(f"{titles[s]} [{s}]" for s in risk.source_ids) + "。措施落实情况待现场核验。"})
    if not draft["attachments"]:
        draft["attachments"] = "编制参考资料（不代表已上传报送附件）：\n" + "\n".join(f"{s['title']} [{s['id']}]" for s in context["sources"])
    return draft
