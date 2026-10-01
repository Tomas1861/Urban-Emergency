"""Teaching data domain: dedicated activities and dedicated learner identities."""
from datetime import datetime
from sqlalchemy import String, Text, JSON, Integer, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models._common import new_id, utcnow

class TeachingSession(Base):
    __tablename__='teaching_sessions'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('CLASS'))
    activity_id:Mapped[str]=mapped_column(ForeignKey('activities.id'),unique=True)
    teacher_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    title:Mapped[str]=mapped_column(String(200))
    scenario:Mapped[dict]=mapped_column(JSON)
    status:Mapped[str]=mapped_column(String(20),default='draft')
    revision:Mapped[int]=mapped_column(Integer,default=1)
    summary:Mapped[str]=mapped_column(Text,default='')
    history:Mapped[list]=mapped_column(JSON,default=list)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class TeachingSeat(Base):
    __tablename__='teaching_seats'
    __table_args__=(UniqueConstraint('session_id','seat'),UniqueConstraint('session_id','user_id'))
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('SEAT'))
    session_id:Mapped[str]=mapped_column(ForeignKey('teaching_sessions.id'),index=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    seat:Mapped[str]=mapped_column(String(30))
    student_name:Mapped[str]=mapped_column(String(100))

class TeachingGrade(Base):
    __tablename__='teaching_grades'
    __table_args__=(UniqueConstraint('session_id','student_id'),)
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('GRADE'))
    session_id:Mapped[str]=mapped_column(ForeignKey('teaching_sessions.id'),index=True)
    student_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    teacher_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    revision:Mapped[int]=mapped_column(Integer,default=1)
    scores:Mapped[dict]=mapped_column(JSON)
    feedback:Mapped[str]=mapped_column(Text)
    evidence_ids:Mapped[list]=mapped_column(JSON)
    history:Mapped[list]=mapped_column(JSON,default=list)

class TeachingReflection(Base):
    __tablename__='teaching_reflections'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('REFLECT'))
    session_id:Mapped[str]=mapped_column(ForeignKey('teaching_sessions.id'),index=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    content:Mapped[str]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class TeachingLearning(Base):
    """Immutable first judgment, model snapshot, and versioned student revisions."""
    __tablename__='teaching_learning'
    __table_args__=(UniqueConstraint('session_id','user_id'),)
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('LEARN'))
    session_id:Mapped[str]=mapped_column(ForeignKey('teaching_sessions.id'),index=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    revision:Mapped[int]=mapped_column(Integer,default=1)
    initial:Mapped[str]=mapped_column(Text)
    advice:Mapped[dict]=mapped_column(JSON,default=dict)
    final:Mapped[str]=mapped_column(Text,default='')
    reason:Mapped[str]=mapped_column(Text,default='')
    history:Mapped[list]=mapped_column(JSON,default=list)

class TeachingAIEvaluation(Base):
    """Teacher assessment bound to an immutable learning snapshot, not an automatic grade."""
    __tablename__='teaching_ai_evaluations'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('AIEVAL'))
    session_id:Mapped[str]=mapped_column(ForeignKey('teaching_sessions.id'),index=True)
    student_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    teacher_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    content:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
