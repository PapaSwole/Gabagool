#!/usr/bin/env python3
"""Validate South Strip layout: reuse, overlaps, roads, slots, load contract."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
LAYOUT = HERE / "south_strip_layout.json"


def poly_of(b):
    fp = b.get("footprint") or []
    if len(fp) < 3:
        return None
    ring = [(p["x"], p["z"]) for p in fp]
    return Polygon(ring)


def main() -> int:
    errors = []
    if not LAYOUT.exists():
        print("FAIL missing layout")
        return 1
    layout = json.loads(LAYOUT.read_text())
    buildings = layout.get("buildings") or []
    if layout.get("doorWidth") != 2.4 or layout.get("doorHeight") != 2.8:
        errors.append("door size")
    load = layout.get("loadContract") or {}
    if not load.get("fullMapUpFront") or load.get("runtimeStreaming"):
        errors.append("load contract")
    ids = [b.get("stableId") for b in buildings]
    if len(ids) != len(set(ids)):
        errors.append("duplicate stable ids")

    # New buildings must not overlap reused footprints.
    reused = [poly_of(b) for b in buildings if b.get("reused")]
    reused = [p for p in reused if p is not None]
    added = [(b, poly_of(b)) for b in buildings if not b.get("reused")]
    tree = STRtree(reused) if reused else None
    overlap = 0
    if tree is not None:
        for b, poly in added:
            if poly is None:
                continue
            for idx in tree.query(poly):
                other = reused[int(idx)]
                if poly.intersects(other) and poly.intersection(other).area > 1.0:
                    overlap += 1
                    if overlap <= 6:
                        errors.append(f"new/reused overlap {b['id']}")
                    break

    # New buildings vs surface roads.
    roads = []
    for road in layout.get("roads") or []:
        if road.get("freewayOwned"):
            continue
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        roads.append(LineString(pts).buffer(float(road["width"]) * 0.5 + float(road.get("sidewalkWidth") or 0), cap_style=2))
    rtree = STRtree(roads) if roads else None
    road_hits = 0
    if rtree is not None:
        for b, poly in added:
            if poly is None:
                continue
            for idx in rtree.query(poly):
                rp = roads[int(idx)]
                if poly.intersects(rp) and poly.intersection(rp).area > 1.0:
                    road_hits += 1
                    if road_hits <= 6:
                        errors.append(f"road hit {b['id']}")
                    break

    slots_path = HERE / "interior_slots.json"
    slot_count = 0
    if slots_path.exists():
        slot_count = json.loads(slots_path.read_text()).get("count") or 0
    enterable = sum(1 for b in buildings if b.get("enterable") and b.get("interiorCategory"))
    if slots_path.exists() and slot_count < enterable:
        errors.append(f"slots {slot_count} < enterable {enterable}")

    # Existing Ring 2 cells in region should still exist.
    missing_existing = 0
    for cell in layout.get("cells") or []:
        if cell.get("existingRing02"):
            path = ROOT / f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cell['x']}_{cell['z']}.unity"
            if not path.exists():
                missing_existing += 1
    if missing_existing:
        errors.append(f"missing existing ring2 cells {missing_existing}")

    landmarks = {m["id"]: m for m in layout.get("landmarks") or []}
    for needed in ("mandalay_bay", "luxor", "excalibur", "nyny", "mgm_grand", "welcome_sign", "allegiant_stadium", "tmobile_arena"):
        if needed not in landmarks:
            errors.append(f"missing landmark {needed}")

    for cx, cz in ((-22, -77), (-31, -68), (-31, -69), (-31, -70)):
        path = ROOT / f"Assets/_Project/City/Vegas/SouthStrip/Cells/Vegas_SouthStrip_Cell_{cx}_{cz}.unity"
        if not path.exists():
            errors.append(f"missing coverage cell {cx}_{cz}")

    landmark_scene = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Landmarks.unity"
    if landmark_scene.exists():
        text = landmark_scene.read_text()
        if "SphinxBody" in text or "StadiumBowl" in text or "SignFace" in text:
            errors.append("landmark scene still uses proxy boxes")
        for hero in ("luxor", "mandalay_bay", "excalibur", "nyny", "mgm_grand", "tropicana", "welcome_sign", "allegiant_stadium", "tmobile_arena"):
            meta = ROOT / f"Assets/_Project/City/Vegas/SouthStrip/Heroes/{hero}.obj.meta"
            if not meta.exists():
                errors.append(f"missing hero meta {hero}")
            else:
                guid = ""
                for line in meta.read_text().splitlines():
                    if line.startswith("guid: "):
                        guid = line.split("guid: ", 1)[1].strip()
                if guid and guid not in text:
                    errors.append(f"landmark scene missing hero mesh {hero}")
    else:
        errors.append("missing landmark scene")

    slot_scene = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Slots.unity"
    if not slot_scene.exists() or "032cbc88d48f3b644762706ee6f93fc4" not in slot_scene.read_text():
        errors.append("interior slots missing LAStorefrontInteriorSlot")
    palm_scene = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Palms.unity"
    if not palm_scene.exists() or "9f11315486fc827b3126566175e5935f" not in palm_scene.read_text():
        errors.append("palm scene missing Dress_Palm prefab")

    print(json.dumps({
        "buildings": len(buildings),
        "reused": layout.get("reusedCount"),
        "added": layout.get("addedCount"),
        "overlap": overlap,
        "roadHits": road_hits,
        "slots": slot_count,
        "errors": errors,
        "errorCount": len(errors),
    }, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
