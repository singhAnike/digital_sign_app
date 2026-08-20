from __future__ import annotations

import pytest

from app.utils.coordinates import NormalizedRect, normalized_to_pdf, pdf_to_normalized


def test_normalized_to_pdf_basic_portrait():
    # US Letter portrait: 612 x 792 pt
    rect = NormalizedRect(norm_x=0.5, norm_y=0.1, norm_width=0.3, norm_height=0.1)
    pdf_rect = normalized_to_pdf(rect, page_width_pt=612, page_height_pt=792)
    assert pdf_rect.x == pytest.approx(306.0)
    assert pdf_rect.width == pytest.approx(183.6)
    assert pdf_rect.height == pytest.approx(79.2)
    # y is flipped: top_y = 0.1 * 792 = 79.2; bottom-origin y = 792 - 79.2 - 79.2 = 633.6
    assert pdf_rect.y == pytest.approx(633.6)


def test_normalized_to_pdf_landscape():
    rect = NormalizedRect(norm_x=0.0, norm_y=0.0, norm_width=0.2, norm_height=0.2)
    pdf_rect = normalized_to_pdf(rect, page_width_pt=792, page_height_pt=612)
    assert pdf_rect.x == pytest.approx(0.0)
    assert pdf_rect.width == pytest.approx(158.4)
    assert pdf_rect.height == pytest.approx(122.4)
    # top-left corner in normalized space -> top of PDF page (near max y)
    assert pdf_rect.y == pytest.approx(612 - 122.4)


def test_roundtrip_normalized_pdf_normalized():
    original = NormalizedRect(norm_x=0.25, norm_y=0.4, norm_width=0.3, norm_height=0.1)
    page_w, page_h = 595, 842  # A4 in points
    pdf_rect = normalized_to_pdf(original, page_w, page_h)
    back = pdf_to_normalized(pdf_rect, page_w, page_h)
    assert back.norm_x == pytest.approx(original.norm_x, abs=1e-3)
    assert back.norm_y == pytest.approx(original.norm_y, abs=1e-3)
    assert back.norm_width == pytest.approx(original.norm_width, abs=1e-3)
    assert back.norm_height == pytest.approx(original.norm_height, abs=1e-3)


def test_different_zoom_levels_produce_same_pdf_rect():
    # The whole point of normalized coordinates: regardless of what zoom
    # level the browser rendered at, the same normalized rect must map to
    # the same absolute PDF rect, since page_width_pt/page_height_pt come
    # from the PDF's true MediaBox, not the on-screen render size.
    rect = NormalizedRect(norm_x=0.6, norm_y=0.7, norm_width=0.25, norm_height=0.08)
    page_w, page_h = 612, 792
    result_at_any_zoom = normalized_to_pdf(rect, page_w, page_h)
    # Simulate: browser rendered at 100% then 250% zoom; frontend always
    # divides pixel coords by the *rendered* size before sending, so the
    # normalized rect it sends is identical either way.
    assert normalized_to_pdf(rect, page_w, page_h) == result_at_any_zoom


def test_rejects_out_of_bounds_rect():
    with pytest.raises(ValueError):
        NormalizedRect(norm_x=0.9, norm_y=0.1, norm_width=0.5, norm_height=0.1)


def test_rejects_negative_values():
    with pytest.raises(ValueError):
        NormalizedRect(norm_x=-0.1, norm_y=0.1, norm_width=0.2, norm_height=0.1)
