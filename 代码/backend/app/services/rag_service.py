"""可追溯的词项检索，仅检索启用文档，事前预案按活动隔离。"""
import re
from sqlalchemy.orm import Session
from app.models.knowledge import KnowledgeDocument
from app.models.preparation import PreparationVersion
from app.models.workspace import Experience
from app.schemas.knowledge import RetrievalResult, RelatedPlanResult, SimilarCaseResult


def terms(text):
    result = set(re.findall(r"[a-z0-9]+", text.lower()))
    for phrase in re.findall(r"[\u4e00-\u9fff]+", text):
        result.update(phrase[i:i + 2] for i in range(max(1, len(phrase) - 1)))
    return result


class RagService:
    def __init__(self, db: Session):
        self.db = db

    def search(self, query_text: str, *, top_k: int = 10, activity_id: str | None = None) -> RetrievalResult:
        query = terms(query_text)
        matches = []
        for document in self.db.query(KnowledgeDocument).filter_by(status="enabled").all():
            content = document.parsed_text or ""
            score = len(query & terms(document.title + " " + content)) / max(1, len(query))
            if score > 0 and content.strip():
                matches.append((score, document))
        matches.sort(key=lambda pair: (-pair[0], pair[1].id))
        result = RetrievalResult()
        for score, document in matches[:max(0, min(top_k, 30))]:
            if document.category == "historical_case":
                result.similar_cases.append(SimilarCaseResult(document_id=document.id, case_name=document.title,
                    main_measures=document.parsed_text[:8000]))
            else:
                result.related_plans.append(RelatedPlanResult(document_id=document.id, document_title=document.title,
                    section=document.category, similarity=score, summary=document.parsed_text[:12000],
                    citation_locator=f"文档 {document.id} · V{document.version}"))
        if activity_id:
            for exp in self.db.query(Experience).filter_by(activity_id=activity_id,status="published").order_by(Experience.created_at.desc()).limit(5):
                result.related_plans.append(RelatedPlanResult(document_id=exp.id,document_title=exp.title,
                    section="已审核经验",similarity=1,summary=f"适用范围：{exp.scope}\n{exp.content}",
                    citation_locator=f"经验 {exp.id} · V{exp.revision} · 来源任务 {exp.work_id}"))
            versions = self.db.query(PreparationVersion).filter_by(activity_id=activity_id).order_by(PreparationVersion.number.desc()).all()
            approved = next((v for v in versions if v.snapshot.get("approval")), None)
            if approved:
                snapshot = approved.snapshot
                result.related_plans.insert(0, RelatedPlanResult(document_id=approved.id,
                    document_title=f"{snapshot['title']} · 已确认事前预案 V{approved.number}",
                    section="事前筹备", similarity=1, summary=snapshot["planBody"],
                    citation_locator=f"活动 {activity_id} · 版本 {approved.id} · 确认人 {snapshot['approval']['name']}"))
        return result
