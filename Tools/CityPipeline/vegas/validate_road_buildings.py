#!/usr/bin/env python3
"""Report roads that pass through buildings in the 1:1 Vegas layouts and cell scenes."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))

from road_buildings import (  # noqa: E402
    OVERLAP_EPS,
    all_linear_segments,
    collect_intersections,
    is_area_road,
    obb_corners,
    sat_overlap,
)

CELL_FOLDERS = [
    ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells",
    ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells",
]


def load_layouts() -> tuple[list[dict], list[dict]]:
    buildings: list[dict] = []
    roads: list[dict] = []
    ring00 = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
    if ring00.exists():
        layout = json.loads(ring00.read_text())
        buildings.extend(layout.get("buildings") or [])
        roads.extend(layout.get("roads") or [])
    ring01 = ROOT / "Assets/_Project/City/Data/ring01_layout.json"
    if ring01.exists():
        layout = json.loads(ring01.read_text())
        buildings.extend(layout.get("buildings") or [])
        roads.extend(layout.get("roads") or [])
    else:
        folder = ROOT / "Assets/_Project/City/Data/ring01"
        if folder.exists():
            for path in sorted(folder.glob("s*_layout.json")):
                frag = json.loads(path.read_text())
                buildings.extend(frag.get("buildings") or [])
                roads.extend(frag.get("roads") or [])
    return buildings, roads


def _yaw_from_quat(y: float, w: float) -> float:
    return math.degrees(2.0 * math.atan2(y, w))


def _prefab_sizes() -> dict[str, tuple[float, float]]:
    sizes = {}
    guid_to_path = {}
    for meta in (ROOT / "Assets/_Project/City").rglob("*.prefab.meta"):
        text = meta.read_text(errors="ignore")
        match = re.search(r"^guid: ([0-9a-f]+)", text, re.M)
        if match:
            guid_to_path[match.group(1)] = Path(str(meta)[:-5])
    return guid_to_path, sizes


def _prefab_wd(path: Path, cache: dict) -> tuple[float, float] | None:
    if path in cache:
        return cache[path]
    if not path.exists():
        cache[path] = None
        return None
    text = path.read_text(errors="ignore")
    match = re.search(
        r"m_Name: Floor\n(?:.*\n){0,20}?  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
        text,
    )
    if not match:
        match = re.search(
            r"m_Name: Body\n(?:.*\n){0,20}?  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
            text,
        )
    if not match:
        cache[path] = None
        return None
    cache[path] = (float(match.group(1)), float(match.group(3)))
    return cache[path]


def parse_scenes() -> tuple[list[dict], list[dict]]:
    guid_to_path, size_cache = _prefab_sizes()
    streets = []
    buildings = []
    for folder in CELL_FOLDERS:
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.unity")):
            text = path.read_text(errors="ignore")
            for match in re.finditer(
                r"m_Name: ((?:Street_|Bld_)[^\n]+)\n(?:.*\n){0,12}?--- !u!4 &\d+\nTransform:\n(?:.*\n){0,8}?  m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}\n  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
                text,
            ):
                name = match.group(1)
                rec = {
                    "id": name,
                    "centerX": float(match.group(6)),
                    "centerZ": float(match.group(8)),
                    "width": float(match.group(9)),
                    "depth": float(match.group(11)),
                    "yawDeg": _yaw_from_quat(float(match.group(3)), float(match.group(5))),
                    "scene": path.name,
                    "scenePath": str(path),
                }
                if name.startswith("Street_"):
                    streets.append(rec)
                else:
                    buildings.append(rec)
            for block in re.finditer(
                r"PrefabInstance:\n(?:.*\n){0,80}?  m_SourcePrefab: \{fileID: \d+, guid: ([0-9a-f]+), type: 3\}",
                text,
            ):
                chunk = block.group(0)
                named = re.search(r"propertyPath: m_Name\n      value: (Bld_[^\n]+)", chunk)
                if not named:
                    continue
                prefab = guid_to_path.get(block.group(1))
                size = _prefab_wd(prefab, size_cache) if prefab else None
                if not size:
                    continue

                def prop(key: str, default: float = 0.0) -> float:
                    found = re.search(rf"propertyPath: {re.escape(key)}\n      value: ([-\d.eE]+)", chunk)
                    return float(found.group(1)) if found else default

                buildings.append(
                    {
                        "id": named.group(1),
                        "centerX": prop("m_LocalPosition.x"),
                        "centerZ": prop("m_LocalPosition.z"),
                        "width": size[0],
                        "depth": size[1],
                        "yawDeg": prop("m_LocalEulerAnglesHint.y"),
                        "scene": path.name,
                    }
                )
    return buildings, streets


def scene_intersections(buildings: list[dict], streets: list[dict]) -> list[dict]:
    segs = []
    for street in streets:
        segs.append(
            {
                "x": street["centerX"],
                "z": street["centerZ"],
                "width": street["width"],
                "length": street["depth"],
                "yaw": street["yawDeg"],
                "ax": street["centerX"],
                "az": street["centerZ"],
                "bx": street["centerX"],
                "bz": street["centerZ"],
                "road": {"id": street["id"], "name": street["id"], "highway": "scene"},
            }
        )
    hits = []
    cell = 64.0
    buckets: dict[tuple[int, int], list[int]] = {}
    for i, seg in enumerate(segs):
        rad = max(seg["width"], seg["length"]) * 0.5 + 4.0
        for ix in range(int(math.floor((seg["x"] - rad) / cell)), int(math.floor((seg["x"] + rad) / cell)) + 1):
            for iz in range(int(math.floor((seg["z"] - rad) / cell)), int(math.floor((seg["z"] + rad) / cell)) + 1):
                buckets.setdefault((ix, iz), []).append(i)
    for building in buildings:
        rad = max(building["width"], building["depth"]) * 0.5 + 4.0
        cand = set()
        cx, cz = building["centerX"], building["centerZ"]
        for ix in range(int(math.floor((cx - rad) / cell)), int(math.floor((cx + rad) / cell)) + 1):
            for iz in range(int(math.floor((cz - rad) / cell)), int(math.floor((cz + rad) / cell)) + 1):
                cand.update(buckets.get((ix, iz), []))
        corners = obb_corners(cx, cz, building["width"], building["depth"], building["yawDeg"])
        worst = 0.0
        worst_seg = None
        for i in cand:
            pen = sat_overlap(corners, obb_corners(segs[i]["x"], segs[i]["z"], segs[i]["width"], segs[i]["length"], segs[i]["yaw"]))
            if pen > worst:
                worst = pen
                worst_seg = segs[i]
        if worst > OVERLAP_EPS and worst_seg is not None:
            hits.append(
                {
                    "building": building["id"],
                    "road": worst_seg["road"]["id"],
                    "highway": "scene",
                    "penetration": round(worst, 3),
                    "x": cx,
                    "z": cz,
                    "scene": building.get("scene"),
                }
            )
    return hits


def validate(scenes: bool = True) -> str:
    buildings, roads = load_layouts()
    layout_hits = []
    ring00 = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
    if ring00.exists():
        layout = json.loads(ring00.read_text())
        layout_hits.extend(collect_intersections(layout.get("buildings") or [], layout.get("roads") or []))
    ring01_roads = []
    ring01_buildings = []
    folder = ROOT / "Assets/_Project/City/Data/ring01"
    if folder.exists():
        for path in sorted(folder.glob("s*_layout.json")):
            frag = json.loads(path.read_text())
            ring01_buildings.extend(frag.get("buildings") or [])
            ring01_roads.extend(frag.get("roads") or [])
    if ring01_buildings and ring01_roads:
        layout_hits.extend(collect_intersections(ring01_buildings, ring01_roads))
    lines = [
        "road-building intersection check",
        f"layout buildings {len(buildings)} roads {len(roads)} areaRoads {sum(1 for r in roads if is_area_road(r))}",
        f"layout intersections {len(layout_hits)}",
    ]
    for hit in layout_hits[:25]:
        lines.append(
            f"LAYOUT {hit['building']} x {hit['road']} ({hit['highway']}) pen={hit['penetration']} @({hit['x']},{hit['z']})"
        )
    scene_hits = []
    if scenes:
        scene_buildings, streets = parse_scenes()
        scene_hits = scene_intersections(scene_buildings, streets)
        lines.append(f"scene buildings {len(scene_buildings)} streets {len(streets)}")
        lines.append(f"scene intersections {len(scene_hits)}")
        for hit in scene_hits[:25]:
            lines.append(
                f"SCENE {hit['building']} x {hit['road']} pen={hit['penetration']} @({hit['x']},{hit['z']}) {hit.get('scene')}"
            )
    failed = bool(layout_hits or scene_hits)
    lines.append("FAIL: roads pass through buildings" if failed else "PASS: no road passes through a building")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate that Vegas roads do not pass through buildings.")
    parser.add_argument("--layouts-only", action="store_true")
    args = parser.parse_args()
    report = validate(scenes=not args.layouts_only)
    print(report)
    return 1 if "FAIL:" in report else 0


if __name__ == "__main__":
    raise SystemExit(main())
