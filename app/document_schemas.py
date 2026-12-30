
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    id: int
    document_code: str
    original_filename: str
    content_type: str
    file_size: int
    document_type: str
    status: str
    uploaded_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]


class DocumentExtractionResponse(BaseModel):
    document_code: str
    extraction_status: str
    character_count: int
    extracted_text: Optional[str] = None
    error_message: Optional[str] = None


class DocumentStatusUpdate(BaseModel):
    status: str = Field(
        min_length=2,
        max_length=40
    )


class DocumentAuditResponse(BaseModel):
    action: str
    details: Optional[str] = None
    actor: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
