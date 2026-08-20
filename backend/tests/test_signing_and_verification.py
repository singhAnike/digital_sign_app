from __future__ import annotations

import io

import pymupdf


def _upload_and_place_field(client, pdf_bytes, name="sample.pdf"):
    resp = client.post(
        "/api/documents", files={"file": (name, io.BytesIO(pdf_bytes), "application/pdf")}
    )
    doc = resp.json()
    field_resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 0,
            "norm_x": 0.55,
            "norm_y": 0.85,
            "norm_width": 0.35,
            "norm_height": 0.08,
            "signer_name": "John Smith",
            "reason": "Document approval",
            "location": "India",
        },
    )
    return doc, field_resp.json()


def test_full_sign_flow(client, sample_pdf_bytes):
    doc, field = _upload_and_place_field(client, sample_pdf_bytes)

    resp = client.post(
        f"/api/documents/{doc['id']}/sign", json={"signature_field_id": field["id"]}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["document"]["status"] == "SIGNED"
    assert body["certificate"]["is_trusted"] is False
    assert "DEVELOPMENT" in body["certificate"]["trust_note"].upper() or "development" in body["certificate"]["trust_note"]

    # Original document must remain unchanged
    status_resp = client.get(f"/api/documents/{doc['id']}/status")
    assert status_resp.json()["sha256"] == doc["sha256"]

    # Download the signed PDF and confirm it's a real, well-formed PDF
    dl = client.get(f"/api/documents/{doc['id']}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    signed_bytes = dl.content
    signed_doc = pymupdf.open(stream=signed_bytes, filetype="pdf")
    assert signed_doc.page_count == 1


def test_signed_pdf_verifies_as_valid(client, sample_pdf_bytes):
    doc, field = _upload_and_place_field(client, sample_pdf_bytes)
    client.post(f"/api/documents/{doc['id']}/sign", json={"signature_field_id": field["id"]})

    verify_resp = client.get(f"/api/documents/{doc['id']}/verify")
    assert verify_resp.status_code == 200
    result = verify_resp.json()
    assert result["signature_count"] == 1
    assert result["overall_valid"] is True
    sig = result["signatures"][0]
    assert sig["cryptographically_valid"] is True
    assert sig["document_intact"] is True
    assert sig["certificate_trusted"] is False  # dev cert must never show as trusted


def test_verify_endpoint_detects_modified_pdf(client, sample_pdf_bytes):
    doc, field = _upload_and_place_field(client, sample_pdf_bytes)
    client.post(f"/api/documents/{doc['id']}/sign", json={"signature_field_id": field["id"]})
    dl = client.get(f"/api/documents/{doc['id']}/download")

    # Tamper with the signed PDF after download
    tampered = pymupdf.open(stream=dl.content, filetype="pdf")
    tampered[0].insert_text((72, 300), "TAMPERED", fontsize=14)
    tampered_bytes = tampered.tobytes(incremental=False)

    verify_resp = client.post(
        "/api/documents/verify",
        files={"file": ("tampered.pdf", io.BytesIO(tampered_bytes), "application/pdf")},
    )
    assert verify_resp.status_code == 200
    result = verify_resp.json()
    assert result["signature_count"] == 1
    assert result["overall_valid"] is False
    assert result["signatures"][0]["document_intact"] is False


def test_verify_unsigned_pdf_reports_zero_signatures(client, sample_pdf_bytes):
    resp = client.post(
        "/api/documents/verify",
        files={"file": ("unsigned.pdf", io.BytesIO(sample_pdf_bytes), "application/pdf")},
    )
    assert resp.status_code == 200
    result = resp.json()
    assert result["signature_count"] == 0
    assert result["overall_valid"] is False


def test_verify_invalid_pdf_reports_error(client):
    resp = client.post(
        "/api/documents/verify",
        files={"file": ("bad.pdf", io.BytesIO(b"not a real pdf"), "application/pdf")},
    )
    assert resp.status_code == 200
    result = resp.json()
    assert result["is_valid_pdf"] is False
    assert result["error"] is not None


def test_sign_with_wrong_field_id_rejected(client, sample_pdf_bytes):
    resp = client.post(
        "/api/documents", files={"file": ("sample.pdf", io.BytesIO(sample_pdf_bytes), "application/pdf")}
    )
    doc = resp.json()
    resp = client.post(f"/api/documents/{doc['id']}/sign", json={"signature_field_id": "bogus-id"})
    assert resp.status_code == 422
