#!/usr/bin/env python3
"""Normalize a bounded NOAA OISST NetCDF SST subdataset to an inspected COG."""

import argparse
from pathlib import Path

import rasterio
from rasterio.transform import from_origin
from rio_cogeo.cogeo import cog_translate
from rio_cogeo.cogeo import cog_validate


def make_geotiff(source: Path, output: Path) -> None:
    with rasterio.open(f"netcdf:{source}:sst") as src:
        data = src.read(1)
        west, south, east, north = src.bounds
        transform = from_origin(west, north, (east - west) / src.width, (north - south) / src.height)
        profile = {
            "driver": "GTiff",
            "height": src.height,
            "width": src.width,
            "count": 1,
            "dtype": data.dtype,
            "crs": "EPSG:4326",
            "transform": transform,
            "nodata": src.nodata,
        }
        with rasterio.open(output, "w", **profile) as dst:
            dst.write(data, 1)


def translate_cog(source: Path, output: Path) -> None:
    cog_translate(
        source,
        output,
        {"driver": "GTiff", "compress": "DEFLATE", "tiled": True, "blockxsize": 512, "blockysize": 512},
        nodata=-999.0,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    intermediate = args.output.with_suffix(".source.tif")
    make_geotiff(args.source, intermediate)
    translate_cog(intermediate, args.output)
    is_valid, errors, _warnings = cog_validate(args.output)
    if not is_valid:
        raise RuntimeError(f"COG validation failed: {errors}")
    print(f"COG válido: {args.output}")
    intermediate.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
