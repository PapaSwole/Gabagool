#!/usr/bin/env python3
"""Place the Downtown Spawn Plaza on open Fremont Street Experience pavement."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable

CLEARANCE_METERS = 2.0
PREFERRED_CLEARANCE = 8.0
SLOT_COUNT = 8
SLOT_ALONG = 4.5
SLOT_ACROSS = 1.75
MALL_NAMES = ("Fremont Street Experience", "Fremont Street")


def dist_to_obb(px: float, pz: float, cx: float, cz: float, width: float, depth: float, yaw_deg: float) -> float:
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    dx, dz = px - cx, pz - cz
    u = dx * rx + dz * rz
    v = dx * tx + dz * tz
    du = max(abs(u) - width * 0.5, 0.0)
    dv = max(abs(v) - depth * 0.5, 0.0)
    if du == 0.0 and dv == 0.0:
        return -min(width * 0.5 - abs(u), depth * 0.5 - abs(v))
    return math.hypot(du, dv)


def min_building_clearance(x: float, z: float, buildings: Iterable[dict]) -> tuple[float, dict | None]:
    best = 1e9
    who = None
    for building in buildings:
        dist = dist_to_obb(
            x,
            z,
            float(building["centerX"]),
            float(building["centerZ"]),
            float(building["width"]),
            float(building["depth"]),
            float(building.get("yawDeg") or 0.0),
        )
        if dist < best:
            best = dist
            who = building
    return best, who


def _dist_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    length2 = dx * dx + dz * dz
    t = 0.0 if length2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / length2))
    qx, qz = ax + t * dx, az + t * dz
    return math.hypot(px - qx, pz - qz), qx, qz, dx, dz


def _mall_roads(layout: dict) -> list[dict]:
    roads = []
    for road in layout.get("roads") or []:
        name = road.get("name") or ""
        if name in MALL_NAMES and (road.get("highway") == "pedestrian" or name == "Fremont Street Experience"):
            roads.append(road)
    if not roads:
        roads = [road for road in layout.get("roads") or [] if (road.get("name") or "") in MALL_NAMES]
    return roads


def _area_interior_samples(road: dict) -> list[tuple[float, float, float, float]]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("vegas_geom", Path(__file__).resolve().parent / "geom.py")
    geom = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(geom)
    point_in_poly = geom.point_in_poly

    pts = [(float(p["x"]), float(p["z"])) for p in road.get("points") or []]
    if len(pts) < 3:
        return []
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    samples = []
    x = min(xs) + 2.0
    while x <= max(xs):
        z = min(zs) + 2.0
        while z <= max(zs):
            if point_in_poly(x, z, pts):
                samples.append((x, z, 1.0, 0.0))
            z += 4.0
        x += 4.0
    return samples


def _slot_offsets() -> list[tuple[float, float]]:
    offsets = []
    for across in (-SLOT_ACROSS, SLOT_ACROSS):
        for col in range(4):
            along = (col - 1.5) * SLOT_ALONG
            offsets.append((along, across))
    return offsets


def _held_fremont_buildings() -> list[dict]:
    path = Path(__file__).resolve().parents[3] / "Assets/_Project/City/Data/fremont_layout.json"
    if not path.exists():
        return []
    import json
    return json.loads(path.read_text()).get("buildings") or []


def _slots_clear(cx, cz, tx, tz, buildings) -> tuple[bool, float]:
    nx, nz = tz, -tx
    worst = 1e9
    for along, across in _slot_offsets():
        x = cx + tx * along + nx * across
        z = cz + tz * along + nz * across
        clear, _ = min_building_clearance(x, z, buildings)
        worst = min(worst, clear)
        if clear < CLEARANCE_METERS:
            return False, worst
    return True, worst


def _held_fremont_buildings() -> list[dict]:
    from pathlib import Path
    path = Path(__file__).resolve().parents[3] / "Assets/_Project/City/Data/fremont_layout.json"
    if not path.exists():
        return []
    import json
    return json.loads(path.read_text()).get("buildings") or []


def build_spawn_plaza(layout: dict) -> dict:
    buildings = list(layout.get("buildings") or []) + _held_fremont_buildings()
    best = None
    for road in _mall_roads(layout):
        pts = road.get("points") or []
        width = float(road.get("width") or 12.0)
        candidates = []
        if road.get("area") and len(pts) >= 3:
            candidates.extend(_area_interior_samples(road))
        else:
            for i in range(len(pts) - 1):
                ax, az = float(pts[i]["x"]), float(pts[i]["z"])
                bx, bz = float(pts[i + 1]["x"]), float(pts[i + 1]["z"])
                length = math.hypot(bx - ax, bz - az)
                if length < 1.0:
                    continue
                tx, tz = (bx - ax) / length, (bz - az) / length
                steps = max(1, int(length / 2.0))
                for step in range(steps + 1):
                    t = step / steps
                    candidates.append((ax + (bx - ax) * t, az + (bz - az) * t, tx, tz))
        for cx, cz, tx, tz in candidates:
            ok, worst = _slots_clear(cx, cz, tx, tz, buildings)
            if not ok or worst < PREFERRED_CLEARANCE:
                continue
            origin_dist = math.hypot(cx, cz)
            # Prefer open mall pavement near the downtown origin.
            score = (origin_dist, -worst)
            if best is None or score < best[0]:
                best = (score, cx, cz, tx, tz, width, road.get("name") or "Fremont Street Experience", worst)

    if best is None:
        raise RuntimeError("No open Fremont Street Experience plaza with 8 clear spawn slots.")

    _, cx, cz, tx, tz, width, street, worst = best
    nx, nz = tz, -tx
    yaw = math.degrees(math.atan2(tx, tz))
    slots = []
    for index, (along, across) in enumerate(_slot_offsets()):
        x = cx + tx * along + nx * across
        z = cz + tz * along + nz * across
        clear, who = min_building_clearance(x, z, buildings)
        slots.append(
            {
                "slot": index,
                "id": f"spawn_slot_{index}",
                "name": f"SpawnSlot_{index}",
                "x": round(x, 3),
                "y": 0.2,
                "z": round(z, 3),
                "yawDeg": round(yaw, 3),
                "clearanceMeters": round(clear, 3),
                "nearestBuilding": (who or {}).get("name") or (who or {}).get("id"),
            }
        )

    sign_x = cx - nx * 5.5
    sign_z = cz - nz * 5.5
    sign_clear, _ = min_building_clearance(sign_x, sign_z, buildings)
    if sign_clear < CLEARANCE_METERS:
        sign_x = cx + nx * 5.5
        sign_z = cz + nz * 5.5

    cam_x = cx - tx * 10.0
    cam_z = cz - tz * 10.0
    return {
        "id": "downtown_plaza",
        "kind": "spawn_plaza",
        "name": "Downtown Plaza",
        "signText": "Downtown Plaza",
        "street": street,
        "untilHomeOwned": True,
        "defaultSpawn": True,
        "x": round(cx, 3),
        "y": 0.15,
        "z": round(cz, 3),
        "yawDeg": round(yaw, 3),
        "widthMeters": width,
        "slotCount": SLOT_COUNT,
        "minClearanceMeters": round(worst, 3),
        "slots": slots,
        "sign": {
            "x": round(sign_x, 3),
            "y": 0.0,
            "z": round(sign_z, 3),
            "yawDeg": round(yaw, 3),
            "text": "Downtown Plaza",
        },
        "previewCamera": {
            "x": round(cam_x, 3),
            "y": 2.35,
            "z": round(cam_z, 3),
            "yawDeg": round(yaw, 3),
        },
    }


def default_spawn_from_plaza(plaza: dict) -> dict:
    slot0 = plaza["slots"][0]
    return {
        "id": "downtown_spawn",
        "kind": "spawn",
        "name": "Downtown Plaza",
        "x": plaza["x"],
        "y": 0.2,
        "z": plaza["z"],
        "yawDeg": plaza["yawDeg"],
        "plazaId": plaza["id"],
        "untilHomeOwned": True,
        "slot0": {"x": slot0["x"], "y": slot0["y"], "z": slot0["z"]},
    }


def home_spawn_table(plaza: dict) -> dict:
    return {
        "defaultUntilHomeOwned": plaza["id"],
        "fallback": plaza["id"],
        "note": "Houses are still facades. Until a player owns a home, spawn at Downtown Plaza. After a deed exists, Kota can fill homeSpawn per player and keep this plaza as the fallback.",
        "players": [
            {
                "slot": slot,
                "homeSpawn": None,
                "fallback": plaza["id"],
            }
            for slot in range(4)
        ],
    }
