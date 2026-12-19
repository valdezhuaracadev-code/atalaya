#!/usr/bin/env python3
"""Minimal public-source probes for NOAA OISST ERDDAP and CHIRPS.

This module only downloads content requested explicitly by the caller. It does
not claim that a successful catalog page is a usable data/API connector.
"""

import argparse
import csv
import hashlib
import sys
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


NOAA_DATASET = "ncdc_oisst_v2_avhrr_by_time_zlev_lat_lon"
NOAA_BASE = "https://www.ncei.noaa.gov/erddap/griddap/" + NOAA_DATASET
CHIRPS_BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v2.0/global_daily/"
USER_AGENT = "Atalaya-FEN/0.1 source connector"


def fetch(url: str, timeout: int = 60) -> tuple[bytes, str]:
    last_error: Exception | None = None
    for attempt in range(3):
        request = Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urlopen(request, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                return response.read(), content_type
        except HTTPError as exc:
            last_error = RuntimeError(f"HTTP {exc.code}: {url}")
            break
        except (URLError, TimeoutError, OSError) as exc:
            last_error = RuntimeError(f"acceso fallido: {url}: {exc}")
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise last_error or RuntimeError(f"acceso fallido: {url}")


def persist_raw(source_id: str, url: str, content: bytes, content_type: str, save_dir: Path) -> dict[str, str]:
    source_dir = save_dir / source_id
    source_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = source_dir / f"{stamp}.raw"
    raw_path.write_bytes(content)
    manifest = {
        "source": source_id,
        "url": url,
        "obtenida_en": datetime.now(timezone.utc).isoformat(),
        "content_type": content_type,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "raw_path": str(raw_path),
    }
    (source_dir / f"{stamp}.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def noaa_probe(save_dir: Path | None = None) -> dict[str, str]:
    url = NOAA_BASE + ".csv?" + quote(
        "sst[(2025-01-01T00:00:00Z)][0][0][0]",
        safe=",:()/",
    )
    content, content_type = fetch(url)
    if b"sst" not in content:
        raise RuntimeError("respuesta NOAA inesperada: no contiene columna sst")
    manifest = None
    if save_dir is not None:
        manifest = persist_raw("noaa-oisst", url, content, content_type, save_dir)
    return {
        "source": "NOAA OISST",
        "status": "probe_ok",
        "url": url,
        "content_type": content_type,
        "sha256": hashlib.sha256(content).hexdigest(),
        "bytes": str(len(content)),
        "raw_path": manifest["raw_path"] if manifest else "",
    }


def chirps_probe(save_dir: Path | None = None) -> dict[str, str]:
    content, content_type = fetch(CHIRPS_BASE)
    text = content.decode("utf-8", errors="replace").lower()
    if "index of" not in text and "global_daily" not in text:
        raise RuntimeError("respuesta CHIRPS inesperada")
    manifest = None
    if save_dir is not None:
        manifest = persist_raw("chirps", CHIRPS_BASE, content, content_type, save_dir)
    return {
        "source": "CHIRPS",
        "status": "catalog_ok",
        "url": CHIRPS_BASE,
        "content_type": content_type,
        "sha256": hashlib.sha256(content).hexdigest(),
        "bytes": str(len(content)),
        "raw_path": manifest["raw_path"] if manifest else "",
    }


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["source", "status", "url", "content_type", "sha256", "bytes"]
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Probes NOAA OISST and CHIRPS public sources.")
    parser.add_argument("--output", type=Path, default=Path("source_probe.csv"))
    parser.add_argument("--save-dir", type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    rows = []
    probes = (
        ("NOAA OISST", NOAA_BASE, lambda: noaa_probe(args.save_dir)),
        ("CHIRPS", CHIRPS_BASE, lambda: chirps_probe(args.save_dir)),
    )
    for source, url, probe in probes:
        try:
            rows.append(probe())
        except RuntimeError as exc:
            rows.append({
                "source": source,
                "status": "error",
                "url": url,
                "content_type": "",
                "sha256": "",
                "bytes": "",
                "raw_path": "",
                "error": str(exc),
            })
    fields = ["source", "status", "url", "content_type", "sha256", "bytes", "raw_path", "error"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Probe escrito en {args.output}")
    return 1 if any(row["status"] == "error" for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
