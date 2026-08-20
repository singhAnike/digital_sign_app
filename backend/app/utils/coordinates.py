"""
Coordinate conversion layer.

The frontend renders each PDF page as an image/canvas at some CSS pixel
size that depends on the current zoom level and the device pixel ratio.
The backend, and pyHanko, work in PDF "points" (1/72 inch), with the
origin (0, 0) at the BOTTOM-LEFT of the page - the opposite corner from
typical screen/DOM coordinate systems, which have (0, 0) at the TOP-LEFT.

To make a signature placement independent of whatever zoom level the user
happened to be looking at when they placed it, the frontend never sends
raw pixel coordinates. Instead it sends NORMALIZED coordinates in the
range [0, 1], relative to the rendered page's own width/height:

    norm_x = pixel_x / rendered_page_width_px
    norm_y = pixel_y / rendered_page_height_px   (top-left origin)

The backend then converts those normalized, top-left-origin coordinates
into absolute PDF points with a bottom-left origin, using the page's true
MediaBox size (obtained from PyMuPDF), which is what pyHanko needs.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NormalizedRect:
    """A rectangle in normalized [0, 1] page space, top-left origin (screen-style)."""

    norm_x: float
    norm_y: float
    norm_width: float
    norm_height: float

    def __post_init__(self) -> None:
        for name, value in (
            ("norm_x", self.norm_x),
            ("norm_y", self.norm_y),
            ("norm_width", self.norm_width),
            ("norm_height", self.norm_height),
        ):
            if not (0.0 <= value <= 1.0 + 1e-6):
                raise ValueError(f"{name} must be within [0, 1], got {value}")
        if self.norm_x + self.norm_width > 1.0 + 1e-6:
            raise ValueError("Rectangle extends past the right edge of the page")
        if self.norm_y + self.norm_height > 1.0 + 1e-6:
            raise ValueError("Rectangle extends past the bottom edge of the page")


@dataclass(frozen=True)
class PdfRect:
    """A rectangle in absolute PDF points, bottom-left origin (PDF-native)."""

    x: float
    y: float
    width: float
    height: float

    def as_box(self) -> tuple[float, float, float, float]:
        """Return (x0, y0, x1, y1) as pyHanko / PDF annotation rects expect."""
        return (self.x, self.y, self.x + self.width, self.y + self.height)


def normalized_to_pdf(
    rect: NormalizedRect, page_width_pt: float, page_height_pt: float
) -> PdfRect:
    """Convert a normalized, top-left-origin rectangle to absolute PDF points."""
    x = rect.norm_x * page_width_pt
    width = rect.norm_width * page_width_pt
    height = rect.norm_height * page_height_pt

    # Flip the Y axis: normalized y is measured from the top, PDF y from the bottom.
    top_y_pt = rect.norm_y * page_height_pt
    y = page_height_pt - top_y_pt - height

    return PdfRect(x=round(x, 2), y=round(y, 2), width=round(width, 2), height=round(height, 2))


def pdf_to_normalized(
    rect: PdfRect, page_width_pt: float, page_height_pt: float
) -> NormalizedRect:
    """Inverse of normalized_to_pdf - useful for redrawing a stored field in the UI."""
    norm_x = rect.x / page_width_pt
    norm_width = rect.width / page_width_pt
    norm_height = rect.height / page_height_pt
    top_y_pt = page_height_pt - rect.y - rect.height
    norm_y = top_y_pt / page_height_pt
    return NormalizedRect(
        norm_x=norm_x, norm_y=norm_y, norm_width=norm_width, norm_height=norm_height
    )
