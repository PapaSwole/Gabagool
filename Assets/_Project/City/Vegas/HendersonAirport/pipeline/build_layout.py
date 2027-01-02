#!/usr/bin/env python3
"""Layout Henderson, Green Valley, and Harry Reid Airport from OSM + Microsoft footprints.

Clips to the region, keeps Rings 0-2 untouched, clears roads, and writes gameplay records.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[6]
PIPE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "Tools/CityPipeline/vegas"))
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))

from classify import classify, parody_name, parse_height, road_width, sidewalk_width  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402

CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/henderson_airport"
OUT = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport"
ORIGIN = LocalTangentPlane(36.17005, -115.14155)
CELL = 128.0
DOOR_W = 2.4
DOOR_H = 2.8

# Query extent. North edge is refined to Tropicana Avenue once OSM is loaded.
SOUTH, WEST, NORTH, EAST = 35.945, -115.245, 36.125, -114.895

PARODY_LOCAL = {
    "m resort": "Ember Resort",
    "m resort spa casino": "Ember Resort",
    "green valley ranch": "Verde Ranch",
    "sunset station": "Sundown Station",
    "the district": "The District Green Valley",
    "harry reid": "Reid International",
}

DRIVE_HIGHWAY = {
    "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
    "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified",
    "residential", "living_street", "service",
}


def local_ring(coords_lonlat):
    pts = []
    for lon, lat in coords_lonlat:
        x, z = ORIGIN.to_local(lat, lon)
        pts.append((x, z))
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def poly_from_local(pts) -> Polygon | None:
    if len(pts) < 3:
        return None
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.is_empty or poly.area < 28.0:
        return None
    return poly


def occupied_ring_cells() -> set[tuple[int, int]]:
    cells = set()
    vegas = ROOT / "Assets/_Project/City/Vegas"
    for folder in ("Vegas_R00", "Vegas_R01", "Vegas_R02"):
        cell_dir = vegas / folder / "Cells"
        if not cell_dir.exists():
            continue
        for path in cell_dir.glob("Vegas_R*_Cell_*.unity"):
            parts = path.stem.split("_")
            cells.add((int(parts[-2]), int(parts[-1])))
    return cells


def load_osm() -> list[dict]:
    path = CACHE / "osm.json"
    if not path.exists():
        raise SystemExit("osm.json missing; run fetch_region.py")
    return json.loads(path.read_text())["elements"]


def way_line(el) -> LineString | None:
    geom = el.get("geometry") or []
    if len(geom) < 2:
        return None
    pts = [ORIGIN.to_local(p["lat"], p["lon"]) for p in geom]
    return LineString(pts)


def tropicana_south_limit(elements) -> float:
    """Return a conservative north clip: south side of Tropicana, else 36.102."""
    zs = []
    for el in elements:
        if el.get("type") != "way":
            continue
        name = ((el.get("tags") or {}).get("name") or "").lower()
        if "tropicana" not in name:
            continue
        line = way_line(el)
        if line is None:
            continue
        for x, z in line.coords:
            # Tropicana runs roughly east-west across the airport north edge.
            if -5000 < x < 16000:
                zs.append(z)
    if len(zs) < 8:
        _, z = ORIGIN.to_local(36.1002, -115.15)
        return z
    zs.sort()
    return zs[len(zs) // 2]


def i15_east_limit(elements) -> list[tuple[float, float]]:
    pts = []
    for el in elements:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        ref = (tags.get("ref") or "") + " " + (tags.get("name") or "")
        if "15" not in ref and "I 15" not in ref and "Interstate 15" not in ref:
            continue
        if tags.get("highway") not in {"motorway", "motorway_link", "trunk"}:
            continue
        line = way_line(el)
        if line is None:
            continue
        pts.extend(list(line.coords))
    return pts


def load_microsoft(clip: Polygon) -> list[dict]:
    out = []
    for path in sorted(CACHE.glob("ms_*.csv.gz")):
        with gzip.open(path, "rt") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                feat = json.loads(line)
                coords = feat["geometry"]["coordinates"][0]
                # cheap reject on first vertex
                lon, lat = coords[0]
                if not (SOUTH - 0.01 <= lat <= NORTH + 0.01 and WEST - 0.01 <= lon <= EAST + 0.01):
                    continue
                pts = local_ring(coords)
                poly = poly_from_local(pts)
                if poly is None or not poly.intersects(clip):
                    continue
                height = feat.get("properties", {}).get("height")
                out.append({"poly": poly, "height": height, "source": path.name})
    return out


def nearest_road(point: Point, roads: list[dict], tree: STRtree):
    if not roads:
        return None
    idx = tree.nearest(point)
    if idx is None:
        return None
    return roads[int(idx)]


def door_on_footprint(poly: Polygon, road_line: LineString) -> dict | None:
    # Closest point on the footprint boundary to the road, then step inward.
    boundary = poly.exterior
    nearest = boundary.interpolate(boundary.project(road_line.interpolate(road_line.project(poly.centroid))))
    # Use the boundary point closest to the road geometry.
    road_pt = road_line.interpolate(road_line.project(nearest))
    # Recompute closest boundary point to that road point.
    dist = boundary.project(road_pt)
    edge_pt = boundary.interpolate(dist)
    cx, cz = poly.centroid.x, poly.centroid.y
    dx, dz = cx - edge_pt.x, cz - edge_pt.y
    length = math.hypot(dx, dz) or 1.0
    inward = (dx / length, dz / length)
    # Door sits on the facade, forward points into the building.
    return {
        "x": round(edge_pt.x, 3),
        "y": 0.0,
        "z": round(edge_pt.y, 3),
        "forwardX": round(inward[0], 4),
        "forwardZ": round(inward[1], 4),
        "yawDeg": round(math.degrees(math.atan2(inward[0], inward[1])), 3),
        "width": DOOR_W,
        "height": DOOR_H,
    }


def interior_category(tags: dict, archetype: str, key: str) -> str:
    amenity = (tags.get("amenity") or "").lower()
    shop = (tags.get("shop") or "").lower()
    if key == "$":
        return "Bank"
    if key == "!":
        return "SyndicateBackroom"
    if key == "W":
        return "SupplyHub" if "supply" in (tags.get("name") or "").lower() else "Warehouse"
    if amenity == "nightclub" or key == "N" and amenity == "nightclub":
        return "Nightclub"
    if amenity == "bar":
        return "Bar"
    if amenity in {"restaurant", "cafe", "fast_food"}:
        return "Restaurant"
    if amenity == "casino" or archetype == "resort":
        return "Nightclub"
    if shop or archetype == "commercial":
        return "Retail"
    if archetype == "tower":
        return "Office"
    return "Retail"


def gameplay_key(tags: dict, archetype: str, name: str) -> str:
    amenity = (tags.get("amenity") or "").lower()
    building = (tags.get("building") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    if amenity == "bank":
        return "$"
    if amenity == "casino" or building in {"hotel", "motel"} or archetype == "resort":
        return "N"
    if building in {"warehouse", "industrial"} or "warehouse" in name.lower():
        return "W"
    if leisure in {"park", "golf_course", "stadium"} or tags.get("aeroway") == "terminal":
        return "P"
    if archetype == "residential":
        return "H"
    if archetype in {"commercial", "tower"}:
        return "B"
    if archetype == "solid":
        return "P" if leisure else "B"
    return "B"


def style_for(archetype: str, key: str, height: float, district: str) -> str:
    if district == "airport" and archetype in {"commercial", "solid", "tower"}:
        return "airport_terminal"
    if archetype == "resort" or key == "N" and height >= 24:
        return "resort_tower"
    if archetype == "tower":
        return "curtain_office"
    if key == "W" or archetype == "solid" and height < 16:
        return "tilt_up"
    if archetype == "residential":
        return "henderson_stucco"
    if archetype == "commercial":
        return "stucco_strip_mall"
    return "henderson_stucco"


def district_of(x: float, z: float) -> str:
    lat, lon = ORIGIN.to_wgs84(x, z)
    if 36.055 <= lat <= 36.105 and -115.185 <= lon <= -115.115:
        return "airport"
    if lat < 35.985 and lon < -115.14:
        return "m_resort"
    if 36.00 <= lat <= 36.045 and -115.11 <= lon <= -115.06:
        return "green_valley"
    if lon > -115.06:
        return "henderson"
    return "south_valley"


def main() -> None:
    elements = load_osm()
    occupied = occupied_ring_cells()
    north_z = tropicana_south_limit(elements)
    i15 = i15_east_limit(elements)
    print(f"Tropicana clip z={north_z:.1f} occupied ring cells={len(occupied)} I-15 samples={len(i15)}", flush=True)

    sw = ORIGIN.to_local(SOUTH, WEST)
    se = ORIGIN.to_local(SOUTH, EAST)
    ne = ORIGIN.to_local(NORTH, EAST)
    nw = ORIGIN.to_local(NORTH, WEST)
    clip = Polygon([sw, se, ne, nw])
    # Keep only south of Tropicana.
    clip = clip.intersection(box(sw[0] - 50, sw[1] - 50, se[0] + 50, north_z))

    roads = []
    road_lines = []
    for el in elements:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if highway not in DRIVE_HIGHWAY:
            continue
        line = way_line(el)
        if line is None or line.length < 4:
            continue
        if not line.intersects(clip):
            continue
        if i15:
            mid = line.interpolate(0.5, normalized=True)
            nearest = min(i15, key=lambda p: (p[0] - mid.x) ** 2 + (p[1] - mid.y) ** 2)
            if mid.x < nearest[0] - 25.0:
                continue
        clipped = line.intersection(clip)
        geoms = []
        if clipped.geom_type == "LineString":
            geoms = [clipped]
        elif clipped.geom_type == "MultiLineString":
            geoms = list(clipped.geoms)
        width = road_width(tags)
        walk = sidewalk_width(tags, 3.0)
        for gi, geom in enumerate(geoms):
            if geom.length < 4:
                continue
            pts = [{"x": round(x, 3), "z": round(z, 3)} for x, z in geom.coords]
            rec = {
                "id": f"way_{el['id']}_{gi}",
                "name": tags.get("name") or "",
                "highway": highway,
                "width": width,
                "sidewalkWidth": walk,
                "lanes": tags.get("lanes"),
                "points": pts,
                "freeway": highway in {"motorway", "motorway_link"},
            }
            roads.append(rec)
            road_lines.append(geom)

    print(f"roads {len(roads)}", flush=True)
    road_tree = STRtree(road_lines) if road_lines else None
    # Clearance corridors: half width plus sidewalk. Buildings must stay outside.
    corridors = []
    for rec, line in zip(roads, road_lines):
        corridors.append(line.buffer(rec["width"] * 0.5 + rec["sidewalkWidth"] + 0.4, cap_style=2, join_style=2))
    corridor_tree = STRtree(corridors) if corridors else None

    osm_buildings = []
    for el in elements:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        if "building" not in tags and tags.get("aeroway") != "terminal":
            continue
        geom = el.get("geometry") or []
        if len(geom) < 4:
            continue
        pts = local_ring([(p["lon"], p["lat"]) for p in geom])
        poly = poly_from_local(pts)
        if poly is None:
            continue
        osm_buildings.append((el, tags, poly))

    print(f"osm buildings in extract {len(osm_buildings)}", flush=True)
    ms = load_microsoft(clip)
    print(f"microsoft footprints in clip {len(ms)}", flush=True)

    kept = []
    osm_polys = [p for _, _, p in osm_buildings]
    osm_tree = STRtree(osm_polys) if osm_polys else None

    def accept(poly: Polygon) -> Polygon | None:
        if not poly.centroid.within(clip) and not clip.contains(poly.centroid):
            return None
        cell = (math.floor(poly.centroid.x / CELL), math.floor(poly.centroid.y / CELL))
        if cell in occupied:
            return None
        if i15:
            cx, cz = poly.centroid.x, poly.centroid.y
            nearest = min(i15, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2)
            if cx < nearest[0] - 25.0:
                return None
        # South of Ring 2, keep the Strip frontage out except the M Resort neighborhood.
        lat, lon = ORIGIN.to_wgs84(poly.centroid.x, poly.centroid.y)
        if lat > 36.078 and -115.188 <= lon <= -115.162 and lat < 36.101:
            return None
        if corridor_tree is not None:
            hits = corridor_tree.query(poly)
            for hi in hits:
                if poly.intersects(corridors[int(hi)]):
                    trimmed = poly.difference(corridors[int(hi)])
                    if trimmed.is_empty:
                        return None
                    if trimmed.geom_type == "MultiPolygon":
                        trimmed = max(trimmed.geoms, key=lambda g: g.area)
                    if trimmed.geom_type != "Polygon" or trimmed.area < 18:
                        return None
                    poly = trimmed
        return poly

    used_ids = set()
    for el, tags, poly in osm_buildings:
        poly = accept(poly)
        if poly is None:
            continue
        bid = f"vegas.henderson.way_{el['id']}"
        if bid in used_ids:
            continue
        used_ids.add(bid)
        kept.append(("osm", bid, tags, poly, None))

    ms_added = 0
    for i, item in enumerate(ms):
        poly = item["poly"]
        if osm_tree is not None:
            hits = osm_tree.query(poly)
            overlap = False
            for hi in hits:
                other = osm_polys[int(hi)]
                if poly.intersection(other).area > 0.35 * min(poly.area, other.area):
                    overlap = True
                    break
            if overlap:
                continue
        poly = accept(poly)
        if poly is None:
            continue
        bid = f"vegas.henderson.ms_{i}"
        kept.append(("ms", bid, {}, poly, item["height"]))
        ms_added += 1
    print(f"kept buildings {len(kept)} microsoft added {ms_added}", flush=True)

    # Drop building-building overlaps, keeping the larger footprint.
    polys = [item[3] for item in kept]
    tree = STRtree(polys)
    drop = set()
    for i, poly in enumerate(polys):
        if i in drop:
            continue
        for hi in tree.query(poly):
            j = int(hi)
            if j <= i or j in drop:
                continue
            inter = poly.intersection(polys[j]).area
            if inter > 0.04:
                if polys[j].area <= poly.area:
                    drop.add(j)
                else:
                    drop.add(i)
                    break
    kept = [item for i, item in enumerate(kept) if i not in drop]
    print(f"after overlap drop {len(kept)}", flush=True)

    buildings = []
    business_index = 4  # Block01 owns 0-3
    for source, bid, tags, poly, ms_height in kept:
        name = parody_name(tags.get("name"))
        raw = (tags.get("name") or "").strip().lower()
        for real, fake in PARODY_LOCAL.items():
            if real in raw:
                name = fake
                break
        seed = int(hashlib.md5(bid.encode()).hexdigest()[:8], 16) % 100000
        archetype = classify(tags, None, 1, 4.0) if tags else "residential"
        if source == "ms" and not tags:
            archetype = "residential" if poly.area < 420 else "commercial"
        stories, height, estimated, height_source = parse_height(
            tags, None, None, ms_height if ms_height not in (None, -1) else None, archetype, seed
        )
        archetype = classify(tags, None, stories, height) if tags else archetype
        if archetype == "skip":
            continue
        key = gameplay_key(tags, archetype, name or "")
        # Sparse syndicate rooms on commercial frontage, stable by seed.
        if key == "B" and seed % 47 == 0:
            key = "!"
        district = district_of(poly.centroid.x, poly.centroid.y)
        style = style_for(archetype, key, height, district)
        minx, minz, maxx, maxz = poly.bounds
        width = max(4.0, maxx - minx)
        depth = max(4.0, maxz - minz)
        # Oriented extents from minimum rotated rectangle.
        rect = poly.minimum_rotated_rectangle
        coords = list(rect.exterior.coords)
        e1 = math.hypot(coords[1][0] - coords[0][0], coords[1][1] - coords[0][1])
        e2 = math.hypot(coords[2][0] - coords[1][0], coords[2][1] - coords[1][1])
        yaw = math.degrees(math.atan2(coords[1][0] - coords[0][0], coords[1][1] - coords[0][1]))
        road = None
        door = None
        if road_tree is not None:
            road = nearest_road(poly.centroid, roads, road_tree)
            if road is not None:
                line = LineString([(p["x"], p["z"]) for p in road["points"]])
                door = door_on_footprint(poly, line)
        enterable = key in {"B", "N", "W", "$", "!", "H"}
        ownable = key in {"B", "N", "W", "$", "!", "H"}
        rec = {
            "id": bid,
            "source": source,
            "name": name or bid,
            "archetype": archetype,
            "style": style,
            "district": district,
            "key": key,
            "seed": seed,
            "stories": stories,
            "height": height,
            "heightEstimated": estimated,
            "heightSource": height_source,
            "centerX": round(poly.centroid.x, 3),
            "centerZ": round(poly.centroid.y, 3),
            "width": round(max(e1, 4.0), 3),
            "depth": round(max(e2, 4.0), 3),
            "yawDeg": round(yaw, 3),
            "area": round(poly.area, 2),
            "footprint": [[round(x, 3), round(z, 3)] for x, z in poly.exterior.coords[:-1]],
            "cellX": math.floor(poly.centroid.x / CELL),
            "cellZ": math.floor(poly.centroid.y / CELL),
            "enterable": enterable,
            "ownable": ownable,
            "tenure": ["buy", "rent"] if key == "H" else (["lease", "buy"] if ownable else []),
            "playableFloors": "ground_and_lobby" if archetype in {"tower", "resort"} or height >= 20 else "ground",
            "door": door,
        }
        if ownable and door is not None and business_index <= 1023:
            rec["businessIndex"] = business_index
            business_index += 1
        elif ownable:
            rec["businessIndexPending"] = True
            rec["stableId"] = bid
            rec["interior"] = {
                "component": "LAStorefrontInteriorSlot",
                "category": interior_category(tags, archetype, key),
                "availableFootprint": {
                    "x": round(min(16.0, max(6.0, rec["width"] * 0.6)), 2),
                    "y": 3.6,
                    "z": round(min(24.0, max(8.0, rec["depth"] * 0.5)), 2),
                },
                "seed": seed,
                "forward": "into_building",
            }
        buildings.append(rec)

    # Landmark heroes pinned even if OSM name differs; matched later by proximity.
    heroes = [
        {"id": "hero.reid.t1", "name": "Reid Terminal 1", "lat": 36.0803, "lon": -115.1524, "style": "airport_terminal"},
        {"id": "hero.reid.t3", "name": "Reid Terminal 3", "lat": 36.0865, "lon": -115.1368, "style": "airport_terminal"},
        {"id": "hero.mresort", "name": "Ember Resort", "lat": 35.9684, "lon": -115.1682, "style": "resort_tower"},
        {"id": "hero.gvr", "name": "Verde Ranch", "lat": 36.0192, "lon": -115.0835, "style": "resort_tower"},
        {"id": "hero.sunset", "name": "Sundown Station", "lat": 36.0716, "lon": -115.0478, "style": "resort_tower"},
        {"id": "hero.district", "name": "The District Green Valley", "lat": 36.0246, "lon": -115.0868, "style": "stucco_strip_mall"},
    ]
    for hero in heroes:
        hx, hz = ORIGIN.to_local(hero["lat"], hero["lon"])
        hero["x"] = round(hx, 3)
        hero["z"] = round(hz, 3)
        best = None
        best_d = 180.0
        for b in buildings:
            d = math.hypot(b["centerX"] - hx, b["centerZ"] - hz)
            if d < best_d:
                best_d = d
                best = b
        if best is not None:
            best["hero"] = hero["id"]
            best["name"] = hero["name"]
            best["style"] = hero["style"]
            hero["buildingId"] = best["id"]

    cells = {}
    for b in buildings:
        cells.setdefault((b["cellX"], b["cellZ"]), 0)
        cells[(b["cellX"], b["cellZ"])] += 1
    for road in roads:
        for p in road["points"]:
            key = (math.floor(p["x"] / CELL), math.floor(p["z"] / CELL))
            cells.setdefault(key, 0)

    road_km = 0.0
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            road_km += math.hypot(pts[i + 1]["x"] - pts[i]["x"], pts[i + 1]["z"] - pts[i]["z"])
    road_km /= 1000.0

    counts = {}
    for b in buildings:
        counts[b["key"]] = counts.get(b["key"], 0) + 1

    OUT.mkdir(parents=True, exist_ok=True)
    layout = {
        "regionId": "henderson_airport",
        "displayName": "Henderson, Green Valley, and Harry Reid Airport",
        "originLat": 36.17005,
        "originLon": -115.14155,
        "cellSizeMeters": CELL,
        "doorWidth": DOOR_W,
        "doorHeight": DOOR_H,
        "northClipZ": north_z,
        "buildingCount": len(buildings),
        "roadCount": len(roads),
        "roadKm": round(road_km, 2),
        "cellCount": len(cells),
        "countsByKey": counts,
        "businessIndexMax": business_index - 1,
        "buildings": buildings,
        "roads": roads,
        "heroes": heroes,
        "cells": [
            {"x": x, "z": z, "sceneName": f"Vegas_R08_Cell_{x}_{z}", "buildingCount": n}
            for (x, z), n in sorted(cells.items())
        ],
        "attribution": "OpenStreetMap ODbL; Microsoft Global ML Building Footprints.",
    }
    (OUT / "layout.json").write_text(json.dumps(layout))
    summary = {k: layout[k] for k in (
        "regionId", "buildingCount", "roadCount", "roadKm", "cellCount", "countsByKey", "businessIndexMax", "northClipZ"
    )}
    (OUT / "layout_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
