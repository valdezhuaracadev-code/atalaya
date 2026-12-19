#!/usr/bin/env python3
"""Submit bounded CHIRPS ClimateSERV requests and retrieve 24h/72h/10d sums."""

import argparse
import csv
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE = "https://climateserv.servirglobal.net/api/"
USER_AGENT = "Atalaya-FEN/0.1 CHIRPS connector"
GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[-75, -12], [-74, -12], [-74, -11], [-75, -11], [-75, -12]]],
}


def get(path: str, params: dict | None = None) -> object:
    url = BASE + path + "/?" + urlencode(params or {})
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def submit(start: str, end: str) -> str:
    geometry = json.dumps(GEOMETRY, separators=(",", ":"))
    result = get("submitDataRequest", {
        "datatype": 0,
        "begintime": start,
        "endtime": end,
        "intervaltype": 0,
        "operationtype": 5,
        "dateType_Category": "default",
        "isZip_CurrentDataType": "false",
        "geometry": geometry,
    })
    if not isinstance(result, list) or not result:
        raise RuntimeError(f"respuesta submit inesperada: {result}")
    return str(result[0])


def wait(job_id: str, timeout_seconds: int = 300) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        progress = get("getDataRequestProgress", {"id": job_id})
        if isinstance(progress, list) and progress and float(progress[0]) >= 100:
            return
        time.sleep(5)
    raise TimeoutError(job_id)


def retrieve(job_id: str) -> dict:
    return get("getDataFromRequest", {"id": job_id})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/chirps_climateserv_windows.csv"))
    parser.add_argument("--timeout", type=int, default=300)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    windows = (
        ("24h", "04/01/2018", "04/01/2018"),
        ("72h", "04/01/2018", "04/03/2018"),
        ("10d", "04/01/2018", "04/10/2018"),
    )
    rows = []
    for name, start, end in windows:
        job_id = submit(start, end)
        wait(job_id, args.timeout)
        result = retrieve(job_id)
        data = result.get("data", []) if isinstance(result, dict) else []
        values = [float(granule.get("raw_value", 0)) for granule in data if isinstance(granule, dict)]
        rows.append({
            "window": name,
            "start": start,
            "end": end,
            "job_id": job_id,
            "granules": len(data),
            "sum_raw_values": sum(values),
        })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} ventanas escritas en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
