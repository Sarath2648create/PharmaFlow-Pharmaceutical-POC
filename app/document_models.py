
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    document_code = Column(
        String(40), unique=True, nullable=False, index=True
    )

    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)

    content_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)

    document_type = Column(
        String(80), nullable=False, default="UNCLASSIFIED"
    )

    status = Column(
        String(40), nullable=False, default="UPLOADED", index=True
    )

    uploaded_by = Column(
        String(120), nullable=False, default="poc-user"
    )

    created_at = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    extraction = relationship(
        "DocumentExtraction",
        back_populates="document",
        uselist=False,
        cascade="all, delete-orphan",
    )

    audit_events = relationship(
        "DocumentAuditEvent",
        back_populates="document",
        cascade="all, delete-orphan",
    )


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        unique=True,
        nullable=False,
        index=True,
    )

    extracted_text = Column(Text, nullable=True)

    character_count = Column(Integer, nullable=False, default=0)

    extraction_status = Column(
        String(40), nullable=False, default="PENDING"
    )

    error_message = Column(Text, nullable=True)

    extracted_at = Column(
        DateTime(timezone=True), nullable=True
    )

    document = relationship(
        "Document", back_populates="extraction"
    )


class DocumentAuditEvent(Base):
    __tablename__ = "document_audit_events"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True,
    )

    action = Column(String(80), nullable=False)

    details = Column(Text, nullable=True)

    actor = Column(
        String(120), nullable=False, default="poc-user"
    )

    created_at = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    document = relationship(
        "Document", back_populates="audit_events"
    )
