#!/usr/bin/env python3
"""Build the R3 Echo Park layout from cached GIS, clipped off roads."""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r3_echopark"
VEGAS = ROOT / "Tools/CityPipeline/vegas"
sys.path.insert(0, str(VEGAS))

from classify import road_width, sidewalk_width  # noqa: E402
from geom import centroid, polygon_area, seed_from_id  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402

CELL = 128.0
ORIGIN_LAT = 34.0483
ORIGIN_LON = -118.2517
ROAD_KEEP = {
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "living_street", "pedestrian", "service", "busway",
}
SKIP_BUILDING = {"roof", "bridge", "carport", "ruins", "construction"}
MIN_AREA = 18.0
MIN_SIDE = 3.6
ROAD_CLEARANCE = 0.35
BUILDING_GAP = 0.5

PIN_ANCHORS = [
    {"id": "griffith_park", "category": "park", "lat": 34.1367, "lon": -118.2942, "radius": 1800.0},
    {"id": "dodger_stadium", "category": "park", "lat": 34.0739, "lon": -118.2400, "radius": 420.0},
    {"id": "echo_park_lake", "category": "park", "lat": 34.0726, "lon": -118.2606, "radius": 280.0},
    {"id": "silver_lake", "category": "business", "lat": 34.0908, "lon": -118.2702, "radius": 380.0},
    {"id": "echo_park_homes", "category": "home", "lat": 34.0780, "lon": -118.2605, "radius": 520.0},
    {"id": "sunset_pawn", "category": "syndicate", "lat": 34.0977, "lon": -118.2910, "radius": 90.0},
    {"id": "little_italy", "category": "syndicate", "lat": 34.0665, "lon": -118.2385, "radius": 90.0},
    {"id": "first_la_bank", "category": "bank", "lat": 34.0615, "lon": -118.2480, "radius": 80.0},
]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def way_points(way: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    return [proj.to_local(g["lat"], g["lon"]) for g in (way.get("geometry") or [])]


def in_bbox(lat: float, lon: float, bbox: dict) -> bool:
    return bbox["south"] <= lat <= bbox["north"] and bbox["west"] <= lon <= bbox["east"]


def load_clip(cfg: dict) -> dict:
    regions = ROOT / "Assets/_Project/City/Data/la/la_regions.geojson"
    if regions.exists():
        data = load_json(regions)
        for feat in data.get("features") or []:
            props = feat.get("properties") or {}
            rid = str(props.get("id") or props.get("regionId") or props.get("name") or "").lower()
            if "r3" in rid or "echo" in rid or "griffith" in rid:
                return {"mode": "polygon", "feature": feat}
    if cfg.get("provisionalPolygonLonLat"):
        return {"mode": "polygon", "feature": {"geometry": {"type": "Polygon", "coordinates": [cfg["provisionalPolygonLonLat"]]}}}
    return {"mode": "bbox", "bbox": cfg["provisionalBbox"]}


def point_in_clip(lat: float, lon: float, clip: dict, proj: LocalTangentPlane) -> bool:
    if clip["mode"] == "bbox":
        return in_bbox(lat, lon, clip["bbox"])
    geom = clip["feature"].get("geometry") or {}
    coords = geom.get("coordinates") or []
    if geom.get("type") == "Polygon" and coords:
        ring = coords[0]
        x, z = proj.to_local(lat, lon)
        pts = [proj.to_local(pt[1], pt[0]) for pt in ring]
        return Polygon(pts).covers(Point(x, z))
    if geom.get("type") == "MultiPolygon":
        x, z = proj.to_local(lat, lon)
        for poly in coords:
            ring = poly[0]
            pts = [proj.to_local(pt[1], pt[0]) for pt in ring]
            if Polygon(pts).covers(Point(x, z)):
                return True
        return False
    return in_bbox(lat, lon, {"south": 34.055, "west": -118.335, "north": 34.180, "east": -118.210})


def parse_height(tags: dict, lariac_h: float | None, seed: int, category: str) -> tuple[int, float, bool, str]:
    stories = 0
    height = None
    source = "estimated"
    estimated = True
    if tags.get("building:levels"):
        try:
            stories = max(1, int(float(str(tags["building:levels"]).split(";")[0])))
            source = "osm:building:levels"
            estimated = False
        except ValueError:
            pass
    if tags.get("height"):
        raw = str(tags["height"]).lower().replace("m", "").strip()
        try:
            height = float(raw.split(";")[0].replace("'", "").replace("ft", ""))
            if "ft" in str(tags["height"]).lower() or "'" in str(tags["height"]):
                height *= 0.3048
            source = "osm:height"
            estimated = False
        except ValueError:
            height = None
    if height is None and lariac_h and lariac_h > 1.5:
        # LARIAC 3D HEIGHT is meters; ELEV is feet.
        height = float(lariac_h)
        source = "lariac:HEIGHT"
        estimated = False
    if stories <= 0:
        if category == "home":
            stories = 1 + (seed % 2)
        elif category in {"business", "nightlife", "bank", "syndicate"}:
            stories = 1 + (seed % 3)
        elif category == "warehouse":
            stories = 1
        else:
            stories = 1 + (seed % 2)
    if height is None:
        height = max(4.0, stories * 3.2)
    stories = max(stories, max(1, int(round(height / 3.2))))
    return stories, round(float(height), 2), estimated, source


def category_for(tags: dict, lat: float, lon: float, area: float) -> tuple[str, str, bool]:
    building = (tags.get("building") or "yes").lower()
    amenity = (tags.get("amenity") or "").lower()
    shop = (tags.get("shop") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    name = (tags.get("name") or "").lower()
    if building in SKIP_BUILDING:
        return "skip", "solid", False
    if amenity == "bank" or "bank" in name:
        return "bank", "commercial", True
    if amenity in {"nightclub", "bar", "pub", "theatre", "cinema", "music_venue"} or building in {"nightclub"}:
        return "nightlife", "commercial", True
    if building in {"warehouse", "industrial"} or amenity == "warehouse":
        return "warehouse", "solid", True
    if leisure in {"stadium", "park"} or tourism in {"attraction", "museum", "viewpoint"} or "stadium" in name or "observatory" in name:
        return "park", "solid", False
    if shop or amenity in {"restaurant", "cafe", "fast_food", "marketplace", "pharmacy"} or building in {
        "commercial", "retail", "office", "supermarket", "kiosk"
    }:
        return "business", "commercial", True
    if building in {"apartments", "residential", "house", "detached", "semidetached_house", "terrace", "bungalow", "dormitory"}:
        style = "midcentury" if lon > -118.275 else "spanish_colonial"
        return "home", style, False
    # Pin influence for unlabeled footprints.
    best = None
    best_d = 1e9
    for pin in PIN_ANCHORS:
        dlat = (lat - pin["lat"]) * 111132.0
        dlon = (lon - pin["lon"]) * 111412.0 * math.cos(math.radians(lat))
        dist = math.hypot(dlat, dlon)
        if dist < pin["radius"] and dist < best_d:
            best = pin
            best_d = dist
    if best and best["category"] in {"syndicate", "bank"} and area < 900:
        arch = "commercial"
        return best["category"], arch, True
    if best and best["category"] == "park" and area > 400:
        return "park", "solid", False
    if building in {"yes", "garage", "parking", "school", "church", "hospital"}:
        if area >= 220:
            return "business", "commercial", True
        return "home", "residential", False
    return "home", "residential", False


def obb_from_poly(poly: Polygon) -> tuple[float, float, float, float, float]:
    rect = poly.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    edges = []
    for i in range(4):
        dx = coords[i + 1][0] - coords[i][0]
        dz = coords[i + 1][1] - coords[i][1]
        edges.append((math.hypot(dx, dz), dx, dz))
    length, dx, dz = max(edges, key=lambda e: e[0])
    yaw = math.degrees(math.atan2(dx, dz))
    width = max(MIN_SIDE, edges[0][0] if edges[0][0] < edges[1][0] else edges[1][0])
    depth = max(MIN_SIDE, length)
    if width > depth:
        width, depth = depth, width
        yaw += 90.0
    cx, cz = rect.centroid.x, rect.centroid.y
    return cx, cz, width, depth, yaw


def valid_poly(pts: list[tuple[float, float]]) -> Polygon | None:
    if len(pts) < 3:
        return None
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.geom_type != "Polygon" or poly.area < MIN_AREA:
        return None
    return poly


def load_lariac_index(proj: LocalTangentPlane) -> list[tuple[Point, float, float]]:
    path = CACHE / "lariac_buildings.geojson"
    if not path.exists():
        return []
    data = load_json(path)
    out = []
    for feat in data.get("features") or []:
        geom = feat.get("geometry") or {}
        props = feat.get("properties") or {}
        if geom.get("type") != "Polygon":
            continue
        ring = geom["coordinates"][0]
        pts = [proj.to_local(lat, lon) for lon, lat in ring]
        if len(pts) < 3:
            continue
        cx, cz = centroid(pts)
        height = props.get("HEIGHT")
        elev = props.get("ELEV")
        try:
            height_f = float(height) if height not in (None, "") else 0.0
        except (TypeError, ValueError):
            height_f = 0.0
        try:
            elev_f = float(elev) if elev not in (None, "") else 0.0
        except (TypeError, ValueError):
            elev_f = 0.0
        out.append((Point(cx, cz), height_f, elev_f))
    return out


def nearest_lariac(index: list[tuple[Point, float, float]], tree: STRtree | None, x: float, z: float) -> tuple[float | None, float | None]:
    if not index or tree is None:
        return None, None
    pt = Point(x, z)
    hits = tree.query(pt.buffer(18.0))
    best = None
    best_d = 18.0
    for idx in hits:
        p, h, e = index[int(idx)]
        d = pt.distance(p)
        if d < best_d:
            best = (h, e)
            best_d = d
    if not best:
        return None, None
    return best


def build_roads(osm: dict, proj: LocalTangentPlane, clip: dict) -> list[dict]:
    roads = []
    for el in osm.get("elements") or []:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if highway not in ROAD_KEEP:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        if not any(point_in_clip(g["lat"], g["lon"], clip, proj) for g in geom):
            continue
        pts = way_points(el, proj)
        width = road_width(tags)
        walk = 0.0 if highway in {"motorway", "motorway_link", "trunk", "trunk_link"} else sidewalk_width(tags, 3.0)
        roads.append({
            "id": f"way/{el['id']}",
            "name": tags.get("name") or "",
            "highway": highway,
            "width": width,
            "sidewalkWidth": walk,
            "lanes": tags.get("lanes") or "",
            "bridge": tags.get("bridge") or "",
            "tunnel": tags.get("tunnel") or "",
            "layer": tags.get("layer") or "0",
            "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in pts],
            "nodeIds": el.get("nodes") or [],
        })
    return roads


def road_clearance_polys(roads: list[dict]) -> tuple[list[Polygon], STRtree | None]:
    polys = []
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        line = LineString(pts)
        half = 0.5 * float(road["width"]) + float(road.get("sidewalkWidth") or 0.0) + ROAD_CLEARANCE
        polys.append(line.buffer(half, cap_style=2, join_style=2))
    tree = STRtree(polys) if polys else None
    return polys, tree


def clear_of_roads(poly: Polygon, road_polys: list[Polygon], tree: STRtree | None) -> Polygon | None:
    if tree is None:
        return poly
    hits = tree.query(poly)
    if len(hits) == 0:
        return poly
    cut = poly
    for idx in hits:
        cut = cut.difference(road_polys[int(idx)])
        if cut.is_empty:
            return None
    if cut.geom_type == "MultiPolygon":
        cut = max(cut.geoms, key=lambda g: g.area)
    if cut.geom_type != "Polygon" or cut.area < MIN_AREA:
        return None
    return cut


def dedup(buildings: list[dict]) -> list[dict]:
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    kept: list[dict] = []
    polys: list[Polygon] = []
    cell = 32.0
    for building in sorted(buildings, key=lambda b: (-float(b["area"]), b["id"])):
        poly = Polygon([(p["x"], p["z"]) for p in building["footprint"]])
        if not poly.is_valid:
            poly = make_valid(poly)
            if poly.geom_type != "Polygon":
                continue
        minx, minz, maxx, maxz = poly.bounds
        keys = [
            (ix, iz)
            for ix in range(int(math.floor(minx / cell)) - 1, int(math.floor(maxx / cell)) + 2)
            for iz in range(int(math.floor(minz / cell)) - 1, int(math.floor(maxz / cell)) + 2)
        ]
        conflict = False
        seen = set()
        for key in keys:
            for idx in grid.get(key, []):
                if idx in seen:
                    continue
                seen.add(idx)
                other = polys[idx]
                if poly.intersects(other) and poly.intersection(other).area > 0.05:
                    conflict = True
                    break
            if conflict:
                break
        if conflict:
            continue
        idx = len(kept)
        kept.append(building)
        polys.append(poly)
        for key in keys:
            grid[key].append(idx)
    return kept


def main() -> None:
    cfg = load_json(HERE / "r3_config.json")
    proj = LocalTangentPlane(ORIGIN_LAT, ORIGIN_LON)
    clip = load_clip(cfg)
    osm_b = load_json(CACHE / "osm_buildings.json")
    osm_h = load_json(CACHE / "osm_highways.json")
    roads = build_roads(osm_h, proj, clip)
    road_polys, road_tree = road_clearance_polys(roads)
    lariac = load_lariac_index(proj)
    lariac_tree = STRtree([p for p, _h, _e in lariac]) if lariac else None

    buildings = []
    skipped = Counter()
    for el in osm_b.get("elements") or []:
        tags = el.get("tags") or {}
        if (tags.get("building") or "yes").lower() in SKIP_BUILDING:
            skipped["skip_tag"] += 1
            continue
        if el.get("type") == "way":
            geom = el.get("geometry") or []
            if len(geom) < 3:
                skipped["short"] += 1
                continue
            lat = sum(g["lat"] for g in geom) / len(geom)
            lon = sum(g["lon"] for g in geom) / len(geom)
            pts = way_points(el, proj)
            source = "way"
            source_id = f"way/{el['id']}"
        elif el.get("type") == "relation":
            geom = el.get("geometry") or []
            if len(geom) < 3:
                skipped["relation"] += 1
                continue
            lat = sum(g["lat"] for g in geom) / len(geom)
            lon = sum(g["lon"] for g in geom) / len(geom)
            pts = [proj.to_local(g["lat"], g["lon"]) for g in geom]
            source = "relation"
            source_id = f"relation/{el['id']}"
        else:
            continue
        if not point_in_clip(lat, lon, clip, proj):
            skipped["outside"] += 1
            continue
        poly = valid_poly(pts)
        if poly is None:
            skipped["small"] += 1
            continue
        cleared = clear_of_roads(poly, road_polys, road_tree)
        if cleared is None:
            skipped["road"] += 1
            continue
        area = float(cleared.area)
        category, archetype, enterable = category_for(tags, lat, lon, area)
        if category == "skip":
            skipped["skip_tag"] += 1
            continue
        seed = seed_from_id(source_id)
        cx, cz = cleared.centroid.x, cleared.centroid.y
        lariac_h, lariac_e = nearest_lariac(lariac, lariac_tree, cx, cz)
        stories, height, estimated, height_source = parse_height(tags, lariac_h, seed, category)
        ocx, ocz, width, depth, yaw = obb_from_poly(cleared)
        cell_x = int(math.floor(round(ocx, 3) / CELL))
        cell_z = int(math.floor(round(ocz, 3) / CELL))
        footprint = [{"x": round(x, 3), "z": round(z, 3)} for x, z in list(cleared.exterior.coords)[:-1]]
        ownable = category in {"business", "nightlife", "warehouse", "bank", "syndicate", "home"}
        buildings.append({
            "id": source_id.replace("/", "_"),
            "sourceId": source_id,
            "name": tags.get("name") or "",
            "category": category,
            "archetype": archetype,
            "facadeArchetype": archetype if archetype in {"spanish_colonial", "midcentury", "commercial", "residential", "solid"} else "residential",
            "seed": seed,
            "stories": stories,
            "height": height,
            "heightEstimated": estimated,
            "heightSource": height_source,
            "elevFt": lariac_e,
            "centerX": round(ocx, 3),
            "centerZ": round(ocz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "yawDeg": round(yaw, 3),
            "enterable": enterable,
            "ownable": ownable,
            "tenure": "buy_or_rent" if category == "home" else ("public" if category == "park" else "lease_or_buy"),
            "streetFacing": True,
            "cellX": cell_x,
            "cellZ": cell_z,
            "area": round(area, 2),
            "source": source,
            "footprint": footprint,
        })

    buildings = dedup(buildings)
    # Final carriageway pass: drop any footprint that still clips a lane.
    lane_polys = []
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        lane_polys.append(LineString(pts).buffer(0.5 * float(road["width"]) + ROAD_CLEARANCE, cap_style=2, join_style=2))
    lane_tree = STRtree(lane_polys) if lane_polys else None
    kept = []
    for building in buildings:
        poly = Polygon([(p["x"], p["z"]) for p in building["footprint"]])
        hit = False
        if lane_tree is not None:
            for idx in lane_tree.query(poly):
                if poly.intersection(lane_polys[int(idx)]).area > 0.4:
                    hit = True
                    break
        if hit:
            skipped["road_final"] += 1
            continue
        kept.append(building)
    buildings = kept
    cells = sorted({(b["cellX"], b["cellZ"]) for b in buildings} | {
        (int(math.floor(p["x"] / CELL)), int(math.floor(p["z"] / CELL)))
        for road in roads for p in road["points"]
    })
    counts = Counter(b["category"] for b in buildings)
    road_km = 0.0
    junctions = 0
    node_uses = defaultdict(int)
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            road_km += math.hypot(pts[i + 1]["x"] - pts[i]["x"], pts[i + 1]["z"] - pts[i]["z"])
        for nid in road.get("nodeIds") or []:
            node_uses[nid] += 1
    junctions = sum(1 for n, c in node_uses.items() if c >= 2)
    road_km /= 1000.0

    counts = Counter(b["category"] for b in buildings)
    summary = {
        "regionId": "r3_echopark",
        "displayName": cfg["displayName"],
        "units": "meters",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "clipMode": clip["mode"],
        "buildingCounts": dict(counts),
        "buildingCount": len(buildings),
        "roadCount": len(roads),
        "roadKm": round(road_km, 3),
        "junctionCount": junctions,
        "cellCount": len(cells),
        "skipped": dict(skipped),
        "lariacMatched": bool(lariac),
        "cells": [{"x": x, "z": z} for x, z in cells],
        "sandboxRule": cfg["sandboxRule"],
        "buildingChunks": [],
    }
    chunk_dir = HERE / "chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    for old in chunk_dir.glob("r3_buildings_*.json"):
        old.unlink()
    chunk_size = 6000
    for i in range(0, len(buildings), chunk_size):
        name = f"r3_buildings_{i // chunk_size:02d}.json"
        (chunk_dir / name).write_text(json.dumps(buildings[i:i + chunk_size], separators=(",", ":")) + "\n")
        summary["buildingChunks"].append(f"chunks/{name}")
    (HERE / "r3_roads.json").write_text(json.dumps(roads, separators=(",", ":")) + "\n")
    (HERE / "r3_layout.json").write_text(json.dumps(summary, indent=2) + "\n")
    (HERE / "r3_layout_summary.json").write_text(json.dumps({k: summary[k] for k in summary if k != "cells"}, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in summary if k != "cells"}, indent=2))


if __name__ == "__main__":
    main()
