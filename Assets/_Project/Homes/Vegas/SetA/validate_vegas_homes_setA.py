#!/usr/bin/env python3
"""Offline validator for Vegas Homes Set A."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "vegas_homes_catalog_setA.json"
REQUIRED = [
    "Home_Summerlin_A",
    "Home_Summerlin_B",
    "Home_Summerlin_C",
    "Home_Henderson_A",
    "Home_Henderson_B",
    "Home_Ranch_A",
    "Home_Ranch_B",
]
AREAS = [
    "summerlin",
    "henderson",
    "green_valley",
    "downtown_huntridge",
    "spring_valley",
    "enterprise",
    "north_las_vegas",
]


def main() -> int:
    fails = passes = 0

    def check(ok: bool, msg: str) -> None:
        nonlocal fails, passes
        if ok:
            passes += 1
            print("PASS", msg)
        else:
            fails += 1
            print("FAIL", msg)

    check(CATALOG.is_file(), "catalog exists")
    data = json.loads(CATALOG.read_text()) if CATALOG.is_file() else {}
    styles = data.get("styles", {})
    check(len(styles.get("summerlin_tract", {}).get("prefabs", [])) >= 3, "Summerlin has 3+ variants")
    check(len(styles.get("henderson_mediterranean", {}).get("prefabs", [])) >= 2, "Henderson has 2+ variants")
    check(len(styles.get("mid_century_ranch", {}).get("prefabs", [])) >= 2, "ranch has 2+ variants")
    for area in AREAS:
        check(area in data.get("areas", {}), f"area {area}")
    geo = data.get("georeference", {})
    check(geo.get("vegasJson") == "Tools/CityPipeline/city/vegas.json", "catalog points at vegas.json")
    check(abs(float(geo.get("fallbackLat", 0)) - 36.1147) < 1e-6, "Strip fallback lat")
    ids = {p.get("id") for p in data.get("prefabs", [])}
    for pid in REQUIRED:
        check(pid in ids, f"catalog prefab {pid}")
        prefab = ROOT / "Prefabs" / f"{pid}.prefab"
        check(prefab.is_file(), f"prefab file {pid}")
        if prefab.is_file():
            text = prefab.read_text(errors="replace")
            check("VegasHomeInstance" in text, f"{pid} VegasHomeInstance")
            check("LaHomeInteriorCuller" in text, f"{pid} reuses LA Core culler")
            check("LaHomeEntryMarker" in text, f"{pid} reuses LA Core entry")
            check("MeshCollider" not in text, f"{pid} no MeshCollider")
            check("m_IsActive: 0" in text, f"{pid} interior starts disabled")
        for lod in ("LOD0", "LOD1", "LOD2", "Interior"):
            mesh = ROOT / "Meshes" / f"{pid}_{lod}.obj"
            check(mesh.is_file(), f"mesh {pid}_{lod}")
            if mesh.is_file():
                tris = sum(1 for line in mesh.read_text().splitlines() if line.startswith("f "))
                budget = {"LOD0": 5000, "LOD1": 2000, "LOD2": 500, "Interior": 3000}[lod]
                check(0 < tris <= budget, f"{pid}_{lod} tris {tris} <= {budget}")
        check((ROOT / "Definitions" / f"{pid}.asset").is_file(), f"definition {pid}")

    for place in data.get("placements", []):
        for key in ("id", "name", "prefab", "lat", "lon", "heading_deg", "footprint_m", "height_m", "clear_footprint"):
            check(key in place, f"{place.get('id')} has {key}")
        check(place.get("blocksRoads") is False, f"{place.get('id')} does not block roads")
        check(len(place.get("clear_footprint", [])) >= 3, f"{place.get('id')} clear polygon")

    check((ROOT / "CREDITS.md").is_file(), "CREDITS.md")
    check((ROOT / "Runtime" / "VegasHomeGeoreference.cs").is_file(), "georeference utility")
    # LA core must remain present and unedited by this validator's scope
    la_core = ROOT.parents[1] / "LA" / "Core" / "LaHomeInteriorCuller.cs"
    check(la_core.is_file(), "LA Core still present")

    print(f"RESULT {passes} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
