"""Phase 4 integration foundations.

These are intentionally disabled: no providers, credentials, or network calls
are configured here.
"""

from dataclasses import dataclass
from typing import Protocol


class AdapterDisabledError(RuntimeError):
    """Raised when an unconfigured foundation adapter is invoked."""


@dataclass(frozen=True)
class AlertMessage:
    subject: str
    body: str


class AlertAdapter(Protocol):
    enabled: bool

    def send(self, message: AlertMessage) -> None:
        """Send an alert through the adapter."""


class EmailAlertAdapter:
    enabled = False

    def send(self, message: AlertMessage) -> None:
        raise AdapterDisabledError("Email alert adapter is disabled; no provider is configured")


@dataclass(frozen=True)
class TelegramAlertAdapter:
    enabled: bool = False

    def send(self, message: AlertMessage) -> None:
        raise AdapterDisabledError("Telegram alert adapter is disabled; no provider is configured")


@dataclass(frozen=True)
class PdfReportRequest:
    title: str
    content: str


class PdfReportAdapter(Protocol):
    enabled: bool

    def render(self, request: PdfReportRequest) -> bytes:
        """Render a PDF report."""


class DisabledPdfReportAdapter:
    enabled = False

    def render(self, request: PdfReportRequest) -> bytes:
        raise AdapterDisabledError("PDF report adapter is disabled; no renderer is configured")
