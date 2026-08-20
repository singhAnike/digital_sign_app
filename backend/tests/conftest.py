from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

# Point the app at an isolated temp storage/DB root before importing app.core.config
_TEST_ROOT = Path(tempfile.mkdtemp(prefix="digisign-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_ROOT / 'test.db'}"
os.environ["STORAGE_ROOT"] = str(_TEST_ROOT / "storage")
os.environ["DEV_CERT_PATH"] = str(Path(__file__).resolve().parents[2] / "certificates" / "development-cert.pem")
os.environ["DEV_KEY_PATH"] = str(Path(__file__).resolve().parents[2] / "certificates" / "development-key.pem")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="session", autouse=True)
def _cleanup():
    yield
    shutil.rmtree(_TEST_ROOT, ignore_errors=True)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 72), "Sample Agreement", fontsize=20)
    page.insert_text((72, 120), "Body text for a test contract.", fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def landscape_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=792, height=612)  # landscape letter
    page.insert_text((72, 72), "Landscape Document", fontsize=20)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def multipage_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    for i in range(3):
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 72), f"Page {i + 1}", fontsize=20)
    data = doc.tobytes()
    doc.close()
    return data
