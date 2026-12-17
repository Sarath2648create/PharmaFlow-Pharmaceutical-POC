from datetime import datetime, timezone
from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from .database import Base

def utc_now():
    return datetime.now(timezone.utc)

class PVCase(Base):
    __tablename__ = "pv_cases"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(30), unique=True, nullable=False, index=True)
    reporter_name = Column(String(120), nullable=False)
    reporter_email = Column(String(255), nullable=False)
    patient_reference = Column(String(80), nullable=False)
    drug_name = Column(String(160), nullable=False, index=True)
    reaction = Column(String(500), nullable=False)
    event_date = Column(Date, nullable=False)
    description = Column(Text, nullable=False)
    source = Column(String(50), nullable=False, default="Web Form")
    status = Column(String(30), nullable=False, default="NEW", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    audit_events = relationship("AuditEvent", back_populates="case", cascade="all, delete-orphan")

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(30), ForeignKey("pv_cases.case_id"), nullable=False, index=True)
    action = Column(String(80), nullable=False)
    details = Column(Text, nullable=True)
    actor = Column(String(120), nullable=False, default="poc-user")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    case = relationship("PVCase", back_populates="audit_events")
