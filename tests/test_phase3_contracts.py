import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_phase3_event_schemas_are_valid_json():
    schemas = [
        ROOT / "docs" / "schemas" / "source_alert_event.schema.json",
        ROOT / "docs" / "schemas" / "job_alert_event.schema.json",
    ]

    for path in schemas:
        with path.open(encoding="utf-8") as stream:
            schema = json.load(stream)
        assert schema["type"] == "object"
        assert "required" in schema


def test_phase3_foundations_document_statuses_without_senamhi_url():
    text = (ROOT / "docs" / "FASE3_FUNDACIONES.md").read_text(encoding="utf-8")

    assert "confirmacion_acceso_pendiente" in text
    assert "formato pendiente de definicion" in text.lower()
    assert "SENAMHI" in text
    assert "no incluye\nURLs" in text
