from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from .database import get_db
from .models import AuditEvent, PVCase
from .schemas import AuditOut, CaseCreate, CaseOut, CaseUpdate
from .services import add_audit, next_case_id

router = APIRouter(prefix="/api/pv", tags=["Pharmacovigilance"])

@router.post("/cases", response_model=CaseOut, status_code=201)
def create_case(payload: CaseCreate, db: Session = Depends(get_db)):
    case = PVCase(case_id=next_case_id(db), **payload.model_dump(), status="NEW")
    db.add(case)
    db.flush()
    add_audit(db, case.case_id, "CASE_CREATED", "Case created through the web application.")
    db.commit()
    db.refresh(case)
    return case

@router.get("/cases", response_model=list[CaseOut])
def list_cases(
    status: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=160),
    db: Session = Depends(get_db),
):
    query = db.query(PVCase)
    if status:
        query = query.filter(PVCase.status == status)
    if search:
        term = f"%{search}%"
        query = query.filter(or_(
            PVCase.case_id.ilike(term),
            PVCase.drug_name.ilike(term),
            PVCase.reaction.ilike(term),
            PVCase.patient_reference.ilike(term),
        ))
    return query.order_by(PVCase.created_at.desc()).all()

@router.get("/cases/{case_id}", response_model=CaseOut)
def get_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(PVCase).filter(PVCase.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case

@router.put("/cases/{case_id}", response_model=CaseOut)
def update_case(case_id: str, payload: CaseUpdate, db: Session = Depends(get_db)):
    case = db.query(PVCase).filter(PVCase.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No update fields supplied")

    for field, value in changes.items():
        setattr(case, field, value)

    add_audit(db, case_id, "CASE_UPDATED", "Updated fields: " + ", ".join(changes.keys()))
    db.commit()
    db.refresh(case)
    return case

@router.get("/cases/{case_id}/audit", response_model=list[AuditOut])
def get_case_audit(case_id: str, db: Session = Depends(get_db)):
    exists = db.query(PVCase).filter(PVCase.case_id == case_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Case not found")
    return db.query(AuditEvent).filter(
        AuditEvent.case_id == case_id
    ).order_by(AuditEvent.created_at.asc()).all()

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    total = db.query(PVCase).count()
    return {
        "total_cases": total,
        "new_cases": db.query(PVCase).filter(PVCase.status == "NEW").count(),
        "under_review": db.query(PVCase).filter(PVCase.status == "UNDER_REVIEW").count(),
        "awaiting_information": db.query(PVCase).filter(PVCase.status == "AWAITING_INFORMATION").count(),
        "closed_cases": db.query(PVCase).filter(PVCase.status == "CLOSED").count(),
    }
