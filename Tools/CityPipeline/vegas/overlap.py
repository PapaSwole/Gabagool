#!/usr/bin/env python3
"""Shared overlap geometry for Vegas layouts, cell scenes, and validators."""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[3]
CELL = 128.0
BUILDING_GAP = 0.5
ROAD_CLEARANCE = 0.35
MIN_BUILDING_AREA = 18.0
MIN_BUILDING_SIDE = 3.6
OVERLAP_EPS = 0.05
SIDEWALK_DRESSING = {
    "street_sign",
    "street_light",
    "traffic_signal",
    "stop_sign",
    "hydrant",
    "bench",
    "trash",
    "bus_stop",
    "parking_meter",
    "palm",
    "newspaper",
}
SOURCE_RANK = {"way": 0, "relation": 0, "osm": 0, "city": 1, "ms": 2}

STREET_RE = re.compile(
    r"m_Name: (Street_\d+)\n(?:.*\n){0,40}?  m_LocalPosition: \{x: ([-\d.]+), y: [-\d.]+, z: ([-\d.]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.]+), y: [-\d.]+, z: ([-\d.]+)\}",
    re.MULTILINE,
)
YAW_RE = re.compile(r"m_LocalEulerAnglesHint: \{x: 0, y: ([-\d.]+), z: 0\}")
CUBE_BLD_RE = re.compile(
    r"m_Name: (Bld_[^\n]+)\n(?:.*\n){0,40}?  m_LocalPosition: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
    re.MULTILINE,
)
PREFAB_NAME_RE = re.compile(r"propertyPath: m_Name\n      value: (Bld_[^\n]+)")
PREFAB_POS_RE = re.compile(
    r"propertyPath: m_LocalPosition\.(x|z)\n      value: ([-\d.]+)"
)
PREFAB_YAW_RE = re.compile(r"propertyPath: m_LocalEulerAnglesHint\.y\n      value: ([-\d.]+)")
DRESS_NAME_RE = re.compile(
    r"propertyPath: m_Name\n      value: ((?:street_sign|street_light|traffic_signal|stop_sign|"
    r"hydrant|bench|trash|bus_stop|parking_meter|palm|newspaper|crosswalk)_[^\n]*)"
)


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


def source_polygon(building: dict) -> Polygon:
    footprint = building.get("footprint")
    if footprint and len(footprint) >= 3:
        pts = [(float(p["x"]), float(p["z"])) if isinstance(p, dict) else (float(p[0]), float(p[1])) for p in footprint]
        poly = Polygon(pts)
        if poly.is_valid and poly.area > 1.0:
            return poly
        if not poly.is_valid:
            poly = poly.buffer(0)
            if poly.area > 1.0:
                return poly
    return emitted_polygon(building)


def emitted_polygon(building: dict) -> Polygon:
    return obb_polygon(
        float(building["centerX"]),
        float(building["centerZ"]),
        float(building["width"]),
        float(building["depth"]),
        float(building.get("yawDeg") or 0.0),
    )


def building_polygon(building: dict) -> Polygon:
    """Emitted building volume. Layout OBBs are what cell scenes instantiate."""
    return emitted_polygon(building)


def obb_along_yaw_poly(poly: Polygon, yaw_deg: float) -> tuple[float, float, float, float]:
    rx, rz, tx, tz = yaw_axes(yaw_deg)
    coords = list(poly.exterior.coords)
    us = [p[0] * rx + p[1] * rz for p in coords]
    vs = [p[0] * tx + p[1] * tz for p in coords]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    width = max(MIN_BUILDING_SIDE, max_u - min_u)
    depth = max(MIN_BUILDING_SIDE, max_v - min_v)
    cu = 0.5 * (min_u + max_u)
    cv = 0.5 * (min_v + max_v)
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    return cx, cz, width, depth


def _area_road(road: dict, pts: list[tuple[float, float]]) -> bool:
    if road.get("area"):
        return True
    highway = road.get("highway") or ""
    if highway not in {"pedestrian", "service", "footway", "path"} or len(pts) < 4:
        return False
    closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 0.35
    if not closed:
        return False
    poly = Polygon(pts)
    return poly.is_valid and poly.area >= 80.0


def road_polygons(layout: dict) -> tuple[list[Polygon], list[Polygon]]:
    roads: list[Polygon] = []
    walks: list[Polygon] = []
    for road in layout.get("roads") or []:
        pts = [(float(p["x"]), float(p["z"])) for p in road.get("points") or []]
        if len(pts) < 2:
            continue
        # OSM area=yes highways are plazas. Fill the polygon instead of stroking
        # a wide ribbon along the building fronts.
        if _area_road(road, pts):
            ring = pts if pts[0] == pts[-1] else pts + [pts[0]]
            plaza = Polygon(ring)
            if not plaza.is_valid:
                plaza = plaza.buffer(0)
            if plaza.geom_type == "MultiPolygon":
                plaza = max(plaza.geoms, key=lambda g: g.area)
            if plaza.geom_type == "Polygon" and plaza.area > 1.0:
                walks.append(plaza)
            continue
        width = float(road.get("width") or 8.0)
        sidewalk = float(road.get("sidewalkWidth") or 3.0)
        line = LineString(pts)
        if line.length < 0.5:
            continue
        carriage = line.buffer(width * 0.5, cap_style=2, join_style=2)
        corridor = line.buffer(width * 0.5 + sidewalk, cap_style=2, join_style=2)
        walk = corridor.difference(carriage)
        if not carriage.is_empty:
            roads.append(carriage)
        if not walk.is_empty:
            walks.append(walk)
    return roads, walks


def polygons_intersect(a: Polygon, b: Polygon, min_depth: float = OVERLAP_EPS) -> bool:
    if a.is_empty or b.is_empty or not a.intersects(b):
        return False
    inter = a.intersection(b)
    return (not inter.is_empty) and inter.area > min_depth


def source_rank(building: dict) -> tuple:
    source = str(building.get("source") or (building.get("sourceId") or "").split("/")[0] or "ms")
    named = 0 if building.get("name") else 1
    enterable = 0 if building.get("enterable") else 1
    return (SOURCE_RANK.get(source, 3), named, enterable, -float(building.get("area") or 0.0), str(building.get("id")))


class PolyIndex:
    def __init__(self, polygons: list[Polygon]):
        self.polygons = polygons
        self.tree = STRtree(polygons) if polygons else None

    def hits(self, geom) -> list[int]:
        if self.tree is None:
            return []
        found = self.tree.query(geom)
        out = []
        for item in found:
            idx = int(item)
            if polygons_intersect(geom, self.polygons[idx]) or geom.intersects(self.polygons[idx]):
                if geom.intersection(self.polygons[idx]).area > OVERLAP_EPS or (
                    geom.geom_type == "Point" and self.polygons[idx].covers(geom)
                ):
                    out.append(idx)
        return out

    def covers_point(self, x: float, z: float) -> bool:
        if self.tree is None:
            return False
        pt = Point(x, z)
        for item in self.tree.query(pt):
            if self.polygons[int(item)].covers(pt):
                return True
        return False


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def ring00_layout() -> dict:
    return load_json(ROOT / "Assets/_Project/City/Data/ring00_layout.json")


def ring01_fragments() -> list[dict]:
    folder = ROOT / "Assets/_Project/City/Data/ring01"
    out = []
    if folder.exists():
        for path in sorted(folder.glob("s*_layout.json")):
            out.append(load_json(path))
    return out


def assemble_ring01_layout() -> dict:
    combined_path = ROOT / "Assets/_Project/City/Data/ring01_layout.json"
    if combined_path.exists():
        layout = load_json(combined_path)
        if layout.get("buildings") and layout.get("roads"):
            return layout
    fragments = ring01_fragments()
    buildings, roads, dressing, sidewalks, cells = [], [], [], [], []
    seen_b, seen_r, seen_d, seen_c = set(), set(), set(), set()
    for frag in fragments:
        for b in frag.get("buildings") or []:
            if b["id"] in seen_b:
                continue
            seen_b.add(b["id"])
            buildings.append(b)
        for r in frag.get("roads") or []:
            key = r.get("id") or json.dumps(r.get("points"), sort_keys=True)
            if key in seen_r:
                continue
            seen_r.add(key)
            roads.append(r)
        for d in frag.get("dressing") or []:
            key = d.get("id")
            if key in seen_d:
                continue
            seen_d.add(key)
            dressing.append(d)
        sidewalks.extend(frag.get("sidewalks") or [])
        for c in frag.get("cells") or []:
            key = (int(c["x"]), int(c["z"]))
            if key in seen_c:
                continue
            seen_c.add(key)
            cells.append(c)
    layout = {
        "ringId": "ring01",
        "cellSizeMeters": 128,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "sidewalkHeight": 0.15,
        "originLat": 36.17005,
        "originLon": -115.14155,
        "buildings": buildings,
        "roads": roads,
        "dressing": dressing,
        "sidewalks": sidewalks,
        "cells": cells,
        "fragments": fragments,
    }
    recovered = recover_missing_from_cells(layout, "Vegas_R01")
    return recovered


def _emit_fields(building: dict) -> dict:
    """Scene recovery only stores pose and size. Emit still needs archetype fields."""
    filled = dict(building)
    height = float(filled.get("height") or 4.0)
    enterable = bool(filled.get("enterable"))
    if not filled.get("archetype"):
        if enterable and height >= 28.0:
            filled["archetype"] = "tower"
        elif enterable:
            filled["archetype"] = "commercial"
        else:
            filled["archetype"] = "solid"
    filled.setdefault("name", "")
    filled.setdefault("sourceId", str(filled.get("id") or "").replace("_", "/", 1))
    filled.setdefault("seed", abs(hash(str(filled.get("id")))) % 1_000_000_007)
    filled.setdefault("stories", max(1, int(round(height / 3.2))))
    filled.setdefault("heightEstimated", True)
    filled.setdefault("heightSource", "scene")
    filled.setdefault("lucode", -1)
    filled.setdefault("streetFacing", enterable)
    return filled


def recover_missing_from_cells(layout: dict, cap: str) -> dict:
    """Fill buildings/roads that a sector fragment omitted, using emitted cell YAML."""
    cell_folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    if not cell_folder.exists():
        return layout
    have_b = {b["id"] for b in layout.get("buildings") or []}
    have_road_cells = {(int(r.get("cellX", 9999)), int(r.get("cellZ", 9999))) for r in layout.get("roads") or []}
    buildings = list(layout.get("buildings") or [])
    roads = list(layout.get("roads") or [])
    dressing = list(layout.get("dressing") or [])
    have_d = {d.get("id") for d in dressing}
    parsed_roads = 0
    for scene in sorted(cell_folder.glob(f"{cap}_Cell_*.unity")):
        text = scene.read_text()
        cell = _scene_cell(scene, cap)
        scene_buildings = parse_scene_buildings(text, cap)
        for b in scene_buildings:
            if b["id"] in have_b:
                continue
            have_b.add(b["id"])
            buildings.append(_emit_fields(b))
        if cell not in have_road_cells:
            scene_roads = parse_scene_roads(text, cell)
            if scene_roads:
                roads.extend(scene_roads)
                parsed_roads += len(scene_roads)
        if not any(int(d.get("cellX", 0)) == cell[0] and int(d.get("cellZ", 0)) == cell[1] for d in dressing):
            for d in parse_scene_dressing(text, cell):
                if d["id"] in have_d:
                    continue
                have_d.add(d["id"])
                dressing.append(d)
    layout["buildings"] = buildings
    layout["roads"] = roads
    layout["dressing"] = dressing
    layout["recoveredFromCells"] = parsed_roads
    return layout


def _scene_cell(path: Path, cap: str) -> tuple[int, int]:
    stem = path.stem.replace(f"{cap}_Cell_", "")
    xs, zs = stem.split("_")
    return int(xs), int(zs)


def parse_scene_roads(text: str, cell: tuple[int, int]) -> list[dict]:
    roads = []
    for match in STREET_RE.finditer(text):
        name, x, z, width, length = match.group(1), float(match.group(2)), float(match.group(3)), float(match.group(4)), float(match.group(5))
        tail = text[match.end() : match.end() + 800]
        yaw_m = YAW_RE.search(tail)
        yaw = float(yaw_m.group(1)) if yaw_m else 0.0
        rad = math.radians(yaw)
        dx, dz = math.sin(rad) * length * 0.5, math.cos(rad) * length * 0.5
        roads.append(
            {
                "id": f"{cell[0]}_{cell[1]}_{name}",
                "width": width,
                "sidewalkWidth": 3.0,
                "cellX": cell[0],
                "cellZ": cell[1],
                "points": [{"x": x - dx, "z": z - dz}, {"x": x + dx, "z": z + dz}],
            }
        )
    return roads


def parse_scene_buildings(text: str, cap: str = "") -> list[dict]:
    buildings = []
    for match in CUBE_BLD_RE.finditer(text):
        name = match.group(1)
        bid = name[4:]
        cx, cy, cz = float(match.group(2)), float(match.group(3)), float(match.group(4))
        width, height, depth = float(match.group(5)), float(match.group(6)), float(match.group(7))
        tail = text[match.end() : match.end() + 400]
        yaw_m = YAW_RE.search(tail)
        yaw = float(yaw_m.group(1)) if yaw_m else 0.0
        buildings.append(
            {
                "id": bid,
                "source": bid.split("_")[0],
                "centerX": cx,
                "centerZ": cz,
                "width": width,
                "depth": depth,
                "height": height,
                "yawDeg": yaw,
                "area": width * depth,
                "enterable": False,
                "cellX": int(math.floor(cx / CELL)),
                "cellZ": int(math.floor(cz / CELL)),
            }
        )
    # Prefab instances: name + position + yaw. Size comes from the prefab when present.
    for match in PREFAB_NAME_RE.finditer(text):
        name = match.group(1)
        bid = name[4:]
        window = text[match.start() : match.start() + 1800]
        xs = [float(v) for axis, v in PREFAB_POS_RE.findall(window) if axis == "x"]
        zs = [float(v) for axis, v in PREFAB_POS_RE.findall(window) if axis == "z"]
        yaws = [float(v) for v in PREFAB_YAW_RE.findall(window)]
        if not xs or not zs:
            continue
        cx, cz = xs[0], zs[0]
        yaw = yaws[0] if yaws else 0.0
        width, depth, height = _prefab_size(bid, cap)
        buildings.append(
            {
                "id": bid,
                "source": bid.split("_")[0],
                "centerX": cx,
                "centerZ": cz,
                "width": width,
                "depth": depth,
                "height": height,
                "yawDeg": yaw,
                "area": width * depth,
                "enterable": True,
                "cellX": int(math.floor(cx / CELL)),
                "cellZ": int(math.floor(cz / CELL)),
            }
        )
    return buildings


def _prefab_size(building_id: str, cap: str = "") -> tuple[float, float, float]:
    candidates = []
    if cap == "Vegas_R01":
        candidates.append(ROOT / "Assets/_Project/City/Prefabs/Vegas/ring01" / f"Bld_{building_id}.prefab")
    elif cap == "Vegas_R02":
        candidates.append(ROOT / "Assets/_Project/City/Prefabs/Vegas/ring02" / f"Bld_{building_id}.prefab")
    candidates.append(ROOT / "Assets/_Project/City/Prefabs/Vegas" / f"Bld_{building_id}.prefab")
    path = next((candidate for candidate in candidates if candidate.exists()), candidates[-1])
    if not path.exists():
        matches = list((ROOT / "Assets/_Project/City").rglob(f"Bld_{building_id}.prefab"))
        path = matches[0] if matches else path
    if path.exists():
        text = path.read_text()
        floor = re.search(
            r"m_Name: Floor\n(?:.*\n){0,30}?  m_LocalScale: \{x: ([-\d.]+), y: [-\d.]+, z: ([-\d.]+)\}",
            text,
        )
        if floor:
            height_m = re.search(r"m_Name: UpperFacade\n(?:.*\n){0,30}?  m_LocalScale: \{x: [-\d.]+, y: ([-\d.]+)", text)
            height = float(height_m.group(1)) + 3.2 if height_m else 8.0
            return float(floor.group(1)), float(floor.group(2)), height
        body = re.search(
            r"m_Name: Body\n(?:.*\n){0,30}?  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
            text,
        )
        if body:
            return float(body.group(1)), float(body.group(3)), float(body.group(2))
    return 8.0, 8.0, 8.0


def parse_scene_dressing(text: str, cell: tuple[int, int]) -> list[dict]:
    items = []
    for match in DRESS_NAME_RE.finditer(text):
        raw = match.group(1)
        kind = raw.split("_", 1)[0]
        if raw.startswith("street_sign_"):
            kind = "street_sign"
        elif raw.startswith("street_light_"):
            kind = "street_light"
        elif raw.startswith("traffic_signal_"):
            kind = "traffic_signal"
        elif raw.startswith("stop_sign_"):
            kind = "stop_sign"
        elif raw.startswith("bus_stop_"):
            kind = "bus_stop"
        elif raw.startswith("parking_meter_"):
            kind = "parking_meter"
        window = text[match.start() : match.start() + 1800]
        xs = [float(v) for axis, v in PREFAB_POS_RE.findall(window) if axis == "x"]
        zs = [float(v) for axis, v in PREFAB_POS_RE.findall(window) if axis == "z"]
        if not xs or not zs:
            continue
        items.append(
            {
                "id": raw,
                "kind": kind,
                "x": xs[0],
                "z": zs[0],
                "cellX": cell[0],
                "cellZ": cell[1],
            }
        )
    return items


def duplicate_ids(buildings: list[dict]) -> list[str]:
    counts: dict[str, int] = defaultdict(int)
    for b in buildings:
        counts[str(b.get("id"))] += 1
    return sorted(k for k, v in counts.items() if v > 1)


def intersecting_building_pairs(buildings: list[dict], gap: float = 0.0) -> list[tuple[str, str]]:
    polys = [building_polygon(b).buffer(gap * 0.5) for b in buildings]
    index = PolyIndex(polys)
    pairs = []
    seen = set()
    for i, poly in enumerate(polys):
        for j in index.hits(poly):
            if j <= i:
                continue
            key = (i, j)
            if key in seen:
                continue
            seen.add(key)
            if polygons_intersect(polys[i], polys[j]):
                pairs.append((str(buildings[i].get("id")), str(buildings[j].get("id"))))
    return pairs


def building_road_hits(buildings: list[dict], roads: list[Polygon], walks: list[Polygon]) -> dict:
    road_index = PolyIndex(roads)
    walk_index = PolyIndex(walks)
    road_buildings = []
    walk_buildings = []
    road_pairs = 0
    walk_pairs = 0
    for b in buildings:
        poly = building_polygon(b)
        rh = road_index.hits(poly)
        wh = walk_index.hits(poly)
        if rh:
            road_buildings.append(b.get("id"))
            road_pairs += len(rh)
        if wh:
            walk_buildings.append(b.get("id"))
            walk_pairs += len(wh)
    return {
        "roadBuildings": road_buildings,
        "walkBuildings": walk_buildings,
        "roadPairs": road_pairs,
        "walkPairs": walk_pairs,
    }


def dressing_violations(dressing: list[dict], buildings: list[dict], roads: list[Polygon], walks: list[Polygon]) -> dict:
    b_index = PolyIndex([building_polygon(b) for b in buildings])
    r_index = PolyIndex(roads)
    w_index = PolyIndex(walks)
    in_building = []
    in_lane = []
    off_sidewalk = []
    for d in dressing:
        kind = d.get("kind")
        x, z = float(d["x"]), float(d["z"])
        pt = Point(x, z)
        if b_index.covers_point(x, z):
            in_building.append(d.get("id"))
        if kind == "crosswalk":
            continue
        on_walk = w_index.covers_point(x, z) or (
            w_index.tree is not None and any(walks[int(item)].distance(Point(x, z)) <= 0.45 for item in w_index.tree.query(Point(x, z).buffer(0.45)))
        )
        if (not on_walk) and r_index.tree is not None:
            for item in r_index.tree.query(Point(x, z)):
                road = roads[int(item)]
                if road.contains(Point(x, z)) or road.covers(Point(x, z)):
                    in_lane.append(d.get("id"))
                    break
        if kind in SIDEWALK_DRESSING and not w_index.covers_point(x, z):
            # Allow a 0.45 m snap tolerance around the sidewalk polygon.
            near = False
            if w_index.tree is not None:
                for item in w_index.tree.query(pt.buffer(0.45)):
                    if walks[int(item)].distance(pt) <= 0.45:
                        near = True
                        break
            if not near:
                off_sidewalk.append(d.get("id"))
    return {"inBuilding": in_building, "inLane": in_lane, "offSidewalk": off_sidewalk}
