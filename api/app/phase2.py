import json
import csv
import importlib.util
from pathlib import Path
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from .phase2_foundations import (
    InMemoryCache,
    InMemoryRateLimiter,
    LocalSseStub,
    ValkeyConfig,
    ping_valkey,
)
from .rainfall_contract import PronosticoDiezDias
from .rules import Action, RuleEvaluation, Threshold, evaluate_thresholds


router = APIRouter(prefix="/fase2", tags=["fase2"])

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "phase2"
CHIRPS_WINDOWS_FILE = DATA_DIR.parent / "chirps_climateserv_windows.csv"


def _read_json(name: str) -> dict:
    with (DATA_DIR / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


@router.get("/chirps/ventanas")
def chirps_ventanas() -> dict:
    if not CHIRPS_WINDOWS_FILE.is_file():
        raise HTTPException(status_code=503, detail="Acumulados CHIRPS no disponibles")
    with CHIRPS_WINDOWS_FILE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return {
        "source": "ClimateSERV CHIRPS datatype 0",
        "source_type": "historical",
        "units": "mm",
        "data": rows,
        "aviso": "Acumulados calculados a partir de granules diarios; no es pronóstico.",
    }


@router.get("/chirps/evaluar")
def chirps_evaluar() -> dict:
    if not CHIRPS_WINDOWS_FILE.is_file():
        raise HTTPException(status_code=503, detail="Acumulados CHIRPS no disponibles")
    with CHIRPS_WINDOWS_FILE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_window = {row["window"]: float(row["sum_raw_values"]) for row in rows}
    metrics = {
        "chirps_24h_mm": by_window.get("24h"),
        "chirps_72h_mm": by_window.get("72h"),
        "lluvia_acumulada_10_dias_mm": by_window.get("10d"),
    }
    config = _read_json("umbrales_acciones_demo.json")
    thresholds = [Threshold(**item) for item in config["thresholds"]]
    evaluations = evaluate_thresholds(
        {key: value for key, value in metrics.items() if value is not None},
        thresholds,
    )
    return {
        "source": "ClimateSERV CHIRPS datatype 0",
        "source_type": "historical",
        "units": "mm",
        "metrics": metrics,
        "evaluations": [evaluation.model_dump() for evaluation in evaluations],
        "aviso": "Evaluación histórica demo; no es alerta oficial ni pronóstico.",
    }


class FuenteRegistryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: list[dict]


class ValkeyStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    configured: bool
    url_configured: bool
    connected: bool
    client_dependency_available: bool
    implementation: str
    aviso: str


class RateLimitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1, max_length=128)
    limit: int = Field(default=10, ge=1, le=1000)
    window_seconds: int = Field(default=60, ge=1, le=86400)


class RateLimitResponse(BaseModel):
    allowed: bool
    remaining: int


class ThresholdRegistryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aviso: str
    thresholds: list[Threshold]
    actions: list[Action]


class RuleEvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metrics: dict[str, float]


class RuleEvaluationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aviso: str
    evaluations: list[RuleEvaluation]


cache = InMemoryCache()
rate_limiter = InMemoryRateLimiter()
sse = LocalSseStub()


@router.get("/fuentes", response_model=FuenteRegistryResponse)
def fuentes() -> FuenteRegistryResponse:
    return FuenteRegistryResponse(**_read_json("fuentes.json"))


@router.get("/raster/fuentes", response_model=FuenteRegistryResponse)
def raster_fuentes() -> FuenteRegistryResponse:
    return FuenteRegistryResponse(**_read_json("raster_sources.json"))


@router.get("/fuentes/{source_id}")
def fuente(source_id: str) -> dict:
    registry = _read_json("fuentes.json")
    for source in registry["sources"]:
        if source["id"] == source_id:
            return source
    raise HTTPException(status_code=404, detail="Fuente no registrada")


@router.get("/lluvia/demo-10-dias", response_model=PronosticoDiezDias)
def lluvia_demo_10_dias() -> PronosticoDiezDias:
    fixture = _read_json("lluvia_demo_10_dias.json")
    # This route intentionally exposes only fixture data, never source results.
    return PronosticoDiezDias.model_validate(fixture)


@router.get("/noaa/estado")
def noaa_estado() -> dict:
    return {
        "id": "noaa-registry-placeholder",
        "status": "not_configured",
        "available": False,
        "contacted": False,
        "motivo": "NOAA no está configurado; no se realizó ni debe asumirse ningún contacto.",
    }


@router.get("/noaa/datos")
def noaa_datos() -> dict:
    raise HTTPException(
        status_code=503,
        detail={
            "status": "source_unavailable",
            "reason": "not_configured",
            "message": "La fuente NOAA no está configurada; no hay datos disponibles.",
        },
    )


@router.get("/umbrales", response_model=ThresholdRegistryResponse)
def umbrales() -> ThresholdRegistryResponse:
    fixture = _read_json("umbrales_acciones_demo.json")
    return ThresholdRegistryResponse.model_validate(
        {
            "aviso": fixture["aviso"],
            "thresholds": fixture["thresholds"],
            "actions": fixture["actions"],
        }
    )


@router.post("/reglas/evaluar", response_model=RuleEvaluationResponse)
def reglas_evaluar(body: RuleEvaluationRequest) -> RuleEvaluationResponse:
    fixture = _read_json("umbrales_acciones_demo.json")
    thresholds = [Threshold.model_validate(item) for item in fixture["thresholds"]]
    actions = [Action.model_validate(item) for item in fixture["actions"]]
    action_ids = {action.id for action in actions}
    evaluations = evaluate_thresholds(body.metrics, thresholds)
    for evaluation in evaluations:
        if evaluation.action_id is not None and evaluation.action_id not in action_ids:
            raise HTTPException(status_code=500, detail="Acción de umbral no registrada")
    return RuleEvaluationResponse(
        aviso=fixture["aviso"],
        evaluations=evaluations,
    )
@router.get("/valkey", response_model=ValkeyStatusResponse)
def valkey_status() -> ValkeyStatusResponse:
    config = ValkeyConfig.from_env()
    client_available = importlib.util.find_spec("valkey") is not None
    connected = bool(config.url and client_available and ping_valkey(config.url))
    if not connected:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "cache_unavailable",
                "reason": "not_configured" if not config.configured else "ping_failed",
                "message": "El servicio Valkey no está disponible.",
            },
        )
    return ValkeyStatusResponse(
        configured=config.configured,
        url_configured=config.url is not None,
        connected=True,
        client_dependency_available=client_available,
        implementation="valkey-python-ping",
        aviso="Estado de conectividad únicamente; Valkey es caché transitoria, no fuente de verdad.",
    )


@router.post("/cache/demo")
def cache_demo() -> dict:
    cache.set("fase2-demo", {"estado": "fixture-local"}, ttl_seconds=60)
    return cache.get("fase2-demo") or {}


@router.post("/rate-limit/evaluar", response_model=RateLimitResponse)
def rate_limit_evaluar(body: RateLimitRequest) -> RateLimitResponse:
    allowed, remaining = rate_limiter.allow(
        body.key, body.limit, body.window_seconds
    )
    return RateLimitResponse(allowed=allowed, remaining=remaining)


async def _sse_demo() -> AsyncIterator[str]:
    for event in sse.events():
        yield f"event: {event['event']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"


@router.get("/sse/demo")
def sse_demo() -> StreamingResponse:
    return StreamingResponse(
        _sse_demo(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

