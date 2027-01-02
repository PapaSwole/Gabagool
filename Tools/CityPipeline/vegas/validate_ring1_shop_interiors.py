#!/usr/bin/env python3
"""Validate the four furnished Ring 1 shop interiors."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRESSER = ROOT / "Assets/_Project/City/Runtime/Ring1ShopInteriorDresser.cs"
LAYOUT_DIR = ROOT / "Assets/_Project/City/Data/ring01"

SHOPS = (
    {
        "id": "way_537085144",
        "name": "7-Eleven",
        "kind": "Convenience",
        "cell": "Vegas_R01_Cell_4_-8",
        "prefab": "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_way_537085144.prefab",
        "scene": "Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_4_-8.unity",
    },
    {
        "id": "way_543178410",
        "name": "Neon Museum Gift Shop",
        "kind": "Souvenir",
        "cell": "Vegas_R01_Cell_4_6",
        "prefab": "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s02/Bld_way_543178410.prefab",
        "scene": "Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_4_6.unity",
    },
    {
        "id": "way_1380483074",
        "name": "Taqueria Ktrina",
        "kind": "Diner",
        "cell": "Vegas_R01_Cell_-3_-8",
        "prefab": "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_way_1380483074.prefab",
        "scene": "Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_-3_-8.unity",
    },
    {
        "id": "way_227012746",
        "name": "Gamblers Gerneral Store",
        "kind": "General",
        "cell": "Vegas_R01_Cell_-7_-6",
        "prefab": "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_way_227012746.prefab",
        "scene": "Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_-7_-6.unity",
    },
)

PAWN_IDS = ("way_228527745", "Building_03")


def fail(message: str) -> None:
    print("FAIL:", message)
    raise SystemExit(1)


def load_buildings() -> dict[str, dict]:
    found: dict[str, dict] = {}
    for path in sorted(LAYOUT_DIR.glob("s*_layout.json")):
        data = json.loads(path.read_text())
        for building in data.get("buildings", []):
            found[building["id"]] = building
    return found


def main() -> None:
    if not DRESSER.exists():
        fail("Ring1ShopInteriorDresser.cs is missing")
    source = DRESSER.read_text()
    if "Building_03" in source or "GabagoolInteriors" in source:
        fail("dresser must not retarget the existing Block01 interiors")

    buildings = load_buildings()
    for shop in SHOPS:
        building = buildings.get(shop["id"])
        if building is None:
            fail(shop["id"] + " missing from Ring 1 layout")
        if not building.get("enterable"):
            fail(shop["name"] + " is not enterable")
        if shop["name"] not in (building.get("name") or ""):
            fail(shop["id"] + " name mismatch: " + str(building.get("name")))
        if shop["id"] in PAWN_IDS:
            fail("pawn shop selected")

        prefab = ROOT / shop["prefab"]
        scene = ROOT / shop["scene"]
        if not prefab.exists():
            fail("missing prefab " + shop["prefab"])
        if not scene.exists():
            fail("missing cell " + shop["scene"])

        prefab_text = prefab.read_text()
        for marker in ("m_Name: Doorway", "m_Name: Floor", "m_Name: Counter", "m_Name: RegisterPoint"):
            if marker not in prefab_text:
                fail(shop["prefab"] + " missing " + marker)

        scene_text = scene.read_text()
        if "Bld_" + shop["id"] not in scene_text:
            fail(shop["scene"] + " does not instance Bld_" + shop["id"])

        token = "Bld_" + shop["id"]
        if token not in source:
            fail("dresser does not target " + token)
        if shop["cell"] not in source:
            fail("dresser does not target " + shop["cell"])
        if shop["kind"] not in source:
            fail("dresser missing kind " + shop["kind"])

        width = float(building["width"])
        depth = float(building["depth"])
        if width < 6.0 or depth < 8.0:
            fail(shop["name"] + " footprint too small")

        print(
            f"OK  {shop['name']:28}  {shop['id']:18}  {width:.1f}x{depth:.1f} m  {shop['cell']}"
        )

    print("Ring 1 shop interiors: 4 enterable shells with doorway, counter, and dresser targets.")


if __name__ == "__main__":
    main()
    sys.exit(0)
