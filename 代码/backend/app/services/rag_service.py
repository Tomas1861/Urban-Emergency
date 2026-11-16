"""可追溯的向量检索（TF-IDF + 余弦相似度），仅检索启用文档，事前预案按活动隔离。
按切片（KnowledgeChunk）而不是整篇文档算相似度，命中结果再映射回所属文档；
没有切片的文档（例如切分流程之前上传的旧数据）退化为用全文本身当一个切片，不丢检索范围。"""
from sqlalchemy.orm import Session
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.models.preparation import PreparationVersion
from app.models.workspace import Experience
from app.schemas.knowledge import RetrievalResult, RelatedPlanResult, SimilarCaseResult
from app.services.vector_index import rank


# 实测：与事件相关的经验得分约 0.12~0.22，无关经验接近 0；低于此值的不带回。
EXPERIENCE_MIN_SIMILARITY = 0.10


class RagService:
    def __init__(self, db: Session):
        self.db = db

    def search(self, query_text: str, *, top_k: int = 10, activity_id: str | None = None) -> RetrievalResult:
        documents = self.db.query(KnowledgeDocument).filter_by(status="enabled").all()
        candidates = []  # (text, document)
        for document in documents:
            chunks = self.db.query(KnowledgeChunk).filter_by(document_id=document.id).order_by(KnowledgeChunk.chunk_index).all()
            texts = [c.content for c in chunks] if chunks else [document.parsed_text or ""]
            for i, text in enumerate(texts):
                if text.strip():
                    locator = f"切片 {chunks[i].id} · 序号 {chunks[i].chunk_index}" if chunks else "原文（未分块）"
                    candidates.append((document.title + " " + text, document, text, locator))
        scores = rank(query_text, [c[0] for c in candidates])
        best = {}  # document_id -> (score, document)
        for score, (_, document, text, locator) in zip(scores, candidates):
            if score > 0 and (document.id not in best or score > best[document.id][0]):
                best[document.id] = (score, document, text, locator)
        matches = sorted(best.values(), key=lambda pair: (-pair[0], pair[1].id))
        result = RetrievalResult()
        for score, document, matched_text, locator in matches[:max(0, min(top_k, 30))]:
            if document.category == "historical_case":
                result.similar_cases.append(SimilarCaseResult(document_id=document.id, case_name=document.title,
                    main_measures=matched_text, citation_locator=f"文档 {document.id} · V{document.version} · {locator}"))
            else:
                result.related_plans.append(RelatedPlanResult(document_id=document.id, document_title=document.title,
                    section=document.category, similarity=score, summary=matched_text,
                    citation_locator=f"文档 {document.id} · V{document.version} · {locator}"))
        if activity_id:
            # 已发布经验和文档一样按相关度打分，不再"最近 5 条一律相似度 1"：桥面事件不该带回通道清理经验。
            experiences = self.db.query(Experience).filter_by(activity_id=activity_id,status="published").all()
            exp_scores = rank(query_text, [f"{e.title} {e.scope} {e.content}" for e in experiences])
            ranked = sorted(zip(exp_scores, experiences), key=lambda pair: (-pair[0], pair[1].id))
            for score, exp in [pair for pair in ranked if pair[0] >= EXPERIENCE_MIN_SIMILARITY][:5]:
                result.related_plans.append(RelatedPlanResult(document_id=exp.id,document_title=exp.title,
                    section="已审核经验",similarity=round(score, 3),summary=f"适用范围：{exp.scope}\n{exp.content}",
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
