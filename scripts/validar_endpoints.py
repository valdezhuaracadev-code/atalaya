#!/usr/bin/env python3
import argparse
import csv
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "fuentes.csv"
OUTPUT = ROOT / "endpoint_validation.csv"
TIMEOUT_SECONDS = 20
USER_AGENT = "Atalaya-FEN/0.1 endpoint validation"
SOURCE_FIELDS = ["fuente", "tipo", "url", "metodo", "licencia"]
RESULT_FIELDS = [
    "estado", "codigo_http", "tipo_contenido", "ultima_modificacion",
    "tiempo_ms", "error", "verificado_en",
]
FIELDNAMES = SOURCE_FIELDS + RESULT_FIELDS


def validate(url: str) -> dict[str, str]:
    url = (url or "").strip()
    if not url:
        return {
            "estado": "pendiente_configuracion", "codigo_http": "",
            "tipo_contenido": "", "ultima_modificacion": "", "tiempo_ms": "",
            "error": "",
        }

    started = datetime.now(timezone.utc)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
            headers = response.headers
            return {
                "estado": "ok", "codigo_http": str(response.status),
                "tipo_contenido": headers.get("Content-Type", ""),
                "ultima_modificacion": headers.get("Last-Modified", ""),
                "tiempo_ms": f"{elapsed:.1f}", "error": "",
            }
    except HTTPError as exc:
        elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        return {
            "estado": "http_error", "codigo_http": str(exc.code),
            "tipo_contenido": "", "ultima_modificacion": "",
            "tiempo_ms": f"{elapsed:.1f}", "error": "",
        }
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        return {
            "estado": "error_acceso", "codigo_http": "",
            "tipo_contenido": "", "ultima_modificacion": "",
            "tiempo_ms": f"{elapsed:.1f}", "error": str(exc),
        }


def load_sources(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: el CSV no tiene encabezados")

        reader.fieldnames = [header.strip() if header is not None else "" for header in reader.fieldnames]
        headers = reader.fieldnames
        if len(set(headers)) != len(headers):
            raise ValueError(f"{path}: el CSV contiene columnas duplicadas")
        missing = [field for field in ("fuente", "url") if field not in headers]
        if missing:
            raise ValueError(f"{path}: faltan columnas requeridas: {', '.join(missing)}")

        rows = []
        for line_number, raw in enumerate(reader, start=2):
            if None in raw:
                raise ValueError(f"{path}:{line_number}: hay más valores que columnas")
            if not any((value or "").strip() for value in raw.values()):
                continue
            row = {field: (raw.get(field) or "").strip() for field in SOURCE_FIELDS}
            if not row["fuente"]:
                raise ValueError(f"{path}:{line_number}: 'fuente' no puede estar vacío")
            rows.append(row)

    return sorted(rows, key=lambda row: tuple(row[field].casefold() for field in SOURCE_FIELDS))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_results(rows: list[dict[str, str]], output_path: Path, verified_at: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            result = validate(row["url"])
            counts[result["estado"]] += 1
            writer.writerow({**row, **result, "verificado_en": verified_at})
    return counts


def print_summary(count: int, counts: Counter[str], output_path: Path) -> None:
    statuses = ["pendiente_configuracion", "ok", "http_error", "error_acceso"]
    detail = ", ".join(f"{status}={counts[status]}" for status in statuses)
    print(f"Resumen: total={count}; {detail}")
    print(f"Validación escrita en {output_path}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Valida los endpoints configurados en el CSV de fuentes.")
    parser.add_argument("input", nargs="?", type=Path, default=INPUT)
    parser.add_argument("output", nargs="?", type=Path, default=OUTPUT)
    parser.add_argument("--verificado-en", help="Marca reproducible de verificación (ISO 8601; por defecto, hora actual)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_sources(args.input)
        counts = write_results(rows, args.output, args.verificado_en or utc_now())
    except (OSError, csv.Error, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print_summary(len(rows), counts, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
