#!/usr/bin/env python3
"""Normalize already downloaded official-source evidence.

This script is intentionally not an ingestion claim: it validates local files
and converts known formats to CSV for inspection.
"""

import argparse
import csv
import re
import subprocess
from pathlib import Path


def normalize_dge(workbook: Path, output: Path) -> int:
    try:
        import openpyxl
    except ImportError as exc:
        raise RuntimeError("openpyxl is required") from exc

    source = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    sheet = source.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise RuntimeError("workbook empty")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerows(rows)
    source.close()
    return len(rows)


ROW_PATTERN = re.compile(
    r"^\s*(\d+)\s+(.*?)\s+(\d{6})\s+(Muy Bajo|Bajo|Medio|Alto|Muy Alto)\s*(.*)$",
    re.MULTILINE,
)


def normalize_sigrid_pdf(pdf: Path, output: Path) -> int:
    pdftotext = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), "-"],
        check=False,
        capture_output=True,
    )
    if pdftotext.returncode != 0:
        raise RuntimeError(pdftotext.stderr.decode("utf-8", errors="replace").strip() or "pdftotext failed")
    text = pdftotext.stdout.decode("utf-8", errors="replace")

    seen = set()
    rows = []
    for match in ROW_PATTERN.finditer(text):
        number, middle, ubigeo, risk, document = match.groups()
        parts = [part.strip() for part in re.split(r"\s{2,}", middle.strip()) if part.strip()]
        if len(parts) < 3:
            continue
        department, province, district = parts[:3]
        key = (number, ubigeo)
        if key in seen:
            continue
        seen.add(key)
        rows.append([number, department, province, district, ubigeo, risk, document.strip()])

    if not rows:
        raise RuntimeError("no SIGRID rows parsed")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(["numero", "departamento", "provincia", "distrito", "ubigeo", "riesgo", "documento"])
        writer.writerows(rows)
    return len(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize downloaded DGE and SIGRID evidence.")
    parser.add_argument("--dge-xlsx", type=Path)
    parser.add_argument("--dge-output", type=Path, default=Path("data/normalized/dge-dengue.csv"))
    parser.add_argument("--sigrid-pdf", type=Path)
    parser.add_argument("--sigrid-output", type=Path, default=Path("data/normalized/sigrid-fondes.csv"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.dge_xlsx and not args.sigrid_pdf:
        raise RuntimeError("provide --dge-xlsx and/or --sigrid-pdf")
    if args.dge_xlsx:
        print(f"DGE rows: {normalize_dge(args.dge_xlsx, args.dge_output)}")
    if args.sigrid_pdf:
        print(f"SIGRID rows: {normalize_sigrid_pdf(args.sigrid_pdf, args.sigrid_output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
