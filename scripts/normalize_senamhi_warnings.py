#!/usr/bin/env python3
"""Normalize the public SENAMHI active weather-warning API response."""

import argparse
import csv
import json
from pathlib import Path
from urllib.request import Request, urlopen


URL = "https://servicios.senamhi.gob.pe/api/risks/weather-warnings/actives"
USER_AGENT = "Atalaya-FEN/0.1 source connector"


def fetch(url: str = URL) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=60) as response:
        return response.read()


def normalize(payload: bytes) -> list[dict[str, object]]:
    document = json.loads(payload.decode("utf-8"))
    rows = document.get("data")
    if not isinstance(rows, list):
        raise RuntimeError("respuesta SENAMHI inesperada: data no es una lista")
    return rows


def write_csv(rows: list[dict[str, object]], output: Path) -> None:
    fields = [
        "id", "number", "year", "mapNumber", "startDate", "endDate",
        "emissionDate", "pmtilesUrl", "sourceLayer", "maxZoom", "bbox",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "id": row.get("id"),
                "number": row.get("number"),
                "year": row.get("year"),
                "mapNumber": row.get("mapNumber"),
                "startDate": row.get("startDate"),
                "endDate": row.get("endDate"),
                "emissionDate": row.get("emissionDate"),
                "pmtilesUrl": row.get("pmtilesUrl"),
                "sourceLayer": row.get("sourceLayer"),
                "maxZoom": row.get("maxZoom"),
                "bbox": json.dumps(row.get("bbox"), ensure_ascii=False) if row.get("bbox") is not None else "",
            })


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/normalized/senamhi-weather-active.csv"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = args.input.read_bytes() if args.input else fetch()
    rows = normalize(payload)
    write_csv(rows, args.output)
    print(f"{len(rows)} avisos escritos en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
