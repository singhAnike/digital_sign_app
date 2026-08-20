from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.services.storage.base import StorageProvider
from app.services.storage.local import LocalStorageProvider


@lru_cache
def get_storage_provider() -> StorageProvider:
    if settings.STORAGE_BACKEND == "local":
        return LocalStorageProvider(settings.STORAGE_ROOT)
    if settings.STORAGE_BACKEND == "s3":
        from app.services.storage.s3 import S3StorageProvider

        raise NotImplementedError(
            "STORAGE_BACKEND=s3 is not implemented yet - see app/services/storage/s3.py"
        )
    raise ValueError(f"Unknown STORAGE_BACKEND: {settings.STORAGE_BACKEND}")
