from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        snapshots=db.info.pop('agent_audit',[])
        db.rollback()
        db.close()
        persist_agent_audit(engine,snapshots)


def persist_agent_audit(bind,snapshots):
    """After releasing business locks, retain trace records without business writes."""
    if not snapshots:return
    from app.models.agent_run import AgentRun
    with Session(bind) as audit:
        for snapshot in snapshots:
            if audit.get(AgentRun,snapshot['id']) is None:
                audit.add(AgentRun(**snapshot))
        audit.commit()
