from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import AuditEvent
from app.models.models import AuditLog


def record_event(
    db: Session,
    event: AuditEvent,
    document_id: str | None = None,
    metadata: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """
    Record an audit event. Never pass secrets (keys, passphrases, raw file
    bytes) in `metadata` - only descriptive, non-sensitive fields.
    """
    entry = AuditLog(
        document_id=document_id,
        event=event.value,
        event_metadata=metadata or {},
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
