from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext


@dataclass
class SignatureVerificationResult:
    field_name: str
    cryptographically_valid: bool  # signature math checks out AND content is intact
    document_intact: bool
    coverage: str  # e.g. "ENTIRE_FILE", "ENTIRE_REVISION"
    certificate_trusted: bool
    certificate_subject: str | None
    certificate_issuer: str | None
    signer_reported_time: datetime | None
    trust_note: str


@dataclass
class DocumentVerificationResult:
    is_valid_pdf: bool
    signature_count: int
    signatures: list[SignatureVerificationResult] = field(default_factory=list)
    error: str | None = None

    @property
    def overall_valid(self) -> bool:
        return self.signature_count > 0 and all(
            s.cryptographically_valid and s.document_intact for s in self.signatures
        )


def _build_validation_context(trust_dev_cert: bool, dev_cert_der=None) -> ValidationContext:
    """
    By default we validate against an EMPTY trust root list, so a
    self-signed development certificate correctly comes back as
    "not trusted" - exactly as it would in Adobe Acrobat with no custom
    trust configured. Set trust_dev_cert=True only for local
    testing/demo purposes where you explicitly want to treat the dev
    certificate as a trust anchor.
    """
    trust_roots = [dev_cert_der] if (trust_dev_cert and dev_cert_der is not None) else []
    return ValidationContext(trust_roots=trust_roots, allow_fetching=False, revocation_mode="soft-fail")


def verify_pdf_signatures(
    pdf_path: str, trust_dev_cert: bool = False, dev_cert_der=None
) -> DocumentVerificationResult:
    try:
        with open(pdf_path, "rb") as f:
            reader = PdfFileReader(f)
            embedded_sigs = list(reader.embedded_regular_signatures)

            if not embedded_sigs:
                return DocumentVerificationResult(
                    is_valid_pdf=True, signature_count=0, signatures=[]
                )

            vc = _build_validation_context(trust_dev_cert, dev_cert_der)
            results: list[SignatureVerificationResult] = []

            for sig in embedded_sigs:
                status = validate_pdf_signature(sig, signer_validation_context=vc)

                subject = None
                issuer = None
                if status.signing_cert is not None:
                    subject = status.signing_cert.subject.human_friendly
                    issuer = status.signing_cert.issuer.human_friendly

                trusted = bool(getattr(status, "trusted", False))
                trust_note = (
                    "Certificate chain is trusted under the current validation context."
                    if trusted
                    else "Signature is cryptographically valid, but the certificate is NOT "
                    "in a trusted chain (expected for a self-signed development certificate)."
                )

                results.append(
                    SignatureVerificationResult(
                        field_name=sig.field_name,
                        cryptographically_valid=bool(status.intact and status.valid),
                        document_intact=bool(status.intact),
                        coverage=status.coverage.name if status.coverage else "UNKNOWN",
                        certificate_trusted=trusted,
                        certificate_subject=subject,
                        certificate_issuer=issuer,
                        signer_reported_time=status.signer_reported_dt,
                        trust_note=trust_note,
                    )
                )

            return DocumentVerificationResult(
                is_valid_pdf=True, signature_count=len(results), signatures=results
            )
    except Exception as exc:
        return DocumentVerificationResult(
            is_valid_pdf=False, signature_count=0, signatures=[], error=str(exc)
        )
