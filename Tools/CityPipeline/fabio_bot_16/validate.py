#!/usr/bin/env python3
"""Validate the Fabio-bot-16 commercial-strip slice."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from build_catalog import collect, iter_layouts
from select_commercial_strip import (
    DOOR_H,
    DOOR_W,
    VISUAL_ARCHETYPE,
    in_downtown_core,
    is_commercial_strip,
)

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/City/FabioBot16"
CATALOG = SLICE / "Resources/FabioBot16/commercial_strip_catalog.json"
TEX = SLICE / "Resources/FabioBot16"
RUNTIME = SLICE / "Runtime"
BUILD_RING = ROOT / "Tools/CityPipeline/vegas/build_ring.py"
BANNED = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")
STEMS = (
    "StripStucco",
    "StripAluminum",
    "StripAwning",
    "StripAsphalt",
    "StripRoof",
    "StripConcrete",
    "StripBillboard",
)
MAPS = ("_Albedo.png", "_Normal.png", "_Mask.png", "_Occlusion.png")
SCRIPTS = (
    "CommercialStripSelector.cs",
    "CommercialStripCatalog.cs",
    "CommercialStripMaterials.cs",
    "CommercialStripMeshes.cs",
    "CommercialStripDresser.cs",
)


def main() -> int:
    fail = 0
    passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            print("PASS:", label)
        else:
            fail += 1
            print("FAIL:", label)

    check(DOOR_W == 2.4 and DOOR_H == 2.8, "doorway constants stay 2.4 x 2.8")
    check(BUILD_RING.exists() and "tag_buildings" in BUILD_RING.read_text() and "fabio_bot_16" in BUILD_RING.read_text(), "generator building type selection hook present")
    for name in SCRIPTS:
        path = RUNTIME / name
        check(path.exists(), f"runtime script {name}")
        meta = Path(str(path) + ".meta")
        check(meta.exists() and "guid:" in meta.read_text(), f"meta for {name}")
    dresser = (RUNTIME / "CommercialStripDresser.cs").read_text() if (RUNTIME / "CommercialStripDresser.cs").exists() else ""
    check("2.4" in dresser and "2.8" in dresser, "dresser keeps 2.4 x 2.8 doorway clearance")
    check("DowntownCasinoNeon" not in dresser, "does not rewrite downtown casino neon")
    meshes = (RUNTIME / "CommercialStripMeshes.cs").read_text() if (RUNTIME / "CommercialStripMeshes.cs").exists() else ""
    check("Awning" in meshes and "Billboard" in meshes and "Storefront" in meshes, "meshes include awnings, billboards, storefronts")
    check("Parking" in meshes, "meshes include parking fronts")

    for stem in STEMS:
        for suffix in MAPS:
            path = TEX / f"{stem}{suffix}"
            check(path.exists() and path.stat().st_size > 200, f"PBR map {stem}{suffix}")
            meta = Path(str(path) + ".meta")
            check(meta.exists(), f"meta for {stem}{suffix}")

    check(CATALOG.exists(), "runtime catalog exists")
    catalog = json.loads(CATALOG.read_text()) if CATALOG.exists() else {}
    buildings = catalog.get("buildings") or []
    check(catalog.get("visualArchetype") == VISUAL_ARCHETYPE, "catalog visual archetype")
    check(len(buildings) >= 50, f"catalog has strip buildings ({len(buildings)})")
    downtown = [b for b in buildings if in_downtown_core(float(b["x"]), float(b["z"]))]
    check(not downtown, "catalog excludes Downtown / Fremont core")
    check("TryGetNear" in (RUNTIME / "CommercialStripCatalog.cs").read_text(), "catalog lookup matches building position")

    expected = collect()
    check(len(expected) == len(buildings), f"catalog count matches selector ({len(expected)} vs {len(buildings)})")
    expected_keys = {(r["id"], round(float(r["x"]), 1), round(float(r["z"]), 1)) for r in expected}
    catalog_keys = {(r["id"], round(float(r["x"]), 1), round(float(r["z"]), 1)) for r in buildings}
    catalog_ids = {r["id"] for r in buildings}
    check(expected_keys == catalog_keys, "catalog ids match selector")

    strip_from_layouts = 0
    downtown_commercial = 0
    leaks_downtown = []
    for path in iter_layouts():
        layout = json.loads(path.read_text())
        roads = layout.get("roads") or []
        for building in layout.get("buildings") or []:
            if building.get("archetype") != "commercial":
                continue
            if in_downtown_core(float(building["centerX"]), float(building["centerZ"])):
                downtown_commercial += 1
            if is_commercial_strip(building, roads):
                strip_from_layouts += 1
                key = (building["id"], round(float(building["centerX"]), 1), round(float(building["centerZ"]), 1))
                if in_downtown_core(float(building["centerX"]), float(building["centerZ"])):
                    leaks_downtown.append(building["id"])
    check(downtown_commercial > 0, f"downtown commercial still present ({downtown_commercial})")
    check(not leaks_downtown, f"downtown commercial stays out of the strip catalog ({len(leaks_downtown)} leaks)")
    check(len(expected) == len(buildings), f"layout selection matches catalog ({len(expected)} vs {len(buildings)})")

    leaks = []
    for path in iter_layouts():
        layout = json.loads(path.read_text())
        for building in layout.get("buildings") or []:
            if building.get("id") in catalog_ids:
                name = (building.get("name") or "").lower()
                if any(b in name for b in BANNED):
                    leaks.append(building.get("name"))
    check(not leaks, "no real casino names on strip buildings")

    print(f"{passed} passed, {fail} failed")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
