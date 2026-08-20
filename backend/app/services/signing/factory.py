from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.services.signing.base import SigningProvider


@lru_cache
def get_signing_provider() -> SigningProvider:
    if settings.SIGNING_PROVIDER == "local":
        from app.services.signing.local_provider import LocalCertificateSigningProvider

        return LocalCertificateSigningProvider(
            cert_path=settings.DEV_CERT_PATH,
            key_path=settings.DEV_KEY_PATH,
            key_passphrase=settings.DEV_KEY_PASSPHRASE,
        )
    if settings.SIGNING_PROVIDER == "esign":
        from app.services.signing.esign_provider import ESignProvider

        return ESignProvider()
    raise ValueError(f"Unknown SIGNING_PROVIDER: {settings.SIGNING_PROVIDER}")
