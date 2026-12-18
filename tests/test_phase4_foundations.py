from api.app.phase4_foundations import (
    AdapterDisabledError,
    AlertMessage,
    DisabledPdfReportAdapter,
    EmailAlertAdapter,
    TelegramAlertAdapter,
)
import pytest


@pytest.mark.parametrize(
    "adapter",
    [EmailAlertAdapter(), TelegramAlertAdapter(), DisabledPdfReportAdapter()],
)
def test_phase4_adapters_are_disabled(adapter):
    assert adapter.enabled is False


def test_disabled_alert_adapters_do_not_send():
    message = AlertMessage(subject="test", body="test")
    with pytest.raises(AdapterDisabledError):
        EmailAlertAdapter().send(message)
    with pytest.raises(AdapterDisabledError):
        TelegramAlertAdapter().send(message)


def test_disabled_pdf_adapter_does_not_render():
    from api.app.phase4_foundations import PdfReportRequest

    with pytest.raises(AdapterDisabledError):
        DisabledPdfReportAdapter().render(PdfReportRequest(title="test", content="test"))
