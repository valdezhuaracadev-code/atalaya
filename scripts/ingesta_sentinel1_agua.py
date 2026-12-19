#!/usr/bin/env python3
"""Máscara experimental de agua con Sentinel-1 RTC sobre una ventana del Perú.

Cadena de datos: Sentinel-1 (ESA/Copernicus) -> producto RTC (ASF/NASA) ->
catálogo abierto de Microsoft Planetary Computer.

No es una alerta ni una medición oficial de inundación: es una máscara
derivada por umbral sobre radar y debe presentarse como contexto.
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio import Affine
from rasterio.features import shapes
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from shapely import set_precision
from shapely.geometry import mapping, shape
from shapely.ops import transform as transformar_geometria

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"
USER_AGENT = "Atalaya-FEN/0.1 ingesta"

ROOT = Path(__file__).resolve().parent.parent
SALIDA = ROOT / "data" / "phase2" / "real" / "sentinel1_agua_piura.geojson"

# Ventana aproximada de Piura ciudad y alrededores (oeste, sur, este, norte).
BBOX_PIURA = [-80.9, -5.5, -80.3, -4.8]

LICENCIA = (
    "Sentinel-1: Copernicus (ESA). Producto RTC: ASF (NASA). "
    "Acceso: Microsoft Planetary Computer."
)
AVISO = (
    "Máscara experimental de agua derivada de radar; "
    "no es una alerta ni una medición oficial de inundación."
)


def _get_json(url: str, payload: dict | None = None) -> dict:
    datos = None if payload is None else json.dumps(payload).encode()
    peticion = urllib.request.Request(
        url, data=datos, headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(peticion, timeout=60) as respuesta:
        return json.load(respuesta)


def _firmar(href: str) -> str:
    """Firma temporal (SAS) de un activo del Planetary Computer."""
    return _get_json(SAS + "?" + urllib.parse.urlencode({"href": href}))["href"]


def buscar_escena(bbox: list[float], inicio: str, fin: str) -> dict:
    cuerpo = {
        "collections": ["sentinel-1-rtc"],
        "bbox": bbox,
        "datetime": f"{inicio}T00:00:00Z/{fin}T23:59:59Z",
        "limit": 10,
    }
    escenas = _get_json(STAC + "/search", cuerpo).get("features") or []
    if not escenas:
        raise ValueError("No hay escenas Sentinel-1 RTC para esa ventana y fechas.")
    return max(escenas, key=lambda e: e["properties"].get("datetime") or "")


def leer_banda(href: str, bbox: list[float], ancho_max: int) -> tuple[np.ndarray, Affine, object]:
    """Lee una ventana geoespacial decimada de un COG remoto."""
    with rasterio.open(href) as src:
        oeste, sur, este, norte = transform_bounds("EPSG:4326", src.crs, *bbox)
        ventana = from_bounds(oeste, sur, este, norte, transform=src.transform)
        ventana = ventana.round_offsets().round_lengths()
        ancho = min(ancho_max, max(1, int(ventana.width)))
        alto = max(1, round(ventana.height * ancho / ventana.width))
        datos = src.read(
            1, window=ventana, out_shape=(alto, ancho), boundless=True, masked=True
        ).filled(np.nan)
        transformada = src.window_transform(ventana) * Affine.scale(
            ventana.width / ancho, ventana.height / alto
        )
        return datos.astype("float32"), transformada, src.crs


def poligonos_agua(
    mascara: np.ndarray, transformada: Affine, crs: object, area_min_m2: float
):
    """Polígonos de agua filtrados por área y reproyectados a EPSG:4326."""
    a_wgs84 = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    salida = []
    area_total = 0.0
    for geometria, valor in shapes(
        mascara.astype("uint8"), mask=mascara, transform=transformada
    ):
        if valor != 1:
            continue
        poligono = shape(geometria)
        if poligono.area < area_min_m2:
            continue
        poligono = poligono.simplify(5.0, preserve_topology=True)
        area_total += poligono.area
        poligono = set_precision(transformar_geometria(a_wgs84.transform, poligono), 0.00001)
        if poligono.is_empty:
            continue
        salida.append(
            {
                "type": "Feature",
                "properties": {"clase": "agua_probable"},
                "geometry": mapping(poligono),
            }
        )
    return salida, area_total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera una máscara experimental de agua Sentinel-1 (RTC)."
    )
    parser.add_argument(
        "--bbox",
        default=",".join(str(v) for v in BBOX_PIURA),
        help="Ventana oeste,sur,este,norte en EPSG:4326 (por defecto Piura ciudad).",
    )
    parser.add_argument("--dias", type=int, default=45, help="Días hacia atrás a buscar.")
    parser.add_argument("--umbral-vv", type=float, default=0.02, help="Umbral VV (potencia).")
    parser.add_argument("--umbral-vh", type=float, default=0.01, help="Umbral VH (potencia).")
    parser.add_argument("--area-min-ha", type=float, default=1.0, help="Área mínima en ha.")
    parser.add_argument("--ancho-max", type=int, default=1800, help="Ancho máximo en píxeles.")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    parser.add_argument("--vista", type=Path, default=None, help="PNG de comprobación opcional.")
    args = parser.parse_args(argv)

    bbox = [float(v) for v in args.bbox.split(",")]
    if len(bbox) != 4:
        print("Error: --bbox requiere oeste,sur,este,norte", file=sys.stderr)
        return 2

    hoy = date.today()
    inicio = (hoy - timedelta(days=args.dias)).isoformat()
    fin = hoy.isoformat()

    try:
        escena = buscar_escena(bbox, inicio, fin)
        vv, transformada, crs = leer_banda(
            _firmar(escena["assets"]["vv"]["href"]), bbox, args.ancho_max
        )
        vh, _, _ = leer_banda(
            _firmar(escena["assets"]["vh"]["href"]), bbox, args.ancho_max
        )

        valida = np.isfinite(vv) & np.isfinite(vh) & (vv > 0) & (vh > 0)
        mascara = valida & (vv < args.umbral_vv) & (vh < args.umbral_vh)
        features, area_m2 = poligonos_agua(
            mascara, transformada, crs, args.area_min_ha * 10000
        )

        procedencia = {
            "fuente": "Sentinel-1 RTC (ESA/Copernicus; procesado por ASF/NASA)",
            "acceso": "Microsoft Planetary Computer (STAC abierto)",
            "escena": escena["id"],
            "fecha_escena": escena["properties"].get("datetime"),
            "consultado_en": datetime.now(timezone.utc).isoformat(),
            "ventana_bbox": bbox,
            "crs_origen": str(crs),
            "resolucion_m": round(abs(transformada.a), 1),
            "metodo": (
                f"Umbral experimental en potencia RTC: VV < {args.umbral_vv} "
                f"(≈ -17 dB) y VH < {args.umbral_vh} (≈ -20 dB); "
                f"polígonos de al menos {args.area_min_ha} ha."
            ),
            "licencia": LICENCIA,
            "oficial": False,
            "aviso": AVISO,
        }
        coleccion = {"type": "FeatureCollection", "features": features}
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(
            json.dumps(
                {"procedencia": procedencia, "geometria": coleccion},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        if args.vista:
            gris = 10 * np.log10(np.clip(vv, 1e-6, None))
            bajo, alto = np.nanpercentile(gris, [2, 98])
            pixeles = (np.clip((gris - bajo) / (alto - bajo), 0, 1) * 255).astype("uint8")
            rgb = np.dstack([pixeles, pixeles, pixeles])
            rgb[mascara] = [255, 90, 60]
            args.vista.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgb).save(args.vista)

        print(
            f"Escena {escena['id']} ({procedencia['fecha_escena']}): "
            f"{len(features)} polígonos, {area_m2 / 10000:.1f} ha de agua probable."
        )
        print(f"Guardado en {args.salida}")
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
