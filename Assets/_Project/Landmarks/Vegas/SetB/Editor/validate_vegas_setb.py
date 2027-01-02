#!/usr/bin/env python3
"""Validate Vegas landmarks Set B without a licensed Unity Editor."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SETB = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[6]
MANIFEST = SETB / "vegas_landmarks_setB.json"
REQUIRED = [
    "luxor",
    "new_york_new_york",
    "fremont_street_experience",
    "allegiant_stadium",
    "neon_museum_boneyard",
    "caesars_palace_frontage",
]


def main() -> int:
    fails = []

    def fail(msg):
        fails.append(msg)
        print("FAIL:", msg)

    if not MANIFEST.exists():
        fail("manifest missing")
        return 1
    data = json.loads(MANIFEST.read_text())
    ids = [lm["id"] for lm in data.get("landmarks", [])]
    for req in REQUIRED:
        if req not in ids:
            fail("missing " + req)
    geo = data.get("georeference", {})
    origin_lat = geo.get("origin_lat", geo.get("preferred_origin_lat"))
    origin_lon = geo.get("origin_lon", geo.get("preferred_origin_lon"))
    if origin_lat != 36.17005 or origin_lon != -115.14155:
        fail("Vegas origin must be Fremont Street 36.17005, -115.14155")
    if geo.get("fallback_origin_lat") == 36.1147 or geo.get("origin_lat") == 36.1147:
        fail("Strip anchor must not be the world origin")

    # Coordinator sanity check: old Strip point is not world zero.
    import math
    lat_rad = 36.17005 * math.pi / 180.0
    m_lat = 111132.92 - 559.82 * math.cos(2.0 * lat_rad) + 1.175 * math.cos(4.0 * lat_rad)
    m_lon = 111412.84 * math.cos(lat_rad) - 93.5 * math.cos(3.0 * lat_rad)
    check_x = ( -115.1728 - (-115.14155) ) * m_lon
    check_z = ( 36.1147 - 36.17005 ) * m_lat
    if abs(check_x - (-2811.556)) > 0.01 or abs(check_z - (-6141.754)) > 0.01:
        fail(f"Strip check point projected to {check_x:.3f}, {check_z:.3f}")
    else:
        print(f"sanity Strip point world=({check_x:.3f}, {check_z:.3f})")

    for lm in data.get("landmarks", []):
        for key in ("id", "name", "prefab", "lat", "lon", "heading_deg", "footprint_m", "height_m", "clear_footprint_xz"):
            if key not in lm:
                fail(f"{lm.get('id')} missing {key}")
        prefab = ROOT / lm["prefab"]
        if not prefab.exists():
            fail("missing prefab " + lm["prefab"])
            continue
        text = prefab.read_text()
        if "LODGroup:" not in text or text.count("m_Name: LOD") < 3:
            fail(lm["id"] + " missing LOD0/1/2")
        if "MeshCollider:" in text:
            fail(lm["id"] + " has MeshCollider")
        if "BoxCollider:" not in text:
            fail(lm["id"] + " missing BoxCollider")
        if "BusinessSlot_" not in text:
            fail(lm["id"] + " missing business/casino slot")
        lod = lm.get("lod_tris", {})
        if not (lod.get("lod0", 0) >= lod.get("lod1", 0) >= lod.get("lod2", 0) > 0):
            fail(f"{lm['id']} bad lod tris {lod}")
        print(f"{lm['id']} tris {lod.get('lod0')}/{lod.get('lod1')}/{lod.get('lod2')}")
        stem = Path(lm["prefab"]).stem
        for i in range(3):
            obj = SETB / "Meshes" / f"{stem}_LOD{i}.obj"
            if not obj.exists():
                fail("missing " + obj.name)
            else:
                tris = sum(1 for line in obj.read_text().splitlines() if line.startswith("f "))
                if tris != lod.get(f"lod{i}"):
                    fail(f"{obj.name} tri mismatch")

    for cs in SETB.rglob("*.cs"):
        src = cs.read_text()
        if "GetInstanceID" in src:
            fail(cs.name + " uses GetInstanceID")
        if re.search(r"KeyCode\.F7|KeyCode\.F9", src):
            fail(cs.name + " binds F7/F9")

    atlas = SETB / "Materials" / "M_Vegas_SetB_Atlas.mat"
    if not atlas.exists() or "m_EnableInstancingVariants: 1" not in atlas.read_text():
        fail("atlas material missing instancing")

    if fails:
        print(f"FAIL: {len(fails)} check(s) failed")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
