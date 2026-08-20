from __future__ import annotations

"""
Placeholder notification interfaces.

Not wired to any paid provider in this first version, per the product
requirements. The share-link flow (see share_links.py) is fully
functional today; these classes give the API layer a stable interface to
call once a real email/WhatsApp integration is added, without needing to
change any calling code.
"""

from abc import ABC, abstractmethod


class EmailService(ABC):
    @abstractmethod
    def send_document(self, to_email: str, share_url: str, document_name: str) -> None:
        """Send an email containing (a link to) the signed document."""


class WhatsAppService(ABC):
    @abstractmethod
    def send_document(self, to_phone_number: str, share_url: str, document_name: str) -> None:
        """Send a WhatsApp message containing a link to the signed document."""


class NoopEmailService(EmailService):
    """Default no-op implementation: logs instead of sending. Swap for a real
    provider (SES, SendGrid, Postmark, ...) later behind this same interface."""

    def send_document(self, to_email: str, share_url: str, document_name: str) -> None:
        print(f"[NoopEmailService] Would email {to_email}: '{document_name}' -> {share_url}")


class NoopWhatsAppService(WhatsAppService):
    """Default no-op implementation. Swap for the WhatsApp Business API later."""

    def send_document(self, to_phone_number: str, share_url: str, document_name: str) -> None:
        print(
            f"[NoopWhatsAppService] Would WhatsApp {to_phone_number}: "
            f"'{document_name}' -> {share_url}"
        )
