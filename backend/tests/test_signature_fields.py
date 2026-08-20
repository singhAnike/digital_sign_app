from __future__ import annotations

import io


def _upload(client, pdf_bytes, name="sample.pdf"):
    resp = client.post(
        "/api/documents", files={"file": (name, io.BytesIO(pdf_bytes), "application/pdf")}
    )
    assert resp.status_code == 201
    return resp.json()


def test_create_signature_field_portrait(client, sample_pdf_bytes):
    doc = _upload(client, sample_pdf_bytes)
    resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 0,
            "norm_x": 0.6,
            "norm_y": 0.8,
            "norm_width": 0.3,
            "norm_height": 0.08,
            "signer_name": "John Smith",
            "reason": "Approval",
            "location": "India",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["document_id"] == doc["id"]
    assert body["signer_name"] == "John Smith"
    assert body["width"] > 0 and body["height"] > 0


def test_create_signature_field_landscape(client, landscape_pdf_bytes):
    doc = _upload(client, landscape_pdf_bytes, "landscape.pdf")
    resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 0,
            "norm_x": 0.1,
            "norm_y": 0.1,
            "norm_width": 0.2,
            "norm_height": 0.1,
            "signer_name": "Jane Doe",
        },
    )
    assert resp.status_code == 201


def test_signature_field_multipage(client, multipage_pdf_bytes):
    doc = _upload(client, multipage_pdf_bytes, "multi.pdf")
    assert doc["page_count"] == 3
    resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 2,
            "norm_x": 0.1,
            "norm_y": 0.1,
            "norm_width": 0.2,
            "norm_height": 0.1,
            "signer_name": "Jane Doe",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["page_number"] == 2


def test_signature_field_out_of_bounds_rejected(client, sample_pdf_bytes):
    doc = _upload(client, sample_pdf_bytes)
    resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 0,
            "norm_x": 0.9,
            "norm_y": 0.9,
            "norm_width": 0.5,
            "norm_height": 0.5,
            "signer_name": "John Smith",
        },
    )
    assert resp.status_code == 422


def test_signature_field_invalid_page_number(client, sample_pdf_bytes):
    doc = _upload(client, sample_pdf_bytes)
    resp = client.post(
        f"/api/documents/{doc['id']}/signature-fields",
        json={
            "page_number": 5,
            "norm_x": 0.1,
            "norm_y": 0.1,
            "norm_width": 0.2,
            "norm_height": 0.1,
            "signer_name": "John Smith",
        },
    )
    assert resp.status_code == 422
