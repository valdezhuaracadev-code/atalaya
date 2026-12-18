import asyncio
import json
import logging
import uuid
from pathlib import Path

import httpx
from fastapi import status

from api.app import app
from api.app import assets
from api.app.auth import Principal, hash_password, require_principal, verify_password
from api.app.main import JsonFormatter
from api.app import phase2
from api.app.phase2_foundations import InMemoryCache, InMemoryRateLimiter
from api.app.rainfall_contract import PronosticoDiezDias
from api.app.raster import inspect_cog
from api.app.rules import Action, Threshold, evaluate_thresholds


def request(path: str) -> httpx.Response:
    async def send() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(send())


def request_method(method: str, path: str, json_body=None) -> httpx.Response:
    async def send() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            if json_body is None:
                return await getattr(client, method)(path)
            return await getattr(client, method)(path, json=json_body)

    return asyncio.run(send())


def test_salud():
    response = request("/salud")

    assert response.status_code == 200
    assert response.json() == {"estado": "ok", "servicio": "api"}


def test_estado():
    response = request("/estado")

    assert response.status_code == 200
    assert response.json() == {
        "estado": "sin dato",
        "motivo": "Conector de fuentes pendiente de configuracion",
        "aviso": "Apoyo a la decision; no es alerta oficial",
    }


def test_openapi_metadata_and_operation_responses():
    response = request("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Atalaya FEN API"
    assert schema["info"]["version"] == "0.1.0"
    assert "/salud" in schema["paths"]
    assert "/estado" in schema["paths"]
    assert "200" in schema["paths"]["/salud"]["get"]["responses"]
    assert "200" in schema["paths"]["/estado"]["get"]["responses"]


def test_fuentes_salud_contract_is_foundational_and_has_no_urls():
    response = request("/fuentes/salud")

    assert response.status_code == 200
    payload = response.json()
    assert "fuentes" in payload
    by_source = {item["fuente"]: item for item in payload["fuentes"]}
    assert by_source["SENAMHI"]["estado"] == "confirmacion_acceso_pendiente"
    assert by_source["CDC-MINSA"]["motivo"] == "Formato pendiente de definicion"
    assert "url" not in payload
    assert all("url" not in item for item in payload["fuentes"])
    assert "integracion" in payload["aviso"].lower()


def test_json_log_formatter():
    record = logging.LogRecord(
        "atalaya",
        logging.INFO,
        __file__,
        1,
        "request completed",
        (),
        None,
    )
    record.http = {
        "method": "GET",
        "path": "/salud",
        "status": 200,
        "duration_ms": 1.0,
    }

    payload = json.loads(JsonFormatter().format(record))

    assert payload["logger"] == "atalaya"
    assert payload["level"] == "INFO"
    assert payload["message"] == "request completed"
    assert payload["http"]["path"] == "/salud"


def test_argon2_password_hash_and_verify():
    password_hash = hash_password("test-only-password")

    assert password_hash != "test-only-password"
    assert verify_password("test-only-password", password_hash)
    assert not verify_password("incorrect", password_hash)


def test_assets_require_database_configuration():
    tenant_id = str(uuid.uuid4())
    app.dependency_overrides[require_principal] = lambda: Principal("test", tenant_id)
    original = assets.SessionLocal
    assets.SessionLocal = None
    try:
        response = request_method("get", f"/clientes/{uuid.uuid4()}/activos")
    finally:
        assets.SessionLocal = original
        app.dependency_overrides.clear()

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json()["detail"] == "Base de datos no configurada"


class FakeScalars:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class FakeSession:
    def __init__(self, cliente):
        self.cliente = cliente
        self.added = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def scalar(self, statement):
        return self.cliente

    def scalars(self, statement):
        return FakeScalars([])

    def add(self, value):
        if value.id is None:
            value.id = uuid.uuid4()
        self.added.append(value)

    def commit(self):
        return None

    def refresh(self, value):
        return None


class FakeSessionLocal:
    def __init__(self, cliente):
        self.cliente = cliente

    def __call__(self):
        return FakeSession(self.cliente)


def test_assets_post_is_tenant_scoped():
    tenant_id = uuid.uuid4()
    cliente_id = uuid.uuid4()
    cliente = assets.Cliente(id=cliente_id, tenant_id=tenant_id, nombre="Cliente test")
    original = assets.SessionLocal
    assets.SessionLocal = FakeSessionLocal(cliente)
    app.dependency_overrides[require_principal] = lambda: Principal("test", str(tenant_id))
    try:
        response = request_method(
            "post",
            f"/clientes/{cliente_id}/activos",
            {"nombre": "Activo test", "tipo": "demo", "longitud": -77.0, "latitud": -12.0},
        )
    finally:
        assets.SessionLocal = original
        app.dependency_overrides.clear()

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["nombre"] == "Activo test"


def test_phase2_source_registry_is_non_contacting_fixture_registry():
    response = request("/fase2/fuentes")

    assert response.status_code == 200
    sources = {source["id"]: source for source in response.json()["sources"]}
    assert sources["lluvia-local-fixture"]["status"] == "fixture_only"
    assert sources["lluvia-local-fixture"]["contacted"] is False
    assert sources["noaa-registry-placeholder"]["status"] == "not_configured"
    assert sources["noaa-registry-placeholder"]["contacted"] is False


def test_phase2_raster_registry_is_explicit_not_configured():
    response = request("/fase2/raster/fuentes")

    assert response.status_code == 200
    sources = {source["id"]: source for source in response.json()["sources"]}
    raster = sources["raster-cog-registry-placeholder"]
    assert raster["status"] == "not_configured"
    assert raster["local_cog_available"] is False
    assert raster["location"] is None


def test_phase2_rainfall_demo_contract_has_ten_days():
    response = request("/fase2/lluvia/demo-10-dias")

    assert response.status_code == 200
    payload = response.json()
    assert payload["origen_datos"] == "fixture_sintetico_no_observado"
    assert len(payload["dias"]) == 10
    PronosticoDiezDias.model_validate(payload)


def test_phase2_noaa_is_explicitly_unavailable_without_config():
    status_response = request("/fase2/noaa/estado")
    data_response = request("/fase2/noaa/datos")

    assert status_response.status_code == 200
    assert status_response.json()["status"] == "not_configured"
    assert status_response.json()["available"] is False
    assert status_response.json()["contacted"] is False
    assert data_response.status_code == 503
    assert data_response.json()["detail"]["status"] == "source_unavailable"


def test_phase2_threshold_data_and_rule_evaluation_are_deterministic():
    thresholds_response = request("/fase2/umbrales")
    assert thresholds_response.status_code == 200

    first = request_method(
        "post",
        "/fase2/reglas/evaluar",
        {"metrics": {"lluvia_acumulada_10_dias_mm": 10000}},
    )
    second = request_method(
        "post",
        "/fase2/reglas/evaluar",
        {"metrics": {"lluvia_acumulada_10_dias_mm": 10000}},
    )

    assert first.status_code == 200
    assert first.json() == second.json()
    assert first.json()["evaluations"][0]["matched"] is True
    assert first.json()["evaluations"][0]["action_id"] == "demo-revisar"


def test_phase2_local_stubs_are_process_local():
    cache = InMemoryCache()
    cache.set("key", {"value": 1}, ttl_seconds=60)
    assert cache.get("key") == {"value": 1}

    limiter = InMemoryRateLimiter()
    assert limiter.allow("client", 1, 60) == (True, 0)
    assert limiter.allow("client", 1, 60) == (False, 0)


def test_phase2_valkey_status_returns_503_when_unavailable(monkeypatch):
    monkeypatch.setenv("VALKEY_URL", "redis://cache:6379/0")
    monkeypatch.setattr(phase2, "ping_valkey", lambda _url: False)

    response = request("/fase2/valkey")

    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "cache_unavailable"


def test_phase2_valkey_status_reports_connected_ping(monkeypatch):
    monkeypatch.setenv("VALKEY_URL", "redis://cache:6379/0")
    monkeypatch.setattr(phase2, "ping_valkey", lambda _url: True)

    response = request("/fase2/valkey")

    assert response.status_code == 200
    assert response.json()["connected"] is True
    assert "fuente de verdad" in response.json()["aviso"]


def test_phase2_rule_engine_skeleton():
    threshold = Threshold(
        id="demo-rule",
        metric="demo_metric",
        operator="gte",
        value=10,
        action_id="demo-action",
    )
    Action(id="demo-action", label="Demo", severity="informativa")
    evaluations = evaluate_thresholds({"demo_metric": 10}, [threshold])

    assert evaluations[0].matched is True
    assert evaluations[0].action_id == "demo-action"


def test_phase2_cog_is_explicit_todo():
    try:
        inspect_cog("https://fixture.invalid/demo.tif")
    except NotImplementedError as error:
        assert "pending" in str(error)
    else:
        raise AssertionError("COG inspection must not pretend to be implemented")


def test_phase2_demo_threshold_fixture_parses():
    fixture_path = Path(__file__).parents[1] / "data" / "phase2" / "umbrales_acciones_demo.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))

    thresholds = [Threshold.model_validate(item) for item in fixture["thresholds"]]
    actions = [Action.model_validate(item) for item in fixture["actions"]]

    assert thresholds[0].action_id == actions[0].id
