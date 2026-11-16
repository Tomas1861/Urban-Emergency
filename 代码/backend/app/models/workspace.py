"""Activity-scoped collaboration, immutable SOP snapshots and evidence."""
from datetime import datetime
from sqlalchemy import String, Text, Integer, JSON, DateTime, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models._common import new_id, utcnow

# 单一真源：这几张表的状态字面量此前散落在 api/workspace.py、services/activity_checks.py、
# api/activity_quality.py 里，这里列出来只是防止拼写漂移，具体流转仍由各自接口的 CAS 更新强制执行。
WORK_ITEM_STATUSES = ["assigned", "in_progress", "submitted", "exception", "returned", "accepted", "cancelled"]
EXPERIENCE_STATUSES = ["queued", "generating", "generation_failed", "candidate", "published", "rejected", "revoked"]
ACTIVITY_CHECK_STATUSES = ["pending", "verified", "inactive"]
ACTIVITY_FINDING_STATUSES = ["open", "rectifying", "closed"]

class LoginSession(Base):
    __tablename__ = 'login_sessions'
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class WorkspaceSetup(Base):
    __tablename__ = 'workspace_setup'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

class ActivityMember(Base):
    __tablename__ = 'activity_members'
    __table_args__ = (UniqueConstraint('activity_id','user_id','duty'),)
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('MEM'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    duty: Mapped[str] = mapped_column(String(30))
    job_title: Mapped[str] = mapped_column(String(100), default='')

class WorkItem(Base):
    __tablename__ = 'work_items'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('WORK'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    source_task_id: Mapped[str | None] = mapped_column(ForeignKey('tasks.id'), unique=True, nullable=True)
    assignee_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    title: Mapped[str] = mapped_column(String(300))
    location: Mapped[str] = mapped_column(String(300), default='')
    sop: Mapped[list] = mapped_column(JSON, default=list)
    completion_criteria: Mapped[str] = mapped_column(Text)
    require_photo: Mapped[bool] = mapped_column(Boolean, default=True)
    due_at: Mapped[str] = mapped_column(String(40), default='')
    status: Mapped[str] = mapped_column(String(30), default='assigned')
    revision: Mapped[int] = mapped_column(Integer, default=1)
    result: Mapped[str] = mapped_column(Text, default='')
    checked_steps: Mapped[list] = mapped_column(JSON, default=list)
    history: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class WorkEvidence(Base):
    __tablename__ = 'work_evidence'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('PHOTO'))
    work_id: Mapped[str] = mapped_column(ForeignKey('work_items.id'), index=True)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    path: Mapped[str] = mapped_column(String(500))
    media_type: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Experience(Base):
    __tablename__ = 'workspace_experiences'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('EXP'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    work_id: Mapped[str] = mapped_column(ForeignKey('work_items.id'))
    author_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    title: Mapped[str] = mapped_column(String(300))
    content: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default='candidate')
    revision: Mapped[int] = mapped_column(Integer, default=1)
    history: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class PreparationReview(Base):
    __tablename__ = 'preparation_reviews'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('REVIEW'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey('preparation_versions.id'), unique=True)
    submitted_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    status: Mapped[str] = mapped_column(String(30), default='pending')
    reviewer_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    comment: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class ActivityCheck(Base):
    __tablename__ = 'activity_checks'
    __table_args__ = (UniqueConstraint('activity_id','key'),)
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('CHECK'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    key: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    owner_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default='pending')
    evidence: Mapped[str] = mapped_column(Text, default='')
    valid_until: Mapped[str] = mapped_column(String(40), default='')
    revision: Mapped[int] = mapped_column(Integer, default=1)
    history: Mapped[list] = mapped_column(JSON, default=list)

class ActivityFinding(Base):
    __tablename__ = 'activity_findings'
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda:new_id('FIND'))
    activity_id: Mapped[str] = mapped_column(ForeignKey('activities.id'), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    title: Mapped[str] = mapped_column(String(300))
    cause: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text)
    work_id: Mapped[str | None] = mapped_column(ForeignKey('work_items.id'), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default='open')
    revision: Mapped[int] = mapped_column(Integer, default=1)
    history: Mapped[list] = mapped_column(JSON, default=list)
