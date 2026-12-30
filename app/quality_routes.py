
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from .database import get_db
from .quality_models import (
    Deviation,
    Investigation,
    CAPAAction,
    QualityAuditEvent,
)
from .quality_schemas import (
    DeviationCreate,
    DeviationUpdate,
    DeviationOut,
    InvestigationCreate,
    InvestigationOut,
    CAPACreate,
    CAPAUpdate,
    CAPAOut,
    QualityAuditOut,
)
from .quality_services import (
    next_deviation_code,
    next_capa_code,
    add_quality_audit,
)

router = APIRouter(
    prefix="/api/quality",
    tags=["Quality Management"],
)


def get_deviation_or_404(db: Session, deviation_code: str):
    deviation = (
        db.query(Deviation)
        .filter(Deviation.deviation_code == deviation_code)
        .first()
    )

    if not deviation:
        raise HTTPException(status_code=404, detail="Deviation not found")

    return deviation


@router.post("/deviations", response_model=DeviationOut, status_code=201)
def create_deviation(
    payload: DeviationCreate,
    db: Session = Depends(get_db),
):
    deviation = Deviation(
        deviation_code=next_deviation_code(db),
        **payload.model_dump(),
        status="OPEN",
    )

    try:
        db.add(deviation)
        db.flush()

        add_quality_audit(
            db,
            deviation.id,
            "DEVIATION_CREATED",
            f"Deviation {deviation.deviation_code} created.",
        )

        db.commit()
        db.refresh(deviation)
        return deviation

    except Exception:
        db.rollback()
        raise


@router.get("/deviations", response_model=list[DeviationOut])
def list_deviations(
    status: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=160),
    db: Session = Depends(get_db),
):
    query = db.query(Deviation)

    if status:
        query = query.filter(Deviation.status == status)

    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Deviation.deviation_code.ilike(term),
                Deviation.title.ilike(term),
                Deviation.description.ilike(term),
                Deviation.department.ilike(term),
                Deviation.category.ilike(term),
            )
        )

    return query.order_by(Deviation.created_at.desc()).all()


@router.get("/deviations/{deviation_code}", response_model=DeviationOut)
def get_deviation(
    deviation_code: str,
    db: Session = Depends(get_db),
):
    return get_deviation_or_404(db, deviation_code)


@router.put("/deviations/{deviation_code}", response_model=DeviationOut)
def update_deviation(
    deviation_code: str,
    payload: DeviationUpdate,
    db: Session = Depends(get_db),
):
    deviation = get_deviation_or_404(db, deviation_code)

    changes = payload.model_dump(exclude_unset=True, exclude_none=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No update fields supplied")

    try:
        for field, value in changes.items():
            setattr(deviation, field, value)

        add_quality_audit(
            db,
            deviation.id,
            "DEVIATION_UPDATED",
            "Updated fields: " + ", ".join(changes.keys()),
        )

        db.commit()
        db.refresh(deviation)
        return deviation

    except Exception:
        db.rollback()
        raise


@router.post(
    "/deviations/{deviation_code}/investigation",
    response_model=InvestigationOut,
    status_code=201,
)
def create_investigation(
    deviation_code: str,
    payload: InvestigationCreate,
    db: Session = Depends(get_db),
):
    deviation = get_deviation_or_404(db, deviation_code)

    existing = (
        db.query(Investigation)
        .filter(Investigation.deviation_id == deviation.id)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="An investigation already exists for this deviation",
        )

    try:
        investigation = Investigation(
            deviation_id=deviation.id,
            **payload.model_dump(),
        )

        db.add(investigation)
        deviation.status = "UNDER_INVESTIGATION"

        add_quality_audit(
            db,
            deviation.id,
            "INVESTIGATION_CREATED",
            "Investigation and root cause recorded.",
        )

        db.commit()
        db.refresh(investigation)
        return investigation

    except Exception:
        db.rollback()
        raise


@router.post(
    "/deviations/{deviation_code}/capa",
    response_model=CAPAOut,
    status_code=201,
)
def create_capa(
    deviation_code: str,
    payload: CAPACreate,
    db: Session = Depends(get_db),
):
    deviation = get_deviation_or_404(db, deviation_code)

    try:
        capa = CAPAAction(
            capa_code=next_capa_code(db),
            deviation_id=deviation.id,
            **payload.model_dump(),
            status="OPEN",
        )

        db.add(capa)
        deviation.status = "CAPA_IN_PROGRESS"

        add_quality_audit(
            db,
            deviation.id,
            "CAPA_CREATED",
            f"{payload.action_type} action assigned to {payload.assigned_to}.",
        )

        db.commit()
        db.refresh(capa)
        return capa

    except Exception:
        db.rollback()
        raise


@router.get(
    "/deviations/{deviation_code}/capa",
    response_model=list[CAPAOut],
)
def list_capa(
    deviation_code: str,
    db: Session = Depends(get_db),
):
    deviation = get_deviation_or_404(db, deviation_code)

    return (
        db.query(CAPAAction)
        .filter(CAPAAction.deviation_id == deviation.id)
        .order_by(CAPAAction.created_at.desc())
        .all()
    )


@router.put("/capa/{capa_code}", response_model=CAPAOut)
def update_capa(
    capa_code: str,
    payload: CAPAUpdate,
    db: Session = Depends(get_db),
):
    capa = (
        db.query(CAPAAction)
        .filter(CAPAAction.capa_code == capa_code)
        .first()
    )

    if not capa:
        raise HTTPException(status_code=404, detail="CAPA action not found")

    changes = payload.model_dump(exclude_unset=True, exclude_none=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No update fields supplied")

    try:
        for field, value in changes.items():
            setattr(capa, field, value)

        add_quality_audit(
            db,
            capa.deviation_id,
            "CAPA_UPDATED",
            f"{capa.capa_code}: updated fields: {', '.join(changes.keys())}",
        )

        db.commit()
        db.refresh(capa)
        return capa

    except Exception:
        db.rollback()
        raise


@router.get(
    "/deviations/{deviation_code}/audit",
    response_model=list[QualityAuditOut],
)
def get_deviation_audit(
    deviation_code: str,
    db: Session = Depends(get_db),
):
    deviation = get_deviation_or_404(db, deviation_code)

    return (
        db.query(QualityAuditEvent)
        .filter(QualityAuditEvent.deviation_id == deviation.id)
        .order_by(QualityAuditEvent.created_at.asc())
        .all()
    )


@router.get("/dashboard")
def quality_dashboard(db: Session = Depends(get_db)):
    total = db.query(Deviation).count()

    return {
        "total_deviations": total,
        "open": db.query(Deviation).filter(Deviation.status == "OPEN").count(),
        "under_investigation": db.query(Deviation).filter(
            Deviation.status == "UNDER_INVESTIGATION"
        ).count(),
        "capa_in_progress": db.query(Deviation).filter(
            Deviation.status == "CAPA_IN_PROGRESS"
        ).count(),
        "pending_verification": db.query(Deviation).filter(
            Deviation.status == "PENDING_VERIFICATION"
        ).count(),
        "closed": db.query(Deviation).filter(
            Deviation.status == "CLOSED"
        ).count(),
        "open_capa_actions": db.query(CAPAAction).filter(
            CAPAAction.status == "OPEN"
        ).count(),
        "in_progress_capa_actions": db.query(CAPAAction).filter(
            CAPAAction.status == "IN_PROGRESS"
        ).count(),
        "completed_capa_actions": db.query(CAPAAction).filter(
            CAPAAction.status == "COMPLETED"
        ).count(),
    }
