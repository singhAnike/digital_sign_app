from __future__ import annotations

import io


def test_upload_valid_pdf(client, sample_pdf_bytes):
    resp = client.post(
        "/api/documents",
        files={"file": ("sample.pdf", io.BytesIO(sample_pdf_bytes), "application/pdf")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "READY_TO_SIGN"
    assert body["page_count"] == 1
    assert len(body["sha256"]) == 64


def test_upload_invalid_file_rejected(client):
    resp = client.post(
        "/api/documents",
        files={"file": ("not-a-pdf.txt", io.BytesIO(b"hello world"), "text/plain")},
    )
    assert resp.status_code == 422


def test_upload_fake_extension_rejected(client):
    # Extension says .pdf but content is not a real PDF - must be rejected
    # by real content validation (PyMuPDF), not just extension checking.
    resp = client.post(
        "/api/documents",
        files={"file": ("fake.pdf", io.BytesIO(b"not actually a pdf"), "application/pdf")},
    )
    assert resp.status_code == 422


def test_upload_oversized_file_rejected(client, monkeypatch):
    import app.services.documents as documents_module

    monkeypatch.setattr(documents_module, "MAX_UPLOAD_BYTES", 100)
    resp = client.post(
        "/api/documents",
        files={"file": ("big.pdf", io.BytesIO(b"%PDF-1.4\n" + b"0" * 1000), "application/pdf")},
    )
    assert resp.status_code == 422
    assert "size" in resp.json()["detail"].lower() or "exceeds" in resp.json()["detail"].lower()


def test_get_nonexistent_document_404(client):
    resp = client.get("/api/documents/does-not-exist")
    assert resp.status_code == 404
