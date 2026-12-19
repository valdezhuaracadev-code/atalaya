#!/usr/bin/env python3
"""Descarga lluvia diaria de 10 días (Open-Meteo) y guarda un snapshot con procedencia.

No es una fuente oficial: son modelos meteorológicos internacionales
consolidados por Open-Meteo, con atribución y licencia CC BY 4.0.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.app.open_meteo import (  # noqa: E402
    AVISO,
    BASE_URL,
    LICENCIA,
    consultar,
    normalizar,
)

SALIDA = ROOT / "data" / "phase2" / "real" / "open_meteo_lluvia.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Descarga lluvia de 10 días desde Open-Meteo.")
    parser.add_argument("--lat", type=float, default=-12.05, help="Latitud del punto (por defecto Lima)")
    parser.add_argument("--lon", type=float, default=-77.05, help="Longitud del punto (por defecto Lima)")
    parser.add_argument(
        "--lugar",
        default="Lima, Perú",
        help="Nombre legible del punto de consulta (por defecto Lima, Perú)",
    )
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)
    try:
        payload = consultar(args.lat, args.lon)
        snapshot = normalizar(
            payload, args.lat, args.lon, datetime.now(timezone.utc).isoformat(), args.lugar
        )
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    total = sum(day["valor_mm"] or 0 for day in snapshot["pronostico"]["dias"])
    print(f"Snapshot escrito en {args.salida} (10 días, total {total:.1f} mm)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
