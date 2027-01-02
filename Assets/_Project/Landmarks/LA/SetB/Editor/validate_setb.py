#!/usr/bin/env python3
"""Validate LA Landmarks Set B assets without a licensed Unity Editor."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SETB = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[6]
MANIFEST = SETB / "la_landmarks_setB.json"

REQUIRED = [
    "santa_monica_pier",
    "lax_theme_building",
    "dodger_stadium",
    "los_angeles_memorial_coliseum",
    "venice_boardwalk",
    "rodeo_drive",
]


def fail(msg: str, fails: list[str]) -> None:
    fails.append(msg)
    print("FAIL:", msg)


def obj_tris(path: Path) -> int:
    return sum(1 for line in path.read_text().splitlines() if line.startswith("f "))


def main() -> int:
    fails: list[str] = []
    if not MANIFEST.exists():
        fail("manifest missing", fails)
        return 1

    data = json.loads(MANIFEST.read_text())
    ids = [lm["id"] for lm in data.get("landmarks", [])]
    for req in REQUIRED:
        if req not in ids:
            fail(f"manifest missing {req}", fails)

    geo = data.get("georeference", {})
    if geo.get("anchor_lat") != 34.0483 or geo.get("anchor_lon") != -118.2517:
        fail("georeference anchor mismatch", fails)
    if data.get("pivot") != "ground_center":
        fail("pivot must be ground_center", fails)

    for lm in data.get("landmarks", []):
        for key in ("id", "name", "prefab", "lat", "lon", "heading", "heading_deg", "footprint_m", "height_m", "clear_footprint_xz"):
            if key not in lm:
                fail(f"{lm.get('id')} missing {key}", fails)
        if len(lm.get("clear_footprint_xz", [])) < 3:
            fail(f"{lm['id']} clear footprint too small", fails)
        prefab = ROOT / lm["prefab"]
        if not prefab.exists():
            fail(f"missing prefab {lm['prefab']}", fails)
            continue
        text = prefab.read_text()
        if "LODGroup:" not in text:
            fail(f"{lm['id']} missing LODGroup", fails)
        if text.count("m_Name: LOD") < 3:
            fail(f"{lm['id']} missing LOD0/1/2", fails)
        if "MeshCollider:" in text:
            fail(f"{lm['id']} has MeshCollider", fails)
        if "BoxCollider:" not in text:
            fail(f"{lm['id']} missing BoxCollider", fails)
        if "LaLandmarkIdentity" in text:
            pass
        if "landmarkId:" not in text:
            fail(f"{lm['id']} missing identity fields", fails)
        slots = text.count("BusinessSlot_")
        min_slots = 24 if lm["id"] == "rodeo_drive" else 8 if lm["id"] == "venice_boardwalk" else 1
        if slots < min_slots:
            fail(f"{lm['id']} expected {min_slots} business slots, found {slots}", fails)
        if "leasable: 1" not in text or "purchasable: 1" not in text:
            fail(f"{lm['id']} slots not leasable/purchasable", fails)

        lod = lm.get("lod_tris", {})
        if not (lod.get("lod0", 0) >= lod.get("lod1", 0) >= lod.get("lod2", 0) > 0):
            fail(f"{lm['id']} LOD triangle counts invalid: {lod}", fails)
        print(f"{lm['id']} tris LOD0/1/2 = {lod.get('lod0')}/{lod.get('lod1')}/{lod.get('lod2')}")

        stem = Path(lm["prefab"]).stem
        for i in range(3):
            obj = SETB / "Meshes" / f"{stem}_LOD{i}.obj"
            if not obj.exists():
                fail(f"missing mesh {obj.name}", fails)
            elif obj_tris(obj) != lod.get(f"lod{i}"):
                fail(f"{obj.name} tri mismatch {obj_tris(obj)} vs {lod.get(f'lod{i}')}", fails)

    for kit in data.get("kit", []):
        prefab = ROOT / kit["prefab"]
        if not prefab.exists():
            fail(f"missing kit {kit['prefab']}", fails)

    # Scripts must not call GetInstanceID or bind F7/F9.
    for cs in SETB.rglob("*.cs"):
        src = cs.read_text()
        if "GetInstanceID" in src:
            fail(f"{cs.name} uses GetInstanceID", fails)
        if re.search(r"KeyCode\.F7|KeyCode\.F9|\"F7\"|\"F9\"", src):
            fail(f"{cs.name} binds F7/F9", fails)

    atlas = SETB / "Materials" / "M_LA_SetB_Atlas.mat"
    if not atlas.exists() or "m_EnableInstancingVariants: 1" not in atlas.read_text():
        fail("atlas material missing or instancing off", fails)

    if fails:
        print(f"FAIL: {len(fails)} check(s) failed")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
