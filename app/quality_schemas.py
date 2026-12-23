
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


DeviationSeverity = Literal["MINOR", "MAJOR", "CRITICAL"]

DeviationStatus = Literal[
    "OPEN",
    "UNDER_INVESTIGATION",
    "CAPA_IN_PROGRESS",
    "PENDING_VERIFICATION",
    "CLOSED",
]

CAPAActionType = Literal["CORRECTIVE", "PREVENTIVE"]

CAPAStatus = Literal["OPEN", "IN_PROGRESS", "COMPLETED"]


class DeviationCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=5000)
    category: str = Field(min_length=2, max_length=80)
    department: str = Field(min_length=2, max_length=120)
    severity: DeviationSeverity = "MINOR"
    source: str = Field(min_length=2, max_length=80)
    reported_by: str = Field(min_length=2, max_length=120)
    assigned_to: Optional[str] = Field(default=None, max_length=120)
    reported_date: date


class DeviationUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, min_length=5, max_length=5000)
    category: Optional[str] = Field(default=None, min_length=2, max_length=80)
    department: Optional[str] = Field(default=None, min_length=2, max_length=120)
    severity: Optional[DeviationSeverity] = None
    source: Optional[str] = Field(default=None, min_length=2, max_length=80)
    assigned_to: Optional[str] = Field(default=None, max_length=120)
    status: Optional[DeviationStatus] = None
    reported_date: Optional[date] = None


class DeviationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    deviation_code: str
    title: str
    description: str
    category: str
    department: str
    severity: str
    source: str
    reported_by: str
    assigned_to: Optional[str]
    status: str
    reported_date: date
    created_at: datetime
    updated_at: datetime


class InvestigationCreate(BaseModel):
    investigation_details: str = Field(min_length=5, max_length=5000)
    root_cause: str = Field(min_length=3, max_length=3000)
    investigated_by: str = Field(min_length=2, max_length=120)


class InvestigationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    deviation_id: int
    investigation_details: str
    root_cause: str
    investigated_by: str
    investigated_at: datetime


class CAPACreate(BaseModel):
    action_type: CAPAActionType
    description: str = Field(min_length=5, max_length=3000)
    assigned_to: str = Field(min_length=2, max_length=120)
    due_date: date


class CAPAUpdate(BaseModel):
    description: Optional[str] = Field(default=None, min_length=5, max_length=3000)
    assigned_to: Optional[str] = Field(default=None, min_length=2, max_length=120)
    due_date: Optional[date] = None
    status: Optional[CAPAStatus] = None
    completion_notes: Optional[str] = Field(default=None, max_length=3000)


class CAPAOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    capa_code: str
    deviation_id: int
    action_type: str
    description: str
    assigned_to: str
    due_date: date
    status: str
    completion_notes: Optional[str]
    created_at: datetime
    updated_at: datetime


class QualityAuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    deviation_id: int
    action: str
    details: Optional[str]
    actor: str
    created_at: datetime
