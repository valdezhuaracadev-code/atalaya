import json
import logging
import sys
import time
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from titiler.core.factory import TilerFactory
from rio_tiler.errors import TileOutsideBounds

from .assets import router as assets_router
from .phase1 import router as phase1_router
from .phase2 import router as phase2_router


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "http"):
            payload["http"] = record.http
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("atalaya")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not any(isinstance(handler.formatter, JsonFormatter) for handler in logger.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    return logger


logger = configure_logging()

HTTP_REQUESTS = Counter(
    "atalaya_http_requests_total",
    "Atalaya API HTTP requests.",
    ["method", "path", "status"],
)
HTTP_REQUEST_DURATION = Histogram(
    "atalaya_http_request_duration_seconds",
    "Atalaya API HTTP request duration.",
    ["method", "path"],
)
API_UP = Gauge("atalaya_api_up", "Atalaya API availability (1=up, 0=down).")
SOURCE_STATUS = Gauge(
    "atalaya_source_status",
    "Atalaya foundation source status (1=active for the labeled state).",
    ["source", "state"],
)
JOB_STATUS = Gauge(
    "atalaya_job_status",
    "Atalaya job status (1=healthy, 0=not healthy/unknown).",
    ["job"],
)
JOB_LAST_SUCCESS = Gauge(
    "atalaya_job_last_success_timestamp_seconds",
    "Unix timestamp of the last successful Atalaya job run (0=never recorded).",
    ["job"],
)

API_UP.set(1)
for source, state in (
    ("SENAMHI", "confirmacion_acceso_pendiente"),
    ("CDC-MINSA", "sin_validar"),
    ("ENFEN/IMARPE", "sin_validar"),
    ("CENEPRED/SIGRID", "sin_validar"),
):
    SOURCE_STATUS.labels(source=source, state=state).set(1)
JOB_STATUS.labels(job="source-validation").set(0)
JOB_LAST_SUCCESS.labels(job="source-validation").set(0)

app = FastAPI(
    title="Atalaya FEN API",
    version="0.1.0",
    description="API de apoyo a la decision para el sistema Atalaya FEN.",
)

app.include_router(assets_router)
app.include_router(phase1_router)
app.include_router(phase2_router)
titiler = TilerFactory()
app.include_router(titiler.router, prefix="/raster")


@app.exception_handler(TileOutsideBounds)
async def tile_outside_bounds(_request: Request, _exc: TileOutsideBounds) -> Response:
    return Response(status_code=204)


class SaludResponse(BaseModel):
    estado: str
    servicio: str


class EstadoResponse(BaseModel):
    estado: str
    motivo: str
    aviso: str


class FuenteSalud(BaseModel):
    fuente: str
    estado: str
    motivo: str


class FuentesSaludResponse(BaseModel):
    fuentes: list[FuenteSalud]
    aviso: str


@app.middleware("http")
async def log_requests(request: Request, call_next) -> Response:
    started_at = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.monotonic() - started_at) * 1000, 3)
        HTTP_REQUESTS.labels(request.method, request.url.path, "500").inc()
        HTTP_REQUEST_DURATION.labels(request.method, request.url.path).observe(
            duration_ms / 1000
        )
        logger.exception(
            "request failed",
            extra={
                "http": {
                    "method": request.method,
                    "path": request.url.path,
                    "status": 500,
                    "duration_ms": duration_ms,
                }
            },
        )
        raise

    duration_ms = round((time.monotonic() - started_at) * 1000, 3)
    HTTP_REQUESTS.labels(request.method, request.url.path, str(response.status_code)).inc()
    HTTP_REQUEST_DURATION.labels(request.method, request.url.path).observe(
        duration_ms / 1000
    )
    logger.info(
        "request completed",
        extra={
            "http": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(content=generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.get(
    "/salud",
    response_model=SaludResponse,
    tags=["operacion"],
    summary="Comprobar la disponibilidad del API",
)
def salud() -> SaludResponse:
    return SaludResponse(estado="ok", servicio="api")


@app.get(
    "/estado",
    response_model=EstadoResponse,
    tags=["operacion"],
    summary="Consultar el estado de las fuentes",
)
def estado() -> EstadoResponse:
    return EstadoResponse(
        estado="sin dato",
        motivo="Conector de fuentes pendiente de configuracion",
        aviso="Apoyo a la decision; no es alerta oficial",
    )


@app.get(
    "/fuentes/salud",
    response_model=FuentesSaludResponse,
    tags=["operacion"],
    summary="Consultar el estado contractual de las fuentes",
)
def fuentes_salud() -> FuentesSaludResponse:
    # These are operational statuses, not evidence of availability or integration.
    # Intentionally no URLs or access credentials are exposed.
    return FuentesSaludResponse(
        fuentes=[
            FuenteSalud(
                fuente="SENAMHI",
                estado="confirmacion_acceso_pendiente",
                motivo="Confirmacion de acceso pendiente",
            ),
            FuenteSalud(
                fuente="CDC-MINSA",
                estado="sin_validar",
                motivo="Formato pendiente de definicion",
            ),
            FuenteSalud(
                fuente="ENFEN/IMARPE",
                estado="sin_validar",
                motivo="Acceso y validacion pendientes",
            ),
            FuenteSalud(
                fuente="CENEPRED/SIGRID",
                estado="sin_validar",
                motivo="Acceso y validacion pendientes",
            ),
        ],
        aviso="Contratos fundacionales; no indican integracion ni disponibilidad",
    )


@app.get(
    "/fuentes/{fuente_id}/salud",
    response_model=FuenteSalud,
    tags=["operacion"],
    summary="Consultar el estado contractual de una fuente",
)
def fuente_salud(fuente_id: str) -> FuenteSalud:
    fuentes = {
        "senamhi": FuenteSalud(
            fuente="SENAMHI",
            estado="confirmacion_acceso_pendiente",
            motivo="Confirmacion de acceso pendiente",
        ),
        "cdc-minsa": FuenteSalud(
            fuente="CDC-MINSA",
            estado="sin_validar",
            motivo="Formato pendiente de definicion",
        ),
        "enfen-imarpe": FuenteSalud(
            fuente="ENFEN/IMARPE",
            estado="sin_validar",
            motivo="Acceso y validacion pendientes",
        ),
        "cenepred-sigrid": FuenteSalud(
            fuente="CENEPRED/SIGRID",
            estado="sin_validar",
            motivo="Acceso y validacion pendientes",
        ),
    }
    try:
        return fuentes[fuente_id]
    except KeyError:
        raise HTTPException(status_code=404, detail="Fuente no encontrada en el registro")
