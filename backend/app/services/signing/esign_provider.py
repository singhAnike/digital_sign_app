from __future__ import annotations

"""
Placeholder for a future CCA-empanelled Indian eSign provider integration
(eMudhra, Protean/NSDL, C-DAC, or another provider licensed by the
Controller of Certifying Authorities).

This is intentionally NOT implemented in the first version, per the
product requirements: no paid third-party eSign provider is integrated
until explicitly requested. It exists so the rest of the application -
API routes, database models, signature placement UI, verification, and
sharing - never needs to change when that integration happens.

A real implementation would typically:
  1. Collect the signer's Aadhaar/OTP or PKI-token consent through the
     provider's hosted flow (often a redirect, deep link, or widget).
  2. Send the document hash (and, depending on the provider, the full PDF)
     to the provider's eSign API.
  3. Receive back either a fully signed PDF or a detached CMS/PKCS#7
     signature to embed into the PDF using pyhanko.sign.external_signer /
     pyhanko.sign.signers.embed_payload_with_cms.
  4. Populate SigningResult with the provider's transaction ID and the
     certificate details returned by the provider (these come from a
     CCA-licensed CA, so `is_trusted_certificate` would be True once the
     provider's root is included in Adobe's/the OS's trust store, or once
     Adobe Approved Trust List (AATL) inclusion applies).

Enable by setting SIGNING_PROVIDER=esign once implemented.
"""

from app.services.signing.base import SigningConfig, SigningProvider, SigningResult


class ESignProvider(SigningProvider):
    name = "esign"

    def __init__(self, *args, **kwargs):
        raise NotImplementedError(
            "ESignProvider is not implemented yet. Set SIGNING_PROVIDER=local, "
            "or implement this class against a CCA-empanelled eSign API."
        )

    def sign_pdf(
        self, input_pdf: str, output_pdf: str, signing_config: SigningConfig
    ) -> SigningResult:  # pragma: no cover
        raise NotImplementedError

    def get_certificate_info(self) -> dict:  # pragma: no cover
        raise NotImplementedError
