from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .database import get_db
from .document_models import Document, DocumentAuditEvent
from .document_schemas import (
    DocumentResponse,
    DocumentListResponse,
    DocumentExtractionResponse,
    DocumentStatusUpdate,
    DocumentAuditResponse,
)
from .document_services import extract_pdf_text, save_extraction

router = APIRouter(prefix="/api/documents", tags=["Document Intelligence"])

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads" / "documents"
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    uploaded_by: str = "poc-user",
    db: Session = Depends(get_db),
):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Maximum PDF size is 10 MB.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_path.write_bytes(content)

        document = Document(
            document_code=f"DOC-{datetime.now().year}-{uuid4().hex[:8].upper()}",
            original_filename=Path(file.filename).name[:255],
            stored_filename=stored_filename,
            file_path=str(file_path),
            content_type="application/pdf",
            file_size=len(content),
            document_type="UNCLASSIFIED",
            status="UPLOADED",
            uploaded_by=uploaded_by[:120],
        )

        db.add(document)
        db.flush()

        db.add(
            DocumentAuditEvent(
                document_id=document.id,
                action="DOCUMENT_UPLOADED",
                details=f"Uploaded {document.original_filename}",
                actor=document.uploaded_by,
            )
        )

        extracted_text, _ = extract_pdf_text(str(file_path))
        save_extraction(db, document, extracted_text)

        document.status = "PROCESSED"
        db.commit()
        db.refresh(document)

        return document

    except Exception as exc:
        db.rollback()
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=400,
            detail=f"PDF processing failed: {str(exc)}",
        ) from exc

    finally:
        await file.close()


@router.get("/", response_model=DocumentListResponse)
def list_documents(db: Session = Depends(get_db)):
    documents = db.query(Document).order_by(Document.created_at.desc()).all()
    return {"total": len(documents), "documents": documents}


@router.get("/{document_code}/extraction", response_model=DocumentExtractionResponse)
def get_extraction(document_code: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(
        Document.document_code == document_code
    ).first()

    if not document or not document.extraction:
        raise HTTPException(status_code=404, detail="Document or extraction not found.")

    return {
        "document_code": document.document_code,
        "extraction_status": document.extraction.extraction_status,
        "character_count": document.extraction.character_count,
        "extracted_text": document.extraction.extracted_text,
        "error_message": document.extraction.error_message,
    }


@router.put("/{document_code}/status", response_model=DocumentResponse)
def update_document_status(
    document_code: str,
    payload: DocumentStatusUpdate,
    db: Session = Depends(get_db),
):
    document = db.query(Document).filter(
        Document.document_code == document_code
    ).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    old_status = document.status
    document.status = payload.status.upper()

    db.add(
        DocumentAuditEvent(
            document_id=document.id,
            action="STATUS_UPDATED",
            details=f"Status changed from {old_status} to {document.status}",
            actor="poc-user",
        )
    )

    db.commit()
    db.refresh(document)
    return document


@router.get("/{document_code}/audit", response_model=list[DocumentAuditResponse])
def get_document_audit(document_code: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(
        Document.document_code == document_code
    ).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    return db.query(DocumentAuditEvent).filter(
        DocumentAuditEvent.document_id == document.id
    ).order_by(DocumentAuditEvent.created_at.asc()).all()