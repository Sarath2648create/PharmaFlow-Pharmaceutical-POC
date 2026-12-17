from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

CaseStatus = Literal["NEW", "UNDER_REVIEW", "AWAITING_INFORMATION", "CLOSED"]

class CaseCreate(BaseModel):
    reporter_name: str = Field(min_length=2, max_length=120)
    reporter_email: str = Field(min_length=5, max_length=255)
    patient_reference: str = Field(min_length=2, max_length=80)
    drug_name: str = Field(min_length=2, max_length=160)
    reaction: str = Field(min_length=2, max_length=500)
    event_date: date
    description: str = Field(min_length=5, max_length=5000)
    source: str = Field(default="Web Form", max_length=50)

class CaseUpdate(BaseModel):
    reporter_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    reporter_email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    patient_reference: Optional[str] = Field(default=None, min_length=2, max_length=80)
    drug_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    reaction: Optional[str] = Field(default=None, min_length=2, max_length=500)
    event_date: Optional[date] = None
    description: Optional[str] = Field(default=None, min_length=5, max_length=5000)
    status: Optional[CaseStatus] = None

class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    case_id: str
    reporter_name: str
    reporter_email: str
    patient_reference: str
    drug_name: str
    reaction: str
    event_date: date
    description: str
    source: str
    status: str
    created_at: datetime
    updated_at: datetime

class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_id: str
    action: str
    details: Optional[str]
    actor: str
    created_at: datetime
