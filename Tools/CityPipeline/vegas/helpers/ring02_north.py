#!/usr/bin/env python3
"""Emit Ring 2 north Strip half: Downtown connection through the Strat.

Boundary (documented for the parallel south-half helper):
  Ring 2 cells x in [-24, -10], z in [-37, -15]
  This helper owns the north half: z in [-26, -15] (180 cells)
  South half owns z in [-37, -27]
  Split plane: world Z = -3328 m (south edge of cell z = -26),
  about lat 36.140 between Sahara Avenue and Circus Circus.

Does not edit Ring 0 / Ring 1 scenes.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

VEGAS = Path(__file__).resolve().parents[1]
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from emit_ring import emit_ring  # noqa: E402
from emit_unity import SceneBuilder, guid_for, write_scene  # noqa: E402
from ring_cells import ring_cells  # noqa: E402

CELL = 128.0
NORTH_Z_MIN = -26
NORTH_Z_MAX = -15
RING2_X_MIN = -24
RING2_X_MAX = -10
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring02/north_layout.json"
SOURCE_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02_layout.json"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"
CELL_FOLDER = ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Cells"
HARD_ROADS = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
    "pedestrian", "busway",
}
SOURCE_RANK = {"relation": 0, "way": 1, "city": 2, "ms": 3}


def north_cells() -> list[tuple[int, int]]:
    return [c for c in ring_cells("ring02") if NORTH_Z_MIN <= c[1] <= NORTH_Z_MAX]


def rotate_yaw(lx: float, lz: float, yaw_deg: float) -> tuple[float, float]:
    c = math.cos(math.radians(yaw_deg))
    s = math.sin(math.radians(yaw_deg))
    return c * lx + s * lz, -s * lx + c * lz


def obb_corners(cx: float, cz: float, w: float, d: float, yaw_deg: float) -> list[tuple[float, float]]:
    hw, hd = w * 0.5, d * 0.5
    out = []
    for lx, lz in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)):
        rx, rz = rotate_yaw(lx, lz, yaw_deg)
        out.append((cx + rx, cz + rz))
    return out


def _axes(corners: list[tuple[float, float]]) -> list[tuple[float, float]]:
    axes = []
    for i in range(len(corners)):
        x1, z1 = corners[i]
        x2, z2 = corners[(i + 1) % len(corners)]
        ex, ez = x2 - x1, z2 - z1
        length = math.hypot(ex, ez) or 1.0
        axes.append((-ez / length, ex / length))
    return axes


def _proj(corners: list[tuple[float, float]], axis: tuple[float, float]) -> tuple[float, float]:
    dots = [p[0] * axis[0] + p[1] * axis[1] for p in corners]
    return min(dots), max(dots)


def obb_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]], pad: float = 0.0) -> bool:
    for axis in _axes(a) + _axes(b):
        amin, amax = _proj(a, axis)
        bmin, bmax = _proj(b, axis)
        if amax < bmin - pad or bmax < amin - pad:
            return False
    return True


def point_in_obb(x: float, z: float, corners: list[tuple[float, float]]) -> bool:
    # Corners are convex and ordered.
    sign = 0
    for i in range(4):
        x1, z1 = corners[i]
        x2, z2 = corners[(i + 1) % 4]
        cross = (x2 - x1) * (z - z1) - (z2 - z1) * (x - x1)
        if abs(cross) < 1e-8:
            continue
        this = 1 if cross > 0 else -1
        if sign == 0:
            sign = this
        elif this != sign:
            return False
    return True


def building_corners(b: dict) -> list[tuple[float, float]]:
    return obb_corners(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"])


def road_segments(layout: dict, hard_only: bool = False) -> list[dict]:
    segs = []
    for road in layout.get("roads") or []:
        highway = road.get("highway") or ""
        if hard_only and highway not in HARD_ROADS:
            continue
        pts = road.get("points") or []
        width = float(road.get("width") or 6.0)
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1.0:
                continue
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            yaw = math.degrees(math.atan2(dx, dz))
            segs.append({
                "corners": obb_corners(mx, mz, width, length, yaw),
                "mx": mx,
                "mz": mz,
                "width": width,
                "highway": highway,
                "name": road.get("name") or "",
            })
    return segs


def priority(b: dict) -> tuple:
    named = 1 if b.get("name") else 0
    return (
        named,
        float(b.get("height") or 0),
        -SOURCE_RANK.get(b.get("source") or "ms", 9),
        float(b.get("area") or 0),
    )


def obb_iou(a: dict, b: dict) -> float:
    ca, cb = building_corners(a), building_corners(b)
    if not obb_overlap(ca, cb, pad=-0.05):
        return 0.0
    xs = [p[0] for p in ca + cb]
    zs = [p[1] for p in ca + cb]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    hit_a = hit_b = hit_both = 0
    steps = 8
    for i in range(steps):
        for j in range(steps):
            x = min_x + (max_x - min_x) * (i + 0.5) / steps
            z = min_z + (max_z - min_z) * (j + 0.5) / steps
            ina = point_in_obb(x, z, ca)
            inb = point_in_obb(x, z, cb)
            hit_a += int(ina)
            hit_b += int(inb)
            hit_both += int(ina and inb)
    union = hit_a + hit_b - hit_both
    return 0.0 if union <= 0 else hit_both / union


def duplicate(a: dict, b: dict) -> bool:
    dist = math.hypot(a["centerX"] - b["centerX"], a["centerZ"] - b["centerZ"])
    if dist < 10.0:
        return True
    ca, cb = building_corners(a), building_corners(b)
    if not obb_overlap(ca, cb, pad=-0.2):
        return False
    area_ratio = min(a["area"], b["area"]) / max(a["area"], b["area"], 1.0)
    if area_ratio >= 0.45 and (
        point_in_obb(a["centerX"], a["centerZ"], cb) or point_in_obb(b["centerX"], b["centerZ"], ca)
    ):
        return True
    return obb_iou(a, b) >= 0.34


def nearest_road_push(b: dict, segs: list[dict]) -> tuple[float, float]:
    best = None
    best_d = 1e9
    corners = building_corners(b)
    for seg in segs:
        if abs(b["centerX"] - seg["mx"]) > 220 or abs(b["centerZ"] - seg["mz"]) > 220:
            continue
        if not obb_overlap(corners, seg["corners"], pad=-0.35):
            continue
        d = math.hypot(b["centerX"] - seg["mx"], b["centerZ"] - seg["mz"])
        if d < best_d:
            best_d = d
            best = seg
    if best is None:
        return 0.0, 0.0
    vx, vz = b["centerX"] - best["mx"], b["centerZ"] - best["mz"]
    length = math.hypot(vx, vz)
    if length < 0.05:
        # Nudge perpendicular to the road yaw using first edge.
        x1, z1 = best["corners"][0]
        x2, z2 = best["corners"][1]
        vx, vz = -(z2 - z1), (x2 - x1)
        length = math.hypot(vx, vz) or 1.0
    step = 1.25
    return vx / length * step, vz / length * step


def overlaps_any_road(b: dict, segs: list[dict], pad: float = -0.2) -> bool:
    corners = building_corners(b)
    for seg in segs:
        if abs(b["centerX"] - seg["mx"]) > 220 or abs(b["centerZ"] - seg["mz"]) > 220:
            continue
        if obb_overlap(corners, seg["corners"], pad=pad):
            return True
    return False


def fit_building_off_roads(raw: dict, segs: list[dict]) -> dict | None:
    b = dict(raw)
    if not overlaps_any_road(b, segs):
        return b
    landmark = bool(b.get("name")) or float(b.get("area") or 0) >= 2500 or float(b.get("height") or 0) >= 40
    min_side = 10.0 if landmark else 4.0
    orig_w, orig_d = float(b["width"]), float(b["depth"])
    orig_x, orig_z = float(b["centerX"]), float(b["centerZ"])

    def apply(scale: float, x: float, z: float) -> dict:
        item = dict(b)
        item["width"] = round(max(min_side, orig_w * scale), 3)
        item["depth"] = round(max(min_side, orig_d * scale), 3)
        item["centerX"] = round(x, 3)
        item["centerZ"] = round(z, 3)
        return item

    # Keep the original centroid when a uniform inset clears the roadway.
    lo, hi = 0.08, 1.0
    best = None
    for _ in range(14):
        mid = (lo + hi) * 0.5
        cand = apply(mid, orig_x, orig_z)
        if overlaps_any_road(cand, segs):
            hi = mid
        else:
            best = cand
            lo = mid
    if best is not None and best["width"] >= min_side and best["depth"] >= min_side:
        best["cellX"] = int(math.floor(best["centerX"] / CELL))
        best["cellZ"] = int(math.floor(best["centerZ"] / CELL))
        return best

    # Otherwise walk the box off the nearest road, shrinking only as needed.
    cand = dict(b)
    for _ in range(36):
        px, pz = nearest_road_push(cand, segs)
        cand["centerX"] = round(cand["centerX"] + px, 3)
        cand["centerZ"] = round(cand["centerZ"] + pz, 3)
        if overlaps_any_road(cand, segs):
            cand["width"] = round(max(min_side, cand["width"] * 0.97), 3)
            cand["depth"] = round(max(min_side, cand["depth"] * 0.97), 3)
        if not overlaps_any_road(cand, segs) and cand["width"] >= 4.0 and cand["depth"] >= 4.0:
            cand["cellX"] = int(math.floor(cand["centerX"] / CELL))
            cand["cellZ"] = int(math.floor(cand["centerZ"] / CELL))
            return cand
    return None


def resolve_road_overlaps(buildings: list[dict], segs: list[dict]) -> tuple[list[dict], dict]:
    kept = []
    stats = {"shrunk": 0, "dropped": 0}
    for raw in buildings:
        fitted = fit_building_off_roads(raw, segs)
        if fitted is None:
            stats["dropped"] += 1
            continue
        if fitted["width"] != raw["width"] or fitted["depth"] != raw["depth"] or fitted["centerX"] != raw["centerX"] or fitted["centerZ"] != raw["centerZ"]:
            stats["shrunk"] += 1
        kept.append(fitted)
    return kept, stats


def dedupe_buildings(buildings: list[dict]) -> tuple[list[dict], int]:
    ordered = sorted(buildings, key=priority, reverse=True)
    kept: list[dict] = []
    dropped = 0
    for b in ordered:
        if any(duplicate(b, other) for other in kept):
            dropped += 1
            continue
        kept.append(b)
    kept.sort(key=lambda item: item["id"])
    return kept, dropped


def resolve_building_overlaps(buildings: list[dict]) -> tuple[list[dict], int]:
    ordered = sorted(buildings, key=priority, reverse=True)
    kept: list[dict] = []
    dropped = 0
    for b in ordered:
        corners = building_corners(b)
        conflict = False
        for other in kept:
            if abs(b["centerX"] - other["centerX"]) > 180 or abs(b["centerZ"] - other["centerZ"]) > 180:
                continue
            if not obb_overlap(corners, building_corners(other), pad=-0.4):
                continue
            area_ratio = min(b["area"], other["area"]) / max(b["area"], other["area"], 1.0)
            contained = (
                point_in_obb(b["centerX"], b["centerZ"], building_corners(other))
                or point_in_obb(other["centerX"], other["centerZ"], corners)
            )
            if obb_iou(b, other) >= 0.18 or (contained and area_ratio >= 0.45):
                conflict = True
                break
        if conflict:
            dropped += 1
            continue
        kept.append(b)
    kept.sort(key=lambda item: item["id"])
    return kept, dropped


def in_north_aabb(x: float, z: float, pad: float = 80.0) -> bool:
    min_x = RING2_X_MIN * CELL - pad
    max_x = (RING2_X_MAX + 1) * CELL + pad
    min_z = NORTH_Z_MIN * CELL - pad
    max_z = (NORTH_Z_MAX + 1) * CELL + pad
    return min_x <= x <= max_x and min_z <= z <= max_z


def clean_layout(layout: dict, allowed: set[tuple[int, int]] | None = None, aabb_fn=None, half: str = "north", boundary: dict | None = None) -> dict:
    allowed = set(allowed) if allowed is not None else set(north_cells())
    in_aabb = aabb_fn or in_north_aabb
    buildings = []
    for b in layout.get("buildings") or []:
        if (int(b["cellX"]), int(b["cellZ"])) not in allowed:
            continue
        buildings.append(b)

    hard = road_segments(layout, hard_only=True)
    soft = road_segments(layout, hard_only=False)
    buildings, dup_dropped = dedupe_buildings(buildings)
    buildings, road_stats = resolve_road_overlaps(buildings, hard)
    # Service roads still cannot be covered by massing.
    buildings, service_stats = resolve_road_overlaps(buildings, [s for s in soft if s["highway"] not in HARD_ROADS])
    buildings, bldg_dropped = resolve_building_overlaps(buildings)
    # Final pass: drop anything that still kisses a hard road after neighbor culling.
    final = []
    leftover = 0
    kept_ids = set()
    for b in buildings:
        if overlaps_any_road(b, hard, pad=-0.2):
            fitted = fit_building_off_roads(b, hard)
            if fitted is None:
                leftover += 1
                continue
            b = fitted
        if overlaps_any_road(b, hard, pad=-0.2):
            leftover += 1
            continue
        if (int(b["cellX"]), int(b["cellZ"])) not in allowed:
            leftover += 1
            continue
        item = dict(b)
        raw_id = item["id"]
        if not str(raw_id).startswith("r02_"):
            item["id"] = f"r02_{raw_id}"
        final.append(item)
        kept_ids.add(raw_id.replace("r02_", "") if str(raw_id).startswith("r02_") else raw_id)

    # Reinsert named landmarks that earlier passes dropped, after a road inset.
    source_named = [b for b in layout.get("buildings") or [] if b.get("name") and (int(b["cellX"]), int(b["cellZ"])) in allowed]
    for raw in source_named:
        raw_id = raw["id"][4:] if str(raw["id"]).startswith("r02_") else raw["id"]
        if raw_id in kept_ids:
            continue
        fitted = fit_building_off_roads(raw, hard)
        if fitted is None or overlaps_any_road(fitted, hard, pad=-0.2):
            continue
        if (int(fitted["cellX"]), int(fitted["cellZ"])) not in allowed:
            continue
        item = dict(fitted)
        item["id"] = f"r02_{raw_id}"
        # Drop unnamed neighbors that the restored landmark would swallow.
        final = [
            other for other in final
            if other.get("name") or obb_iou(item, other) < 0.18
        ]
        final.append(item)
        kept_ids.add(raw_id)

    roads = []
    for road in layout.get("roads") or []:
        if any(in_aabb(p["x"], p["z"]) for p in road.get("points") or []):
            roads.append(road)
    sidewalks = []
    for walk in layout.get("sidewalks") or []:
        if any(in_aabb(p["x"], p["z"]) for p in walk.get("points") or []):
            sidewalks.append(walk)
    dressing = [d for d in layout.get("dressing") or [] if (int(d["cellX"]), int(d["cellZ"])) in allowed]

    counts = Counter(b["archetype"] for b in final)
    dress_counts = Counter(d["kind"] for d in dressing)
    cells = []
    for cx, cz in sorted(allowed):
        cells.append({
            "x": cx,
            "z": cz,
            "sceneName": f"Vegas_R02_Cell_{cx}_{cz}",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
        })

    cleaned = dict(layout)
    cleaned.update({
        "ringId": "ring02",
        "half": half,
        "boundary": boundary or {
            "owns": "Ring 2 north half, Downtown/Ring 1 connection through the Strat",
            "cellX": [RING2_X_MIN, RING2_X_MAX],
            "cellZ": [NORTH_Z_MIN, NORTH_Z_MAX],
            "southHalfOwnsCellZ": [-37, -27],
            "splitWorldZ": NORTH_Z_MIN * CELL,
            "splitNote": "South edge of cell z=-26, about lat 36.140 between Sahara Avenue and Circus Circus. Fabio-bot-4 owns z<=-27.",
            "connectsTo": "Ring 1 southern cells at z=-14",
        },
        "buildings": final,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "cells": cells,
        "buildingCounts": dict(counts),
        "dressingCounts": dict(dress_counts),
        "cleanup": {
            "duplicatesDropped": dup_dropped,
            "roadShrinks": road_stats["shrunk"] + service_stats["shrunk"],
            "roadDrops": road_stats["dropped"] + service_stats["dropped"],
            "buildingOverlapDrops": bldg_dropped,
            "leftoverDrops": leftover,
        },
    })
    return cleaned


def recount_overlaps(layout: dict) -> dict:
    hard = road_segments(layout, hard_only=True)
    buildings = layout["buildings"]
    road_hits = [b["id"] for b in buildings if overlaps_any_road(b, hard, pad=-0.2)]
    pair_hits = 0
    for i, a in enumerate(buildings):
        ca = building_corners(a)
        for b in buildings[i + 1:]:
            if abs(a["centerX"] - b["centerX"]) > 180 or abs(a["centerZ"] - b["centerZ"]) > 180:
                continue
            if obb_overlap(ca, building_corners(b), pad=-0.4):
                area_ratio = min(a["area"], b["area"]) / max(a["area"], b["area"], 1.0)
                contained = (
                    point_in_obb(a["centerX"], a["centerZ"], building_corners(b))
                    or point_in_obb(b["centerX"], b["centerZ"], ca)
                )
                if obb_iou(a, b) >= 0.18 or (contained and area_ratio >= 0.45):
                    pair_hits += 1
    return {"roadHits": road_hits, "buildingPairs": pair_hits}


def write_layout(layout: dict) -> Path:
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    return LAYOUT_PATH


def prune_extra_cells(allowed: set[tuple[int, int]]) -> None:
    if not CELL_FOLDER.exists():
        return
    for path in CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        key = (int(xs), int(zs))
        if key not in allowed:
            path.unlink()
            meta = Path(str(path) + ".meta")
            if meta.exists():
                meta.unlink()


def ensure_empty_cells(allowed: set[tuple[int, int]]) -> None:
    CELL_FOLDER.mkdir(parents=True, exist_ok=True)
    for cx, cz in sorted(allowed):
        path = CELL_FOLDER / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        if path.exists():
            continue
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_R02_Cell_{cx}_{cz}", 0)
        scene.empty("Roads", root)
        scene.empty("Sidewalks", root)
        scene.empty("Curbs", root)
        scene.empty("LaneMarkings", root)
        scene.empty("Buildings", root)
        scene.empty("Dressing", root)
        write_scene(f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity", scene.dump())


def update_manifest(layout: dict) -> None:
    manifest = json.loads(MANIFEST_PATH.read_text())
    cell_records = []
    buildings_by_cell: dict[tuple[int, int], int] = Counter()
    dressing_by_cell: dict[tuple[int, int], int] = Counter()
    for b in layout["buildings"]:
        buildings_by_cell[(int(b["cellX"]), int(b["cellZ"]))] += 1
    for d in layout["dressing"]:
        dressing_by_cell[(int(d["cellX"]), int(d["cellZ"]))] += 1
    for cx, cz in north_cells():
        cell_records.append({
            "x": cx,
            "z": cz,
            "sceneName": f"Vegas_R02_Cell_{cx}_{cz}",
            "scenePath": f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
            "buildingCount": int(buildings_by_cell[(cx, cz)]),
            "dressingCount": int(dressing_by_cell[(cx, cz)]),
        })
    for ring in manifest["rings"]:
        if ring.get("id") != "ring02":
            continue
        previous = {(int(c["x"]), int(c["z"])): c for c in ring.get("cells") or []}
        for rec in cell_records:
            previous[(rec["x"], rec["z"])] = rec
        ring["status"] = "partial"
        ring["layoutPath"] = "Assets/_Project/City/Data/ring02/north_layout.json"
        ring["districtSceneName"] = "Vegas_R02_District"
        ring["districtScenePath"] = "Assets/_Project/City/Vegas/Vegas_R02/Vegas_R02_District.unity"
        ring["cellFolder"] = "Assets/_Project/City/Vegas/Vegas_R02/Cells"
        ring["generatedHalf"] = "north"
        ring["northHalfBoundary"] = layout["boundary"]
        ring["cells"] = [previous[k] for k in sorted(previous)]
        ring["buildingCounts"] = layout["buildingCounts"]
        ring["dressingCounts"] = layout["dressingCounts"]
        ring["buildingCount"] = len(layout["buildings"])
        ring["dressingCount"] = len(layout["dressing"])
        ring["enterableCount"] = sum(1 for b in layout["buildings"] if b.get("enterable"))
        break
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")


def add_build_settings() -> int:
    text = BUILD_SETTINGS.read_text()
    added = 0
    scenes = [
        ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Vegas_R02_District.unity",
        *sorted(CELL_FOLDER.glob("Vegas_R02_Cell_*.unity")),
    ]
    insert = []
    for scene in scenes:
        rel = str(scene.relative_to(ROOT)).replace("\\", "/")
        if rel in text:
            continue
        meta = Path(str(scene) + ".meta")
        guid = guid_for(rel)
        if meta.exists():
            for line in meta.read_text().splitlines():
                if line.startswith("guid:"):
                    guid = line.split(":", 1)[1].strip()
                    break
        insert.append(f"  - enabled: 1\n    path: {rel}\n    guid: {guid}\n")
        added += 1
    if insert:
        needle = "  m_configObjects:"
        text = text.replace(needle, "".join(insert) + needle, 1)
        BUILD_SETTINGS.write_text(text)
    return added


def render_preview(layout: dict, out_path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    buildings = layout["buildings"]
    roads = layout["roads"]
    xs = [p["x"] for r in roads for p in r["points"]] + [b["centerX"] for b in buildings]
    zs = [p["z"] for r in roads for p in r["points"]] + [b["centerZ"] for b in buildings]
    min_x, max_x = min(xs) - 40, max(xs) + 40
    min_z, max_z = min(zs) - 40, max(zs) + 40
    width, height = 1600, 1800
    sx = (width - 40) / max(1.0, max_x - min_x)
    sz = (height - 80) / max(1.0, max_z - min_z)
    scale = min(sx, sz)

    def xy(x, z):
        px = 20 + (x - min_x) * scale
        py = height - 40 - (z - min_z) * scale
        return px, py

    img = Image.new("RGB", (width, height), (28, 26, 24))
    draw = ImageDraw.Draw(img)
    # Ring 1 south edge
    y_edge = xy(0, -14 * CELL)[1]
    draw.line([(0, y_edge), (width, y_edge)], fill=(80, 160, 220), width=2)
    # Split plane
    y_split = xy(0, NORTH_Z_MIN * CELL)[1]
    draw.line([(0, y_split), (width, y_split)], fill=(220, 160, 60), width=2)

    for road in roads:
        pts = [xy(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        highway = road.get("highway") or ""
        color = (70, 70, 74)
        w = 2
        if highway in {"primary", "primary_link"}:
            color, w = (210, 180, 70), 4
        elif highway in {"secondary", "secondary_link", "tertiary"}:
            color, w = (150, 150, 150), 3
        elif highway in HARD_ROADS:
            color, w = (110, 110, 114), 2
        else:
            color, w = (60, 60, 64), 1
        draw.line(pts, fill=color, width=w)

    palette = {
        "resort": (196, 72, 92),
        "tower": (220, 190, 80),
        "commercial": (80, 150, 190),
        "residential": (120, 120, 110),
        "solid": (90, 90, 100),
    }
    for b in buildings:
        corners = [xy(x, z) for x, z in building_corners(b)]
        draw.polygon(corners, fill=palette.get(b["archetype"], (140, 140, 140)))

    # Strat marker
    strat = next((b for b in buildings if (b.get("name") or "") == "Sky Needle" and b["height"] > 100), None)
    if strat:
        px, py = xy(strat["centerX"], strat["centerZ"])
        draw.ellipse((px - 6, py - 6, px + 6, py + 6), outline=(255, 240, 160), width=2)

    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    draw.text((20, 16), "Ring 2 north half  |  z=-15 Downtown edge (blue)  |  z=-26 split (gold)  |  Strat marked", fill=(230, 230, 230), font=font)
    draw.text((20, 34), f"{len(buildings)} buildings, {len(roads)} roads, cells x[-24,-10] z[-26,-15]", fill=(200, 200, 200), font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_strat_closeup(layout: dict, out_path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    cx, cz = -1255.0, -2502.0
    span = 420.0
    min_x, max_x = cx - span, cx + span
    min_z, max_z = cz - span, cz + span
    width = height = 1200
    scale = (width - 40) / (max_x - min_x)

    def xy(x, z):
        return 20 + (x - min_x) * scale, height - 20 - (z - min_z) * scale

    img = Image.new("RGB", (width, height), (28, 26, 24))
    draw = ImageDraw.Draw(img)
    for road in layout["roads"]:
        pts = road["points"]
        if not any(min_x <= p["x"] <= max_x and min_z <= p["z"] <= max_z for p in pts):
            continue
        draw.line([xy(p["x"], p["z"]) for p in pts], fill=(200, 180, 80), width=3)
    palette = {
        "resort": (196, 72, 92),
        "tower": (220, 190, 80),
        "commercial": (80, 150, 190),
        "residential": (120, 120, 110),
        "solid": (90, 90, 100),
    }
    for b in layout["buildings"]:
        if not (min_x - 80 <= b["centerX"] <= max_x + 80 and min_z - 80 <= b["centerZ"] <= max_z + 80):
            continue
        draw.polygon([xy(x, z) for x, z in building_corners(b)], fill=palette.get(b["archetype"], (140, 140, 140)))
    font = ImageFont.load_default()
    draw.text((20, 16), "Strat / Sky Needle close-up, South Las Vegas Boulevard", fill=(230, 230, 230), font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main() -> int:
    source = SOURCE_LAYOUT if SOURCE_LAYOUT.exists() else LAYOUT_PATH
    if not source.exists():
        from fetch_ring import fetch_ring
        from build_ring import build_ring
        fetch_ring("ring02", skip_fetch=False)
        source = build_ring("ring02", cells=north_cells())
    layout = json.loads(Path(source).read_text())
    cleaned = clean_layout(layout)
    write_layout(cleaned)
    print(
        f"Cleaned north layout: {len(cleaned['buildings'])} buildings {cleaned['buildingCounts']}, "
        f"{len(cleaned['roads'])} roads, {len(cleaned['dressing'])} dressing, cleanup={cleaned['cleanup']}"
    )
    emit_ring("ring02", LAYOUT_PATH, cells=north_cells(), write_manifest=False, emit_shell=True)
    prune_extra_cells(set(north_cells()))
    ensure_empty_cells(set(north_cells()))
    update_manifest(cleaned)
    added = add_build_settings()
    from build_streaming_catalog import main as build_streaming_catalog
    build_streaming_catalog()
    overlaps = recount_overlaps(cleaned)
    disk = list(CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"))
    print(f"Disk cells: {len(disk)}  build settings added: {added}")
    print(f"Overlap check: roadHits={len(overlaps['roadHits'])} buildingPairs={overlaps['buildingPairs']}")
    preview_dir = Path("/opt/cursor/artifacts")
    render_preview(cleaned, preview_dir / "ring02_north_overview.png")
    render_strat_closeup(cleaned, preview_dir / "ring02_strat_closeup.png")
    named = [b for b in cleaned["buildings"] if b.get("name")]
    print("Named buildings:")
    for b in sorted(named, key=lambda item: -item["area"])[:20]:
        print(f"  {b['name']} h={b['height']} cell=({b['cellX']},{b['cellZ']})")
    if overlaps["roadHits"] or overlaps["buildingPairs"] or len(disk) != len(north_cells()):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
