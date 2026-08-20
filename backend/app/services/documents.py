from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import AuditEvent, DocumentStatus, SigningTransactionStatus
from app.models.models import Document, SignatureField, SigningTransaction
from app.services.audit import record_event
from app.services.signing.base import (
    SignatureAppearanceConfig,
    SignatureFieldPlacement,
    SigningConfig,
    SigningProviderError,
)
from app.services.signing.factory import get_signing_provider
from app.services.storage.factory import get_storage_provider
from app.utils.coordinates import NormalizedRect, normalized_to_pdf
from app.utils.pdf_inspect import InvalidPdfError, get_all_page_info, get_page_info, validate_and_open
from app.utils.security import sanitize_filename, sha256_of_file


class DocumentValidationError(Exception):
    pass


class DocumentNotFoundError(Exception):
    pass


MAX_UPLOAD_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def _reject_unless_allowed(filename: str, content_type: str | None) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise DocumentValidationError(f"Unsupported file extension: {ext or '(none)'}")
    # Client-supplied content_type is a hint only, never trusted alone -
    # the real check happens below via validate_and_open() (PyMuPDF actually
    # parses the file), but we still reject obviously-wrong declared types.
    if content_type and content_type not in settings.ALLOWED_UPLOAD_MIME_TYPES:
        raise DocumentValidationError(f"Unsupported content type: {content_type}")


def ingest_upload(db: Session, upload: UploadFile, user_id: str | None = None) -> Document:
    """
    Validate, hash, store, and register a new uploaded PDF.
    Raises DocumentValidationError for any rejected upload.
    """
    safe_name = sanitize_filename(upload.filename or "document.pdf")
    _reject_unless_allowed(safe_name, upload.content_type)

    # Stream to a secure temp file first, enforcing the size limit as we go,
    # so we never buffer an oversized upload fully in memory.
    tmp_dir = Path(settings.STORAGE_ROOT) / "temp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=tmp_dir, delete=False, suffix=".pdf") as tmp:
        tmp_path = Path(tmp.name)
        total = 0
        while chunk := upload.file.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                tmp.close()
                tmp_path.unlink(missing_ok=True)
                raise DocumentValidationError(
                    f"File exceeds maximum upload size of {settings.MAX_UPLOAD_SIZE_MB}MB"
                )
            tmp.write(chunk)

    if total == 0:
        tmp_path.unlink(missing_ok=True)
        raise DocumentValidationError("Uploaded file is empty")

    # Real content validation - this is what actually rejects non-PDF files,
    # regardless of what extension/MIME type the client claimed.
    try:
        page_infos = get_all_page_info(tmp_path)
    except InvalidPdfError as exc:
        tmp_path.unlink(missing_ok=True)
        raise DocumentValidationError(str(exc)) from exc

    document_id = str(uuid.uuid4())
    digest = sha256_of_file(tmp_path)

    storage = get_storage_provider()
    original_key = f"original/{document_id}.pdf"
    storage.save_from_path(original_key, str(tmp_path))
    tmp_path.unlink(missing_ok=True)

    document = Document(
        id=document_id,
        user_id=user_id,
        original_filename=safe_name,
        original_path=original_key,
        sha256=digest,
        file_size=total,
        page_count=len(page_infos),
        status=DocumentStatus.READY_TO_SIGN.value,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    record_event(
        db,
        AuditEvent.DOCUMENT_UPLOADED,
        document_id=document.id,
        metadata={"filename": safe_name, "size": total, "pages": len(page_infos)},
    )
    return document


def get_document_or_raise(db: Session, document_id: str) -> Document:
    doc = db.get(Document, document_id)
    if doc is None:
        raise DocumentNotFoundError(document_id)
    return doc


def get_page_info_for_document(db: Session, document_id: str, page_number: int):
    doc = get_document_or_raise(db, document_id)
    storage = get_storage_provider()
    path = storage.get_path(doc.original_path)
    return get_page_info(path, page_number)


def create_signature_field(
    db: Session,
    document_id: str,
    page_number: int,
    norm_rect: NormalizedRect,
    signer_name: str,
    reason: str | None,
    location: str | None,
) -> SignatureField:
    doc = get_document_or_raise(db, document_id)
    storage = get_storage_provider()
    path = storage.get_path(doc.original_path)
    page_info = get_page_info(path, page_number)

    pdf_rect = normalized_to_pdf(norm_rect, page_info.width_pt, page_info.height_pt)

    field = SignatureField(
        document_id=document_id,
        page_number=page_number,
        x=pdf_rect.x,
        y=pdf_rect.y,
        width=pdf_rect.width,
        height=pdf_rect.height,
        signer_name=signer_name,
        reason=reason,
        location=location,
    )
    db.add(field)
    db.commit()
    db.refresh(field)

    record_event(
        db,
        AuditEvent.SIGNATURE_FIELD_CREATED,
        document_id=document_id,
        metadata={"page": page_number, "signer_name": signer_name},
    )
    return field


def sign_document(db: Session, document_id: str, signature_field_id: str) -> tuple[Document, dict]:
    from datetime import datetime, timezone

    doc = get_document_or_raise(db, document_id)
    field = db.get(SignatureField, signature_field_id)
    if field is None or field.document_id != document_id:
        raise DocumentValidationError("Signature field not found for this document")

    storage = get_storage_provider()
    input_path = storage.get_path(doc.original_path)

    doc.status = DocumentStatus.SIGNING.value
    db.commit()

    transaction = SigningTransaction(
        document_id=document_id,
        provider=settings.SIGNING_PROVIDER,
        status=SigningTransactionStatus.IN_PROGRESS.value,
    )
    db.add(transaction)
    db.commit()

    record_event(db, AuditEvent.SIGNING_STARTED, document_id=document_id)

    provider = get_signing_provider()
    signed_key = f"signed/{document_id}.pdf"

    tmp_dir = Path(settings.STORAGE_ROOT) / "temp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    output_tmp = tmp_dir / f"{document_id}-signed.pdf"

    try:
        cert_info = provider.get_certificate_info()
        signing_config = SigningConfig(
            placement=SignatureFieldPlacement(
                page_number=field.page_number,
                x=field.x,
                y=field.y,
                width=field.width,
                height=field.height,
            ),
            appearance=SignatureAppearanceConfig(
                signer_name=field.signer_name,
                reason=field.reason,
                location=field.location,
                signing_time=datetime.now(timezone.utc),
                certificate_subject=cert_info.get("subject"),
                is_trusted_certificate=cert_info.get("is_trusted", False),
            ),
            field_name=f"Signature-{field.id[:8]}",
        )

        result = provider.sign_pdf(input_path, str(output_tmp), signing_config)

        storage.save_from_path(signed_key, str(output_tmp))
        signed_digest = sha256_of_file(output_tmp)
        output_tmp.unlink(missing_ok=True)

        doc.signed_path = signed_key
        doc.signed_sha256 = signed_digest
        doc.status = DocumentStatus.SIGNED.value
        doc.signed_at = result.signing_time
        db.commit()
        db.refresh(doc)

        transaction.status = SigningTransactionStatus.COMPLETED.value
        transaction.certificate_subject = result.certificate_subject
        transaction.certificate_issuer = result.certificate_issuer
        transaction.signing_time = result.signing_time
        transaction.provider_transaction_id = result.provider_transaction_id
        db.commit()

        record_event(
            db,
            AuditEvent.SIGNING_COMPLETED,
            document_id=document_id,
            metadata={"provider": provider.name, "field_name": signing_config.field_name},
        )
        return doc, cert_info

    except (SigningProviderError, Exception) as exc:
        doc.status = DocumentStatus.FAILED.value
        db.commit()
        transaction.status = SigningTransactionStatus.FAILED.value
        transaction.error_message = str(exc)
        db.commit()
        record_event(
            db, AuditEvent.SIGNING_FAILED, document_id=document_id, metadata={"error": str(exc)}
        )
        output_tmp.unlink(missing_ok=True)
        raise
