#!/usr/bin/env python3
"""Rebuild the seamless road network for Rings 0-2 and recheck building clearance."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(VEGAS.parent))

from clearance import apply_clearance  # noqa: E402
from emit_roads import emit_all  # noqa: E402
from overlap import assemble_ring01_layout  # noqa: E402
from road_network import get_network  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, separators=(",", ":")) + "\n")


def _roads_for_cells(roads: list[dict], cells: set[tuple[int, int]]) -> list[dict]:
    kept = []
    for road in roads:
        pts = road.get("points") or []
        hit = False
        for p in pts:
            cx = int(float(p["x"]) // 128)
            cz = int(float(p["z"]) // 128)
            if (cx, cz) in cells or (cx - 1, cz) in cells or (cx, cz - 1) in cells:
                hit = True
                break
        if hit:
            kept.append(road)
    return kept


def update_layouts(network) -> dict:
    roads = network.layout_roads()
    stats = {}
    ring0_path = DATA / "ring00_layout.json"
    ring0 = json.loads(ring0_path.read_text())
    ring0_cells = {(int(c["x"]), int(c["z"])) for c in ring0.get("cells") or []}
    ring0["roads"] = _roads_for_cells(roads, ring0_cells)
    ring0["roadNetwork"] = "global-deduped-v1"
    before = len(ring0.get("buildings") or [])
    ring0 = apply_clearance(ring0)
    stats["ring00"] = {"buildingsBefore": before, "buildingsAfter": len(ring0.get("buildings") or []), "clearance": ring0.get("clearanceStats")}
    _write(ring0_path, ring0)

    ring01_dir = DATA / "ring01"
    ring1_buildings = []
    for path in sorted(ring01_dir.glob("s*_layout.json")):
        frag = json.loads(path.read_text())
        cells = {(int(c["x"]), int(c["z"])) for c in frag.get("cells") or []}
        frag["roads"] = _roads_for_cells(roads, cells)
        frag["roadNetwork"] = "global-deduped-v1"
        before = len(frag.get("buildings") or [])
        if frag.get("buildings"):
            frag = apply_clearance(frag, extra_obstacles=ring0.get("buildings") or [])
        stats[path.stem] = {"buildingsBefore": before, "buildingsAfter": len(frag.get("buildings") or []), "clearance": frag.get("clearanceStats")}
        _write(path, frag)
        ring1_buildings.extend(frag.get("buildings") or [])

    extra = (ring0.get("buildings") or []) + ring1_buildings
    for path in sorted((DATA / "ring02").glob("*_layout.json")):
        frag = json.loads(path.read_text())
        cells = {(int(c["x"]), int(c["z"])) for c in frag.get("cells") or []}
        frag["roads"] = _roads_for_cells(roads, cells)
        frag["roadNetwork"] = "global-deduped-v1"
        before = len(frag.get("buildings") or [])
        if frag.get("buildings"):
            frag = apply_clearance(frag, extra_obstacles=extra)
        stats[path.stem] = {"buildingsBefore": before, "buildingsAfter": len(frag.get("buildings") or []), "clearance": frag.get("clearanceStats")}
        _write(path, frag)
    # Keep the assembled Ring 1 view available to validators that look for it.
    assembled = assemble_ring01_layout()
    assembled["roads"] = _roads_for_cells(roads, {(int(c["x"]), int(c["z"])) for c in assembled.get("cells") or []})
    assembled["roadNetwork"] = "global-deduped-v1"
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild seamless Vegas roads.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--skip-clearance", action="store_true")
    parser.add_argument("--rings", default="ring00,ring01,ring02")
    args = parser.parse_args()
    network = get_network(fetch=not args.skip_fetch)
    if not args.skip_clearance:
        stats = update_layouts(network)
        print(json.dumps(stats, indent=2), flush=True)
    if not args.skip_emit:
        emit_all(rings=[r.strip() for r in args.rings.split(",") if r.strip()], fetch=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
