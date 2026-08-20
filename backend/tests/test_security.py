from __future__ import annotations

import io

import pytest

from app.utils.security import resolve_safe_path, sanitize_filename


def test_sanitize_filename_strips_path_traversal():
    assert sanitize_filename("../../etc/passwd") == "passwd"
    # Backslashes aren't path separators on POSIX (where this app runs), so
    # they're neutralized as ordinary unsafe characters instead - the
    # important property is that no path traversal or separator survives.
    result = sanitize_filename("..\\..\\windows\\system32\\evil.pdf")
    assert "/" not in result and "\\" not in result and ".." not in result
    assert result.endswith("evil.pdf")


def test_sanitize_filename_strips_special_chars():
    result = sanitize_filename("my <script>alert(1)</script>.pdf")
    assert "<" not in result and ">" not in result


def test_resolve_safe_path_blocks_traversal(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()
    with pytest.raises(ValueError):
        resolve_safe_path(root, "../../../etc/passwd")


def test_resolve_safe_path_allows_normal_key(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()
    result = resolve_safe_path(root, "original/abc123.pdf")
    assert str(result).startswith(str(root))


def test_unauthorized_document_access_returns_404(client):
    resp = client.get("/api/documents/nonexistent-id-1234")
    assert resp.status_code == 404
    resp = client.get("/api/documents/nonexistent-id-1234/download")
    assert resp.status_code == 404


def test_invalid_share_token_returns_404(client):
    resp = client.get("/api/shared/not-a-real-token")
    assert resp.status_code == 404


def test_share_link_for_unsigned_document_rejected(client, sample_pdf_bytes):
    resp = client.post(
        "/api/documents", files={"file": ("sample.pdf", io.BytesIO(sample_pdf_bytes), "application/pdf")}
    )
    doc = resp.json()
    share_resp = client.post(f"/api/documents/{doc['id']}/share")
    assert share_resp.status_code == 409


def test_share_link_expired_returns_410(client, sample_pdf_bytes, monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.db.session import SessionLocal
    from app.models.models import ShareLink

    resp = client.post(
        "/api/documents", files={"file": ("sample.pdf", io.BytesIO(sample_pdf_bytes), "application/pdf")}
    )
    doc = resp.json()
    field_resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 0, "norm_x": 0.5, "norm_y": 0.5, "norm_width": 0.3, "norm_height": 0.08,
            "signer_name": "Test",
        },
    )
    field = field_resp.json()
    client.post(f"/api/documents/{doc['id']}/sign", json={"signature_field_id": field["id"]})
    share_resp = client.post(f"/api/documents/{doc['id']}/share")
    token = share_resp.json()["token"]

    # Force the link into the past
    db = SessionLocal()
    link = db.query(ShareLink).filter(ShareLink.token == token).first()
    link.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    db.close()

    resp = client.get(f"/api/shared/{token}")
    assert resp.status_code == 410
