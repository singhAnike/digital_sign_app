from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.enums import AuditEvent
from app.models.models import Document
from app.schemas.schemas import SignatureVerificationOut, VerificationResultOut
from app.services.audit import record_event
from app.services.verification.verify import verify_pdf_signatures
from app.utils.security import sanitize_filename

router = APIRouter(tags=["verification"])


@router.post("/documents/verify", response_model=VerificationResultOut)
def verify_uploaded_pdf(file: UploadFile, db: Session = Depends(get_db)):
    # Deliberately a *sync* def: FastAPI runs sync route handlers in a
    # worker thread with no event loop of its own, which pyHanko's
    # validate_pdf_signature() needs (it calls asyncio.run() internally,
    # which raises if called from within an already-running event loop).
    safe_name = sanitize_filename(file.filename or "document.pdf")
    if Path(safe_name).suffix.lower() not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=422, detail="Only PDF files can be verified")

    tmp_dir = Path(settings.STORAGE_ROOT) / "temp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=tmp_dir, delete=False, suffix=".pdf") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name

    try:
        result = verify_pdf_signatures(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    record_event(
        db,
        AuditEvent.DOCUMENT_VERIFIED,
        metadata={"filename": safe_name, "signature_count": result.signature_count},
    )

    return VerificationResultOut(
        is_valid_pdf=result.is_valid_pdf,
        signature_count=result.signature_count,
        overall_valid=result.overall_valid,
        error=result.error,
        signatures=[
            SignatureVerificationOut(
                field_name=s.field_name,
                cryptographically_valid=s.cryptographically_valid,
                document_intact=s.document_intact,
                coverage=s.coverage,
                certificate_trusted=s.certificate_trusted,
                certificate_subject=s.certificate_subject,
                certificate_issuer=s.certificate_issuer,
                signer_reported_time=s.signer_reported_time,
                trust_note=s.trust_note,
            )
            for s in result.signatures
        ],
    )


@router.get("/documents/{document_id}/verify", response_model=VerificationResultOut)
def verify_signed_document(document_id: str, db: Session = Depends(get_db)):
    """Convenience endpoint: verify a document this app already signed, by ID."""
    from app.services.storage.factory import get_storage_provider

    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not doc.signed_path:
        raise HTTPException(status_code=409, detail="Document has not been signed yet")

    storage = get_storage_provider()
    path = storage.get_path(doc.signed_path)
    result = verify_pdf_signatures(path)

    record_event(
        db,
        AuditEvent.DOCUMENT_VERIFIED,
        document_id=document_id,
        metadata={"signature_count": result.signature_count},
    )

    return VerificationResultOut(
        is_valid_pdf=result.is_valid_pdf,
        signature_count=result.signature_count,
        overall_valid=result.overall_valid,
        error=result.error,
        signatures=[
            SignatureVerificationOut(
                field_name=s.field_name,
                cryptographically_valid=s.cryptographically_valid,
                document_intact=s.document_intact,
                coverage=s.coverage,
                certificate_trusted=s.certificate_trusted,
                certificate_subject=s.certificate_subject,
                certificate_issuer=s.certificate_issuer,
                signer_reported_time=s.signer_reported_time,
                trust_note=s.trust_note,
            )
            for s in result.signatures
        ],
    )
