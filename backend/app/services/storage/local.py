from __future__ import annotations

import shutil
from pathlib import Path

from app.services.storage.base import StorageProvider
from app.utils.security import resolve_safe_path


class LocalStorageProvider(StorageProvider):
    """
    Stores files under STORAGE_ROOT/<key>. Keys are always generated
    server-side (see app/services/documents.py) - never derived from
    client-supplied filenames - which combined with `resolve_safe_path`
    rules out path traversal.
    """

    def __init__(self, root: str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        path = resolve_safe_path(self.root, key)
        return path

    def save(self, key: str, data: bytes) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    def save_from_path(self, key: str, local_path: str) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local_path, path)
        return key

    def get_path(self, key: str) -> str:
        path = self._resolve(key)
        if not path.exists():
            raise FileNotFoundError(key)
        return str(path)

    def get_bytes(self, key: str) -> bytes:
        return Path(self.get_path(key)).read_bytes()

    def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            path.unlink()

    def exists(self, key: str) -> bool:
        try:
            return self._resolve(key).exists()
        except ValueError:
            return False
