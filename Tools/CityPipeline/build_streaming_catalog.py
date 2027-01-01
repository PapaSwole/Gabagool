#!/usr/bin/env python3
"""Build the runtime cell-streaming catalog from committed city manifests.

Reads:
  - Assets/_Project/City/Data/vegas_manifest.json (generated ring cells + district shells)
  - Assets/_Project/City/Data/ring01/s*_layout.json (Ring 1 fallback if the manifest has no cells)
  - Assets/_Project/City/Data/city_manifest.json (held Fremont cells)

Writes:
  - Assets/_Project/City/Resources/GabagoolCity/streaming_catalog.json

The catalog is what CityCellStreamer loads at runtime. Re-run after regenerating
rings or merging a Ring 1 sector so newly committed cells stream.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Assets/_Project/City/Data"
OUT_DIR = ROOT / "Assets/StreamingAssets/GabagoolCity"
OUT_PATH = OUT_DIR / "streaming_catalog.json"
LEGACY_RESOURCES_PATH = ROOT / "Assets/_Project/City/Resources/GabagoolCity/streaming_catalog.json"
CELL_SIZE = 128.0


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def cell_record(raw: dict, district_id: str, default_path_fmt: str) -> dict:
    x = int(raw["x"])
    z = int(raw["z"])
    scene_name = raw.get("sceneName") or default_path_fmt.format(x=x, z=z)
    scene_path = raw.get("scenePath") or ""
    min_x = float(raw.get("minX", x * CELL_SIZE))
    max_x = float(raw.get("maxX", (x + 1) * CELL_SIZE))
    min_z = float(raw.get("minZ", z * CELL_SIZE))
    max_z = float(raw.get("maxZ", (z + 1) * CELL_SIZE))
    return {
        "districtId": district_id,
        "x": x,
        "z": z,
        "sceneName": scene_name,
        "scenePath": scene_path,
        "minX": min_x,
        "maxX": max_x,
        "minZ": min_z,
        "maxZ": max_z,
        "buildingCount": int(raw.get("buildingCount", 0)),
        "dressingCount": int(raw.get("dressingCount", 0)),
    }


def vegas_districts(manifest: dict) -> list[dict]:
    districts = []
    offset = manifest.get("worldOffset") or {"x": 0, "y": 0, "z": 0}
    for ring in manifest.get("rings", []):
        cells = ring.get("cells") or []
        if not cells:
            continue
        ring_id = ring["id"]
        index = int(ring.get("index", 0))
        district_id = f"vegas_r{index:02d}"
        districts.append(
            {
                "id": district_id,
                "displayName": ring.get("displayName", district_id),
                "kind": "vegas",
                "includeByDefault": True,
                "districtSceneName": ring.get("districtSceneName") or f"Vegas_R{index:02d}_District",
                "districtScenePath": ring.get("districtScenePath")
                or f"Assets/_Project/City/Vegas/Vegas_R{index:02d}/Vegas_R{index:02d}_District.unity",
                "worldOffset": offset,
                "cells": [
                    cell_record(c, district_id, f"Vegas_R{index:02d}_Cell_{{x}}_{{z}}")
                    for c in cells
                ],
            }
        )
    return districts


def ring01_district(existing_ids: set[str]) -> dict | None:
    if "vegas_r01" in existing_ids:
        return None
    layout_dir = DATA / "ring01"
    if not layout_dir.is_dir():
        return None

    cells = []
    seen = set()
    for path in sorted(layout_dir.glob("s*_layout.json")):
        layout = load_json(path)
        for raw in layout.get("cells") or []:
            rec = cell_record(raw, "vegas_r01", "Vegas_R01_Cell_{x}_{z}")
            if rec["sceneName"] in seen:
                continue
            seen.add(rec["sceneName"])
            cells.append(rec)

    if not cells:
        return None

    cells.sort(key=lambda c: (c["x"], c["z"]))
    return {
        "id": "vegas_r01",
        "displayName": "Surrounding Downtown, Arts District, Medical District",
        "kind": "vegas",
        "includeByDefault": True,
        "districtSceneName": "Vegas_R01_District",
        "districtScenePath": "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity",
        "worldOffset": {"x": 0, "y": 0, "z": 0},
        "cells": cells,
    }


def fremont_district(city_manifest: dict) -> dict | None:
    for district in city_manifest.get("districts") or []:
        if district.get("id") != "fremont":
            continue
        cells = [
            cell_record(c, "fremont", "Fremont_Cell_{x}_{z}")
            for c in district.get("cells") or []
        ]
        if not cells:
            return None
        return {
            "id": "fremont",
            "displayName": district.get("displayName", "Fremont"),
            "kind": "fremont",
            "includeByDefault": False,
            "districtSceneName": district.get("districtSceneName", "Fremont_District"),
            "districtScenePath": district.get(
                "districtScenePath", "Assets/_Project/City/Fremont/Fremont_District.unity"
            ),
            "worldOffset": district.get("worldOffset") or {"x": 0, "y": 0, "z": 0},
            "cells": cells,
        }
    return None


CELL_NAME = {
    "vegas": re.compile(r"^Vegas_R(\d+)_Cell_(-?\d+)_(-?\d+)$"),
    "fremont": re.compile(r"^Fremont_Cell_(-?\d+)_(-?\d+)$"),
}


def discover_disk_cells(districts: list[dict]) -> None:
    """Add any committed cell scene that a layout/manifest missed.

    Sector helpers sometimes land scenes before the shared manifest lists them.
    AABB comes from the 128 m grid encoded in the scene name.
    """
    by_id = {d["id"]: d for d in districts}
    scans = [
        ("vegas", ROOT / "Assets/_Project/City/Vegas"),
        ("fremont", ROOT / "Assets/_Project/City/Fremont/Cells"),
    ]
    for kind, folder in scans:
        if not folder.exists():
            continue
        pattern = CELL_NAME[kind]
        for scene in folder.rglob("*.unity"):
            match = pattern.match(scene.stem)
            if not match:
                continue
            if kind == "vegas":
                ring = int(match.group(1))
                x = int(match.group(2))
                z = int(match.group(3))
                district_id = f"vegas_r{ring:02d}"
            else:
                x = int(match.group(1))
                z = int(match.group(2))
                district_id = "fremont"

            district = by_id.get(district_id)
            if district is None:
                district = {
                    "id": district_id,
                    "displayName": district_id,
                    "kind": kind,
                    "includeByDefault": kind == "vegas",
                    "districtSceneName": (
                        f"Vegas_R{int(district_id[-2:]):02d}_District" if kind == "vegas" else "Fremont_District"
                    ),
                    "districtScenePath": (
                        f"Assets/_Project/City/Vegas/Vegas_R{int(district_id[-2:]):02d}/Vegas_R{int(district_id[-2:]):02d}_District.unity"
                        if kind == "vegas"
                        else "Assets/_Project/City/Fremont/Fremont_District.unity"
                    ),
                    "worldOffset": {"x": 0, "y": 0, "z": 0},
                    "cells": [],
                }
                districts.append(district)
                by_id[district_id] = district

            known = {c["sceneName"] for c in district["cells"]}
            if scene.stem in known:
                continue
            district["cells"].append(
                {
                    "districtId": district_id,
                    "x": x,
                    "z": z,
                    "sceneName": scene.stem,
                    "scenePath": str(scene.relative_to(ROOT)).replace("\\", "/"),
                    "minX": x * CELL_SIZE,
                    "maxX": (x + 1) * CELL_SIZE,
                    "minZ": z * CELL_SIZE,
                    "maxZ": (z + 1) * CELL_SIZE,
                    "buildingCount": 0,
                    "dressingCount": 0,
                }
            )


def scene_exists(scene_name: str, scene_path: str) -> bool:
    if scene_path:
        return (ROOT / scene_path).is_file()
    matches = list((ROOT / "Assets/_Project/City").rglob(scene_name + ".unity"))
    return len(matches) > 0


def main() -> int:
    vegas = load_json(DATA / "vegas_manifest.json")
    city = load_json(DATA / "city_manifest.json")

    districts = vegas_districts(vegas)
    existing = {d["id"] for d in districts}
    ring01 = ring01_district(existing)
    if ring01 is not None:
        districts.append(ring01)
    fremont = fremont_district(city)
    if fremont is not None:
        districts.append(fremont)
    discover_disk_cells(districts)

    missing = []
    cell_count = 0
    for district in districts:
        kept = []
        for cell in district["cells"]:
            cell_count += 1
            if scene_exists(cell["sceneName"], cell["scenePath"]):
                kept.append(cell)
            else:
                missing.append(cell["sceneName"])
        district["cells"] = kept
        district["cellCount"] = len(kept)

    catalog = {
        "id": "gabagool_streaming_catalog",
        "cellSizeMeters": float(vegas.get("cellSizeMeters", CELL_SIZE)),
        "worldOffset": vegas.get("worldOffset") or {"x": 0, "y": 0, "z": 0},
        "districtCount": len(districts),
        "cellCount": sum(d["cellCount"] for d in districts),
        "districts": districts,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(catalog, indent=2) + "\n")
    print(f"Wrote {OUT_PATH.relative_to(ROOT)}")
    print(f"Districts: {catalog['districtCount']}  cells: {catalog['cellCount']}")
    for district in districts:
        flag = "default" if district["includeByDefault"] else "opt-in"
        print(f"  {district['id']}: {district['cellCount']} cells ({flag})")
    if missing:
        print(f"Skipped {len(missing)} catalog cells with no scene file:")
        for name in missing[:12]:
            print(f"  missing {name}")
        if len(missing) > 12:
            print(f"  ... {len(missing) - 12} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
