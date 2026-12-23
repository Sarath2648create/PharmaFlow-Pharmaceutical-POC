
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .quality_models import Deviation, CAPAAction, QualityAuditEvent


def next_deviation_code(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"DEV-{year}-"

    latest = (
        db.query(Deviation)
        .filter(Deviation.deviation_code.like(f"{prefix}%"))
        .order_by(Deviation.id.desc())
        .first()
    )

    next_number = 1

    if latest:
        next_number = int(latest.deviation_code.split("-")[-1]) + 1

    return f"{prefix}{next_number:05d}"


def next_capa_code(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"CAPA-{year}-"

    latest = (
        db.query(CAPAAction)
        .filter(CAPAAction.capa_code.like(f"{prefix}%"))
        .order_by(CAPAAction.id.desc())
        .first()
    )

    next_number = 1

    if latest:
        next_number = int(latest.capa_code.split("-")[-1]) + 1

    return f"{prefix}{next_number:05d}"


def add_quality_audit(
    db: Session,
    deviation_id: int,
    action: str,
    details: str,
):
    event = QualityAuditEvent(
        deviation_id=deviation_id,
        action=action,
        details=details,
        actor="poc-user",
        created_at=datetime.now(timezone.utc),
    )

    db.add(event)
