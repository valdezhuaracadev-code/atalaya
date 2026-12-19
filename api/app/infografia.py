"""Infografías PNG para redes sociales a partir de avisos oficiales de SENAMHI.

La imagen no crea ni reclasifica alertas: agrupa los avisos vigentes tal como
los publica SENAMHI, por tema y ámbito, y usa el color solo como apoyo visual
del nivel publicado. Se genera localmente con Pillow (licencia HPND) y fuentes
DejaVu Sans (licencia libre incluida en ``recursos/fuentes``).
"""

from __future__ import annotations

import io
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, ConfigDict

TemaId = Literal["todos", "lluvia", "rios", "calor", "heladas", "viento", "otros"]

ANCHO = 1080
ALTO = 1350

TEMAS: list[dict[str, str]] = [
    {
        "id": "todos",
        "etiqueta": "Todos los avisos",
        "descripcion": "Todas las familias de avisos oficiales vigentes",
        "titular": "Avisos oficiales vigentes",
    },
    {
        "id": "lluvia",
        "etiqueta": "Lluvia y quebradas",
        "descripcion": "Pronóstico de lluvia 24 h y activación de quebradas",
        "titular": "Lluvia y quebradas en alerta",
    },
    {
        "id": "rios",
        "etiqueta": "Crecidas de ríos",
        "descripcion": "Avisos hidrológicos",
        "titular": "Crecidas de ríos en alerta",
    },
    {
        "id": "calor",
        "etiqueta": "Calor",
        "descripcion": "Avisos meteorológicos por altas temperaturas",
        "titular": "Calor en alerta",
    },
    {
        "id": "heladas",
        "etiqueta": "Heladas y frío",
        "descripcion": "Avisos meteorológicos por heladas o frío",
        "titular": "Heladas y frío en alerta",
    },
    {
        "id": "viento",
        "etiqueta": "Viento",
        "descripcion": "Avisos meteorológicos por viento",
        "titular": "Viento en alerta",
    },
    {
        "id": "otros",
        "etiqueta": "Otros avisos",
        "descripcion": "Avisos meteorológicos de otro tipo",
        "titular": "Avisos del tiempo en alerta",
    },
]
TEMAS_POR_ID = {tema["id"]: tema for tema in TEMAS}

_FUENTES_DIR = Path(__file__).resolve().parent / "recursos" / "fuentes"

# Paleta de la infografía (coherente con la interfaz web).
_FONDO = "#eaf0f4"
_TINTA = "#10263a"
_TINTA_SUAVE = "#3d5063"
_APAGADO = "#566779"
_LINEA = "#d5dde6"
_MAR = "#0b5f73"
_MAR_OSCURO = "#05252f"
_MAR_CLARO = "#0e7490"
_MAR_SUAVE = "#e3f1f4"
_AMBAR = "#f2c66d"

_PALETAS = {
    4: {"color": "#b91c1c", "bg": "#fee2e2", "ink": "#7f1d1d", "line": "#e0a3a3"},
    3: {"color": "#c2410c", "bg": "#ffedd5", "ink": "#7c2d12", "line": "#efb07f"},
    2: {"color": "#a16207", "bg": "#fef9c3", "ink": "#713f12", "line": "#e3ca6b"},
    1: {"color": "#0b5f73", "bg": "#e3f1f4", "ink": "#073b47", "line": "#b9dbe2"},
    0: {"color": "#64748b", "bg": "#f1f5f9", "ink": "#334155", "line": "#cbd5e1"},
}


class ProcedenciaInfografia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fuente: str
    oficial: bool
    consultado_en: str


class TemaInfografia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    etiqueta: str
    descripcion: str
    total: int
    max_rango: int


class AmbitoInfografia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    etiqueta: str
    total: int


class SugeridoInfografia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema: str
    ambito: str


class InfografiaOpcionesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    procedencia: ProcedenciaInfografia
    temas: list[TemaInfografia]
    ambitos: list[AmbitoInfografia]
    sugerido: SugeridoInfografia


def _rgb(color: str) -> tuple[int, int, int]:
    valor = color.lstrip("#")
    return (int(valor[0:2], 16), int(valor[2:4], 16), int(valor[4:6], 16))


def _sin_acentos(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(letra for letra in normal if not unicodedata.combining(letra))


def clave_lugar(texto: str) -> str:
    limpio = " ".join((texto or "").split())
    return _sin_acentos(limpio).upper()


_NOMBRES_LUGAR = {
    "ANCASH": "Áncash",
    "APURIMAC": "Apurímac",
    "HUANUCO": "Huánuco",
    "JUNIN": "Junín",
    "SAN MARTIN": "San Martín",
    "LIMA": "Lima",
    "CALLAO": "Callao",
    "ICA": "Ica",
    "CUSCO": "Cusco",
    "PIURA": "Piura",
    "TUMBES": "Tumbes",
    "TACNA": "Tacna",
    "LORETO": "Loreto",
    "AMAZONAS": "Amazonas",
    "CAJAMARCA": "Cajamarca",
    "LA LIBERTAD": "La Libertad",
    "LAMBAYEQUE": "Lambayeque",
    "PUNO": "Puno",
    "AYACUCHO": "Ayacucho",
    "AREQUIPA": "Arequipa",
    "MOQUEGUA": "Moquegua",
    "PASCO": "Pasco",
    "UCAYALI": "Ucayali",
    "MADRE DE DIOS": "Madre de Dios",
    "MORROPON": "Morropón",
    "JULCAN": "Julcán",
    "SANCHEZ CARRION": "Sánchez Carrión",
    "GRAN CHIMU": "Gran Chimú",
    "ASUNCION": "Asunción",
    "RODRIGUEZ DE MENDOZA": "Rodríguez de Mendoza",
    "CARLOS FERMIN FITZCARRALD": "Carlos Fermín Fitzcarrald",
    "HUANCAVELICA": "Huancavelica",
}
_NACIONALES = {"", "NACIONAL", "TODOS", "TODO", "PERU"}


def nombre_lugar(valor: str) -> str:
    texto = " ".join((valor or "").split())
    if not texto:
        return ""
    clave = clave_lugar(texto)
    if clave in _NOMBRES_LUGAR:
        return _NOMBRES_LUGAR[clave]
    return " ".join(
        palabra[:1].upper() + palabra[1:].lower() for palabra in texto.split(" ")
    )


def rango_nivel(nivel: str) -> int:
    texto = _sin_acentos((nivel or "").strip().lower())
    numero = re.search(r"nivel\s*(\d+)", texto)
    if numero:
        return max(1, min(4, int(numero.group(1))))
    if "rojo" in texto:
        return 4
    if "naranja" in texto:
        return 3
    if "amarillo" in texto:
        return 2
    if "verde" in texto:
        return 1
    if texto.isdigit():
        return max(1, min(4, int(texto)))
    return 0


def etiqueta_nivel(nivel: str) -> str:
    texto = (nivel or "").strip()
    if not texto or texto.lower() == "sin nivel":
        return "Sin nivel"
    return texto[0].upper() + texto[1:].lower()


def tema_de_aviso(familia_id: str, aviso: dict) -> str:
    """Agrupa un aviso en un tema de la infografía según familia y texto oficial.

    No modifica ni crea el nivel del aviso; solo sirve para filtrar por tema.
    """
    if familia_id == "hidro":
        return "rios"
    if familia_id in ("prono_quebradas", "activacion_quebradas"):
        return "lluvia"
    texto = _sin_acentos(
        f"{aviso.get('titulo', '')} {aviso.get('detalle', '')}".lower()
    )
    if any(
        clave in texto
        for clave in (
            "calor",
            "altas temperaturas",
            "temperaturas maximas",
            "temperatura maxima",
        )
    ):
        return "calor"
    if any(
        clave in texto
        for clave in (
            "helada",
            "frio",
            "temperaturas minimas",
            "temperatura minima",
            "descenso de temperatura",
        )
    ):
        return "heladas"
    if any(clave in texto for clave in ("viento", "rachas")):
        return "viento"
    if any(clave in texto for clave in ("lluvia", "lluvias", "precipitacion")):
        return "lluvia"
    return "otros"


def _es_nacional(ambito: str) -> bool:
    return clave_lugar(ambito) in _NACIONALES


def _iterar_avisos(datos: dict):
    for familia in datos.get("familias", []):
        if familia.get("estado") != "ok":
            continue
        for aviso in familia.get("avisos", []):
            yield familia, aviso


def _seleccionar(datos: dict, tema: str, ambito: str) -> list[tuple[dict, dict]]:
    nacional = _es_nacional(ambito)
    ambito_clave = clave_lugar(ambito)
    seleccionados: list[tuple[dict, dict]] = []
    for familia, aviso in _iterar_avisos(datos):
        if tema != "todos" and tema_de_aviso(familia.get("id", ""), aviso) != tema:
            continue
        if not nacional and clave_lugar(aviso.get("departamento", "")) != ambito_clave:
            continue
        seleccionados.append((familia, aviso))
    return seleccionados


def _plural(cantidad: int, singular: str, plural: str | None = None) -> str:
    if cantidad == 1:
        return singular
    return plural or f"{singular}s"


def _resumen_lugares(lugares: list[str], singular: str, plural: str) -> str:
    if not lugares:
        return ""
    if len(lugares) <= 4:
        return " · ".join(lugares)
    restantes = len(lugares) - 3
    return f"{' · '.join(lugares[:3])} y {restantes} {_plural(restantes, singular, plural)} más"


def _formato_fecha(iso: str) -> str:
    try:
        momento = datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    except ValueError:
        return "—"
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    lima = momento.astimezone(timezone(timedelta(hours=-5)))
    return lima.strftime("%d/%m/%Y, %H:%M")


def construir_resumen(datos: dict, tema: str, ambito: str) -> dict:
    meta = TEMAS_POR_ID.get(tema)
    if meta is None:
        raise ValueError(f"Tema desconocido: {tema}")

    nacional = _es_nacional(ambito)
    seleccionados = _seleccionar(datos, tema, ambito)
    if nacional:
        ambito_etiqueta = "Nacional"
    else:
        encontrado = next(
            (
                nombre_lugar(aviso.get("departamento", ""))
                for _, aviso in seleccionados
                if aviso.get("departamento")
            ),
            "",
        )
        ambito_etiqueta = encontrado or nombre_lugar(ambito)

    grupos: dict[int, dict] = {}
    recomendaciones: dict[str, dict[str, int | str]] = {}
    detalles: dict[tuple[str, int], dict] = {}
    departamentos: set[str] = set()
    sin_departamento = 0

    for familia, aviso in seleccionados:
        rango = rango_nivel(aviso.get("nivel", ""))
        etiqueta = etiqueta_nivel(aviso.get("nivel", ""))
        grupo = grupos.setdefault(
            rango,
            {
                "rango": rango,
                "etiquetas": set(),
                "cantidad": 0,
                "lugares": {},
            },
        )
        grupo["etiquetas"].add(etiqueta)
        grupo["cantidad"] += 1

        titulo = (aviso.get("titulo") or familia.get("titulo") or "Aviso oficial").strip()
        detalle_actual = None
        if len(seleccionados) <= 12:
            clave_detalle = (titulo, rango)
            detalle_actual = detalles.setdefault(
                clave_detalle,
                {
                    "titulo": titulo,
                    "nivel": etiqueta,
                    "rango": rango,
                    "cantidad": 0,
                    "lugares": [],
                },
            )
            detalle_actual["cantidad"] += 1

        if nacional:
            departamento = (aviso.get("departamento") or "").strip()
            lugar = nombre_lugar(departamento) if departamento else "Varias zonas del país"
            if departamento:
                departamentos.add(clave_lugar(departamento))
            else:
                sin_departamento += 1
        else:
            provincia = (aviso.get("provincia") or "").strip()
            distrito = (aviso.get("distrito") or "").strip()
            lugar = (
                nombre_lugar(provincia)
                if provincia
                else (nombre_lugar(distrito) if distrito else ambito_etiqueta)
            )
        lugares = grupo["lugares"]
        lugares[lugar] = lugares.get(lugar, 0) + 1
        if detalle_actual is not None and lugar not in detalle_actual["lugares"]:
            detalle_actual["lugares"].append(lugar)

        texto = (aviso.get("recomendacion") or "").strip()
        if texto:
            item = recomendaciones.setdefault(
                texto, {"texto": texto, "rango": rango, "cantidad": 0}
            )
            item["rango"] = max(int(item["rango"]), rango)
            item["cantidad"] = int(item["cantidad"]) + 1

    niveles: list[dict] = []
    for rango in sorted(grupos, reverse=True):
        grupo = grupos[rango]
        lugares_ordenados = sorted(
            grupo["lugares"].items(), key=lambda par: (-par[1], par[0])
        )
        nombres = [nombre for nombre, _ in lugares_ordenados]
        etiquetas = sorted(
            grupo["etiquetas"],
            key=lambda texto: (0 if texto.lower().startswith("nivel") else 1, texto),
        )
        niveles.append(
            {
                "rango": rango,
                "etiqueta": " / ".join(etiquetas),
                "cantidad": grupo["cantidad"],
                "lugares": nombres,
                "lugares_resumen": _resumen_lugares(nombres, "región", "regiones")
                if nacional
                else _resumen_lugares(nombres, "provincia", "provincias"),
            }
        )

    recomendaciones_ordenadas = sorted(
        recomendaciones.values(),
        key=lambda item: (-int(item["rango"]), -int(item["cantidad"]), str(item["texto"])),
    )

    avisos_detalle: list[dict] = []
    if len(seleccionados) <= 12:
        for detalle in sorted(
            detalles.values(), key=lambda item: (-int(item["rango"]), item["titulo"])
        ):
            avisos_detalle.append(
                {
                    "titulo": detalle["titulo"],
                    "nivel": detalle["nivel"],
                    "rango": detalle["rango"],
                    "cantidad": detalle["cantidad"],
                    "lugares": detalle["lugares"],
                }
            )

    max_rango = niveles[0]["rango"] if niveles else 0
    max_etiqueta = niveles[0]["etiqueta"] if niveles else "Sin nivel"
    procedencia = datos.get("procedencia") or {}
    return {
        "tema": {
            "id": meta["id"],
            "etiqueta": meta["etiqueta"],
            "descripcion": meta["descripcion"],
            "titular": meta["titular"],
        },
        "ambito": {
            "id": "nacional" if nacional else clave_lugar(ambito),
            "etiqueta": ambito_etiqueta,
            "nacional": nacional,
        },
        "total": len(seleccionados),
        "regiones": len(departamentos),
        "sin_departamento": sin_departamento,
        "max_rango": max_rango,
        "max_etiqueta": max_etiqueta,
        "niveles": niveles,
        "recomendaciones": [str(item["texto"]) for item in recomendaciones_ordenadas[:3]],
        "avisos_detalle": avisos_detalle,
        "procedencia": {
            "fuente": str(procedencia.get("fuente", "SENAMHI")),
            "oficial": bool(procedencia.get("oficial", True)),
            "consultado_en": str(procedencia.get("consultado_en", "")),
        },
    }


def construir_opciones(datos: dict) -> dict:
    procedencia = datos.get("procedencia") or {}
    temas: list[dict] = []
    for meta in TEMAS:
        total = 0
        max_rango = 0
        for familia, aviso in _iterar_avisos(datos):
            if meta["id"] != "todos" and tema_de_aviso(familia.get("id", ""), aviso) != meta["id"]:
                continue
            total += 1
            max_rango = max(max_rango, rango_nivel(aviso.get("nivel", "")))
        temas.append(
            {
                "id": meta["id"],
                "etiqueta": meta["etiqueta"],
                "descripcion": meta["descripcion"],
                "total": total,
                "max_rango": max_rango,
            }
        )

    departamentos: dict[str, dict] = {}
    total_general = 0
    for _, aviso in _iterar_avisos(datos):
        total_general += 1
        departamento = (aviso.get("departamento") or "").strip()
        if not departamento:
            continue
        clave = clave_lugar(departamento)
        item = departamentos.setdefault(
            clave,
            {"id": clave, "etiqueta": nombre_lugar(departamento), "total": 0},
        )
        item["total"] += 1

    ambitos = [
        {"id": "nacional", "etiqueta": "Nacional", "total": total_general},
        *sorted(
            departamentos.values(),
            key=lambda item: (-item["total"], item["etiqueta"]),
        ),
    ]

    candidatos = [
        tema
        for tema in temas
        if tema["id"] != "todos" and tema["total"] > 0
    ]
    if candidatos:
        sugerido_tema = max(
            candidatos, key=lambda tema: (tema["max_rango"], tema["total"])
        )["id"]
    else:
        sugerido_tema = "todos"

    return {
        "procedencia": {
            "fuente": str(procedencia.get("fuente", "SENAMHI")),
            "oficial": bool(procedencia.get("oficial", True)),
            "consultado_en": str(procedencia.get("consultado_en", "")),
        },
        "temas": temas,
        "ambitos": ambitos,
        "sugerido": {"tema": sugerido_tema, "ambito": "nacional"},
    }


@lru_cache(maxsize=128)
def _fuente(tam: int, negrita: bool = False):
    nombre = "DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf"
    ruta = _FUENTES_DIR / nombre
    try:
        return ImageFont.truetype(str(ruta), tam)
    except OSError:
        try:
            return ImageFont.load_default(size=tam)
        except TypeError:  # pragma: no cover - Pillow muy antiguo
            return ImageFont.load_default()


def _envolver(draw: ImageDraw.ImageDraw, texto: str, fuente, ancho: float) -> list[str]:
    palabras = (texto or "").split()
    if not palabras:
        return [""]
    lineas: list[str] = []
    actual = palabras[0]
    for palabra in palabras[1:]:
        prueba = f"{actual} {palabra}"
        if draw.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    lineas.append(actual)

    resultado: list[str] = []
    for linea in lineas:
        if draw.textlength(linea, font=fuente) <= ancho:
            resultado.append(linea)
            continue
        parte = ""
        for caracter in linea:
            if draw.textlength(parte + caracter, font=fuente) <= ancho:
                parte += caracter
            else:
                resultado.append(parte)
                parte = caracter
        if parte:
            resultado.append(parte)
    return resultado or [""]


def _limitar_lineas(
    draw: ImageDraw.ImageDraw,
    texto: str,
    fuente,
    ancho: float,
    max_lineas: int,
) -> list[str]:
    lineas = _envolver(draw, texto, fuente, ancho)
    if len(lineas) <= max_lineas:
        return lineas
    recorte = lineas[:max_lineas]
    ultima = recorte[-1]
    while ultima and draw.textlength(ultima + "…", font=fuente) > ancho:
        ultima = ultima[:-1].rstrip()
    recorte[-1] = f"{ultima}…" if ultima else "…"
    return recorte


def _gradiente_vertical(imagen: Image.Image, y0: int, y1: int, inicio: tuple[int, int, int], fin: tuple[int, int, int]) -> None:
    draw = ImageDraw.Draw(imagen)
    alto = max(1, y1 - y0)
    for indice in range(alto):
        proporcion = indice / max(1, alto - 1)
        color = tuple(
            round(inicio[canal] + (fin[canal] - inicio[canal]) * proporcion)
            for canal in range(3)
        )
        draw.line([(0, y0 + indice), (ANCHO, y0 + indice)], fill=color)


def _etiqueta_pastilla(
    draw: ImageDraw.ImageDraw,
    x_derecha: float,
    y: float,
    texto: str,
    fuente,
    fondo: str,
    color_texto: str,
    alto: int = 40,
    relleno: int = 20,
) -> float:
    ancho_texto = draw.textlength(texto, font=fuente)
    ancho = ancho_texto + relleno * 2
    x0 = x_derecha - ancho
    draw.rounded_rectangle(
        [x0, y, x_derecha, y + alto], radius=alto / 2, fill=fondo
    )
    draw.text(
        (x0 + ancho / 2, y + alto / 2), texto, font=fuente, fill=color_texto, anchor="mm"
    )
    return x0


def _dibujar_encabezado(imagen: Image.Image, draw: ImageDraw.ImageDraw) -> None:
    _gradiente_vertical(imagen, 0, 176, _rgb(_MAR_OSCURO), _rgb(_MAR_CLARO))
    overlay = Image.new("RGBA", (ANCHO, 176), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.ellipse([820, -110, 1180, 250], fill=(79, 179, 196, 52))
    odraw.ellipse([640, -150, 900, 110], fill=(242, 198, 109, 34))
    recorte = imagen.crop((0, 0, ANCHO, 176)).convert("RGBA")
    combinado = Image.alpha_composite(recorte, overlay).convert("RGB")
    imagen.paste(combinado, (0, 0))

    draw = ImageDraw.Draw(imagen)
    draw.text(
        (60, 38),
        "EL NIÑO COSTERO 2026-2027",
        font=_fuente(20, True),
        fill=_rgb(_AMBAR),
    )
    draw.text(
        (58, 66),
        "ATALAYA FEN",
        font=_fuente(52, True),
        fill=(255, 255, 255),
    )
    _etiqueta_pastilla(
        draw,
        1020,
        64,
        "AVISOS OFICIALES SENAMHI",
        _fuente(18, True),
        "#0e7490",
        "#ffffff",
        alto=42,
        relleno=20,
    )


def _dibujar_fondo(imagen: Image.Image) -> None:
    ImageDraw.Draw(imagen).rectangle([0, 0, ANCHO, ALTO], fill=_rgb(_FONDO))


def _dibujar_hoja(draw: ImageDraw.ImageDraw) -> None:
    # Sombra simple y hoja principal.
    draw.rounded_rectangle(
        [40, 204, 1040, 1272], radius=28, fill=_rgb("#d8e1ea")
    )
    draw.rounded_rectangle(
        [40, 196, 1040, 1264], radius=28, fill=(255, 255, 255), outline=_rgb(_LINEA), width=2
    )


def _dibujar_tarjeta_nivel(
    draw: ImageDraw.ImageDraw,
    y: float,
    alto: int,
    nivel: dict,
) -> None:
    paleta = _PALETAS.get(int(nivel["rango"]), _PALETAS[0])
    x0, x1 = 88, 992
    draw.rounded_rectangle(
        [x0, y, x1, y + alto],
        radius=20,
        fill=_rgb(paleta["bg"]),
        outline=_rgb(paleta["line"]),
        width=2,
    )
    bloque = 168
    draw.rounded_rectangle(
        [x0, y, x0 + bloque, y + alto], radius=20, fill=_rgb(paleta["color"])
    )
    # Cuadrado el borde derecho del bloque de conteo para que se una a la tarjeta.
    draw.rectangle(
        [x0 + bloque - 22, y + 2, x0 + bloque, y + alto - 2],
        fill=_rgb(paleta["color"]),
    )

    cantidad = int(nivel["cantidad"])
    fuente_cifra = _fuente(54 if cantidad < 1000 else 42, True)
    draw.text(
        (x0 + bloque / 2, y + alto / 2 - 12),
        str(cantidad),
        font=fuente_cifra,
        fill=(255, 255, 255),
        anchor="mm",
    )
    draw.text(
        (x0 + bloque / 2, y + alto / 2 + 29),
        _plural(cantidad, "aviso"),
        font=_fuente(18),
        fill=(255, 255, 255),
        anchor="mm",
    )

    texto_x = x0 + bloque + 28
    ancho_texto = x1 - texto_x - 24
    etiqueta = str(nivel["etiqueta"])
    if int(nivel["rango"]) >= 4:
        etiqueta = f"{etiqueta} · el nivel más alto"
    fuente_titulo = _fuente(27 if alto >= 108 else 25, True)
    draw.text(
        (texto_x, y + (14 if alto >= 108 else 10)),
        etiqueta,
        font=fuente_titulo,
        fill=_rgb(paleta["ink"]),
    )

    lugares = nivel.get("lugares") or []
    unidades = " · ".join(lugares[:4]) if lugares else "Sin ubicación detallada"
    if len(lugares) > 4:
        unidades = f"{unidades} y {len(lugares) - 4} más"
    fuente_lugar = _fuente(20)
    lineas = _limitar_lineas(draw, unidades, fuente_lugar, ancho_texto, 2)
    inicio_lugares = y + (50 if alto >= 108 else 42)
    for indice, linea in enumerate(lineas):
        draw.text(
            (texto_x, inicio_lugares + indice * 26),
            linea,
            font=fuente_lugar,
            fill=_rgb(_TINTA_SUAVE),
        )


def _dibujar_vacio(
    draw: ImageDraw.ImageDraw, y: float, limite: float, resumen: dict
) -> float:
    x0, x1 = 88, 992
    alto = max(300.0, limite - y)
    draw.rounded_rectangle(
        [x0, y, x1, y + alto],
        radius=22,
        fill=_rgb(_MAR_SUAVE),
        outline=_rgb("#b9dbe2"),
        width=2,
    )
    centro_x = (x0 + x1) / 2
    tema = resumen["tema"]["etiqueta"]
    if resumen["ambito"]["nacional"]:
        ambito_frase = "en el ámbito nacional"
    else:
        ambito_frase = f"en {resumen['ambito']['etiqueta']}"
    mensaje = (
        f"SENAMHI no publica avisos oficiales de {tema.lower()} "
        f"{ambito_frase} en este momento."
    )
    fuente_mensaje = _fuente(34, True)
    lineas = _limitar_lineas(draw, mensaje, fuente_mensaje, x1 - x0 - 120, 3)
    aviso = (
        "La ausencia de avisos no garantiza que no haya peligro: "
        "sigue la información oficial."
    )
    fuente_aviso = _fuente(23)
    lineas_aviso = _limitar_lineas(draw, aviso, fuente_aviso, x1 - x0 - 140, 2)
    alto_bloque = len(lineas) * 46 + 28 + len(lineas_aviso) * 32
    cursor = y + (alto - alto_bloque) / 2
    for linea in lineas:
        draw.text(
            (centro_x, cursor),
            linea,
            font=fuente_mensaje,
            fill=_rgb("#073b47"),
            anchor="mt",
        )
        cursor += 46
    cursor += 28
    for linea in lineas_aviso:
        draw.text(
            (centro_x, cursor),
            linea,
            font=fuente_aviso,
            fill=_rgb(_APAGADO),
            anchor="mt",
        )
        cursor += 32
    return y + alto


def _dibujar_recomendaciones(
    draw: ImageDraw.ImageDraw,
    y: float,
    limite: float,
    resumen: dict,
    paleta: dict,
) -> float:
    recomendaciones = resumen.get("recomendaciones") or []
    if not recomendaciones:
        return y
    x0, x1 = 88, 992
    ancho_texto = x1 - (x0 + 58) - 24
    fuente_texto = _fuente(21)
    alto_disponible = limite - y
    encabezado = 42
    alto_linea = 28
    separacion = 10
    relleno_inferior = 22

    elegidas: list[list[str]] = []
    for texto in recomendaciones:
        agregada = False
        for max_lineas in (3, 2, 1):
            lineas = _limitar_lineas(draw, texto, fuente_texto, ancho_texto, max_lineas)
            total_lineas = sum(len(item) for item in elegidas) + len(lineas)
            necesario = (
                encabezado
                + total_lineas * alto_linea
                + len(elegidas) * separacion
                + relleno_inferior
            )
            if necesario <= alto_disponible:
                elegidas.append(lineas)
                agregada = True
                break
        if not agregada:
            break
    if not elegidas:
        return y

    alto = (
        encabezado
        + sum(len(item) for item in elegidas) * alto_linea
        + (len(elegidas) - 1) * separacion
        + relleno_inferior
    )
    draw.rounded_rectangle(
        [x0, y, x1, y + alto],
        radius=20,
        fill=_rgb("#f5f8fa"),
        outline=_rgb(_LINEA),
        width=2,
    )
    draw.rounded_rectangle(
        [x0, y, x0 + 10, y + alto], radius=5, fill=_rgb(paleta["color"])
    )
    draw.text(
        (x0 + 32, y + 18),
        "QUÉ HACER",
        font=_fuente(19, True),
        fill=_rgb(paleta["ink"]),
    )
    cursor = y + 52
    for lineas in elegidas:
        draw.ellipse(
            [x0 + 34, cursor + 8, x0 + 46, cursor + 20],
            fill=_rgb(paleta["color"]),
        )
        for linea in lineas:
            draw.text(
                (x0 + 58, cursor),
                linea,
                font=fuente_texto,
                fill=_rgb(_TINTA),
            )
            cursor += alto_linea
        cursor += separacion
    return y + alto


def _dibujar_detalles(
    draw: ImageDraw.ImageDraw,
    y: float,
    limite: float,
    resumen: dict,
) -> float:
    detalles = resumen.get("avisos_detalle") or []
    if not detalles:
        return y
    x0, x1 = 88, 992
    alto = max(120.0, limite - y)
    draw.rounded_rectangle(
        [x0, y, x1, y + alto],
        radius=20,
        fill=_rgb("#fbfcfd"),
        outline=_rgb(_LINEA),
        width=2,
    )
    draw.text(
        (x0 + 30, y + 18),
        "AVISOS INCLUIDOS",
        font=_fuente(18, True),
        fill=_rgb(_APAGADO),
    )
    cursor = y + 52.0
    fuente_titulo = _fuente(21, True)
    fuente_meta = _fuente(17)
    ancho_titulo = x1 - (x0 + 52) - 28
    limite_items = y + alto - 40
    for detalle in detalles:
        paleta = _PALETAS.get(int(detalle["rango"]), _PALETAS[0])
        lineas = _limitar_lineas(
            draw, detalle["titulo"], fuente_titulo, ancho_titulo, 2
        )
        lugares = detalle.get("lugares") or []
        meta_partes = [detalle["nivel"]]
        if int(detalle["cantidad"]) > 1:
            meta_partes.append(
                f"{detalle['cantidad']} {_plural(int(detalle['cantidad']), 'aviso')}"
            )
        if lugares:
            meta_partes.append(" · ".join(lugares[:2]))
        meta = " · ".join(meta_partes)
        altura_item = len(lineas) * 27 + 24
        if cursor + altura_item > limite_items and cursor > y + 52:
            break
        draw.ellipse(
            [x0 + 30, cursor + 8, x0 + 42, cursor + 20],
            fill=_rgb(paleta["color"]),
        )
        for linea in lineas:
            draw.text(
                (x0 + 52, cursor),
                linea,
                font=fuente_titulo,
                fill=_rgb(_TINTA),
            )
            cursor += 27
        draw.text(
            (x0 + 52, cursor + 2),
            meta,
            font=fuente_meta,
            fill=_rgb(_APAGADO),
        )
        cursor += 24
    draw.text(
        (x0 + 30, y + alto - 28),
        "Detalle completo, mapa y recomendaciones en Atalaya FEN.",
        font=_fuente(16),
        fill=_rgb(_APAGADO),
    )
    return y + alto


def _dibujar_pie(draw: ImageDraw.ImageDraw, resumen: dict) -> None:
    draw.line([(88, 1174), (992, 1174)], fill=_rgb(_LINEA), width=2)
    procedencia = resumen["procedencia"]
    fuente = procedencia.get("fuente", "SENAMHI")
    fecha = _formato_fecha(procedencia.get("consultado_en", ""))
    linea1 = (
        f"Fuente: {fuente} · avisos oficiales publicados por WFS público · "
        f"Consultado {fecha} (hora de Perú)"
    )
    draw.text((88, 1188), linea1, font=_fuente(16), fill=_rgb(_APAGADO))
    draw.text(
        (88, 1212),
        "El color indica el nivel publicado. Atalaya no crea ni reclasifica alertas.",
        font=_fuente(16),
        fill=_rgb(_APAGADO),
    )
    draw.text(
        (88, 1234),
        "La ausencia de avisos no garantiza que no haya peligro: sigue la información oficial.",
        font=_fuente(16),
        fill=_rgb(_APAGADO),
    )


def generar_infografia_png(datos: dict, tema: str, ambito: str) -> bytes:
    """Renderiza la infografía PNG (1080×1350) del tema y ámbito indicados."""
    resumen = construir_resumen(datos, tema, ambito)
    imagen = Image.new("RGB", (ANCHO, ALTO), _rgb(_FONDO))
    _dibujar_fondo(imagen)
    _dibujar_encabezado(imagen, ImageDraw.Draw(imagen))
    draw = ImageDraw.Draw(imagen)
    _dibujar_hoja(draw)

    total = resumen["total"]
    niveles = resumen["niveles"]
    max_rango = resumen["max_rango"]
    paleta = _PALETAS.get(max_rango if total else 0, _PALETAS[0])

    # Fila superior: procedencia + ámbito.
    draw.text(
        (88, 232),
        "SENAMHI · AVISOS OFICIALES VIGENTES",
        font=_fuente(19, True),
        fill=_rgb(_MAR),
    )
    ambito_texto = f"ÁMBITO: {resumen['ambito']['etiqueta'].upper()}"
    _etiqueta_pastilla(
        draw,
        992,
        226,
        ambito_texto,
        _fuente(17, True),
        _MAR_SUAVE,
        "#073b47",
        alto=34,
        relleno=16,
    )

    cursor = 274.0
    if total > 0:
        titular = resumen["tema"]["titular"]
    else:
        titular = "Sin avisos vigentes"
    fuente_titular = _fuente(62, True)
    lineas_titular = _limitar_lineas(draw, titular, fuente_titular, 904, 2)
    for linea in lineas_titular:
        draw.text((86, cursor), linea, font=fuente_titular, fill=_rgb(_TINTA))
        cursor += 72
    cursor += 4

    if total > 0:
        if resumen["ambito"]["nacional"]:
            regiones = resumen["regiones"]
            subtitulo = (
                f"{total} {_plural(total, 'aviso')} {_plural(total, 'oficial', 'oficiales')} "
                f"{_plural(total, 'vigente')} · {regiones} {_plural(regiones, 'región', 'regiones')}"
            )
            if resumen["sin_departamento"]:
                subtitulo += f" + {resumen['sin_departamento']} sin región asignada"
        else:
            subtitulo = (
                f"{resumen['ambito']['etiqueta']} · {total} "
                f"{_plural(total, 'aviso')} {_plural(total, 'oficial', 'oficiales')} "
                f"{_plural(total, 'vigente')}"
            )
    else:
        subtitulo = (
            f"{resumen['tema']['etiqueta']} · {resumen['ambito']['etiqueta']}: "
            "sin avisos publicados por SENAMHI en este momento."
        )
    fuente_sub = _fuente(24)
    for linea in _limitar_lineas(draw, subtitulo, fuente_sub, 904, 2):
        draw.text((88, cursor), linea, font=fuente_sub, fill=_rgb(_TINTA_SUAVE))
        cursor += 32
    cursor += 12

    if total > 0:
        etiqueta_badge = resumen["max_etiqueta"]
        if max_rango >= 4:
            etiqueta_badge = f"{etiqueta_badge} · EL NIVEL MÁS ALTO"
        else:
            etiqueta_badge = etiqueta_badge.upper()
        ancho_badge = draw.textlength(etiqueta_badge, font=_fuente(20, True)) + 44
        draw.rounded_rectangle(
            [88, cursor, 88 + ancho_badge, cursor + 42],
            radius=21,
            fill=_rgb(paleta["color"]),
        )
        draw.text(
            (88 + ancho_badge / 2, cursor + 21),
            etiqueta_badge,
            font=_fuente(20, True),
            fill=(255, 255, 255),
            anchor="mm",
        )
        cursor += 42 + 24
    else:
        cursor += 8

    limite_contenido = 1152.0

    if total > 0:
        draw.text(
            (88, cursor),
            "POR NIVEL PUBLICADO",
            font=_fuente(18, True),
            fill=_rgb(_APAGADO),
        )
        cursor += 30
        inicio_tarjetas = cursor
        cantidad_niveles = len(niveles)
        hueco = 12
        espacio = limite_contenido - inicio_tarjetas
        # Reserva para el bloque "Qué hacer" y reparte el alto entre las tarjetas.
        reserva_rec = 134 if cantidad_niveles >= 4 else 150
        alto_disponible_tarjetas = espacio - reserva_rec - 18
        alto_tarjeta = int(
            (alto_disponible_tarjetas - (cantidad_niveles - 1) * hueco) / max(1, cantidad_niveles)
        )
        alto_tarjeta = max(92, min(150, alto_tarjeta))
        for nivel in niveles:
            _dibujar_tarjeta_nivel(draw, cursor, alto_tarjeta, nivel)
            cursor += alto_tarjeta + hueco
        cursor += 8
        cursor = _dibujar_recomendaciones(draw, cursor, limite_contenido, resumen, paleta)
        if resumen.get("avisos_detalle"):
            cursor = _dibujar_detalles(draw, cursor + 16, limite_contenido, resumen)
    else:
        cursor += 20
        _dibujar_vacio(draw, cursor, limite_contenido, resumen)

    _dibujar_pie(draw, resumen)

    salida = io.BytesIO()
    imagen.save(salida, format="PNG", optimize=True)
    return salida.getvalue()
