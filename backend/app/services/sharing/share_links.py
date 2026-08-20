from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import ShareLink
from app.utils.security import generate_share_token


class ShareLinkExpiredError(Exception):
    pass


class ShareLinkNotFoundError(Exception):
    pass


def create_share_link(db: Session, document_id: str) -> ShareLink:
    link = ShareLink(
        document_id=document_id,
        token=generate_share_token(),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.SHARE_LINK_EXPIRY_HOURS),
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def resolve_share_link(db: Session, token: str) -> ShareLink:
    link = db.query(ShareLink).filter(ShareLink.token == token).first()
    if link is None or link.revoked:
        raise ShareLinkNotFoundError()

    expires_at = link.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise ShareLinkExpiredError()
    return link


def build_share_url(token: str) -> str:
    return f"{settings.SHARE_LINK_BASE_URL}/{token}"
