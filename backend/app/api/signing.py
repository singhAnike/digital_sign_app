from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.schemas import CertificateInfoOut, DocumentOut, SignRequest, SignResultOut
from app.services.documents import DocumentNotFoundError, DocumentValidationError, sign_document
from app.services.signing.base import SigningProviderError

router = APIRouter(prefix="/documents", tags=["signing"])


@router.post("/{document_id}/sign", response_model=SignResultOut)
def sign(document_id: str, payload: SignRequest, db: Session = Depends(get_db)):
    try:
        doc, cert_info = sign_document(db, document_id, payload.signature_field_id)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
    except DocumentValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except SigningProviderError as exc:
        raise HTTPException(status_code=500, detail=f"Signing failed: {exc}")

    return SignResultOut(
        document=DocumentOut.model_validate(doc),
        provider=doc.signing_transactions[-1].provider if doc.signing_transactions else "local",
        certificate=CertificateInfoOut(**cert_info),
        signing_time=doc.signed_at,
    )
