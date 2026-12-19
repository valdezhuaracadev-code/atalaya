#!/usr/bin/env python3
"""Probes for identified public official-source endpoints.

This script validates HTTP responses only. It does not interpret pages as APIs
or treat an HTML response as usable normalized data.
"""

import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


USER_AGENT = "Atalaya-FEN/0.1 source connector"
PROBES = {
    "senamhi-events": "https://servicios.senamhi.gob.pe/api/citizens/events",
    "senamhi-weather-active": "https://servicios.senamhi.gob.pe/api/risks/weather-warnings/actives",
    "senamhi-weather": "https://servicios.senamhi.gob.pe/api/risks/weather-warnings",
    "senamhi-hydrology": "https://servicios.senamhi.gob.pe/api/hydrology/warnings",
    "senamhi-fire": "https://servicios.senamhi.gob.pe/api/risks/fire-warnings",
    "sigrid-escenarios": "https://sigrid.cenepred.gob.pe/sigridv3/escenarios",
    "sigrid-fondes-zip": "https://sigrid.cenepred.gob.pe/sigridv3/storage/fondes/FONDES_relacion_distritos_nov26.zip",
    "dge-dengue-shiny": "https://app7.dge.gob.pe/maps2/shiny_metaxenicas_web/",
}


def fetch(url: str, timeout: int = 60) -> tuple[bytes, str]:
    last_error: Exception | None = None
    for attempt in range(3):
        request = Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urlopen(request, timeout=timeout) as response:
                return response.read(), response.headers.get("Content-Type", "")
        except HTTPError as exc:
            raise RuntimeError(f"HTTP {exc.code}: {url}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            last_error = RuntimeError(f"acceso fallido: {url}: {exc}")
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise last_error or RuntimeError(f"acceso fallido: {url}")


def persist(source_id: str, url: str, content: bytes, content_type: str, save_dir: Path) -> dict[str, object]:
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
    (source_dir / f"{stamp}.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def run(save_dir: Path | None = None) -> list[dict[str, str]]:
    rows = []
    for source_id, url in PROBES.items():
        try:
            content, content_type = fetch(url)
            if not content:
                raise RuntimeError("respuesta vacía")
            manifest = persist(source_id, url, content, content_type, save_dir) if save_dir else None
            kind = "api_json" if source_id.startswith("senamhi-") else "archive_or_page"
            rows.append({
                "source": source_id,
                "status": "probe_ok",
                "url": url,
                "content_type": content_type,
                "bytes": str(len(content)),
                "kind": kind,
                "raw_path": str(manifest["raw_path"]) if manifest else "",
            })
        except (RuntimeError, OSError) as exc:
            rows.append({
                "source": source_id,
                "status": "error",
                "url": url,
                "content_type": "",
                "bytes": "",
                "kind": "",
                "raw_path": "",
                "error": str(exc),
            })
    return rows


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["source", "status", "url", "content_type", "bytes", "kind", "raw_path", "error"]
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Probe identified official public sources.")
    parser.add_argument("--output", type=Path, default=Path("official_source_probe.csv"))
    parser.add_argument("--save-dir", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = run(args.save_dir)
    write_report(args.output, rows)
    print(f"Probe escrito en {args.output}")
    return 1 if any(row["status"] == "error" for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
