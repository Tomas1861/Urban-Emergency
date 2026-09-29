from datetime import datetime
from sqlalchemy import String,Text,JSON,Float,Integer,DateTime,ForeignKey,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from app.core.database import Base
from app.models._common import new_id,utcnow

class WeatherSite(Base):
    __tablename__='weather_sites'
    activity_id:Mapped[str]=mapped_column(ForeignKey('activities.id'),primary_key=True)
    latitude:Mapped[float]=mapped_column(Float)
    longitude:Mapped[float]=mapped_column(Float)
    label:Mapped[str]=mapped_column(String(200))

class WeatherSnapshot(Base):
    __tablename__='weather_snapshots'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('WEATHER'))
    activity_id:Mapped[str]=mapped_column(ForeignKey('activities.id'),index=True)
    latitude:Mapped[float]=mapped_column(Float)
    longitude:Mapped[float]=mapped_column(Float)
    fetched_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    payload:Mapped[dict]=mapped_column(JSON)

class ExternalDocument(Base):
    __tablename__='external_documents'
    __table_args__=(UniqueConstraint('activity_id','series','version'),)
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=lambda:new_id('EXTDOC'))
    activity_id:Mapped[str]=mapped_column(ForeignKey('activities.id'),index=True)
    series:Mapped[str]=mapped_column(String(40))
    version:Mapped[int]=mapped_column(Integer)
    title:Mapped[str]=mapped_column(String(300))
    source:Mapped[str]=mapped_column(String(2000))
    content:Mapped[str]=mapped_column(Text)
    digest:Mapped[str]=mapped_column(String(64))
    author_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    valid_until:Mapped[str]=mapped_column(String(40))
    status:Mapped[str]=mapped_column(String(30),default='candidate')
    history:Mapped[list]=mapped_column(JSON,default=list)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
