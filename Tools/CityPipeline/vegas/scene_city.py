#!/usr/bin/env python3
"""Read Vegas cell-scene buildings and street boxes."""

from __future__ import annotations

import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

SOLID_RE = re.compile(
    r"m_Name: (Bld_[^\n]+)\n"
    r"(?:.*\n){0,18}?"
    r"  m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}\n"
    r"  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
    re.M,
)
STREET_RE = re.compile(
    r"m_Name: (Street_[^\n]+)\n"
    r"(?:.*\n){0,18}?"
    r"  m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}\n"
    r"  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
    re.M,
)
PREFAB_NAME_RE = re.compile(r"propertyPath: m_Name\n\s+value: (Bld_[^\n]+)")
PREFAB_GUID_RE = re.compile(r"guid: ([0-9a-f]{32}), type: 3")
PREFAB_POS_RE = re.compile(
    r"propertyPath: m_LocalPosition\.(x|z)\n\s+value: ([-\d.eE]+)"
)
PREFAB_YAW_RE = re.compile(r"propertyPath: m_LocalEulerAnglesHint\.y\n\s+value: ([-\d.eE]+)")
FLOOR_SCALE_RE = re.compile(
    r"m_Name: (?:Floor|Body)\n(?:.*\n){0,16}?  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
    re.M,
)


def yaw_from_quat(y: float, w: float) -> float:
    return math.degrees(2.0 * math.atan2(y, w))


def find_prefab(building_id: str) -> Path | None:
    name = f"Bld_{building_id}.prefab"
    folder = ROOT / "Assets/_Project/City"
    direct = folder / name
    if direct.exists():
        return direct
    if folder.exists():
        matches = list(folder.rglob(name))
        if matches:
            return matches[0]
    return None


def prefab_size(path: Path) -> tuple[float, float] | None:
    match = FLOOR_SCALE_RE.search(path.read_text())
    if not match:
        return None
    return float(match.group(1)), float(match.group(3))


_GUID_INDEX: dict[str, Path] | None = None


def prefab_by_guid(guid: str) -> Path | None:
    global _GUID_INDEX
    if _GUID_INDEX is None:
        _GUID_INDEX = {}
        folder = ROOT / "Assets/_Project/City"
        if folder.exists():
            for meta in folder.rglob("Bld_*.prefab.meta"):
                text = meta.read_text()
                if "guid: " not in text:
                    continue
                g = text.split("guid: ", 1)[1].splitlines()[0].strip()
                _GUID_INDEX[g] = Path(str(meta)[:-5])
    return _GUID_INDEX.get(guid)


def parse_cell(path: Path) -> dict:
    text = path.read_text()
    streets = []
    for match in STREET_RE.finditer(text):
        streets.append(
            {
                "id": match.group(1),
                "name": match.group(1),
                "yawDeg": yaw_from_quat(float(match.group(3)), float(match.group(5))),
                "centerX": float(match.group(6)),
                "centerZ": float(match.group(8)),
                "width": float(match.group(9)),
                "depth": float(match.group(11)),
                "points": None,
            }
        )
    buildings = []
    for match in SOLID_RE.finditer(text):
        name = match.group(1)
        buildings.append(
            {
                "id": name[4:],
                "sceneName": name,
                "kind": "solid",
                "centerX": float(match.group(6)),
                "centerZ": float(match.group(8)),
                "width": float(match.group(9)),
                "depth": float(match.group(11)),
                "height": float(match.group(10)),
                "yawDeg": yaw_from_quat(float(match.group(3)), float(match.group(5))),
                "enterable": False,
                "cellPath": str(path),
            }
        )
    for block in text.split("PrefabInstance:")[1:]:
        name_m = PREFAB_NAME_RE.search(block)
        if not name_m:
            continue
        name = name_m.group(1)
        guid_m = PREFAB_GUID_RE.search(block)
        xs = {axis: float(val) for axis, val in PREFAB_POS_RE.findall(block)}
        yaw_m = PREFAB_YAW_RE.search(block)
        guid = guid_m.group(1) if guid_m else ""
        prefab = prefab_by_guid(guid) if guid else find_prefab(name[4:])
        size = prefab_size(prefab) if prefab else None
        buildings.append(
            {
                "id": name[4:],
                "sceneName": name,
                "kind": "enterable",
                "centerX": xs.get("x", 0.0),
                "centerZ": xs.get("z", 0.0),
                "width": size[0] if size else 8.0,
                "depth": size[1] if size else 8.0,
                "yawDeg": float(yaw_m.group(1)) if yaw_m else 0.0,
                "enterable": True,
                "prefab": str(prefab) if prefab else "",
                "guid": guid,
                "cellPath": str(path),
            }
        )
    return {"path": path, "streets": streets, "buildings": buildings}


def street_as_road(street: dict) -> dict:
    yaw = math.radians(street["yawDeg"])
    tx, tz = math.sin(yaw), math.cos(yaw)
    half = street["depth"] * 0.5
    cx, cz = street["centerX"], street["centerZ"]
    return {
        "id": street["id"],
        "name": street["name"],
        "width": street["width"],
        "points": [
            {"x": cx - tx * half, "z": cz - tz * half},
            {"x": cx + tx * half, "z": cz + tz * half},
        ],
    }
