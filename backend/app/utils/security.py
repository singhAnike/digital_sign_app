from __future__ import annotations

import hashlib
import re
import secrets
import unicodedata
from pathlib import Path

_SAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """
    Strip directory components and any character that could be used for
    path traversal or shell/HTML injection. Keeps the file extension.
    """
    # Drop any path component the client may have sent.
    name = Path(filename).name
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    name = _SAFE_CHARS.sub("_", name).strip("._") or "file"
    return name[:200]


def sha256_of_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate_share_token() -> str:
    """Cryptographically random, URL-safe, non-guessable token."""
    return secrets.token_urlsafe(32)


def resolve_safe_path(root: str | Path, *parts: str) -> Path:
    """
    Join `parts` onto `root` and guarantee the result stays inside `root`.
    Raises ValueError on any attempted path traversal.
    """
    root_path = Path(root).resolve()
    candidate = (root_path / Path(*parts)).resolve()
    if root_path not in candidate.parents and candidate != root_path:
        raise ValueError("Path traversal detected")
    return candidate
