"""
SQLAlchemy async models for HCP CRM.
Tables: hcp_profiles, interaction_logs
"""
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from datetime import datetime, timezone
import uuid
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./hcp_crm.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


class Base(DeclarativeBase):
    pass


class HCPProfile(Base):
    __tablename__ = "hcp_profiles"

    id          = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name        = Column(String(200), nullable=False)
    specialty   = Column(String(120))
    location    = Column(String(200))
    npi         = Column(String(20), unique=True, nullable=True)
    email       = Column(String(200), nullable=True)
    phone       = Column(String(30), nullable=True)
    created_at  = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at  = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    interactions = relationship("InteractionLog", back_populates="hcp", cascade="all, delete-orphan")


class InteractionLog(Base):
    __tablename__ = "interaction_logs"

    id               = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    hcp_id           = Column(String, ForeignKey("hcp_profiles.id"), nullable=False)
    interaction_type = Column(String(80))
    summary          = Column(Text)
    drug_mentions    = Column(JSON, default=list)
    trial_mentions   = Column(JSON, default=list)
    sentiment        = Column(String(40))
    follow_up_date   = Column(String(20), nullable=True)
    follow_up_notes  = Column(Text, nullable=True)
    next_action      = Column(String(100), nullable=True)
    rep_id           = Column(String(100), nullable=True)
    
    # Simplified interaction form fields
    date             = Column(String(20), nullable=True)
    time             = Column(String(20), nullable=True)
    attendees        = Column(Text, nullable=True)
    materials_shared = Column(JSON, default=list)
    samples_distributed = Column(JSON, default=list)
    outcomes         = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    follow_up_time   = Column(String(20), nullable=True)
    ai_suggested_followups = Column(JSON, default=list)
    
    created_at       = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at       = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    hcp = relationship("HCPProfile", back_populates="interactions")


async def init_db():
    """Create all tables and seed demo data if empty."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed demo HCPs
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select, func
        result = await session.execute(select(func.count(HCPProfile.id)))
        count = result.scalar()
        if count == 0:
            demo_hcps = [
                HCPProfile(id="hcp-001", name="Dr. Sarah Chen",   specialty="Cardiologist",    location="Apollo Hospital, Mumbai"),
                HCPProfile(id="hcp-002", name="Dr. Rahul Patel",  specialty="Oncologist",       location="Tata Memorial, Mumbai"),
                HCPProfile(id="hcp-003", name="Dr. Anika Mehta",  specialty="Neurologist",      location="AIIMS, Delhi"),
                HCPProfile(id="hcp-004", name="Dr. James Rivera",  specialty="Endocrinologist",  location="Fortis Hospital, Bangalore"),
                HCPProfile(id="hcp-005", name="Dr. Priya Sharma", specialty="Pulmonologist",    location="Max Healthcare, Delhi"),
            ]
            session.add_all(demo_hcps)
            await session.commit()
