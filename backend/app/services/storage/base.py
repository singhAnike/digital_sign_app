from __future__ import annotations

from abc import ABC, abstractmethod


class StorageProvider(ABC):
    """
    Storage abstraction so the rest of the app never touches the filesystem
    (or S3) directly. `key` is an internal, opaque identifier
    (e.g. "original/<uuid>.pdf") - never a client-controlled path.
    """

    @abstractmethod
    def save(self, key: str, data: bytes) -> str:
        """Persist `data` under `key`. Returns the internal key (or storage URI)."""

    @abstractmethod
    def save_from_path(self, key: str, local_path: str) -> str:
        """Persist the file at `local_path` under `key`."""

    @abstractmethod
    def get_path(self, key: str) -> str:
        """
        Return a local filesystem path that can be opened for `key`.
        For remote backends (S3) this may download to a secure temp file.
        """

    @abstractmethod
    def get_bytes(self, key: str) -> bytes:
        ...

    @abstractmethod
    def delete(self, key: str) -> None:
        ...

    @abstractmethod
    def exists(self, key: str) -> bool:
        ...
