import json
import logging
import sys
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from pydantic import BaseModel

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

app = FastAPI(
    title="Atalaya FEN API",
    version="0.1.0",
    description="API de apoyo a la decision para el sistema Atalaya FEN.",
)

app.include_router(assets_router)
app.include_router(phase1_router)
app.include_router(phase2_router)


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
