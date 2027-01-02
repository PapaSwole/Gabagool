#!/usr/bin/env python3
"""Estimate city load cost from committed scenes and the streaming catalog."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "Assets/StreamingAssets/GabagoolCity/streaming_catalog.json"
VEGAS = ROOT / "Assets/_Project/City/Vegas"
PLAZA = (-61.299, -15.005)
RENDERER_RE = re.compile(r"^MeshRenderer:", re.M)


def cell_distance(cell: dict, x: float, z: float) -> float:
    dx = 0.0
    if x < cell["minX"]:
        dx = cell["minX"] - x
    elif x > cell["maxX"]:
        dx = x - cell["maxX"]
    dz = 0.0
    if z < cell["minZ"]:
        dz = cell["minZ"] - z
    elif z > cell["maxZ"]:
        dz = z - cell["maxZ"]
    return (dx * dx + dz * dz) ** 0.5


def main() -> int:
    catalog = json.loads(CATALOG.read_text())
    scenes = {}
    totals = defaultdict(lambda: {"scenes": 0, "bytes": 0, "renderers": 0})
    for path in VEGAS.rglob("*.unity"):
        text = path.read_text(errors="ignore")
        rec = {
            "bytes": path.stat().st_size,
            "renderers": len(RENDERER_RE.findall(text)),
        }
        scenes[path.stem] = rec
        ring = "other"
        if "Vegas_R00" in str(path):
            ring = "R00"
        elif "Vegas_R01" in str(path):
            ring = "R01"
        elif "Vegas_R02" in str(path):
            ring = "R02"
        totals[ring]["scenes"] += 1
        totals[ring]["bytes"] += rec["bytes"]
        totals[ring]["renderers"] += rec["renderers"]

    print("catalog cells", catalog.get("cellCount"))
    all_bytes = all_renderers = all_scenes = 0
    for ring, stats in sorted(totals.items()):
        print(f"{ring}: scenes={stats['scenes']} MB={stats['bytes']/1e6:.1f} renderers={stats['renderers']}")
        all_bytes += stats["bytes"]
        all_renderers += stats["renderers"]
        all_scenes += stats["scenes"]
    print(f"ALL: scenes={all_scenes} MB={all_bytes/1e6:.1f} renderers={all_renderers}")

    near = []
    buildings = dressing = 0
    for district in catalog.get("districts") or []:
        if district.get("kind") != "vegas":
            continue
        for cell in district.get("cells") or []:
            if cell_distance(cell, PLAZA[0], PLAZA[1]) <= 384.0:
                near.append(cell)
                buildings += cell.get("buildingCount", 0)
                dressing += cell.get("dressingCount", 0)
    near_renderers = sum(scenes.get(cell["sceneName"], {}).get("renderers", 0) for cell in near)
    near_bytes = sum(scenes.get(cell["sceneName"], {}).get("bytes", 0) for cell in near)
    print(
        f"plaza 384m: cells={len(near)} buildings={buildings} dressing={dressing} "
        f"renderers={near_renderers} MB={near_bytes/1e6:.1f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
