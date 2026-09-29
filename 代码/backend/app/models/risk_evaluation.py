from sqlalchemy import JSON, String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models._common import new_id, utcnow
from datetime import datetime

class RiskEvaluation(Base):
    """Immutable experiment submission; one independent rating, no business approval."""
    __tablename__ = 'risk_evaluations'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('EVAL'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    experiment_key: Mapped[str] = mapped_column(String(64), unique=True)
    payload: Mapped[dict] = mapped_column(JSON)
    review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
