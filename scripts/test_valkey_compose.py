#!/usr/bin/env python3
"""Run a best-effort Valkey round-trip against the Compose cache service."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ROOT / "compose.yaml"
KEY = "phase2-compose-runtime-test"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> int:
    if not COMPOSE.is_file():
        print(json.dumps({"deployed": None, "error": "compose.yaml not found"}))
        return 2

    docker = run("docker", "--version")
    if docker.returncode != 0:
        print(json.dumps({"deployed": None, "error": "Docker CLI unavailable"}))
        return 2

    ps = run("docker", "compose", "-f", str(COMPOSE), "ps", "--status", "running", "cache")
    if ps.returncode != 0:
        print(json.dumps({"deployed": None, "error": ps.stderr.strip() or "Compose query failed"}))
        return 2
    if "cache" not in ps.stdout:
        print(json.dumps({"deployed": False, "reason": "Compose cache service is not running"}))
        return 3

    prefix = ["docker", "compose", "-f", str(COMPOSE), "exec", "-T", "cache", "valkey-cli"]
    ping = run(*prefix, "ping")
    set_result = run(*prefix, "set", KEY, "ok", "PX", "5000")
    get_result = run(*prefix, "get", KEY)
    delete_result = run(*prefix, "del", KEY)

    success = (
        ping.returncode == 0
        and ping.stdout.strip() == "PONG"
        and set_result.stdout.strip() == "OK"
        and get_result.stdout.strip() == "ok"
        and delete_result.returncode == 0
    )
    print(json.dumps({
        "deployed": True,
        "ping": ping.stdout.strip(),
        "set": set_result.stdout.strip(),
        "get": get_result.stdout.strip(),
        "round_trip": success,
    }))
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
