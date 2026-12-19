#!/usr/bin/env bash
set -euo pipefail

: "${BASE_URL:?Set BASE_URL to an authorized non-production target}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if command -v k6 >/dev/null 2>&1; then
  k6 run -e "BASE_URL=$BASE_URL" "$script_dir/phase4-smoke.js"
  exit
fi

command -v docker >/dev/null || { echo "k6 is not installed and Docker is unavailable" >&2; exit 2; }
docker info >/dev/null || { echo "k6 is not installed and Docker daemon is unavailable" >&2; exit 2; }
docker image inspect grafana/k6:latest >/dev/null 2>&1 ||
  docker pull grafana/k6:latest >/dev/null

# The bind mount is read-only and is only used to execute the repository script.
docker run --rm \
  --add-host=host.docker.internal:host-gateway \
  -e "BASE_URL=$BASE_URL" \
  -v "$script_dir:/work:ro" -w /work \
  grafana/k6:latest run -e "BASE_URL=$BASE_URL" phase4-smoke.js
