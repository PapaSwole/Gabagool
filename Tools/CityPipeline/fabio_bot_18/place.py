#!/usr/bin/env python3
"""Offline street-level placement checks for Fabio-bot-18."""

from __future__ import annotations

import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

POS_RE = re.compile(
    r"m_Name: (?P<name>[^\n]+)\n(?:.*\n){0,28}?  m_LocalPosition: \{x: (?P<x>[-0-9.]+), y: (?P<y>[-0-9.]+), z: (?P<z>[-0-9.]+)\}\n"
    r"  m_LocalScale: \{x: (?P<sx>[-0-9.]+), y: (?P<sy>[-0-9.]+), z: (?P<sz>[-0-9.]+)\}",
    re.MULTILINE,
)
YAW_RE = re.compile(
    r"m_Name: (?P<name>[^\n]+)\n(?:.*\n){0,26}?  m_LocalRotation: \{x: (?P<qx>[-0-9.]+), y: (?P<qy>[-0-9.]+), z: (?P<qz>[-0-9.]+), w: (?P<qw>[-0-9.]+)\}",
    re.MULTILINE,
)
PREFAB_POS_RE = re.compile(
    r"value: (?P<name>Bld_[^\n]+)\n(?:.*\n){0,20}?"
    r"\s+propertyPath: m_LocalPosition\.x\n\s+value: (?P<x>[-0-9.]+)\n(?:.*\n){0,4}?"
    r"\s+propertyPath: m_LocalPosition\.y\n\s+value: (?P<y>[-0-9.]+)\n(?:.*\n){0,4}?"
    r"\s+propertyPath: m_LocalPosition\.z\n\s+value: (?P<z>[-0-9.]+)",
    re.MULTILINE,
)
PREFAB_YAW_RE = re.compile(
    r"value: (?P<name>Bld_[^\n]+)\n(?:.*\n){0,36}?"
    r"\s+propertyPath: m_LocalRotation\.y\n\s+value: (?P<qy>[-0-9.]+)\n(?:.*\n){0,8}?"
    r"\s+propertyPath: m_LocalRotation\.w\n\s+value: (?P<qw>[-0-9.]+)",
    re.MULTILINE,
)

POLE_SPACING = 44.0
END_INSET = 6.0
MAX_POLES = 10
MAX_ALLEYS = 8
SPAWN = (-35.932, -14.566)
SPAWN_CLEAR = 28.0


def _yaw_deg(qx: float, qy: float, qz: float, qw: float) -> float:
    # Unity yaw from quaternion, Y-up.
    siny = 2.0 * (qw * qy + qx * qz)
    cosy = 1.0 - 2.0 * (qy * qy + qz * qz)
    return math.degrees(math.atan2(siny, cosy))


def parse_cell(path: Path) -> dict:
    text = path.read_text(errors="ignore")
    yaws = {m.group("name"): _yaw_deg(float(m.group("qx")), float(m.group("qy")), float(m.group("qz")), float(m.group("qw"))) for m in YAW_RE.finditer(text)}
    items = {"sidewalks": [], "curbs": [], "streets": [], "buildings": [], "palms": text.count("value: palm_")}
    for m in POS_RE.finditer(text):
        name = m.group("name").strip()
        rec = {
            "name": name,
            "x": float(m.group("x")),
            "y": float(m.group("y")),
            "z": float(m.group("z")),
            "sx": abs(float(m.group("sx"))),
            "sy": abs(float(m.group("sy"))),
            "sz": abs(float(m.group("sz"))),
            "yaw": yaws.get(name, 0.0),
        }
        if name.startswith("Sidewalk_"):
            items["sidewalks"].append(rec)
        elif name.startswith("Curb_"):
            items["curbs"].append(rec)
        elif name.startswith("Street_"):
            items["streets"].append(rec)
        elif name.startswith("Bld_") and rec["sx"] > 1.5 and rec["sz"] > 1.5:
            items["buildings"].append(rec)

    seen = {b["name"] for b in items["buildings"]}
    prefab_yaw = {
        m.group("name"): _yaw_deg(0.0, float(m.group("qy")), 0.0, float(m.group("qw")))
        for m in PREFAB_YAW_RE.finditer(text)
    }
    for m in PREFAB_POS_RE.finditer(text):
        name = m.group("name").strip()
        if name in seen:
            continue
        items["buildings"].append({
            "name": name,
            "x": float(m.group("x")),
            "y": float(m.group("y")),
            "z": float(m.group("z")),
            "sx": 12.0,
            "sy": 8.0,
            "sz": 10.0,
            "yaw": prefab_yaw.get(name, 0.0),
        })
        seen.add(name)
    return items


def _axes(yaw_deg: float) -> tuple[tuple[float, float], tuple[float, float]]:
    rad = math.radians(yaw_deg)
    forward = (math.sin(rad), math.cos(rad))
    right = (math.cos(rad), -math.sin(rad))
    return right, forward


def _contains(box: dict, x: float, z: float, radius: float) -> bool:
    right, forward = _axes(box["yaw"])
    dx, dz = x - box["x"], z - box["z"]
    lx = abs(dx * right[0] + dz * right[1])
    lz = abs(dx * forward[0] + dz * forward[1])
    return lx <= box["sx"] * 0.5 + radius and lz <= box["sz"] * 0.5 + radius


def _near_spawn(x: float, z: float) -> bool:
    return (x - SPAWN[0]) ** 2 + (z - SPAWN[1]) ** 2 <= SPAWN_CLEAR ** 2


def plan_cell(items: dict) -> dict:
    poles = []
    occupied = []
    streets = items["streets"]
    buildings = items["buildings"]

    for walk in items["sidewalks"]:
        if len(poles) >= MAX_POLES:
            break
        if walk["sz"] < 16.0 or walk["sx"] < 1.6:
            continue
        right, forward = _axes(walk["yaw"])
        nearest = None
        best = 1e18
        for street in streets:
            d = (street["x"] - walk["x"]) ** 2 + (street["z"] - walk["z"]) ** 2
            if d < best:
                best = d
                nearest = street
        street_sign = 1.0
        if nearest is not None:
            side = (nearest["x"] - walk["x"]) * right[0] + (nearest["z"] - walk["z"]) * right[1]
            street_sign = 1.0 if side >= 0.0 else -1.0
        building_side = -street_sign * max(0.28, walk["sx"] * 0.5 - 0.38)
        usable = walk["sz"] - END_INSET * 2.0
        if usable < 8.0:
            continue
        slots = max(1, int(usable / POLE_SPACING) + 1)
        for s in range(slots):
            if len(poles) >= MAX_POLES:
                break
            t = 0.0 if slots == 1 else -usable * 0.5 + usable * s / (slots - 1)
            x = walk["x"] + forward[0] * t + right[0] * building_side
            z = walk["z"] + forward[1] * t + right[1] * building_side
            if _near_spawn(x, z):
                continue
            if any(_contains(st, x, z, 0.35) for st in streets):
                continue
            if any(_contains(b, x, z, 0.45) for b in buildings):
                continue
            if any((x - px) ** 2 + (z - pz) ** 2 <= 3.2 ** 2 for px, pz in occupied):
                continue
            poles.append({"x": x, "z": z, "walk": walk["name"]})
            occupied.append((x, z))

    alleys = []
    dumpsters = []
    for i, bld in enumerate(buildings):
        if len(alleys) >= MAX_ALLEYS:
            break
        if bld["sx"] < 6.4 or bld["sz"] < 6.4:
            continue
        nearest = None
        best = 1e18
        for street in streets:
            d = (street["x"] - bld["x"]) ** 2 + (street["z"] - bld["z"]) ** 2
            if d < best:
                best = d
                nearest = street
        if nearest is None:
            continue
        bx, bz = nearest["x"] - bld["x"], nearest["z"] - bld["z"]
        mag = math.hypot(bx, bz)
        if mag < 1.0:
            continue
        back = (-bx / mag, -bz / mag)
        right, forward = _axes(bld["yaw"])
        depth = abs(back[0] * right[0] + back[1] * right[1]) * bld["sx"] * 0.5 + abs(back[0] * forward[0] + back[1] * forward[1]) * bld["sz"] * 0.5
        alley_w = 3.6
        cx = bld["x"] + back[0] * (depth + alley_w * 0.5 + 0.55)
        cz = bld["z"] + back[1] * (depth + alley_w * 0.5 + 0.55)
        if _near_spawn(cx, cz):
            continue
        if any(_contains(st, cx, cz, alley_w * 0.35) for st in streets):
            continue
        if any(_contains(other, cx, cz, alley_w * 0.4) for j, other in enumerate(buildings) if j != i):
            continue
        alleys.append({"x": cx, "z": cz})
        dx = bld["x"] + back[0] * (depth + 0.85)
        dz = bld["z"] + back[1] * (depth + 0.85)
        if not any(_contains(st, dx, dz, 0.7) for st in streets) and not any(
            _contains(other, dx, dz, 0.7) for j, other in enumerate(buildings) if j != i
        ):
            dumpsters.append({"x": dx, "z": dz})

    return {"poles": poles, "alleys": alleys, "dumpsters": dumpsters}


def sample_cells() -> list[Path]:
    vegas = ROOT / "Assets/_Project/City/Vegas"
    samples = [
        vegas / "Vegas_R00/Cells/Vegas_R00_Cell_0_0.unity",
        vegas / "Vegas_R00/Cells/Vegas_R00_Cell_5_2.unity",
        vegas / "Vegas_R01/Cells/Vegas_R01_Cell_1_3.unity",
        vegas / "Vegas_R01/Cells/Vegas_R01_Cell_7_3.unity",
        vegas / "Vegas_R02/Cells/Vegas_R02_Cell_-30_-67.unity",
    ]
    return [p for p in samples if p.exists()]
