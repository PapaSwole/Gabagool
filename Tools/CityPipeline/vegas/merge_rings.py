#!/usr/bin/env python3
"""Merge Ring 1 sector fragments into vegas_manifest.json and plan Ring 2."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ring_cells import (
    RING01_CELL_MAX,
    RING01_CELL_MIN,
    RING02_CELL_MAX_X,
    RING02_CELL_MAX_Z,
    RING02_CELL_MIN_X,
    RING02_CELL_MIN_Z,
    band_sector_cells,
    cell_angle,
    ring_cells,
    sector_bounds,
)

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
RING01_DIR = ROOT / "Assets/_Project/City/Data/ring01"
CELL = 128.0


def load_fragments() -> list[dict]:
    fragments = []
    for i in range(1, 11):
        path = RING01_DIR / f"s{i:02d}_layout.json"
        if not path.exists():
            raise FileNotFoundError(path)
        fragments.append(json.loads(path.read_text()))
    return fragments


def coverage_report(fragments: list[dict], ring0: set[tuple[int, int]]) -> dict:
    expected = set()
    for x in range(RING01_CELL_MIN, RING01_CELL_MAX + 1):
        for z in range(RING01_CELL_MIN, RING01_CELL_MAX + 1):
            if (x, z) not in ring0:
                expected.add((x, z))
    seen: dict[tuple[int, int], list[int]] = {}
    cells = []
    building_counts: Counter = Counter()
    dressing_counts: Counter = Counter()
    enterable = 0
    buildings = 0
    dressing = 0
    sectors = []
    for frag in fragments:
        sector = int(frag.get("sector") or 0)
        frag_cells = []
        for raw in frag.get("cells") or []:
            key = (int(raw["x"]), int(raw["z"]))
            seen.setdefault(key, []).append(sector)
            rec = {
                "x": key[0],
                "z": key[1],
                "sceneName": raw.get("sceneName") or f"Vegas_R01_Cell_{key[0]}_{key[1]}",
                "scenePath": raw.get("scenePath") or f"Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_{key[0]}_{key[1]}.unity",
                "minX": float(raw.get("minX", key[0] * CELL)),
                "maxX": float(raw.get("maxX", (key[0] + 1) * CELL)),
                "minZ": float(raw.get("minZ", key[1] * CELL)),
                "maxZ": float(raw.get("maxZ", (key[1] + 1) * CELL)),
                "buildingCount": int(raw.get("buildingCount") or 0),
                "dressingCount": int(raw.get("dressingCount") or 0),
                "enterableCount": int(raw.get("enterableCount") or 0),
                "sector": sector,
                "angleDeg": round(float(raw.get("angleDeg", cell_angle(*key))), 3),
            }
            cells.append(rec)
            frag_cells.append(key)
        bcounts = frag.get("buildingCounts") or {}
        dcounts = frag.get("dressingCounts") or {}
        building_counts.update({k: int(v) for k, v in bcounts.items()})
        dressing_counts.update({k: int(v) for k, v in dcounts.items()})
        buildings += int(frag.get("buildingCount") or sum(int(v) for v in bcounts.values()) or len(frag.get("buildings") or []))
        dressing += int(frag.get("dressingCount") or sum(int(v) for v in dcounts.values()) or len(frag.get("dressing") or []))
        enterable += int(frag.get("enterableCount") or 0)
        sectors.append({
            "sector": sector,
            "angleMinDeg": frag.get("angleMinDeg"),
            "angleMaxDeg": frag.get("angleMaxDeg"),
            "cellCount": len(frag_cells),
            "buildingCount": int(frag.get("buildingCount") or sum(int(v) for v in bcounts.values()) or 0),
            "enterableCount": int(frag.get("enterableCount") or 0),
            "dressingCount": int(frag.get("dressingCount") or sum(int(v) for v in dcounts.values()) or 0),
            "layoutPath": f"Assets/_Project/City/Data/ring01/s{sector:02d}_layout.json",
        })
    listed = set(seen)
    dups = {f"{x},{z}": owners for (x, z), owners in seen.items() if len(owners) > 1}
    missing = sorted(expected - listed)
    extra = sorted(listed - expected)
    overlap = sorted(listed & ring0)
    disk = set()
    cell_dir = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells"
    if cell_dir.exists():
        for path in cell_dir.glob("Vegas_R01_Cell_*.unity"):
            stem = path.stem.replace("Vegas_R01_Cell_", "")
            xs, zs = stem.split("_")
            disk.add((int(xs), int(zs)))
    return {
        "expected": expected,
        "listed": listed,
        "disk": disk,
        "dups": dups,
        "missing": missing,
        "extra": extra,
        "overlap": overlap,
        "diskMissing": sorted(expected - disk),
        "diskExtra": sorted(disk - expected),
        "cells": sorted(cells, key=lambda c: (c["x"], c["z"])),
        "buildingCounts": dict(building_counts),
        "dressingCounts": dict(dressing_counts),
        "buildingCount": buildings,
        "enterableCount": enterable,
        "dressingCount": dressing,
        "sectors": sectors,
        "ok": not dups and not missing and not extra and not overlap and disk == expected,
    }


def ring02_plan() -> dict:
    cells = []
    occupied = set()
    # Ring 2 is planned from the cell rectangle; rings 0-1 occupy [-14, 13]^2.
    for x in range(-14, 14):
        for z in range(-14, 14):
            occupied.add((x, z))
    for x in range(RING02_CELL_MIN_X, RING02_CELL_MAX_X + 1):
        for z in range(RING02_CELL_MIN_Z, RING02_CELL_MAX_Z + 1):
            if (x, z) not in occupied:
                cells.append((x, z))
    sectors = []
    for sector in range(1, 11):
        subset = band_sector_cells(cells, sector)
        bounds = sector_bounds(subset) if subset else {}
        sectors.append({
            "sector": sector,
            "helper": f"Tools/CityPipeline/vegas/helpers/ring02_s{sector:02d}.py",
            "cellCount": len(subset),
            "cells": [{"x": x, "z": z} for x, z in subset],
            "bounds": bounds,
            "split": "south-to-north bands along the North Strip, 10 helpers",
        })
    xs = [c[0] for c in cells]
    zs = [c[1] for c in cells]
    return {
        "cellMinX": min(xs),
        "cellMaxX": max(xs),
        "cellMinZ": min(zs),
        "cellMaxZ": max(zs),
        "minX": min(xs) * CELL,
        "maxX": (max(xs) + 1) * CELL,
        "minZ": min(zs) * CELL,
        "maxZ": (max(zs) + 1) * CELL,
        "cellCount": len(cells),
        "cells": [{"x": x, "z": z} for x, z in cells],
        "sectorSplit": {
            "mode": "bands",
            "sectorCount": 10,
            "note": "Ring 2 sits south of downtown, so helpers split by south-to-north cell bands instead of origin angle.",
            "sectors": sectors,
        },
    }


def merge() -> dict:
    manifest = json.loads(MANIFEST.read_text())
    ring0 = next(r for r in manifest["rings"] if r["id"] == "ring00")
    ring0_cells = {(int(c["x"]), int(c["z"])) for c in ring0.get("cells") or []}
    fragments = load_fragments()
    report = coverage_report(fragments, ring0_cells)
    if not report["ok"]:
        raise SystemExit(
            "Ring 1 coverage failed: "
            f"missing={report['missing'][:8]} extra={report['extra'][:8]} "
            f"dups={list(report['dups'])[:8]} overlap={report['overlap'][:8]} "
            f"diskMissing={report['diskMissing'][:8]} diskExtra={report['diskExtra'][:8]}"
        )

    bounds = sector_bounds(sorted(report["listed"]))
    ring01 = {
        "id": "ring01",
        "index": 1,
        "displayName": "Surrounding Downtown, Arts District, Medical District",
        "status": "generated",
        "shape": "cell_grid",
        "cellMinX": RING01_CELL_MIN,
        "cellMaxX": RING01_CELL_MAX,
        "cellMinZ": RING01_CELL_MIN,
        "cellMaxZ": RING01_CELL_MAX,
        "south": 36.1538,
        "west": -115.1616,
        "north": 36.1863,
        "east": -115.1215,
        "helperHint": "Ten 36-degree sectors by cell-center angle. Do not edit another helper's cell.",
        "districtSceneName": "Vegas_R01_District",
        "districtScenePath": "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity",
        "layoutPath": "Assets/_Project/City/Data/ring01/",
        "cellFolder": "Assets/_Project/City/Vegas/Vegas_R01/Cells",
        "cellCount": len(report["cells"]),
        "buildingCount": report["buildingCount"],
        "enterableCount": report["enterableCount"],
        "dressingCount": report["dressingCount"],
        "buildingCounts": report["buildingCounts"],
        "dressingCounts": report["dressingCounts"],
        "bounds": bounds,
        "sectors": report["sectors"],
        "cells": report["cells"],
        "coverage": {
            "expectedCells": len(report["expected"]),
            "listedCells": len(report["listed"]),
            "diskCells": len(report["disk"]),
            "duplicates": 0,
            "gaps": 0,
            "ring0Overlap": 0,
        },
    }

    plan = ring02_plan()
    ring02 = {
        "id": "ring02",
        "index": 2,
        "displayName": "North Strip and Stratosphere / Sky-needle area",
        "status": "planned",
        "shape": "cell_grid",
        "cellMinX": plan["cellMinX"],
        "cellMaxX": plan["cellMaxX"],
        "cellMinZ": plan["cellMinZ"],
        "cellMaxZ": plan["cellMaxZ"],
        "south": 36.128,
        "west": -115.175,
        "north": 36.1538,
        "east": -115.155,
        "helperHint": "Ten south-to-north cell bands covering the North Strip. Skip any cell already in rings 0-1.",
        "districtSceneName": "Vegas_R02_District",
        "districtScenePath": "Assets/_Project/City/Vegas/Vegas_R02/Vegas_R02_District.unity",
        "cellFolder": "Assets/_Project/City/Vegas/Vegas_R02/Cells",
        "cellCount": plan["cellCount"],
        "bounds": {
            "minCellX": plan["cellMinX"],
            "maxCellX": plan["cellMaxX"],
            "minCellZ": plan["cellMinZ"],
            "maxCellZ": plan["cellMaxZ"],
            "minX": plan["minX"],
            "maxX": plan["maxX"],
            "minZ": plan["minZ"],
            "maxZ": plan["maxZ"],
        },
        "sectorSplit": plan["sectorSplit"],
        "proposedCells": plan["cells"],
    }

    rings = []
    for ring in manifest["rings"]:
        if ring["id"] == "ring01":
            rings.append(ring01)
        elif ring["id"] == "ring02":
            rings.append(ring02)
        else:
            rings.append(ring)
    manifest["rings"] = rings
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        f"Merged ring01: {ring01['cellCount']} cells, {ring01['buildingCount']} buildings, "
        f"{ring01['enterableCount']} enterable, {ring01['dressingCount']} dressing"
    )
    print(f"Planned ring02: {ring02['cellCount']} cells x[{ring02['cellMinX']},{ring02['cellMaxX']}] z[{ring02['cellMinZ']},{ring02['cellMaxZ']}]")
    return {"ring01": ring01, "ring02": ring02, "coverage": report}


if __name__ == "__main__":
    merge()
