#!/usr/bin/env python3
"""Calculate NOAA OISST SST rolling windows (24h, 72h, 10d)."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rio_cogeo.cogeo import cog_translate, cog_validate


WINDOWS = (("24h", 1), ("72h", 3), ("10d", 10))


def calculate(source: Path) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    with rasterio.open(f"netcdf:{source}:sst") as src:
        data = src.read(masked=True)
        transform = src.transform
        bounds = list(src.bounds)
        crs = src.crs or CRS.from_epsg(4326)
        profile = src.profile
    nodata = profile.get("nodata", -999.0)
    results = {}
    arrays = {}
    for name, days in WINDOWS:
        window = data[-days:]
        mean = np.ma.mean(window, axis=0)
        arrays[name] = mean.filled(nodata).astype("float32")
        valid = mean.compressed()
        results[name] = {
            "days": days,
            "valid_cells": int(valid.size),
            "mean_celsius": float(valid.mean()) if valid.size else None,
            "min_celsius": float(valid.min()) if valid.size else None,
            "max_celsius": float(valid.max()) if valid.size else None,
        }
    return {
        "source": str(source),
        "count_bands": data.shape[0],
        "bounds": bounds,
        "crs": crs.to_string(),
        "transform": [transform.a, transform.b, transform.c, transform.d, transform.e, transform.f],
        "windows": results,
    }, arrays


def write_cogs(source: Path, output_dir: Path) -> dict[str, str]:
    metadata, arrays = calculate(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(f"netcdf:{source}:sst") as src:
        profile = src.profile
        transform = src.transform
        crs = src.crs or CRS.from_epsg(4326)
        height, width = src.height, src.width

    outputs = {}
    for name, data in arrays.items():
        intermediate = output_dir / f"noaa-sst-{name}.source.tif"
        output = output_dir / f"noaa-sst-{name}.cog.tif"
        profile_tif = {
            "driver": "GTiff",
            "height": height,
            "width": width,
            "count": 1,
            "dtype": "float32",
            "crs": crs,
            "transform": transform,
            "nodata": -999.0,
        }
        with rasterio.open(intermediate, "w", **profile_tif) as dst:
            dst.write(data, 1)
        cog_translate(
            intermediate,
            output,
            {"driver": "GTiff", "compress": "DEFLATE", "tiled": True, "blockxsize": 512, "blockysize": 512},
            nodata=-999.0,
        )
        is_valid, errors, _warnings = cog_validate(output)
        if not is_valid:
            raise RuntimeError(f"COG inválido {output}: {errors}")
        intermediate.unlink(missing_ok=True)
        outputs[name] = str(output)
    (output_dir / "metadata.json").write_text(
        json.dumps({**metadata, "outputs": outputs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("data/cogs/noaa-windows"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    write_cogs(args.source, args.output_dir)
    print(f"Ventanas NOAA COG creadas en {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
