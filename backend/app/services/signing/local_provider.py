from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.text import TextBoxStyle
from pyhanko.sign.fields import SigFieldSpec, VisibleSigSettings
from pyhanko.sign.signers import PdfSignatureMetadata, PdfSigner, SimpleSigner
from pyhanko.stamp import TextStampStyle

from app.services.signing.base import (
    SigningConfig,
    SigningProvider,
    SigningProviderError,
    SigningResult,
)

# A self-signed development certificate can never claim to be a publicly
# trusted CA - this is enforced here, not left to the UI to remember.
DEV_CERT_TRUSTED = False

# pyHanko substitutes these %(...)s placeholders into the visible stamp text.
# %(signer)s, %(ts)s (timestamp) and %(reason)s/%(location)s are built in;
# we also inject our own "valid" / "trust" markers so the appearance matches
# the Acrobat-style layout requested by the product spec, including the
# explicit "not publicly trusted" disclaimer for the dev certificate.
STAMP_TEXT_TEMPLATE = (
    "Digitally signed by %(signer)s\n"
    "Date: %(ts)s\n"
    "Reason: %(reason)s\n"
    "Location: %(location)s\n"
    "%(trust_line)s"
)


class LocalCertificateSigningProvider(SigningProvider):
    """
    Signs PDFs using a locally-held certificate/private key with pyHanko.

    Intended for local development and as the default provider until a
    CCA-empanelled Indian eSign provider (see app/services/signing/esign_provider.py)
    is plugged in via SIGNING_PROVIDER=esign.
    """

    name = "local"

    def __init__(self, cert_path: str, key_path: str, key_passphrase: str | None = None):
        self.cert_path = cert_path
        self.key_path = key_path
        self.key_passphrase = key_passphrase.encode() if key_passphrase else None

        if not Path(cert_path).exists() or not Path(key_path).exists():
            raise SigningProviderError(
                f"Development certificate/key not found at {cert_path} / {key_path}. "
                "Run `python scripts/create_dev_certificate.py` first."
            )

        self._signer = SimpleSigner.load(
            key_file=key_path,
            cert_file=cert_path,
            key_passphrase=self.key_passphrase,
        )
        if self._signer is None:
            raise SigningProviderError("Failed to load development signing certificate/key")

    def get_certificate_info(self) -> dict:
        cert = self._signer.signing_cert
        return {
            "subject": cert.subject.human_friendly,
            "issuer": cert.issuer.human_friendly,
            "serial_number": str(cert.serial_number),
            "not_valid_before": cert.not_valid_before.isoformat(),
            "not_valid_after": cert.not_valid_after.isoformat(),
            "is_trusted": DEV_CERT_TRUSTED,
            "trust_note": (
                "This is a self-signed DEVELOPMENT/TEST certificate. It is NOT "
                "trusted by Adobe Acrobat by default, is NOT an Aadhaar eSign "
                "certificate, and is NOT issued by a CCA-licensed CA."
            ),
        }

    def sign_pdf(self, input_pdf: str, output_pdf: str, signing_config: SigningConfig) -> SigningResult:
        placement = signing_config.placement
        appearance = signing_config.appearance
        cert_info = self.get_certificate_info()

        trust_line = (
            "\u26a0 Development certificate - not publicly trusted"
            if not DEV_CERT_TRUSTED
            else "\u2713 Certificate trusted"
        )

        stamp_style = TextStampStyle(
            stamp_text=STAMP_TEXT_TEMPLATE,
            border_width=1,
            text_box_style=TextBoxStyle(font_size=8),
        )

        box = (
            int(placement.x),
            int(placement.y),
            int(placement.x + placement.width),
            int(placement.y + placement.height),
        )

        field_spec = SigFieldSpec(
            sig_field_name=signing_config.field_name,
            on_page=placement.page_number,
            box=box,
            visible_sig_settings=VisibleSigSettings(
                rotate_with_page=True, scale_with_page_zoom=True, print_signature=True
            ),
        )

        signing_time = appearance.signing_time or datetime.now(timezone.utc)

        signature_meta = PdfSignatureMetadata(
            field_name=signing_config.field_name,
            reason=appearance.reason or "Document approval",
            location=appearance.location or "",
            name=appearance.signer_name,
        )

        try:
            with open(input_pdf, "rb") as inf:
                writer = IncrementalPdfFileWriter(inf)
                pdf_signer = PdfSigner(
                    signature_meta,
                    signer=self._signer,
                    stamp_style=stamp_style,
                    new_field_spec=field_spec,
                )

                Path(output_pdf).parent.mkdir(parents=True, exist_ok=True)
                with open(output_pdf, "wb") as outf:
                    pdf_signer.sign_pdf(
                        writer,
                        output=outf,
                        appearance_text_params={
                            "signer": appearance.signer_name,
                            "reason": appearance.reason or "Document approval",
                            "location": appearance.location or "Not specified",
                            "trust_line": trust_line,
                        },
                    )
        except Exception as exc:  # surfaced to the caller as a signing failure
            raise SigningProviderError(f"pyHanko signing failed: {exc}") from exc

        return SigningResult(
            output_path=output_pdf,
            provider=self.name,
            provider_transaction_id=None,
            certificate_subject=cert_info["subject"],
            certificate_issuer=cert_info["issuer"],
            signing_time=signing_time,
            is_trusted_certificate=DEV_CERT_TRUSTED,
        )
