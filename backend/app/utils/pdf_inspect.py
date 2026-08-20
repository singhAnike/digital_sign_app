from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf


class InvalidPdfError(Exception):
    pass


@dataclass(frozen=True)
class PageInfo:
    page_number: int  # 0-indexed
    width_pt: float
    height_pt: float
    rotation: int


def validate_and_open(path: str | Path) -> pymupdf.Document:
    """
    Open a PDF with PyMuPDF, raising InvalidPdfError for anything that isn't
    a well-formed PDF. This is used as a real content check rather than
    trusting the client-supplied filename/extension/MIME type.
    """
    try:
        doc = pymupdf.open(str(path))
    except Exception as exc:  # pymupdf raises various errors for bad files
        raise InvalidPdfError(f"File is not a readable PDF: {exc}") from exc

    if doc.is_encrypted:
        doc.close()
        raise InvalidPdfError("Encrypted/password-protected PDFs are not supported")

    if doc.page_count < 1:
        doc.close()
        raise InvalidPdfError("PDF has no pages")

    return doc


def get_page_count(path: str | Path) -> int:
    with validate_and_open(path) as doc:
        return doc.page_count


def get_page_info(path: str | Path, page_number: int) -> PageInfo:
    with validate_and_open(path) as doc:
        if not (0 <= page_number < doc.page_count):
            raise InvalidPdfError(f"Page {page_number} out of range (0-{doc.page_count - 1})")
        page = doc[page_number]
        rect = page.rect
        return PageInfo(
            page_number=page_number,
            width_pt=rect.width,
            height_pt=rect.height,
            rotation=page.rotation,
        )


def get_all_page_info(path: str | Path) -> list[PageInfo]:
    with validate_and_open(path) as doc:
        infos = []
        for i in range(doc.page_count):
            rect = doc[i].rect
            infos.append(
                PageInfo(
                    page_number=i,
                    width_pt=rect.width,
                    height_pt=rect.height,
                    rotation=doc[i].rotation,
                )
            )
        return infos


def render_page_png(path: str | Path, page_number: int, dpi: int = 150) -> bytes:
    """Render a page to PNG bytes - used as a lightweight preview/fallback viewer."""
    with validate_and_open(path) as doc:
        if not (0 <= page_number < doc.page_count):
            raise InvalidPdfError(f"Page {page_number} out of range (0-{doc.page_count - 1})")
        page = doc[page_number]
        pix = page.get_pixmap(dpi=dpi)
        return pix.tobytes("png")
