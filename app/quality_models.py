
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Date, DateTime, ForeignKey,
    Integer, String, Text
)
from sqlalchemy.orm import relationship

from .database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Deviation(Base):
    __tablename__ = "deviations"

    id = Column(Integer, primary_key=True, index=True)
    deviation_code = Column(String(30), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(80), nullable=False)
    department = Column(String(120), nullable=False)
    severity = Column(String(30), nullable=False, default="MINOR")
    source = Column(String(80), nullable=False)
    reported_by = Column(String(120), nullable=False)
    assigned_to = Column(String(120), nullable=True)
    status = Column(String(40), nullable=False, default="OPEN", index=True)
    reported_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    investigation = relationship(
        "Investigation",
        back_populates="deviation",
        uselist=False,
        cascade="all, delete-orphan",
    )

    capa_actions = relationship(
        "CAPAAction",
        back_populates="deviation",
        cascade="all, delete-orphan",
    )

    audit_events = relationship(
        "QualityAuditEvent",
        back_populates="deviation",
        cascade="all, delete-orphan",
    )


class Investigation(Base):
    __tablename__ = "quality_investigations"

    id = Column(Integer, primary_key=True, index=True)
    deviation_id = Column(Integer, ForeignKey("deviations.id"), unique=True, nullable=False)
    investigation_details = Column(Text, nullable=False)
    root_cause = Column(Text, nullable=False)
    investigated_by = Column(String(120), nullable=False)
    investigated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    deviation = relationship("Deviation", back_populates="investigation")


class CAPAAction(Base):
    __tablename__ = "capa_actions"

    id = Column(Integer, primary_key=True, index=True)
    capa_code = Column(String(30), unique=True, nullable=False, index=True)
    deviation_id = Column(Integer, ForeignKey("deviations.id"), nullable=False, index=True)
    action_type = Column(String(30), nullable=False)
    description = Column(Text, nullable=False)
    assigned_to = Column(String(120), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(30), nullable=False, default="OPEN")
    completion_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    deviation = relationship("Deviation", back_populates="capa_actions")


class QualityAuditEvent(Base):
    __tablename__ = "quality_audit_events"

    id = Column(Integer, primary_key=True, index=True)
    deviation_id = Column(Integer, ForeignKey("deviations.id"), nullable=False, index=True)
    action = Column(String(80), nullable=False)
    details = Column(Text, nullable=True)
    actor = Column(String(120), nullable=False, default="poc-user")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    deviation = relationship("Deviation", back_populates="audit_events")
