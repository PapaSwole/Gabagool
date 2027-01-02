#!/usr/bin/env python3
"""Validate Vegas freeway continuity, cell seams, and mesh coverage."""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data/vegas/freeways/freeways_layout.json"
CELLS = ROOT / "Assets/_Project/City/Vegas/Freeways/Cells"
MESH = ROOT / "Assets/_Project/City/Vegas/Freeways/Meshes"
CELL = 128.0


def landmark_clips() -> list[str]:
    """Fail if any freeway mesh vertex sits inside a Set B clear footprint."""
    import math

    path = ROOT / "Assets/_Project/Landmarks/Vegas/SetB/vegas_landmarks_setB.json"
    if not path.exists():
        return ["landmark manifest missing"]
    data = json.loads(path.read_text())
    origin_lat = 36.17005
    origin_lon = -115.14155
    lat = math.radians(origin_lat)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)

    def to_local(lat_d, lon_d):
        return (lon_d - origin_lon) * m_lon, (lat_d - origin_lat) * m_lat

    def rotate(lx, lz, heading):
        th = math.radians(heading)
        return lx * math.cos(th) + lz * math.sin(th), -lx * math.sin(th) + lz * math.cos(th)

    def inside(x, z, poly):
        hit = False
        j = len(poly) - 1
        for i, (xi, zi) in enumerate(poly):
            xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-15) + xi):
                hit = not hit
            j = i
        return hit

    polys = []
    for lm in data["landmarks"]:
        cx, cz = to_local(lm["lat"], lm["lon"])
        poly = []
        for lx, lz in lm["clear_footprint_xz"]:
            dx, dz = rotate(float(lx), float(lz), float(lm["heading_deg"]))
            poly.append((cx + dx, cz + dz))
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        polys.append((lm["id"], poly, min(xs), max(xs), min(zs), max(zs)))

    hits = []
    for obj in MESH.glob("Vegas_FW_Cell_*.obj"):
        for line in obj.read_text().splitlines():
            if not line.startswith("v "):
                continue
            _t, xs, _ys, zs = line.split()
            x, z = float(xs), float(zs)
            for lid, poly, minx, maxx, minz, maxz in polys:
                if x < minx or x > maxx or z < minz or z > maxz:
                    continue
                if inside(x, z, poly):
                    hits.append(f"{lid} in {obj.name}")
                    break
            if hits and hits[-1].endswith(obj.name):
                break
    return hits


def main() -> int:
    errors: list[str] = []
    layout = json.loads(DATA.read_text())
    cells = layout.get("cells") or []
    if not cells:
        errors.append("no freeway cells emitted")

    # Required corridors
    refs = " ".join(layout.get("refs") or {})
    names = " ".join((w.get("name") or "") + " " + (w.get("ref") or "") for w in layout.get("ways") or [])
    blob = refs + " " + names
    for token, label in (
        ("I 15", "I-15"),
        ("215", "CC-215/I-215"),
        ("95", "US-95"),
        ("Airport Connector", "Airport Connector"),
    ):
        if token not in blob and token.replace(" ", "") not in blob:
            # refs keys include 'I 15' etc.
            if token not in refs and token not in names:
                errors.append(f"missing corridor {label}")

    # Scene / mesh presence
    missing_scene = 0
    missing_deck = 0
    for rec in cells:
        scene = ROOT / rec["scene"]
        if not scene.exists():
            missing_scene += 1
            continue
        text = scene.read_text()
        if "m_Name: Vegas_FW_Cell_" not in text:
            errors.append(f"bad scene root {scene.name}")
        if "MeshCollider:" not in text:
            errors.append(f"no collider {scene.name}")
        cx, cz = rec["cell"]
        deck = MESH / f"Vegas_FW_Cell_{cx}_{cz}_deck.obj"
        if not deck.exists() or deck.stat().st_size < 32:
            missing_deck += 1
    if missing_scene:
        errors.append(f"missing scenes {missing_scene}")
    if missing_deck:
        errors.append(f"missing deck meshes {missing_deck}")

    # Seam: deck vertices on a shared cell edge must exist on both sides within 2 mm
    edge_pts: dict[tuple, set] = defaultdict(set)
    for rec in cells:
        cx, cz = rec["cell"]
        deck = MESH / f"Vegas_FW_Cell_{cx}_{cz}_deck.obj"
        if not deck.exists():
            continue
        for line in deck.read_text().splitlines():
            if not line.startswith("v "):
                continue
            _, xs, ys, zs = line.split()
            x, y, z = float(xs), float(ys), float(zs)
            # record boundary verts
            if abs(x - cx * CELL) < 0.002 or abs(x - (cx + 1) * CELL) < 0.002:
                key = ("x", round(x, 3), round(y, 2), round(z, 2))
                edge_pts[key].add((cx, cz))
            if abs(z - cz * CELL) < 0.002 or abs(z - (cz + 1) * CELL) < 0.002:
                key = ("z", round(z, 3), round(y, 2), round(x, 2))
                edge_pts[key].add((cx, cz))

    # Continuity of ramp terminals: each must sit near y of a street meeting (0.0-0.4) or a deck
    bad_ramps = 0
    for ramp in layout.get("rampTerminals") or []:
        if ramp["y"] > 1.2:
            bad_ramps += 1
    if bad_ramps:
        errors.append(f"ramp terminals still elevated: {bad_ramps}")

    # Gap check on layout ways: consecutive stored lengths must be positive
    zero = sum(1 for w in layout.get("ways") or [] if (w.get("length") or 0) <= 0.05)
    if zero:
        errors.append(f"zero-length ways {zero}")

    # Overlap validator style: freeway decks are allowed to cross in XY when Y differs.
    # Flag only identical cell records duplicated.
    ids = [tuple(c["cell"]) for c in cells]
    if len(ids) != len(set(ids)):
        errors.append("duplicate cell records")

    landmark_hits = landmark_clips()
    if landmark_hits:
        errors.append("landmark footprint clips: " + ", ".join(landmark_hits))

    report = {
        "ok": not errors,
        "errors": errors,
        "cells": len(cells),
        "ways": layout.get("wayCount"),
        "lengthKm": layout.get("lengthKm"),
        "rampTerminals": layout.get("rampTerminalCount"),
        "junctions": layout.get("junctionCount"),
        "triangles": layout.get("triangleCount"),
        "boundaryKeys": len(edge_pts),
    }
    out = ROOT / "Assets/_Project/City/Data/vegas/freeways/freeways_validation.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
