from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import client_ip
from app.db.session import get_db
from app.models.enums import AuditEvent
from app.models.models import Document, SignatureField
from app.schemas.schemas import (
    DocumentOut,
    PageInfoOut,
    SignatureFieldCreate,
    SignatureFieldOut,
)
from app.services.audit import record_event
from app.services.documents import (
    DocumentNotFoundError,
    DocumentValidationError,
    create_signature_field,
    get_document_or_raise,
    get_page_info_for_document,
    ingest_upload,
)
from app.services.storage.factory import get_storage_provider
from app.utils.coordinates import NormalizedRect
from app.utils.pdf_inspect import InvalidPdfError, render_page_png

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(request: Request, file: UploadFile, db: Session = Depends(get_db)):
    try:
        document = ingest_upload(db, file)
    except DocumentValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return document


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, db: Session = Depends(get_db)):
    try:
        return get_document_or_raise(db, document_id)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")


@router.get("/{document_id}/pages/{page_number}", response_model=PageInfoOut)
def get_page(document_id: str, page_number: int, db: Session = Depends(get_db)):
    try:
        info = get_page_info_for_document(db, document_id, page_number)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
    except InvalidPdfError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return PageInfoOut(
        page_number=info.page_number,
        width_pt=info.width_pt,
        height_pt=info.height_pt,
        rotation=info.rotation,
    )


@router.get("/{document_id}/pages/{page_number}/preview.png")
def get_page_preview(document_id: str, page_number: int, db: Session = Depends(get_db)):
    """Lightweight PNG preview of a page - optional fallback if the frontend
    doesn't render the PDF client-side with PDF.js/react-pdf."""
    try:
        doc = get_document_or_raise(db, document_id)
        storage = get_storage_provider()
        path = storage.get_path(doc.original_path)
        png_bytes = render_page_png(path, page_number)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
    except InvalidPdfError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{document_id}/file")
def get_document_file(document_id: str, db: Session = Depends(get_db)):
    """Serves the original PDF bytes for the frontend PDF viewer (PDF.js/react-pdf)."""
    try:
        doc = get_document_or_raise(db, document_id)
        storage = get_storage_provider()
        path = storage.get_path(doc.original_path)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, media_type="application/pdf", filename=doc.original_filename)


@router.post("/{document_id}/signature-fields", response_model=SignatureFieldOut, status_code=201)
def add_signature_field(
    document_id: str, payload: SignatureFieldCreate, db: Session = Depends(get_db)
):
    try:
        norm_rect = NormalizedRect(
            norm_x=payload.norm_x,
            norm_y=payload.norm_y,
            norm_width=payload.norm_width,
            norm_height=payload.norm_height,
        )
        field = create_signature_field(
            db,
            document_id,
            payload.page_number,
            norm_rect,
            payload.signer_name,
            payload.reason,
            payload.location,
        )
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
    except (ValueError, InvalidPdfError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return field


@router.get("/{document_id}/signature-fields", response_model=list[SignatureFieldOut])
def list_signature_fields(document_id: str, db: Session = Depends(get_db)):
    get_document_or_raise_or_404(db, document_id)
    return db.query(SignatureField).filter(SignatureField.document_id == document_id).all()


@router.get("/{document_id}/status", response_model=DocumentOut)
def get_status(document_id: str, db: Session = Depends(get_db)):
    return get_document_or_raise_or_404(db, document_id)


@router.get("/{document_id}/download")
def download_signed(document_id: str, request: Request, db: Session = Depends(get_db)):
    doc = get_document_or_raise_or_404(db, document_id)
    if not doc.signed_path:
        raise HTTPException(status_code=409, detail="Document has not been signed yet")
    storage = get_storage_provider()
    path = storage.get_path(doc.signed_path)
    record_event(
        db,
        AuditEvent.DOCUMENT_DOWNLOADED,
        document_id=document_id,
        ip_address=client_ip(request),
    )
    filename = f"signed-{doc.original_filename}"
    return FileResponse(path, media_type="application/pdf", filename=filename)


def get_document_or_raise_or_404(db: Session, document_id: str) -> Document:
    try:
        return get_document_or_raise(db, document_id)
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail="Document not found")
