#!/usr/bin/env python3
"""Offline validation for the Vegas transit layer."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSIT = HERE.parent
REPO = TRANSIT.parents[4]
DATA = REPO / "Assets/_Project/City/Data/vegas/transit"
MANIFEST = DATA / "vegas_transit_manifest.json"
LAYOUT_ROOT = REPO / "Assets/_Project/City/Data"

REQUIRED_KINDS = {"beam", "column", "station", "train", "loop", "bridge", "tower", "deuce"}
ROAD_PAD = 0.45


def fail(msg: str, fails: list[str]) -> None:
    fails.append(msg)
    print("FAIL", msg)


def guid_of(path: Path) -> str | None:
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        return None
    m = re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(), re.M)
    return m.group(1) if m else None


def obj_tris(path: Path) -> int:
    n = 0
    if not path.exists():
        return 0
    for line in path.read_text().splitlines():
        if line.startswith("f "):
            n += 1
    return n


def dist_point_seg(px, pz, ax, az, bx, bz) -> float:
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-8:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def layout_paths():
    paths = []
    ring00 = LAYOUT_ROOT / "ring00_layout.json"
    if ring00.exists():
        paths.append(ring00)
    ring01_dir = LAYOUT_ROOT / "ring01"
    if ring01_dir.exists():
        paths.extend(sorted(ring01_dir.glob("s*_layout.json")))
    ring02 = LAYOUT_ROOT / "ring02"
    if ring02.exists():
        paths.extend(sorted(ring02.glob("*_layout.json")))
    return paths


def load_roads():
    roads = []
    seen = set()
    for path in layout_paths():
        data = json.loads(path.read_text())
        for road in data.get("roads") or []:
            rid = road.get("id")
            if rid in seen:
                continue
            seen.add(rid)
            pts = [(p["x"], p["z"]) for p in road.get("points") or []]
            if len(pts) >= 2:
                roads.append((pts, float(road.get("width") or 8.0), road.get("highway") or ""))
    return roads


def hits_road(x, z, roads, radius) -> bool:
    for pts, width, highway in roads:
        if highway in {"footway", "path", "steps", "pedestrian", "cycleway"}:
            continue
        limit = width * 0.5 + ROAD_PAD + radius
        for i in range(len(pts) - 1):
            if dist_point_seg(x, z, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) < limit:
                return True
    return False


def main() -> int:
    fails: list[str] = []
    print("[Vegas Transit] offline validate")
    if not MANIFEST.exists():
        fail("missing manifest", fails)
        return 1
    manifest = json.loads(MANIFEST.read_text())
    if manifest.get("format") != "gabagool.vegas.transit.v1":
        fail("unexpected manifest format", fails)

    items = manifest.get("items") or []
    kinds = {rec["kind"] for rec in items}
    missing = REQUIRED_KINDS - kinds
    if missing:
        fail(f"missing kinds {sorted(missing)}", fails)

    stations = [r for r in items if r["kind"] == "station"]
    if len(stations) != 7:
        fail(f"expected 7 monorail stations, got {len(stations)}", fails)
    loops = [r for r in items if r["kind"] == "loop"]
    if len(loops) < 8:
        fail(f"expected at least 8 Loop portals, got {len(loops)}", fails)
    bridges = [r for r in items if r["kind"] == "bridge"]
    if len(bridges) < 8:
        fail(f"expected ped bridge spans at 4 crossings, got {len(bridges)}", fails)
    deuce = [r for r in items if r["kind"] == "deuce"]
    if len(deuce) < 8:
        fail(f"expected Deuce stops, got {len(deuce)}", fails)

    for rec in items:
        for key in ("id", "name", "prefab", "lat", "lon", "heading_deg", "footprint_m", "height_m", "clear_footprint_xz"):
            if key not in rec:
                fail(f"{rec.get('id')} missing {key}", fails)
        prefab = REPO / rec["prefab"]
        if not prefab.exists():
            fail(f"missing prefab {rec['prefab']}", fails)
        if not guid_of(prefab):
            fail(f"missing prefab meta {rec['prefab']}", fails)

    for kind in REQUIRED_KINDS:
        lod0 = TRANSIT / "Meshes" / f"{kind}_LOD0.obj"
        if obj_tris(lod0) < 12:
            fail(f"{kind} LOD0 too simple ({obj_tris(lod0)} tris)", fails)
        if not (TRANSIT / "Meshes" / f"{kind}_Impostor.asset").exists():
            fail(f"missing impostor {kind}", fails)

    mats = list((TRANSIT / "Materials").glob("*.mat"))
    if len(mats) < 8:
        fail("expected shared PBR transit materials", fails)
    for mat in mats:
        text = mat.read_text()
        if "m_EnableInstancingVariants: 1" not in text:
            fail(f"{mat.name} instancing off", fails)
        if "_BumpMap" not in text or "_MaskMap" not in text:
            fail(f"{mat.name} missing PBR maps", fails)
        if "afecd65ccb16eb6d33920c649a03036f" not in text:
            fail(f"{mat.name} does not reuse weathered PBR shader", fails)

    scene = TRANSIT / "Scenes" / "Vegas_Transit.unity"
    if not scene.exists():
        fail("missing Vegas_Transit.unity", fails)
    else:
        text = scene.read_text()
        for banned in ("Main Camera", "NetworkManager", "EventSystem"):
            if banned in text:
                fail(f"scene contains {banned}", fails)

    roads = load_roads()
    ground_hits = []
    for rec in items:
        if rec.get("elevated"):
            continue
        radius = 0.5 * max(rec["footprint_m"])
        if rec["kind"] == "column":
            radius = 1.3
        elif rec["kind"] == "deuce":
            radius = 1.15
        elif rec["kind"] == "tower":
            radius = 3.2
        elif rec["kind"] == "loop":
            radius = 7.0
        if hits_road(rec["x"], rec["z"], roads, radius):
            ground_hits.append(rec["id"])
    if ground_hits:
        fail(f"{len(ground_hits)} ground transit pieces sit in a road: {ground_hits[:12]}", fails)
    else:
        print("PASS: ground transit pieces stay out of road lanes")

    # Elevated decks must keep clearance.
    for rec in items:
        if rec["kind"] in {"beam", "bridge"} and rec.get("y", 0) + 0.0 < 5.0 and rec["kind"] == "beam":
            fail(f"{rec['id']} beam below 5 m", fails)
        if rec["kind"] == "bridge" and rec.get("height_m", 0) < 5.0:
            fail(f"{rec['id']} bridge clearance low", fails)

    marker = TRANSIT / "Runtime" / "VegasTransitMarker.cs"
    if not guid_of(marker):
        fail("missing marker script meta", fails)
    for cs in TRANSIT.rglob("*.cs"):
        text = cs.read_text()
        if "GetInstanceID(" in text:
            fail(f"{cs.name} uses GetInstanceID", fails)
        if re.search(r"KeyCode\.F7|KeyCode\.F9", text):
            fail(f"{cs.name} binds F7/F9", fails)

    counts = manifest.get("counts") or {}
    print("counts", counts)
    print("items", len(items))
    if fails:
        print(f"{len(fails)} failure(s)")
        return 1
    print("All transit checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
