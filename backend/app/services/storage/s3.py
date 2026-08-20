from __future__ import annotations

"""
Production-ready placeholder for an S3/MinIO-backed StorageProvider.

Not wired up or exercised yet - `STORAGE_BACKEND=local` is the only
supported value today. This class documents the intended shape so that
switching backends later does not require touching any calling code,
since everything goes through the `StorageProvider` interface.

To implement: use boto3's S3 client, uploading/downloading through
`get_storage_provider()` in app/services/storage/factory.py. Remote reads
via `get_path()` should stream to a NamedTemporaryFile under
STORAGE_ROOT/temp and return that path, since pyHanko and PyMuPDF need a
real filesystem path (or a seekable file-like object) to operate on.
"""

from app.services.storage.base import StorageProvider


class S3StorageProvider(StorageProvider):
    def __init__(self, bucket: str, prefix: str = "", **boto3_client_kwargs):
        raise NotImplementedError(
            "S3StorageProvider is a placeholder for future production deployment. "
            "Implement using boto3's S3 client; see module docstring."
        )

    def save(self, key: str, data: bytes) -> str:  # pragma: no cover
        raise NotImplementedError

    def save_from_path(self, key: str, local_path: str) -> str:  # pragma: no cover
        raise NotImplementedError

    def get_path(self, key: str) -> str:  # pragma: no cover
        raise NotImplementedError

    def get_bytes(self, key: str) -> bytes:  # pragma: no cover
        raise NotImplementedError

    def delete(self, key: str) -> None:  # pragma: no cover
        raise NotImplementedError

    def exists(self, key: str) -> bool:  # pragma: no cover
        raise NotImplementedError
