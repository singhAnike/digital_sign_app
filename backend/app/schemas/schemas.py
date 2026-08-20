from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    file_size: int
    sha256: str
    signed_sha256: str | None
    page_count: int
    status: str
    created_at: datetime
    updated_at: datetime
    signed_at: datetime | None


class PageInfoOut(BaseModel):
    page_number: int
    width_pt: float
    height_pt: float
    rotation: int


class SignatureFieldCreate(BaseModel):
    """
    Coordinates are sent normalized (top-left origin, [0,1] range) so they
    are independent of whatever zoom level the browser was at. See
    app/utils/coordinates.py for the conversion this gets fed into.
    """

    page_number: int = Field(ge=0)
    norm_x: float = Field(ge=0, le=1)
    norm_y: float = Field(ge=0, le=1)
    norm_width: float = Field(gt=0, le=1)
    norm_height: float = Field(gt=0, le=1)
    signer_name: str = Field(min_length=1, max_length=255)
    reason: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=255)


class SignatureFieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    page_number: int
    x: float
    y: float
    width: float
    height: float
    signer_name: str
    reason: str | None
    location: str | None
    created_at: datetime


class SignRequest(BaseModel):
    signature_field_id: str


class CertificateInfoOut(BaseModel):
    subject: str
    issuer: str
    serial_number: str
    not_valid_before: str
    not_valid_after: str
    is_trusted: bool
    trust_note: str


class SignResultOut(BaseModel):
    document: DocumentOut
    provider: str
    certificate: CertificateInfoOut
    signing_time: datetime


class SignatureVerificationOut(BaseModel):
    field_name: str
    cryptographically_valid: bool
    document_intact: bool
    coverage: str
    certificate_trusted: bool
    certificate_subject: str | None
    certificate_issuer: str | None
    signer_reported_time: datetime | None
    trust_note: str


class VerificationResultOut(BaseModel):
    is_valid_pdf: bool
    signature_count: int
    overall_valid: bool
    signatures: list[SignatureVerificationOut]
    error: str | None = None


class ShareLinkOut(BaseModel):
    token: str
    url: str
    expires_at: datetime


class ErrorResponse(BaseModel):
    detail: str
