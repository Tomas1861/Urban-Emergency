from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models._common import new_id, utcnow


class PreparationVersion(Base):
    """事前方案不可变快照；每次编辑或确认都创建新版本。"""

    __tablename__ = "preparation_versions"
    __table_args__ = (UniqueConstraint("activity_id", "number"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("PREP"))
    activity_id: Mapped[str] = mapped_column(String(40), ForeignKey("activities.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
