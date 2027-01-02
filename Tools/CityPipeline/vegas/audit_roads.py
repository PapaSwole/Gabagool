#!/usr/bin/env python3
"""Audit duplicate, overlapping, and mismatched Vegas road geometry.

Reports, per ring and fragment:
- the same OSM way emitted by more than one ring, fragment, or cell
- overlapping road polygons and coplanar z-fighting surfaces
- road boxes that spill across cell bounds
- gaps, width mismatches, and height mismatches on shared cell edges
- intersections that are only overlapping quads
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from shapely.geometry import LineString, Polygon, box
from shapely.strtree import STRtree
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[3]
CELL = 128.0
DATA = ROOT / "Assets/_Project/City/Data"

STREET_RE = re.compile(
    r"m_Name: ((?:Street_|Street_Area_|Sidewalk_|Curb_|Lane_|Junction_|Crosswalk_)[^\n]*)\n"
    r"(?:.*\n){0,48}?"
    r"  m_LocalPosition: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
    re.MULTILINE,
)
YAW_RE = re.compile(r"m_LocalEulerAnglesHint: \{x: 0, y: ([-\d.]+), z: 0\}")
MESH_RE = re.compile(r"m_Mesh: \{fileID: 4300000, guid: ([0-9a-f]+), type: 3\}")

RING_CAPS = {"ring00": "Vegas_R00", "ring01": "Vegas_R01", "ring02": "Vegas_R02"}


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def fragment_sources() -> list[tuple[str, str, Path]]:
    out = [("ring00", "ring00", DATA / "ring00_layout.json")]
    ring01 = DATA / "ring01"
    if ring01.exists():
        for path in sorted(ring01.glob("s*_layout.json")):
            out.append(("ring01", path.stem.replace("_layout", ""), path))
    ring02 = DATA / "ring02"
    if ring02.exists():
        for path in sorted(ring02.glob("*_layout.json")):
            out.append(("ring02", path.stem.replace("_layout", ""), path))
    return out


def yaw_axes(yaw_deg: float) -> tuple[float, float, float, float]:
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    return rx, rz, tx, tz


def obb_polygon(cx: float, cz: float, width: float, depth: float, yaw_deg: float) -> Polygon:
    rx, rz, tx, tz = yaw_axes(yaw_deg)
    hw, hd = width * 0.5, depth * 0.5
    corners = []
    for su, sv in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
        corners.append((cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv))
    return Polygon(corners)


def _valid(poly: Polygon) -> Polygon:
    if poly.is_empty:
        return poly
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.geom_type != "Polygon":
        return Polygon()
    return poly


def road_polygon(road: dict) -> Polygon | None:
    pts = [(float(p["x"]), float(p["z"])) for p in road.get("points") or []]
    if len(pts) < 2:
        return None
    width = float(road.get("width") or 8.0)
    line = LineString(pts)
    if line.length < 0.4:
        return None
    poly = line.buffer(width * 0.5, cap_style=2, join_style=2)
    return _valid(poly) if not poly.is_empty else None


def parse_scene_surfaces(text: str) -> list[dict]:
    surfaces = []
    for match in STREET_RE.finditer(text):
        name = match.group(1)
        x, y, z = float(match.group(2)), float(match.group(3)), float(match.group(4))
        sx, sy, sz = float(match.group(5)), float(match.group(6)), float(match.group(7))
        tail = text[match.end() : match.end() + 500]
        yaw_m = YAW_RE.search(tail)
        yaw = float(yaw_m.group(1)) if yaw_m else 0.0
        kind = "road"
        if name.startswith("Sidewalk_"):
            kind = "sidewalk"
        elif name.startswith("Curb_"):
            kind = "curb"
        elif name.startswith("Lane_") or name.startswith("Crosswalk_"):
            kind = "marking"
        elif name.startswith("Junction_"):
            kind = "junction"
        surfaces.append(
            {
                "name": name,
                "kind": kind,
                "x": x,
                "y": y,
                "z": z,
                "width": sx,
                "height": sy,
                "length": sz,
                "yaw": yaw,
                "top": y + sy * 0.5,
                "poly": obb_polygon(x, z, sx, sz, yaw),
            }
        )
    return surfaces


def scene_uses_meshes(text: str) -> bool:
    return "m_Name: Street_" in text and MESH_RE.search(text) is not None


def _obj_polygons(path: Path) -> list[Polygon]:
    if not path.exists():
        return []
    verts = []
    faces = []
    for line in path.read_text().splitlines():
        if line.startswith("v "):
            _v, x, _y, z = line.split()[:4]
            verts.append((float(x), float(z)))
        elif line.startswith("f "):
            idx = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:4]]
            faces.append(idx)
    polys = []
    for face in faces:
        try:
            poly = Polygon([verts[i] for i in face])
        except (IndexError, ValueError):
            continue
        if poly.is_valid and poly.area > 1e-4:
            polys.append(poly)
    return polys


def mesh_road_surfaces(cap: str, cell: tuple[int, int]) -> list[dict]:
    path = ROOT / f"Assets/_Project/City/Meshes/Roads/{cap}/Street_{cell[0]}_{cell[1]}.obj"
    polys = _obj_polygons(path)
    if not polys:
        return []
    from shapely.ops import unary_union

    merged = unary_union(polys)
    parts = list(merged.geoms) if merged.geom_type == "MultiPolygon" else [merged]
    out = []
    for i, poly in enumerate(parts):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        out.append(
            {
                "name": f"Street_{cell[0]}_{cell[1]}_{i}",
                "kind": "road",
                "x": poly.centroid.x,
                "y": 0.0,
                "z": poly.centroid.y,
                "width": 0.0,
                "height": 0.0,
                "length": 0.0,
                "yaw": 0.0,
                "top": 0.0,
                "poly": poly,
            }
        )
    return out


def iter_cells() -> list[tuple[str, str, Path, tuple[int, int]]]:
    out = []
    for ring, cap in RING_CAPS.items():
        folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
        if not folder.exists():
            continue
        for path in sorted(folder.glob(f"{cap}_Cell_*.unity")):
            stem = path.stem.replace(f"{cap}_Cell_", "")
            xs, zs = stem.split("_")
            out.append((ring, cap, path, (int(xs), int(zs))))
    return out


def layout_duplicate_report() -> dict:
    owners: dict[str, list[str]] = defaultdict(list)
    geom_owners: dict[str, list[str]] = defaultdict(list)
    per_fragment = {}
    for ring, frag, path in fragment_sources():
        if not path.exists():
            continue
        layout = _load(path)
        roads = layout.get("roads") or []
        ids = [r.get("id") for r in roads]
        dup_local = len(ids) - len(set(ids))
        per_fragment[f"{ring}/{frag}"] = {"roads": len(roads), "duplicateIdsInFragment": dup_local}
        for road in roads:
            rid = road.get("id") or ""
            owners[rid].append(f"{ring}/{frag}")
            pts = road.get("points") or []
            if len(pts) >= 2:
                key_pts = tuple((round(float(p["x"]), 1), round(float(p["z"]), 1)) for p in pts)
                rev = tuple(reversed(key_pts))
                key = key_pts if key_pts <= rev else rev
                geom_owners[str(key)].append(f"{ring}/{frag}:{rid}")
    cross = {rid: sorted(set(frags)) for rid, frags in owners.items() if rid and len(set(frags)) > 1}
    geom_dups = {k: v for k, v in geom_owners.items() if len(v) > 1}
    by_ring = defaultdict(int)
    for frags in cross.values():
        rings = {f.split("/")[0] for f in frags}
        if len(rings) > 1:
            by_ring["crossRing"] += 1
        else:
            by_ring[next(iter(rings))] += 1
    return {
        "fragments": per_fragment,
        "waysInMultipleFragments": len(cross),
        "waysInMultipleFragmentsByRing": dict(by_ring),
        "geometryDuplicates": len(geom_dups),
        "sampleWays": [
            {"id": rid, "fragments": frags} for rid, frags in list(sorted(cross.items()))[:12]
        ],
    }


def _edge_samples(poly: Polygon, cell: tuple[int, int]) -> dict:
    min_x, min_z = cell[0] * CELL, cell[1] * CELL
    max_x, max_z = min_x + CELL, min_z + CELL
    hits = {"west": [], "east": [], "south": [], "north": []}
    if poly is None or poly.is_empty:
        return hits
    if poly.geom_type == "MultiPolygon":
        for part in poly.geoms:
            part_hits = _edge_samples(part, cell)
            for key, values in part_hits.items():
                hits[key].extend(values)
        return hits
    if poly.geom_type != "Polygon":
        return hits
    coords = list(poly.exterior.coords)
    for i in range(len(coords) - 1):
        x1, z1 = coords[i]
        x2, z2 = coords[i + 1]
        for edge, axis, value in (
            ("west", "x", min_x),
            ("east", "x", max_x),
            ("south", "z", min_z),
            ("north", "z", max_z),
        ):
            a = x1 if axis == "x" else z1
            b = x2 if axis == "x" else z2
            if abs(a - value) <= 0.08 and abs(b - value) <= 0.08:
                hits[edge].append(((z1 + z2) * 0.5) if axis == "x" else ((x1 + x2) * 0.5))
            elif (a - value) * (b - value) < 0:
                t = (value - a) / ((b - a) or 1e-9)
                hits[edge].append((z1 + (z2 - z1) * t) if axis == "x" else (x1 + (x2 - x1) * t))
    return hits


def audit_scenes(limit: int | None = None) -> dict:
    cells = iter_cells()
    if limit:
        cells = cells[:limit]
    per_ring = {
        ring: {
            "cells": 0,
            "roadPieces": 0,
            "sidewalkPieces": 0,
            "overlappingRoadPairs": 0,
            "coplanarOverlaps": 0,
            "piecesOutsideCell": 0,
            "intersectionQuadOverlaps": 0,
            "edgeGaps": 0,
            "widthMismatches": 0,
            "heightMismatches": 0,
            "meshCells": 0,
        }
        for ring in RING_CAPS
    }
    cell_roads: dict[tuple[str, int, int], list[dict]] = {}
    parsed = 0
    for ring, cap, path, cell in cells:
        text = path.read_text()
        surfaces = parse_scene_surfaces(text)
        roads = [s for s in surfaces if s["kind"] in {"road", "junction"}]
        walks = [s for s in surfaces if s["kind"] == "sidewalk"]
        stats = per_ring[ring]
        stats["cells"] += 1
        if scene_uses_meshes(text):
            stats["meshCells"] += 1
            mesh_roads = mesh_road_surfaces(cap, cell)
            if mesh_roads:
                roads = mesh_roads
        stats["roadPieces"] += len(roads)
        stats["sidewalkPieces"] += len(walks)
        cell_box = box(cell[0] * CELL, cell[1] * CELL, (cell[0] + 1) * CELL, (cell[1] + 1) * CELL)
        for road in roads:
            outside = road["poly"].difference(cell_box.buffer(0.05))
            if not outside.is_empty and outside.area > 0.35:
                stats["piecesOutsideCell"] += 1
        if len(roads) >= 2:
            polys = [r["poly"] for r in roads]
            tree = STRtree(polys)
            seen = set()
            for i, poly in enumerate(polys):
                for raw in tree.query(poly):
                    j = int(raw)
                    if j <= i:
                        continue
                    pair = (i, j)
                    if pair in seen:
                        continue
                    seen.add(pair)
                    other = polys[j]
                    if not poly.intersects(other):
                        continue
                    inter = poly.intersection(other)
                    if inter.is_empty or inter.area <= 0.08:
                        continue
                    stats["overlappingRoadPairs"] += 1
                    if abs(roads[i]["top"] - roads[j]["top"]) <= 0.02:
                        stats["coplanarOverlaps"] += 1
                    # Crossing strips: overlap is a compact blob, not a shared edge sliver.
                    if inter.area > 1.0 and min(poly.area, other.area) > 0:
                        stats["intersectionQuadOverlaps"] += 1
        cell_roads[(ring, cell[0], cell[1])] = roads
        parsed += 1
        if parsed % 400 == 0:
            print(f"audit scenes {parsed}/{len(cells)}", flush=True)

    # Shared-edge continuity between neighboring cells, including ring borders.
    by_coord: dict[tuple[int, int], list[tuple[str, list[dict]]]] = defaultdict(list)
    for (ring, cx, cz), roads in cell_roads.items():
        by_coord[(cx, cz)].append((ring, roads))

    neighbor_pairs = 0
    for (cx, cz), entries in by_coord.items():
        for dx, dz, edge_a, edge_b in ((1, 0, "east", "west"), (0, 1, "north", "south")):
            other = by_coord.get((cx + dx, cz + dz))
            if not other:
                continue
            for ring_a, roads_a in entries:
                for ring_b, roads_b in other:
                    neighbor_pairs += 1
                    union_a = None
                    union_b = None
                    from shapely.ops import unary_union

                    if roads_a:
                        union_a = unary_union([r["poly"] for r in roads_a])
                    if roads_b:
                        union_b = unary_union([r["poly"] for r in roads_b])
                    samples_a = _edge_samples(union_a, (cx, cz)) if union_a is not None else {edge_a: []}
                    samples_b = _edge_samples(union_b, (cx + dx, cz + dz)) if union_b is not None else {edge_b: []}
                    hits_a = samples_a.get(edge_a) or []
                    hits_b = samples_b.get(edge_b) or []
                    if hits_a and not hits_b:
                        per_ring[ring_a]["edgeGaps"] += 1
                    elif hits_b and not hits_a:
                        per_ring[ring_b]["edgeGaps"] += 1
                    elif hits_a and hits_b:
                        # Width proxy: span of road crossings on the shared edge.
                        span_a = max(hits_a) - min(hits_a)
                        span_b = max(hits_b) - min(hits_b)
                        if abs(span_a - span_b) > 1.25:
                            per_ring[ring_a]["widthMismatches"] += 1
                        tops_a = [r["top"] for r in roads_a]
                        tops_b = [r["top"] for r in roads_b]
                        if tops_a and tops_b and abs(sorted(tops_a)[len(tops_a) // 2] - sorted(tops_b)[len(tops_b) // 2]) > 0.03:
                            per_ring[ring_a]["heightMismatches"] += 1

    totals = defaultdict(int)
    for stats in per_ring.values():
        for key, value in stats.items():
            totals[key] += value
    return {"rings": per_ring, "totals": dict(totals), "neighborPairs": neighbor_pairs, "cellsParsed": parsed}


def audit_layout_overlaps() -> dict:
    """Count overlapping buffered layout roads inside each fragment."""
    report = {}
    for ring, frag, path in fragment_sources():
        if not path.exists():
            continue
        layout = _load(path)
        polys = []
        for road in layout.get("roads") or []:
            poly = road_polygon(road)
            if poly is not None and poly.area > 1.0:
                polys.append(poly)
        overlaps = 0
        if len(polys) >= 2:
            tree = STRtree(polys)
            for i, poly in enumerate(polys):
                for raw in tree.query(poly):
                    j = int(raw)
                    if j <= i:
                        continue
                    if poly.intersects(polys[j]) and poly.intersection(polys[j]).area > 0.5:
                        overlaps += 1
        report[f"{ring}/{frag}"] = {"roadPolygons": len(polys), "overlappingPairs": overlaps}
    return report


def seam_failures(ring: str, cells: set[tuple[int, int]] | None = None) -> dict:
    """Count seam defects for one ring, optionally limited to a fragment's cells."""
    if cells is None:
        report = audit_scenes()
        return dict(report["rings"].get(ring) or {})
    stats = {}
    # Recompute a cell-limited slice from the already parsed scene totals when
    # the caller only needs the ring totals. Fragment callers pass cells and we
    # rescan those scenes so a fragment check stays local.
    cap = RING_CAPS[ring]
    overlaps = outside = coplanar = gaps = 0
    mesh_cells = 0
    folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    for cell in sorted(cells):
        path = folder / f"{cap}_Cell_{cell[0]}_{cell[1]}.unity"
        if not path.exists():
            gaps += 1
            continue
        text = path.read_text()
        if scene_uses_meshes(text):
            mesh_cells += 1
            roads = mesh_road_surfaces(cap, cell)
        else:
            roads = [s for s in parse_scene_surfaces(text) if s["kind"] in {"road", "junction"}]
        cell_box = box(cell[0] * CELL, cell[1] * CELL, (cell[0] + 1) * CELL, (cell[1] + 1) * CELL)
        for road in roads:
            spill = road["poly"].difference(cell_box.buffer(0.05))
            if not spill.is_empty and spill.area > 0.35:
                outside += 1
        if len(roads) >= 2:
            polys = [r["poly"] for r in roads]
            tree = STRtree(polys)
            for i, poly in enumerate(polys):
                for raw in tree.query(poly):
                    j = int(raw)
                    if j <= i:
                        continue
                    if poly.intersects(polys[j]) and poly.intersection(polys[j]).area > 0.08:
                        overlaps += 1
                        if abs(roads[i]["top"] - roads[j]["top"]) <= 0.02:
                            coplanar += 1
    stats.update(
        {
            "fragmentCells": len(cells),
            "overlappingRoadPairs": overlaps,
            "coplanarOverlaps": coplanar,
            "piecesOutsideCell": outside,
            "meshCells": mesh_cells,
            "edgeGaps": gaps,
        }
    )
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Vegas road overlap and seams.")
    parser.add_argument("--scenes", action="store_true", help="Also parse emitted cell scenes.")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    report = {
        "layoutDuplicates": layout_duplicate_report(),
        "layoutOverlaps": audit_layout_overlaps(),
    }
    if args.scenes:
        report["scenes"] = audit_scenes(limit=args.limit or None)
    text = json.dumps(report, indent=2)
    print(text)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n")
    if args.scenes:
        totals = (report.get("scenes") or {}).get("totals") or {}
        bad = (
            totals.get("overlappingRoadPairs", 0)
            or totals.get("coplanarOverlaps", 0)
            or totals.get("piecesOutsideCell", 0)
            or totals.get("edgeGaps", 0)
            or totals.get("widthMismatches", 0)
            or totals.get("heightMismatches", 0)
        )
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
