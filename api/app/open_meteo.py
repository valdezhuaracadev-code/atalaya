"""Integración con Open-Meteo: pronóstico de lluvia y geocodificación.

Open-Meteo consolida modelos meteorológicos internacionales. No es una fuente
oficial peruana: sus datos no son avisos de SENAMHI ni alertas. Licencia
CC BY 4.0; la atribución a Open-Meteo.com es obligatoria.
"""

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .rainfall_contract import PronosticoDiezDias

BASE_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
TIMEOUT_SECONDS = 20
USER_AGENT = "Atalaya-FEN/0.1"
LICENCIA = "CC BY 4.0 (Open-Meteo); requiere atribución a Open-Meteo.com"
AVISO = (
    "Consolidación de modelos meteorológicos internacionales; "
    "no es un dato oficial de SENAMHI ni una alerta."
)


def _get_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def consultar(lat: float, lon: float) -> dict:
    """Lluvia diaria de 10 días para un punto (hora de Perú)."""
    query = urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": "precipitation_sum",
            "timezone": "America/Lima",
            "forecast_days": 10,
        }
    )
    return _get_json(f"{BASE_URL}?{query}")


def _nombre_corto(parte: str | None) -> str | None:
    """Quita el prefijo administrativo para una etiqueta legible."""
    if not parte:
        return None
    for prefijo in ("Provincia de ", "Departamento de ", "Región de ", "Region de "):
        if parte.startswith(prefijo):
            return parte[len(prefijo) :]
    return parte


def geocodificar(nombre: str) -> dict | None:
    """Primer lugar de Perú que coincide con ``nombre``, con etiqueta legible."""
    query = urlencode(
        {
            "name": nombre,
            "count": 5,
            "language": "es",
            "format": "json",
            "countryCode": "PE",
        }
    )
    payload = _get_json(f"{GEOCODING_URL}?{query}")

    for resultado in payload.get("results") or []:
        if resultado.get("country_code") not in (None, "PE"):
            continue
        partes: list[str] = []
        for parte in (
            _nombre_corto(resultado.get("name")),
            _nombre_corto(resultado.get("admin2")),
            _nombre_corto(resultado.get("admin1")),
        ):
            if parte and parte not in partes:
                partes.append(parte)
        return {
            "lat": resultado["latitude"],
            "lon": resultado["longitude"],
            "lugar": ", ".join([*partes, "Perú"]),
        }
    return None


def normalizar(
    payload: dict, lat: float, lon: float, consultado_en: str, lugar: str | None = None
) -> dict:
    """Convierte la respuesta de Open-Meteo al contrato ``lluvia-10-dias/v1``."""
    dias = [
        {"fecha": fecha, "valor_mm": valor, "estado": "modelo"}
        for fecha, valor in zip(
            payload["daily"]["time"], payload["daily"]["precipitation_sum"]
        )
    ]
    pronostico = PronosticoDiezDias.model_validate(
        {
            "contrato": "lluvia-10-dias/v1",
            "fuente": "open-meteo",
            "origen_datos": "modelo_meteorologico_internacional_no_oficial",
            "aviso": AVISO,
            "dias": dias,
        }
    )
    procedencia = {
        "fuente": "Open-Meteo",
        "url_consulta": BASE_URL,
        "consultado_en": consultado_en,
        "latitud": payload.get("latitude", lat),
        "longitud": payload.get("longitude", lon),
        "zona_horaria": payload.get("timezone", "America/Lima"),
        "licencia": LICENCIA,
        "oficial": False,
    }
    if lugar:
        procedencia["lugar"] = lugar
    return {
        "procedencia": procedencia,
        "pronostico": pronostico.model_dump(mode="json"),
    }
