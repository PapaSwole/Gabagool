#!/usr/bin/env python3
"""Copy or refresh the R8 GIS cache into the gitignored pipeline cache."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r8_valley"
TMP = Path("/tmp/r8_cache")
NEEDED = [
    "bbox.json",
    "osm_tiles.json",
    "lariac_buildings.geojson",
    "ms_footprints.geojson",
]


def cache_ready(folder: Path) -> bool:
    if not folder.exists():
        return False
    if not (folder / "lariac_buildings.geojson").exists():
        return False
    if not (folder / "ms_footprints.geojson").exists():
        return False
    tiles = list(folder.glob("osm_*.json"))
    return len(tiles) >= 2


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    src = TMP if cache_ready(TMP) else CACHE
    if src != CACHE and cache_ready(src):
        for path in src.iterdir():
            dest = CACHE / path.name
            if path.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(path, dest)
            else:
                shutil.copy2(path, dest)
    summary = {
        "cache": str(CACHE),
        "ready": cache_ready(CACHE),
        "osmTiles": len(list(CACHE.glob("osm_r*.json"))),
        "hasLariac": (CACHE / "lariac_buildings.geojson").exists(),
        "hasMs": (CACHE / "ms_footprints.geojson").exists(),
    }
    (CACHE / "cache_status.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if not summary["ready"]:
        raise SystemExit("R8 GIS cache is incomplete")


if __name__ == "__main__":
    main()
