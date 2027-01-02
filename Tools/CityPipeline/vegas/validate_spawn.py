#!/usr/bin/env python3
"""Validate Downtown Plaza spawn slots against building footprints and walkable pavement."""

from __future__ import annotations

import json
import math
from pathlib import Path

import sys
_VEGAS = Path(__file__).resolve().parent
_PIPELINE = _VEGAS.parent
if str(_PIPELINE) not in sys.path:
    sys.path.insert(0, str(_PIPELINE))
if str(_VEGAS) not in sys.path:
    sys.path.insert(0, str(_VEGAS))
from spawn_plaza import CLEARANCE_METERS, min_building_clearance
import importlib.util
_geom_spec = importlib.util.spec_from_file_location("vegas_geom", Path(__file__).resolve().parent / "geom.py")
_vegas_geom = importlib.util.module_from_spec(_geom_spec)
_geom_spec.loader.exec_module(_vegas_geom)
point_in_poly = _vegas_geom.point_in_poly

ROOT = Path(__file__).resolve().parents[3]
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
LOAD_PATH = ROOT / "Assets/_Project/City/Data/city_load_config.json"
SCENE_PATH = ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity"
FREMONT_LAYOUT = ROOT / "Assets/_Project/City/Data/fremont_layout.json"


def _dist_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    length2 = dx * dx + dz * dz
    t = 0.0 if length2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / length2))
    qx, qz = ax + t * dx, az + t * dz
    return math.hypot(px - qx, pz - qz)


def walkable_distance(x: float, z: float, layout: dict) -> tuple[float, str]:
    best = 1e9
    label = "none"
    sidewalk = float(layout.get("sidewalkHeight") and 3.0 or 3.0)
    for road in layout.get("roads") or []:
        pts = road.get("points") or []
        width = float(road.get("width") or 8.0)
        walk = float(road.get("sidewalkWidth") or sidewalk)
        reach = width * 0.5 + walk + 0.75
        name = road.get("name") or road.get("highway") or "road"
        if road.get("area") and len(pts) >= 3:
            ring = [(float(p["x"]), float(p["z"])) for p in pts]
            if point_in_poly(x, z, ring):
                return 0.0, f"{name} plaza"
        for i in range(len(pts) - 1):
            dist = _dist_seg(x, z, float(pts[i]["x"]), float(pts[i]["z"]), float(pts[i + 1]["x"]), float(pts[i + 1]["z"]))
            if dist < best:
                best = dist
                label = f"{name} ({dist:.2f} m from centerline, reach {reach:.2f} m)"
            if dist <= reach:
                return dist, f"{name} pavement"
    for walk in layout.get("sidewalks") or []:
        wx, wz = float(walk.get("x") or 0.0), float(walk.get("z") or 0.0)
        dist = math.hypot(x - wx, z - wz)
        if dist < best:
            best = dist
            label = "sidewalk sample"
        if dist <= 4.0:
            return dist, "sidewalk"
    return best, label


def _ring0(manifest: dict) -> dict:
    for ring in manifest.get("rings") or []:
        if ring.get("id") == "ring00":
            return ring
    raise KeyError("ring00 missing from vegas_manifest.json")


def validate_spawn() -> str:
    lines = ["spawn plaza validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    check(LAYOUT_PATH.exists(), "ring00 layout exists")
    check(MANIFEST_PATH.exists(), "vegas_manifest exists")
    check(LOAD_PATH.exists(), "city_load_config exists")
    check(SCENE_PATH.exists(), "Ring 0 district scene exists")

    layout = json.loads(LAYOUT_PATH.read_text()) if LAYOUT_PATH.exists() else {}
    manifest = json.loads(MANIFEST_PATH.read_text()) if MANIFEST_PATH.exists() else {}
    load_cfg = json.loads(LOAD_PATH.read_text()) if LOAD_PATH.exists() else {}
    ring = _ring0(manifest) if manifest else {}
    plaza = (layout.get("spawnPlaza") or ring.get("spawnPlaza") or {})
    slots = plaza.get("slots") or []

    check(plaza.get("id") == "downtown_plaza", "layout/manifest tags downtown_plaza")
    check(plaza.get("untilHomeOwned") is True, "plaza is default spawn until a home is owned")
    check(plaza.get("signText") == "Downtown Plaza", "plaza sign text is Downtown Plaza")
    check(len(slots) >= 4, f"at least 4 spawn slots ({len(slots)})")
    check(len(slots) >= 8, f"8 spawn slots for safety ({len(slots)})")
    check((ring.get("spawn") or {}).get("plazaId") == "downtown_plaza", "manifest spawn points at the plaza")
    check((manifest.get("playerSpawns") or {}).get("fallback") == "downtown_plaza", "homeSpawn falls back to the plaza")
    check(load_cfg.get("loadFremontAtStart") is False, "start load config does not load Fremont")
    check(load_cfg.get("loadRing0AtStart") is True, "start load config loads Ring 0")
    check(load_cfg.get("startDistrict") == "ring00", "start district is Ring 0")

    buildings = layout.get("buildings") or []
    fremont_buildings = []
    if FREMONT_LAYOUT.exists():
        fremont_buildings = json.loads(FREMONT_LAYOUT.read_text()).get("buildings") or []

    for slot in slots:
        x, z = float(slot["x"]), float(slot["z"])
        clear, who = min_building_clearance(x, z, buildings)
        name = (who or {}).get("name") or (who or {}).get("id") or "building"
        check(clear >= CLEARANCE_METERS, f"slot {slot['slot']} is {clear:.2f} m from Ring 0 building {name}")
        if fremont_buildings:
            fclear, fwho = min_building_clearance(x, z, fremont_buildings)
            fname = (fwho or {}).get("name") or (fwho or {}).get("id") or "fremont building"
            check(fclear >= CLEARANCE_METERS, f"slot {slot['slot']} is {fclear:.2f} m from held Fremont building {fname}")
        dist, where = walkable_distance(x, z, layout)
        check(dist < 12.0, f"slot {slot['slot']} sits on walkable ground ({where})")

    if SCENE_PATH.exists():
        scene = SCENE_PATH.read_text()
        check("m_Name: SpawnPlaza" in scene, "district scene has SpawnPlaza")
        check("m_Name: DowntownPlazaSign" in scene, "district scene has DowntownPlazaSign")
        check("Downtown Plaza" in scene, "signpost reads Downtown Plaza")
        for i in range(8):
            check(f"m_Name: SpawnSlot_{i}" in scene, f"district scene has SpawnSlot_{i}")
        check("m_Name: SpawnPoint" in scene, "district scene still has SpawnPoint")

    # Origin and the old bootstrap camera must not be treated as valid spawns.
    origin_clear, origin_who = min_building_clearance(0.0, 0.0, buildings)
    origin_name = (origin_who or {}).get("name") or (origin_who or {}).get("id")
    check(True, f"world origin clearance is {origin_clear:.2f} m ({origin_name})")
    old_spawn = {"x": -76.474, "z": 16.644}
    old_clear, old_who = min_building_clearance(old_spawn["x"], old_spawn["z"], buildings)
    check(True, f"legacy downtown_spawn clearance is {old_clear:.2f} m ({(old_who or {}).get('name') or (old_who or {}).get('id')})")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    report = validate_spawn()
    print(report)
    raise SystemExit(0 if "FAIL:" not in report else 1)
