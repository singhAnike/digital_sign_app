from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import AuditEvent
from app.models.models import Document
from app.schemas.schemas import ShareLinkOut
from app.services.audit import record_event
from app.services.sharing.share_links import (
    ShareLinkExpiredError,
    ShareLinkNotFoundError,
    build_share_url,
    create_share_link,
    resolve_share_link,
)
from app.services.storage.factory import get_storage_provider

router = APIRouter(tags=["sharing"])


@router.post("/documents/{document_id}/share", response_model=ShareLinkOut)
def share_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not doc.signed_path:
        raise HTTPException(status_code=409, detail="Only signed documents can be shared")

    link = create_share_link(db, document_id)
    record_event(db, AuditEvent.DOCUMENT_SHARED, document_id=document_id, metadata={"token_prefix": link.token[:8]})

    return ShareLinkOut(token=link.token, url=build_share_url(link.token), expires_at=link.expires_at)


@router.get("/shared/{token}")
def get_shared_document(token: str, db: Session = Depends(get_db)):
    try:
        link = resolve_share_link(db, token)
    except ShareLinkNotFoundError:
        raise HTTPException(status_code=404, detail="Share link not found")
    except ShareLinkExpiredError:
        raise HTTPException(status_code=410, detail="Share link has expired")

    doc = db.get(Document, link.document_id)
    storage = get_storage_provider()
    path = storage.get_path(doc.signed_path)
    return FileResponse(path, media_type="application/pdf", filename=f"signed-{doc.original_filename}")


@router.get("/shared/{token}/info")
def get_shared_document_info(token: str, db: Session = Depends(get_db)):
    try:
        link = resolve_share_link(db, token)
    except ShareLinkNotFoundError:
        raise HTTPException(status_code=404, detail="Share link not found")
    except ShareLinkExpiredError:
        raise HTTPException(status_code=410, detail="Share link has expired")

    doc = db.get(Document, link.document_id)
    return {
        "document_id": doc.id,
        "filename": doc.original_filename,
        "signed_at": doc.signed_at,
        "expires_at": link.expires_at,
    }
