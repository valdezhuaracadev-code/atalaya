#!/usr/bin/env python3
"""Inspect a local raster and run only locally verifiable COG basics.

This is intentionally not an authoritative COG validator: validating TIFF IFD
layout (and therefore Cloud Optimized GeoTIFF compliance) requires an
authoritative COG validator such as GDAL's validate_cloud_optimized_geotiff.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import rasterio
except ImportError:
    rasterio = None


def inspect(path: Path | None) -> dict:
    if rasterio is None:
        return {
            "status": "not_configured",
            "configured": False,
            "rasterio_available": False,
            "count": 0,
            "reason": "rasterio_not_installed",
        }
    if path is None:
        return {
            "status": "not_configured",
            "configured": False,
            "rasterio_available": True,
            "count": 0,
            "reason": "raster_not_provided",
        }

    if not path.is_file():
        raise FileNotFoundError(f"Archivo local no encontrado: {path}")

    with rasterio.open(path) as dataset:
        profile = dataset.profile
        blocks = dataset.block_shapes
        overviews = [dataset.overviews(index) for index in range(1, dataset.count + 1)]
        block_size = blocks[0] if blocks and len(set(blocks)) == 1 else None
        tiled = bool(profile.get("tiled"))
        square_tiled = bool(block_size and block_size[0] == block_size[1])
        reasonable_tile = bool(block_size and max(block_size) <= 512)
        overviews_present = any(overviews)
        dimensions = (dataset.width, dataset.height)
        overview_optional = max(dimensions) <= 512

        checks = {
            "geoTIFF_driver": profile.get("driver") == "GTiff",
            "tiled": tiled,
            "square_tile": square_tiled,
            "tile_size_le_512": reasonable_tile,
            "overviews_present": overviews_present or overview_optional,
            "crs_defined": dataset.crs is not None,
        }
        checks["basic_local_validation"] = all(checks.values())

        return {
            "path": str(path),
            "driver": profile.get("driver"),
            "width": dataset.width,
            "height": dataset.height,
            "count": dataset.count,
            "dtype": str(dataset.dtypes[0]) if dataset.dtypes else None,
            "crs": dataset.crs.to_string() if dataset.crs else None,
            "bounds": list(dataset.bounds),
            "block_shapes": blocks,
            "overviews": overviews,
            "checks": checks,
            "authoritative_cog_validation": False,
            "validation_scope": "basic local structural checks only; not IFD-layout COG validation",
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a local GeoTIFF/COG candidate")
    parser.add_argument("path", nargs="?", type=Path)
    args = parser.parse_args()

    if rasterio is None:
        print(json.dumps(inspect(args.path), ensure_ascii=False, indent=2))
        return 0
    if args.path is None:
        print(json.dumps(inspect(args.path), ensure_ascii=False, indent=2))
        return 0

    try:
        result = inspect(args.path)
    except (FileNotFoundError, rasterio.errors.RasterioError, OSError) as error:
        print(json.dumps({"error": str(error), "path": str(args.path)}, ensure_ascii=False))
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["checks"]["basic_local_validation"] else 1


if __name__ == "__main__":
    sys.exit(main())
