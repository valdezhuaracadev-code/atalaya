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


def test_phase1_sigrid_demo_is_explicitly_synthetic():
    response = request("/fase1/sigrid/demo")

    assert response.status_code == 200
    payload = response.json()
    assert payload["type"] == "FeatureCollection"
    assert payload["is_demo"] is True
    assert "no es una fuente oficial" in payload["aviso"]
    assert payload["features"]
    assert all(feature["properties"]["geographic_claim"] is False for feature in payload["features"])
    assert all(feature["properties"]["demo"] is True for feature in payload["features"])


def test_data_dir_honors_env_override(monkeypatch, tmp_path):
    from api.app.rutas_datos import directorio_datos

    monkeypatch.setenv("ATALAYA_DATA_DIR", str(tmp_path))

    assert directorio_datos("phase2") == tmp_path / "phase2"


def test_phase2_real_rain_requires_snapshot(monkeypatch, tmp_path):
    monkeypatch.setattr(phase2, "DATA_DIR", tmp_path)

    response = request("/fase2/lluvia/real")

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "sin_snapshot"


def test_phase2_real_rain_serves_snapshot_with_provenance(monkeypatch, tmp_path):
    monkeypatch.setattr(phase2, "DATA_DIR", tmp_path)
    (tmp_path / "real").mkdir()
    dias = [
        {"fecha": f"2026-01-{day:02d}", "valor_mm": 0.0, "estado": "modelo"}
        for day in range(1, 11)
    ]
    snapshot = {
        "procedencia": {
            "fuente": "Open-Meteo",
            "url_consulta": "https://api.open-meteo.com/v1/forecast",
            "consultado_en": "2026-12-18T00:00:00+00:00",
            "latitud": -12.05,
            "longitud": -77.05,
            "lugar": "Lima, Perú",
            "zona_horaria": "America/Lima",
            "licencia": "CC BY 4.0 (Open-Meteo); requiere atribución a Open-Meteo.com",
            "oficial": False,
        },
        "pronostico": {
            "contrato": "lluvia-10-dias/v1",
            "fuente": "open-meteo",
            "origen_datos": "modelo_meteorologico_internacional_no_oficial",
            "aviso": "Modelo internacional; no es dato oficial ni alerta.",
            "dias": dias,
        },
    }
    (tmp_path / "real" / "open_meteo_lluvia.json").write_text(
        json.dumps(snapshot), encoding="utf-8"
    )

    response = request("/fase2/lluvia/real")

    assert response.status_code == 200
    payload = response.json()
    assert payload["procedencia"]["oficial"] is False
    assert payload["procedencia"]["lugar"] == "Lima, Perú"
    assert "CC BY 4.0" in payload["procedencia"]["licencia"]
    assert len(payload["pronostico"]["dias"]) == 10


def open_meteo_payload() -> dict:
    return {
        "latitude": -5.194,
        "longitude": -80.632,
        "timezone": "America/Lima",
        "daily": {
            "time": [f"2026-12-{day:02d}" for day in range(18, 28)],
            "precipitation_sum": [0.2] * 10,
        },
    }


def test_phase2_rain_point_uses_open_meteo_with_provenance(monkeypatch):
    monkeypatch.setattr(phase2, "lluvia_cache", InMemoryCache())
    monkeypatch.setattr(phase2, "consultar_open_meteo", lambda lat, lon: open_meteo_payload())

    response = request("/fase2/lluvia/punto?lat=-5.194&lon=-80.632")

    assert response.status_code == 200
    payload = response.json()
    assert payload["procedencia"]["fuente"] == "Open-Meteo"
    assert payload["procedencia"]["oficial"] is False
    assert payload["procedencia"]["lugar"] is None
    assert payload["pronostico"]["origen_datos"] == (
        "modelo_meteorologico_internacional_no_oficial"
    )
    assert len(payload["pronostico"]["dias"]) == 10


def test_phase2_rain_point_geocodes_place(monkeypatch):
    monkeypatch.setattr(phase2, "lluvia_cache", InMemoryCache())
    monkeypatch.setattr(
        phase2,
        "geocodificar",
        lambda nombre: {"lat": -5.194, "lon": -80.632, "lugar": "Piura, Perú"},
    )
    monkeypatch.setattr(phase2, "consultar_open_meteo", lambda lat, lon: open_meteo_payload())

    response = request("/fase2/lluvia/punto?q=Piura")

    assert response.status_code == 200
    assert response.json()["procedencia"]["lugar"] == "Piura, Perú"


def test_phase2_rain_point_without_geocoding_result(monkeypatch):
    monkeypatch.setattr(phase2, "geocodificar", lambda nombre: None)

    response = request("/fase2/lluvia/punto?q=Atlantis")

    assert response.status_code == 404
    assert response.json()["detail"]["reason"] == "sin_resultado"


def test_phase2_rain_point_reports_upstream_failure(monkeypatch):
    monkeypatch.setattr(phase2, "lluvia_cache", InMemoryCache())

    def falla(lat, lon):
        raise OSError("sin red")

    monkeypatch.setattr(phase2, "consultar_open_meteo", falla)

    response = request("/fase2/lluvia/punto?lat=0&lon=0")

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "fuente_no_disponible"


def test_phase2_rain_point_requires_coordinates_or_query():
    response = request("/fase2/lluvia/punto")

    assert response.status_code == 422
    assert response.json()["detail"]["reason"] == "parametros_incompletos"


def test_phase2_satellite_water_mask_serves_stored_geojson(monkeypatch, tmp_path):
    monkeypatch.setattr(phase2, "DATA_DIR", tmp_path)
    (tmp_path / "real").mkdir()
    mascara = {
        "procedencia": {
            "fuente": "Sentinel-1 RTC (ESA/Copernicus; procesado por ASF/NASA)",
            "oficial": False,
            "aviso": "Máscara experimental de agua; no es una alerta.",
        },
        "geometria": {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"clase": "agua_probable"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[-80.6, -5.2], [-80.5, -5.2], [-80.5, -5.1], [-80.6, -5.2]]],
                    },
                }
            ],
        },
    }
    (tmp_path / "real" / "sentinel1_agua_piura.geojson").write_text(
        json.dumps(mascara), encoding="utf-8"
    )

    response = request("/fase2/satelite/sentinel1/agua")

    assert response.status_code == 200
    payload = response.json()
    assert payload["procedencia"]["oficial"] is False
    assert len(payload["geometria"]["features"]) == 1


def test_phase2_satellite_water_mask_requires_file(monkeypatch, tmp_path):
    monkeypatch.setattr(phase2, "DATA_DIR", tmp_path)

    response = request("/fase2/satelite/sentinel1/agua")

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "sin_mascara"


def test_open_meteo_geocoding_labels_peru_place(monkeypatch):
    from api.app import open_meteo

    monkeypatch.setattr(
        open_meteo,
        "_get_json",
        lambda url: {
            "results": [
                {
                    "name": "Piura",
                    "admin1": "Piura",
                    "admin2": "Piura",
                    "latitude": -5.194,
                    "longitude": -80.632,
                    "country_code": "PE",
                }
            ]
        },
    )

    assert open_meteo.geocodificar("Piura") == {
        "lat": -5.194,
        "lon": -80.632,
        "lugar": "Piura, Perú",
    }


def test_open_meteo_geocoding_ignores_foreign_results(monkeypatch):
    from api.app import open_meteo

    monkeypatch.setattr(
        open_meteo,
        "_get_json",
        lambda url: {
            "results": [
                {"name": "Piura", "country_code": "EC", "latitude": 0, "longitude": 0}
            ]
        },
    )

    assert open_meteo.geocodificar("Piura") is None


def test_open_meteo_geocoding_shortens_administrative_labels(monkeypatch):
    from api.app import open_meteo

    monkeypatch.setattr(
        open_meteo,
        "_get_json",
        lambda url: {
            "results": [
                {
                    "name": "Sullana",
                    "admin1": "Departamento de Piura",
                    "admin2": "Provincia de Sullana",
                    "latitude": -4.9,
                    "longitude": -80.68,
                    "country_code": "PE",
                }
            ]
        },
    )

    assert open_meteo.geocodificar("Sullana") == {
        "lat": -4.9,
        "lon": -80.68,
        "lugar": "Sullana, Piura, Perú",
    }


def test_phase1_senamhi_avisos_aggregates_families(monkeypatch):
    from api.app import phase1

    monkeypatch.setattr(phase1, "cache_avisos", InMemoryCache())

    def familia_ok(familia):
        return {
            "id": familia["id"],
            "titulo": familia["titulo"],
            "url_consulta": phase1.url_wfs(familia["type_name"]),
            "estado": "ok",
            "total": 1,
            "niveles": {"AMARILLO": 1},
            "avisos": [
                {
                    "id": "a-1",
                    "nivel": "AMARILLO",
                    "titulo": "Aviso demo",
                    "ubicacion": "EST · DIST · DEP",
                    "detalle": "Peligro demo",
                    "recomendacion": "Recomendación demo",
                    "fecha": "2026-12-18T11:00:00Z",
                    "departamento": "LIMA",
                    "provincia": "LIMA",
                    "distrito": "LIMA",
                    "geometry": {"type": "Point", "coordinates": [-75.0, -9.0]},
                }
            ],
        }

    monkeypatch.setattr(phase1, "_descargar_familia", familia_ok)

    response = request("/fase1/senamhi/avisos")

    assert response.status_code == 200
    payload = response.json()
    assert payload["procedencia"]["oficial"] is True
    assert payload["procedencia"]["fuente"] == "SENAMHI"
    assert len(payload["familias"]) == len(phase1.FAMILIAS)
    assert all(familia["estado"] == "ok" for familia in payload["familias"])
    assert payload["familias"][0]["avisos"][0]["titulo"] == "Aviso demo"


def test_phase1_senamhi_normalizes_levels_and_department():
    from api.app.phase1 import _normalizar_aviso

    quebrada = _normalizar_aviso(
        {
            "id": "q-1",
            "geometry": {"type": "MultiPolygon", "coordinates": []},
            "properties": {
                "gid": 7,
                "nivel": "Nivel 3",
                "nombdep": "PIURA",
                "nombprov": "AYABACA",
                "nombdist": "SICCHEZ",
                "descripcion": "Posible activación.",
                "recomendacion": "Evitar zonas expuestas.",
                "fecha": "2026-12-17Z",
            },
        },
        "Aviso de activación de quebradas",
    )
    assert quebrada["nivel"] == "Nivel 3"
    assert quebrada["departamento"] == "PIURA"
    assert quebrada["provincia"] == "AYABACA"
    assert quebrada["distrito"] == "SICCHEZ"
    assert quebrada["ubicacion"] == "SICCHEZ · AYABACA · PIURA"

    numerica = _normalizar_aviso(
        {"properties": {"nivel": 4}}, "Familia"
    )
    assert numerica["nivel"] == "Nivel 4"

    color = _normalizar_aviso(
        {"properties": {"nivel": 1, "color_text": "AMARILLO"}}, "Familia"
    )
    assert color["nivel"] == "AMARILLO"


def test_phase1_senamhi_avisos_reports_family_failure_without_hiding_others(monkeypatch):
    from api.app import phase1

    monkeypatch.setattr(phase1, "cache_avisos", InMemoryCache())

    def fallar(familia):
        raise OSError("sin red")

    monkeypatch.setattr(phase1, "_descargar_familia", fallar)

    response = request("/fase1/senamhi/avisos")

    assert response.status_code == 200
    payload = response.json()
    assert all(familia["estado"] == "error" for familia in payload["familias"])
    assert all(familia["total"] == 0 for familia in payload["familias"])


def _familias_senamhi_para_infografia():
    from api.app import phase1

    def aviso(ident, nivel, dep, prov, dist, titulo, detalle, recomendacion):
        return {
            "id": ident,
            "nivel": nivel,
            "titulo": titulo,
            "ubicacion": " · ".join(parte for parte in (dist, prov, dep) if parte),
            "detalle": detalle,
            "recomendacion": recomendacion,
            "fecha": "2026-12-17Z",
            "departamento": dep,
            "provincia": prov,
            "distrito": dist,
            "geometry": {"type": "MultiPolygon", "coordinates": []},
        }

    datos = {
        "hidro": [
            aviso(
                "h-1",
                "AMARILLO",
                "HUANUCO",
                "PUERTO INCA",
                "PUERTO INCA",
                "INCREMENTO DEL NIVEL DEL RÍO PACHITEA",
                "Probables condiciones en el río.",
                "Evitar actividades cercanas al río.",
            )
        ],
        "prono_quebradas": [
            aviso(
                "p-1",
                "Nivel 2",
                "",
                "",
                "",
                "Pronóstico de lluvia 24 h · posible activación de quebradas",
                "Ante el pronóstico de lluvias es probable la activación de quebradas.",
                "Estar atentos a la información oficial.",
            )
        ],
        "activacion_quebradas": [
            aviso(
                "q-1",
                "Nivel 4",
                "PIURA",
                "AYABACA",
                "SICCHEZ",
                "Aviso de activación de quebradas",
                "Ante el pronóstico de lluvias es probable la activación de quebradas.",
                "Revisar procedimientos de emergencia.",
            ),
            aviso(
                "q-2",
                "Nivel 3",
                "ANCASH",
                "HUARAZ",
                "HUARAZ",
                "Aviso de activación de quebradas",
                "Ante el pronóstico de lluvias es probable la activación de quebradas.",
                "Revisar procedimientos de emergencia.",
            ),
        ],
        "meteo": [
            aviso(
                "m-1",
                "Nivel 3",
                "LIMA",
                "LIMA",
                "LIMA",
                "Aviso meteorológico por altas temperaturas",
                "Calor intenso en la costa.",
                "Hidratarse y evitar exposición al sol.",
            ),
            aviso(
                "m-2",
                "Nivel 2",
                "PUNO",
                "PUNO",
                "PUNO",
                "Aviso meteorológico por heladas",
                "Descenso de temperatura en la sierra.",
                "Abrigarse y proteger cultivos.",
            ),
        ],
    }
    familias = []
    for familia in phase1.FAMILIAS:
        avisos = datos.get(familia["id"], [])
        familias.append(
            {
                "id": familia["id"],
                "titulo": familia["titulo"],
                "url_consulta": phase1.url_wfs(familia["type_name"]),
                "estado": "ok",
                "total": len(avisos),
                "niveles": {},
                "avisos": avisos,
            }
        )
    return familias


def test_phase1_infografia_opciones_agrupa_temas_y_ambitos(monkeypatch):
    from api.app import phase1
    from api.app.infografia import construir_opciones

    monkeypatch.setattr(phase1, "cache_avisos", InMemoryCache())
    familias = _familias_senamhi_para_infografia()
    monkeypatch.setattr(
        phase1,
        "_descargar_familia",
        lambda familia: next(item for item in familias if item["id"] == familia["id"]),
    )

    response = request("/fase1/senamhi/infografia/opciones")

    assert response.status_code == 200
    payload = response.json()
    assert payload["procedencia"]["fuente"] == "SENAMHI"
    assert payload["procedencia"]["oficial"] is True
    assert set(payload) == {"procedencia", "temas", "ambitos", "sugerido"}
    temas = {tema["id"]: tema for tema in payload["temas"]}
    assert temas["todos"]["total"] == 6
    assert temas["lluvia"]["total"] == 3
    assert temas["lluvia"]["max_rango"] == 4
    assert temas["rios"]["total"] == 1
    assert temas["calor"]["total"] == 1
    assert temas["heladas"]["total"] == 1
    assert temas["viento"]["total"] == 0
    assert payload["sugerido"] == {"tema": "lluvia", "ambito": "nacional"}
    ambitos = {ambito["id"]: ambito for ambito in payload["ambitos"]}
    assert ambitos["nacional"]["total"] == 6
    assert ambitos["PIURA"]["etiqueta"] == "Piura"
    assert ambitos["HUANUCO"]["etiqueta"] == "Huánuco"

    opciones = construir_opciones(
        {
            "procedencia": {"fuente": "SENAMHI", "oficial": True, "consultado_en": "2026-12-18T12:00:00+00:00"},
            "familias": familias,
        }
    )
    assert opciones["sugerido"]["tema"] == "lluvia"


def test_phase1_infografia_resumen_filtra_por_tema_y_ambito():
    from api.app.infografia import construir_resumen, rango_nivel, tema_de_aviso

    datos = {
        "procedencia": {
            "fuente": "SENAMHI",
            "oficial": True,
            "consultado_en": "2026-12-18T15:00:00+00:00",
        },
        "familias": _familias_senamhi_para_infografia(),
    }

    nacional = construir_resumen(datos, "lluvia", "nacional")
    assert nacional["total"] == 3
    assert nacional["max_rango"] == 4
    assert [nivel["rango"] for nivel in nacional["niveles"]] == [4, 3, 2]
    assert [nivel["cantidad"] for nivel in nacional["niveles"]] == [1, 1, 1]
    assert nacional["niveles"][0]["lugares_resumen"] == "Piura"
    assert "Varias zonas del país" in nacional["niveles"][2]["lugares_resumen"]
    assert nacional["regiones"] == 2
    assert nacional["sin_departamento"] == 1
    assert nacional["recomendaciones"][0] == "Revisar procedimientos de emergencia."
    assert "Estar atentos a la información oficial." in nacional["recomendaciones"]
    assert len(nacional["avisos_detalle"]) >= 2

    piura = construir_resumen(datos, "lluvia", "piura")
    assert piura["total"] == 1
    assert piura["ambito"] == {"id": "PIURA", "etiqueta": "Piura", "nacional": False}
    assert piura["niveles"][0]["lugares_resumen"] == "Ayabaca"
    assert piura["max_etiqueta"] == "Nivel 4"

    calor = construir_resumen(datos, "calor", "nacional")
    assert calor["total"] == 1
    assert calor["max_etiqueta"] == "Nivel 3"

    todos = construir_resumen(datos, "todos", "nacional")
    assert todos["total"] == 6
    etiqueta_rango_2 = next(nivel for nivel in todos["niveles"] if nivel["rango"] == 2)
    assert etiqueta_rango_2["etiqueta"] == "Nivel 2 / Amarillo"

    assert rango_nivel("Nivel 4") == 4
    assert rango_nivel("AMARILLO") == 2
    assert rango_nivel("ROJO") == 4
    assert rango_nivel("sin nivel") == 0
    assert tema_de_aviso("hidro", {"titulo": "Río"}) == "rios"
    assert tema_de_aviso("meteo", {"titulo": "Aviso por calor"}) == "calor"
    assert tema_de_aviso("meteo", {"titulo": "Heladas"}) == "heladas"
    assert tema_de_aviso("meteo", {"titulo": "Viento fuerte"}) == "viento"
    assert tema_de_aviso("meteo", {"titulo": "Lluvias intensas"}) == "lluvia"
    assert tema_de_aviso("meteo", {"titulo": "Niebla"}) == "otros"


def test_phase1_infografia_png_y_cache_compartido(monkeypatch):
    import io

    from PIL import Image

    from api.app import phase1

    monkeypatch.setattr(phase1, "cache_avisos", InMemoryCache())
    familias = _familias_senamhi_para_infografia()
    llamadas: list[str] = []

    def descargar(familia):
        llamadas.append(familia["id"])
        return next(item for item in familias if item["id"] == familia["id"])

    monkeypatch.setattr(phase1, "_descargar_familia", descargar)

    avisos_response = request("/fase1/senamhi/avisos")
    assert avisos_response.status_code == 200
    imagen_response = request("/fase1/senamhi/infografia?tema=lluvia&ambito=piura")
    assert imagen_response.status_code == 200
    assert imagen_response.headers["content-type"] == "image/png"
    assert imagen_response.headers["cache-control"] == "no-store"
    assert imagen_response.content[:8] == b"\x89PNG\r\n\x1a\n"
    imagen = Image.open(io.BytesIO(imagen_response.content))
    assert imagen.size == (1080, 1350)
    assert len(llamadas) == len(phase1.FAMILIAS)

    opciones = request("/fase1/senamhi/infografia/opciones")
    assert opciones.status_code == 200
    assert len(llamadas) == len(phase1.FAMILIAS)

    vacia = request("/fase1/senamhi/infografia?tema=calor&ambito=nacional")
    assert vacia.status_code == 200
    assert vacia.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert Image.open(io.BytesIO(vacia.content)).size == (1080, 1350)

    invalida = request("/fase1/senamhi/infografia?tema=terremoto")
    assert invalida.status_code == 422
