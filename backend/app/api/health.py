from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "signing_provider": settings.SIGNING_PROVIDER,
        "storage_backend": settings.STORAGE_BACKEND,
    }
