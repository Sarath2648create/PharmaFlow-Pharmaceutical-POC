from datetime import datetime, timezone
from sqlalchemy.orm import Session
from .models import AuditEvent, PVCase

def add_audit(db: Session, case_id: str, action: str, details: str):
    db.add(AuditEvent(
        case_id=case_id,
        action=action,
        details=details,
        actor="poc-user",
        created_at=datetime.now(timezone.utc),
    ))

def next_case_id(db: Session) -> str:
    # Simple demo ID generator. For production, use a database sequence/UUID strategy.
    latest = db.query(PVCase).order_by(PVCase.id.desc()).first()
    next_number = (latest.id + 1) if latest else 1
    return f"PV-{datetime.now(timezone.utc).year}-{next_number:05d}"
