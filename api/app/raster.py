from typing import Any


def inspect_cog(_url: str) -> dict[str, Any]:
    """COG/raster foundation: intentionally unimplemented.

    Do not call this for operational decisions. It must not fabricate metadata.
    """
    raise NotImplementedError("COG/raster inspection is pending Phase 2 implementation")
