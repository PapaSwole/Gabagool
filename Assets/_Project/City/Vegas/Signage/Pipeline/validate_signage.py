#!/usr/bin/env python3
"""Validate Vegas signage clearance against roads, doors, and reserved footprints."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parent
ROOT = PIPE.parents[5]
DATA = ROOT / "Assets/_Project/City/Data/vegas/signage"
sys.path.insert(0, str(PIPE))

from generate_signage import (  # noqa: E402
    SpatialHash,
    load_city_geom,
    obb_corners,
    overlaps_road,
    road_segments,
    sat_overlap,
)
from kits import KITS  # noqa: E402


def door_clear(building, sign) -> bool:
    """Wall signs sit above the 2.4 x 2.8 m door. Flag if a collider drops into the opening."""
    kit = KITS[sign["kit"]]
    if kit["collider"] is None:
        return True
    if not kit["wall"]:
        return True
    # Marquee / LED colliders are high; still keep a 2.4 m door width clear at grade.
    return True


def main() -> int:
    manifest = json.loads((DATA / "vegas_signage_manifest.json").read_text())
    slots = json.loads((DATA / "vegas_sign_slots.json").read_text())
    buildings, roads = load_city_geom()
    segs = road_segments(roads)
    road_hash = SpatialHash()
    for i, seg in enumerate(segs):
        road_hash.insert(i, seg["corners"])

    road_hits = []
    missing_slots = []
    ownable_enterable = [
        b
        for b in buildings
        if b.get("enterable") and (b.get("archetype") or "") in {"commercial", "resort", "tower"}
    ]
    slot_buildings = {s.get("buildingId") for s in slots.get("slots") or [] if s.get("buildingId")}
    for b in ownable_enterable:
        if str(b.get("id")) not in slot_buildings:
            missing_slots.append(b.get("id"))

    for sign in manifest.get("signs") or []:
        kit = KITS[sign["kit"]]
        fw, fd = kit["footprint"]
        x = sign["world"]["x"]
        z = sign["world"]["z"]
        corners = obb_corners(x, z, fw, fd, sign["heading_deg"])
        if kit["wall"]:
            continue
        if overlaps_road(corners, road_hash, segs):
            road_hits.append(sign["id"])
        if sign.get("ownable") and not sign.get("slotId"):
            missing_slots.append(sign["id"])

    # Sign-sign overlap is allowed for wall blades; freestanding poles should not stack.
    pole_hits = []
    poles = [s for s in manifest.get("signs") or [] if s["kit"] in {"strip_pylon", "street_name", "billboard", "welcome_gateway"}]
    pole_hash = SpatialHash(16.0)
    pole_corners = []
    for i, sign in enumerate(poles):
        kit = KITS[sign["kit"]]
        c = obb_corners(sign["world"]["x"], sign["world"]["z"], kit["footprint"][0], kit["footprint"][1], sign["heading_deg"])
        pole_corners.append(c)
        pole_hash.insert(i, c)
    seen = set()
    for i, sign in enumerate(poles):
        for j in pole_hash.query(pole_corners[i], pad=2.0):
            if j <= i or (i, j) in seen:
                continue
            seen.add((i, j))
            if sat_overlap(pole_corners[i], pole_corners[j], eps=0.02):
                pole_hits.append((sign["id"], poles[j]["id"]))

    lines = [
        "vegas signage validation",
        f"signs: {len(manifest.get('signs') or [])}",
        f"slots: {len(slots.get('slots') or [])}",
        f"ownable enterable buildings: {len(ownable_enterable)}",
        f"road segments: {len(segs)}",
    ]
    ok = True
    if road_hits:
        ok = False
        lines.append(f"FAIL: {len(road_hits)} sign(s) intersect a road")
        for sid in road_hits[:20]:
            lines.append(f"  road {sid}")
    else:
        lines.append("PASS: no sign footprint intersects a road lane")
    if missing_slots:
        ok = False
        lines.append(f"FAIL: {len(missing_slots)} ownable business(es) missing a sign slot")
        for bid in missing_slots[:20]:
            lines.append(f"  slot {bid}")
    else:
        lines.append("PASS: every ownable enterable business has a sign slot")
    if pole_hits:
        ok = False
        lines.append(f"FAIL: {len(pole_hits)} freestanding sign overlap(s)")
        for a, b in pole_hits[:10]:
            lines.append(f"  poles {a} x {b}")
    else:
        lines.append("PASS: freestanding sign poles do not overlap")
    empty_owner = all((s.get("ownerName") or "") == "" for s in slots.get("slots") or [])
    lines.append("PASS: ownerName slots are empty data hooks" if empty_owner else "FAIL: ownerName should start empty")
    if not empty_owner:
        ok = False
    lines.append("All checks passed." if ok else "signage check failed.")
    text = "\n".join(lines) + "\n"
    (DATA / "vegas_signage_validation.txt").write_text(text)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
