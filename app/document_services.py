from datetime import datetime
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy.orm import Session

from .document_models import (
    Document,
    DocumentExtraction,
    DocumentAuditEvent,
)


def extract_pdf_text(file_path: str) -> tuple[str, int]:
    reader = PdfReader(file_path)

    extracted_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    return extracted_text, len(extracted_text)


def save_extraction(
    db: Session,
    document: Document,
    extracted_text: str,
):
    extraction = DocumentExtraction(
        document_id=document.id,
        extracted_text=extracted_text,
        character_count=len(extracted_text),
        extraction_status="COMPLETED",
        extracted_at=datetime.now(),
    )

    db.add(extraction)

    db.add(
        DocumentAuditEvent(
            document_id=document.id,
            action="TEXT_EXTRACTED",
            details=f"Extracted {len(extracted_text)} characters from PDF.",
            actor=document.uploaded_by,
        )
    )

    db.commit()
    db.refresh(extraction)

    return extraction