import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict

from .infografia import (
    InfografiaOpcionesResponse,
    TemaId,
    construir_opciones,
    generar_infografia_png,
)
from .phase2_foundations import InMemoryCache
from .rutas_datos import directorio_datos

router = APIRouter(prefix="/fase1", tags=["fase1"])

DATA_DIR = directorio_datos("demo")

# WFS público de SENAMHI. Catálogo verificado el 2026-12-18 (1140 capas).
WFS_BASE = "https://idesep.senamhi.gob.pe/geoserver/ows"
SENAMHI_TIMEOUT_SECONDS = 15
SENAMHI_CACHE_SECONDS = 300
SENAMHI_CACHE_ERROR_SECONDS = 30
USER_AGENT = "Atalaya-FEN/0.1 validacion"

FAMILIAS = [
    {"id": "hidro", "titulo": "Avisos hidrológicos", "type_name": "g_dbphisis:aviso_hidro_pub"},
    {
        "id": "prono_quebradas",
        "titulo": "Pronóstico de lluvia 24 h · posible activación de quebradas",
        "type_name": "g_prono_pp_24h:view_aviso24h",
    },
    {
        "id": "activacion_quebradas",
        "titulo": "Aviso de activación de quebradas",
        "type_name": "g_acti_quebrada:view_av_activ_qdra",
    },
    {"id": "meteo", "titulo": "Avisos meteorológicos", "type_name": "g_aviso:view_aviso"},
]

cache_avisos = InMemoryCache()


class AvisoNormalizado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    nivel: str
    titulo: str
    ubicacion: str
    detalle: str
    recomendacion: str
    fecha: str
    departamento: str
    provincia: str
    distrito: str
    geometry: dict | None


class FamiliaAvisos(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    titulo: str
    url_consulta: str
    estado: str
    total: int
    niveles: dict[str, int]
    avisos: list[AvisoNormalizado]


class AvisosProcedencia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fuente: str
    oficial: bool
    consultado_en: str


class AvisosSenamhiResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    procedencia: AvisosProcedencia
    familias: list[FamiliaAvisos]


def url_wfs(type_name: str) -> str:
    return (
        f"{WFS_BASE}?service=WFS&version=2.0.0&request=GetFeature"
        f"&typeNames={type_name}&outputFormat=application/json"
    )


@router.get("/sigrid/demo")
def sigrid_demo() -> dict:
    """Fixture SIGRID-ready sintético del repositorio.

    No es una fuente real de CENEPRED/SIGRID ni representa ubicaciones reales:
    los polígonos declaran ``geographic_claim=false``. La respuesta se marca
    explícitamente como demo y no debe tratarse como alerta ni capa oficial.
    """
    with (DATA_DIR / "sigrid-ready-demo.geojson").open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    data["is_demo"] = True
    data["aviso"] = (
        "Capa demo sintética: no es una fuente oficial de CENEPRED/SIGRID "
        "ni representa ubicaciones reales."
    )
    return data


def _texto(props: dict, *campos: str) -> str:
    for campo in campos:
        valor = props.get(campo)
        if valor not in (None, ""):
            return str(valor)
    return ""


def _normalizar_aviso(feature: dict, titulo_familia: str) -> dict:
    props = feature.get("properties") or {}
    color = _texto(props, "color_text")
    nivel_numero = props.get("nivel")
    if color:
        nivel = color
    elif nivel_numero is not None and str(nivel_numero).strip():
        texto_nivel = str(nivel_numero).strip()
        nivel = (
            texto_nivel
            if texto_nivel.lower().startswith("nivel")
            else f"Nivel {texto_nivel}"
        )
    else:
        nivel = "Sin nivel"
    ubicacion = " · ".join(
        parte
        for parte in (
            _texto(props, "nom_estacion"),
            _texto(props, "nom_distrito", "nombdist"),
            _texto(props, "nom_provincia", "nombprov"),
            _texto(props, "nom_departamento", "nombdep"),
        )
        if parte
    )
    return {
        "id": str(feature.get("id") or props.get("gid") or props.get("id_aviso") or ""),
        "nivel": nivel,
        "titulo": _texto(props, "titulo") or titulo_familia,
        "ubicacion": ubicacion,
        "detalle": _texto(props, "peligro_nivel", "descripcion", "descripcio"),
        "recomendacion": _texto(props, "recomendacion_nivel", "recomendacion", "recomendac"),
        "fecha": _texto(props, "fecha_hora", "fecha"),
        "departamento": _texto(props, "nom_departamento", "nombdep"),
        "provincia": _texto(props, "nom_provincia", "nombprov"),
        "distrito": _texto(props, "nom_distrito", "nombdist"),
        "geometry": feature.get("geometry"),
    }


def _descargar_familia(familia: dict) -> dict:
    request = Request(url_wfs(familia["type_name"]), headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=SENAMHI_TIMEOUT_SECONDS) as response:
        coleccion = json.load(response)
    avisos = [_normalizar_aviso(feature, familia["titulo"]) for feature in coleccion.get("features") or []]
    niveles: dict[str, int] = {}
    for aviso in avisos:
        niveles[aviso["nivel"]] = niveles.get(aviso["nivel"], 0) + 1
    return {
        "id": familia["id"],
        "titulo": familia["titulo"],
        "url_consulta": url_wfs(familia["type_name"]),
        "estado": "ok",
        "total": len(avisos),
        "niveles": niveles,
        "avisos": avisos,
    }


@router.get("/senamhi/avisos", response_model=AvisosSenamhiResponse)
def senamhi_avisos() -> AvisosSenamhiResponse:
    """Avisos oficiales vigentes publicados por SENAMHI (WFS público).

    Cada familia de avisos se consulta por separado: si una falla, se informa su
    estado sin ocultar las demás. Son avisos de la fuente, no alertas generadas
    por Atalaya. Se cachea brevemente para no saturar el servicio.
    """
    return AvisosSenamhiResponse.model_validate(_avisos_actuales())


def _avisos_actuales() -> dict:
    cacheado = cache_avisos.get("senamhi-avisos")
    if cacheado is None:
        familias = []
        for familia in FAMILIAS:
            try:
                familias.append(_descargar_familia(familia))
            except (OSError, ValueError):
                familias.append(
                    {
                        "id": familia["id"],
                        "titulo": familia["titulo"],
                        "url_consulta": url_wfs(familia["type_name"]),
                        "estado": "error",
                        "total": 0,
                        "niveles": {},
                        "avisos": [],
                    }
                )
        cacheado = {
            "procedencia": {
                "fuente": "SENAMHI",
                "oficial": True,
                "consultado_en": datetime.now(timezone.utc).isoformat(),
            },
            "familias": familias,
        }
        todo_ok = all(familia["estado"] == "ok" for familia in familias)
        cache_avisos.set(
            "senamhi-avisos",
            cacheado,
            ttl_seconds=SENAMHI_CACHE_SECONDS if todo_ok else SENAMHI_CACHE_ERROR_SECONDS,
        )
    return cacheado


@router.get(
    "/senamhi/infografia/opciones",
    response_model=InfografiaOpcionesResponse,
    summary="Opciones y conteos para la infografía de redes",
)
def senamhi_infografia_opciones() -> InfografiaOpcionesResponse:
    """Temas y ámbitos disponibles según los avisos oficiales vigentes."""
    return InfografiaOpcionesResponse.model_validate(construir_opciones(_avisos_actuales()))


@router.get(
    "/senamhi/infografia",
    summary="Infografía PNG (1080×1350) de avisos oficiales para redes",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def senamhi_infografia(
    tema: TemaId = "todos",
    ambito: str = Query(default="nacional", max_length=60),
) -> Response:
    """Genera una infografía PNG con los avisos oficiales agrupados por nivel.

    El tema agrupa avisos por familia o texto publicado; el ámbito puede ser
    ``nacional`` o un departamento. Atalaya no crea ni reclasifica niveles.
    """
    datos = _avisos_actuales()
    png = generar_infografia_png(datos, tema, ambito)
    nombre = f"atalaya-fen-{tema}-{ambito.lower().replace(' ', '-')}.png"
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'inline; filename="{nombre}"',
        },
    )
