import json
import shutil
import subprocess
import csv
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


def test_phase3_source_registry_and_source_urls_are_not_configured():
    registry = json.loads(
        (ROOT / "data" / "source_status_registry.json").read_text(encoding="utf-8")
    )

    assert registry["sources"]
    # A public probe may record contact; live integration remains distinguishable
    # via status and format/license validation fields.
    assert "http://" not in json.dumps(registry).lower()
    assert "https://" not in json.dumps(registry).lower()

    with (ROOT / "data" / "fuentes.csv").open(encoding="utf-8", newline="") as stream:
        fuentes = list(csv.DictReader(stream))
    assert fuentes
    # Candidate public pages/services may be listed; no row is treated as live
    # merely because a URL responded successfully.
    assert any((row["url"] or "").strip() for row in fuentes)


def test_phase3_contract_schemas_parse():
    for name in [
        "source_status_registry.schema.json",
        "manual_source_import_contract.schema.json",
        "retry_job.schema.json",
    ]:
        path = ROOT / "docs" / "schemas" / name
        schema = json.loads(path.read_text(encoding="utf-8"))
        assert schema["type"] == "object"


def test_phase3_pending_and_available_source_states_are_not_conflated():
    text = (ROOT / "docs" / "FASE3_FUNDACIONES.md").read_text(encoding="utf-8")
    main = (ROOT / "api" / "app" / "main.py").read_text(encoding="utf-8")
    health_section = main.split("def fuentes_salud()", 1)[1]

    for pending_state in (
        "confirmacion_acceso_pendiente",
        "sin_validar",
    ):
        assert pending_state in text

    assert "No se considera integrada una fuente" in text
    assert 'estado="healthy"' not in health_section
    assert 'estado="available"' not in health_section
    assert 'estado="disponible"' not in health_section
    assert "No declara" in text


def test_phase3_contracts_make_no_real_source_live_claim():
    text = (ROOT / "docs" / "FASE3_FUNDACIONES.md").read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    assert "No declara" in text
    assert "datos obtenidos" in text
    assert "disponibilidad externa" in text
    assert "falta validar en ejecucion los contenedores" in normalized
    assert "no se implementan ni se afirman" in normalized


def test_phase3_compose_configuration_is_valid():
    docker = shutil.which("docker")
    if docker is None:
        import pytest

        pytest.skip("Docker CLI unavailable")

    result = subprocess.run(
        [docker, "compose", "-f", str(ROOT / "compose.yaml"), "config", "--quiet"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr or result.stdout
