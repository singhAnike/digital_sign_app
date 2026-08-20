from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SignatureAppearanceConfig:
    """Everything needed to render the visible, Acrobat-style signature stamp."""

    signer_name: str
    reason: str | None
    location: str | None
    signing_time: datetime
    certificate_subject: str | None = None
    logo_path: str | None = None
    signature_image_path: str | None = None
    is_trusted_certificate: bool = False


@dataclass(frozen=True)
class SignatureFieldPlacement:
    """Where on the page (in absolute PDF points) the signature should appear."""

    page_number: int  # 0-indexed
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class SigningConfig:
    placement: SignatureFieldPlacement
    appearance: SignatureAppearanceConfig
    field_name: str = "Signature1"


@dataclass(frozen=True)
class SigningResult:
    output_path: str
    provider: str
    provider_transaction_id: str | None
    certificate_subject: str | None
    certificate_issuer: str | None
    signing_time: datetime
    is_trusted_certificate: bool


class SigningProviderError(Exception):
    pass


class SigningProvider(ABC):
    """
    Abstraction over "who actually performs the cryptographic PDF signing".

    LocalCertificateSigningProvider implements this today using a local
    development certificate + pyHanko. A future ESignProvider (eMudhra,
    Protean, C-DAC, or another CCA-empanelled Indian eSign provider) can
    implement the same interface - typically calling an external eSign API
    that returns a signed PDF or a CMS signature to embed - without any
    change to the API layer, database models, or frontend.
    """

    name: str = "base"

    @abstractmethod
    def sign_pdf(
        self,
        input_pdf: str,
        output_pdf: str,
        signing_config: SigningConfig,
    ) -> SigningResult:
        """
        Cryptographically sign `input_pdf`, embedding a visible signature
        appearance built from `signing_config.appearance` at the location
        described by `signing_config.placement`, writing the result to
        `output_pdf`. Must never mutate `input_pdf`.
        """

    @abstractmethod
    def get_certificate_info(self) -> dict:
        """Return non-secret metadata about the signing identity (subject, issuer, trusted)."""
