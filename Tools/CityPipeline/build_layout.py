#!/usr/bin/env python3
"""Convert OSM + city footprints into a committed city_layout JSON in local meters."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from fetch_district import CACHE, load_district

ROOT = Path(__file__).resolve().parents[2]

SKIP_BUILDING = {"roof", "bridge", "carport", "ruins", "construction"}
ROAD_KEEP = {
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "pedestrian",
    "living_street",
}
ROAD_WIDTH = {
    "primary": 16.0,
    "secondary": 14.0,
    "tertiary": 12.0,
    "unclassified": 11.0,
    "residential": 10.0,
    "pedestrian": 14.0,
    "living_street": 10.0,
}

PARODY = {
    "golden nugget las vegas": "Gilded Nugget",
    "golden nugget": "Gilded Nugget",
    "four queens": "Four Jacks",
    "binion's gambling hall and hotel": "Benny's Hall",
    "binion's": "Benny's Hall",
    "fremont hotel & casino las vegas": "Fremont Lodge",
    "fremont hotel & casino": "Fremont Lodge",
    "el cortez hotel & casino": "El Cortejo",
    "el cortez hotel and casino": "El Cortejo",
    "el cortez cabana suites": "Cortejo Cabana Suites",
    "circa resort & casino": "Circle Resort",
    "plaza hotel & casino": "Piazza Hotel",
    "golden gate hotel and casino": "Golden Arch Hotel",
    "california hotel and casino": "Californian Hotel",
    "downtown grand": "Downtown Grande",
    "the d las vegas": "The Ace Downtown",
    "gold spike": "Gold Nail",
    "oasis at gold spike": "Oasis at Gold Nail",
    "main street station": "Depot Station",
    "neonopolis": "Neon Plaza",
    "slotzilla launch tower": "Slotcannon Launch Tower",
    "garage mahal at circa resort & casino": "Garage Mahal at Circle Resort",
}

RESIDENTIAL_BUILDING = {
    "apartments",
    "residential",
    "house",
    "detached",
    "semidetached_house",
    "terrace",
    "dormitory",
    "bungalow",
}
COMMERCIAL_BUILDING = {
    "commercial",
    "retail",
    "office",
    "supermarket",
    "kiosk",
    "warehouse",
}
HOTEL_BUILDING = {"hotel", "motel"}
SOLID_BUILDING = {"garage", "parking", "church", "service", "transportation", "annexe"}


def meters_per_degree(lat: float) -> tuple[float, float]:
    m_lat = 111132.92 - 559.82 * math.cos(2 * math.radians(lat)) + 1.175 * math.cos(4 * math.radians(lat))
    m_lon = 111412.84 * math.cos(math.radians(lat)) - 93.5 * math.cos(3 * math.radians(lat))
    return m_lat, m_lon


def to_local(lat: float, lon: float, origin_lat: float, origin_lon: float) -> tuple[float, float]:
    m_lat, m_lon = meters_per_degree(origin_lat)
    return (lon - origin_lon) * m_lon, (lat - origin_lat) * m_lat


def snap(value: float, grid: float) -> float:
    return round(value / grid) * grid


def polygon_area(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for i in range(len(pts) - 1):
        a += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    if pts[0] != pts[-1]:
        a += pts[-1][0] * pts[0][1] - pts[0][0] * pts[-1][1]
    return abs(a) * 0.5


def centroid(pts: list[tuple[float, float]]) -> tuple[float, float]:
    ring = pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts
    if not ring:
        return 0.0, 0.0
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


def point_in_poly(x: float, z: float, pts: list[tuple[float, float]]) -> bool:
    ring = pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts
    inside = False
    j = len(ring) - 1
    for i, (xi, zi) in enumerate(ring):
        xj, zj = ring[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def dist_point_seg(px, pz, ax, az, bx, bz) -> tuple[float, float, float]:
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az), ax, az
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    qx, qz = ax + t * dx, az + t * dz
    return math.hypot(px - qx, pz - qz), qx, qz


def seed_from_id(source_id: str) -> int:
    digest = hashlib.sha256(source_id.encode()).hexdigest()
    return int(digest[:8], 16)


def parody_name(name: str | None) -> str:
    if not name:
        return ""
    key = name.strip().lower()
    if key in PARODY:
        return PARODY[key]
    for real, fake in PARODY.items():
        if real in key:
            return fake
    banned = (
        "golden nugget",
        "four queens",
        "binion",
        "el cortez",
        "circa",
        "fremont hotel",
        "plaza hotel",
        "golden gate",
        "california hotel",
        "downtown grand",
        "gold spike",
        "neonopolis",
        "slotzilla",
    )
    if any(b in key for b in banned):
        return "Downtown Property"
    return name


def parse_height(tags: dict, stories: int, archetype: str, seed: int) -> tuple[int, float]:
    if "building:levels" in tags:
        try:
            stories = max(1, int(float(str(tags["building:levels"]).split(";")[0])))
        except ValueError:
            pass
    height = None
    if "height" in tags:
        raw = str(tags["height"]).lower().replace("m", "").strip()
        try:
            height = float(raw.split(";")[0])
        except ValueError:
            height = None
    if stories <= 0:
        if archetype == "tower":
            stories = 8 + (seed % 8)
        elif archetype == "resort":
            stories = 6 + (seed % 10)
        elif archetype == "residential":
            stories = 2 + (seed % 3)
        else:
            stories = 1 + (seed % 2)
    if height is None:
        height = max(4.0, stories * 3.4)
    return stories, round(height, 2)


def classify(tags: dict, lucode: int | None, stories: int, height: float, area: float) -> str:
    building = (tags.get("building") or "yes").lower()
    amenity = (tags.get("amenity") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    name = (tags.get("name") or "").lower()

    if building in SKIP_BUILDING:
        return "skip"
    if building in SOLID_BUILDING or amenity == "parking" or "parking" in name:
        return "solid"
    food_or_shop = amenity in {
        "restaurant",
        "bar",
        "cafe",
        "fast_food",
        "nightclub",
        "bank",
        "pharmacy",
        "marketplace",
    } or bool(tags.get("shop"))
    if food_or_shop and building not in HOTEL_BUILDING and amenity != "casino":
        return "commercial"
    if (
        amenity == "casino"
        or building in HOTEL_BUILDING
        or tourism in ("hotel", "motel")
        or lucode in (310, 311, 312, 320, 321, 325)
    ):
        return "resort"
    if building in RESIDENTIAL_BUILDING:
        if stories >= 8 or height >= 28:
            return "tower"
        return "residential"
    if stories >= 8 or height >= 28 or building == "tower":
        if lucode is not None and 100 <= lucode < 200:
            return "tower"
        return "tower"
    if (
        building in COMMERCIAL_BUILDING
        or amenity in {"restaurant", "bar", "cafe", "fast_food", "nightclub", "bank", "pharmacy", "marketplace"}
        or tags.get("shop")
        or tourism in {"gallery", "museum"}
        or (lucode is not None and 300 <= lucode < 400)
    ):
        return "commercial"
    if lucode is not None and 100 <= lucode < 200:
        if stories >= 8 or height >= 28:
            return "tower"
        return "residential"
    if lucode is not None and lucode >= 400:
        return "solid"
    # Downtown default: street-facing yes-buildings become commercial.
    return "commercial"


def rent_tier(archetype: str, dist_to_fremont: float) -> int:
    if archetype == "resort":
        return 3 if dist_to_fremont < 80 else 2
    if dist_to_fremont < 60:
        return 2
    return 1


def osm_nodes(osm: dict) -> dict:
    return {e["id"]: e for e in osm["elements"] if e["type"] == "node"}


def way_points(way: dict, nodes: dict, origin_lat: float, origin_lon: float) -> list[tuple[float, float]]:
    pts = []
    for nid in way.get("nodes", []):
        n = nodes.get(nid)
        if not n:
            continue
        pts.append(to_local(n["lat"], n["lon"], origin_lat, origin_lon))
    return pts


def relation_outer_points(rel: dict, ways: dict, nodes: dict, origin_lat: float, origin_lon: float):
    for member in rel.get("members", []):
        if member.get("type") == "way" and member.get("role") in ("outer", ""):
            way = ways.get(member.get("ref"))
            if way:
                return way_points(way, nodes, origin_lat, origin_lon)
    return []


def city_features(city: dict | None, origin_lat: float, origin_lon: float) -> list[dict]:
    if not city:
        return []
    out = []
    seen = set()
    for feat in city.get("features", []):
        geom = feat.get("geometry") or {}
        if geom.get("type") != "Polygon":
            continue
        ring = geom["coordinates"][0]
        pts = [to_local(lat, lon, origin_lat, origin_lon) for lon, lat in ring]
        props = feat.get("properties") or {}
        area = polygon_area(pts)
        # City Shape area is square feet; skip huge parcel-like blobs.
        if area > 25000:
            continue
        cx, cz = centroid(pts)
        key = (round(cx, 1), round(cz, 1), round(area, 0))
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "objectId": props.get("OBJECTID"),
                "lucode": props.get("LUCODE"),
                "capacity": props.get("CAPACITY"),
                "points": pts,
                "centroid": (cx, cz),
                "area": area,
            }
        )
    return out


def match_city(cx: float, cz: float, city_polys: list[dict]) -> dict | None:
    for poly in city_polys:
        if point_in_poly(cx, cz, poly["points"]):
            return poly
    return None


def nearest_road(cx, cz, roads: list[dict]) -> tuple[dict | None, float, float, float, float]:
    best = None
    best_d = 1e9
    qx = qz = 0.0
    tx = tz = 1.0
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            d, x, z = dist_point_seg(cx, cz, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            if d < best_d:
                best_d = d
                best = road
                qx, qz = x, z
                dx, dz = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
                length = math.hypot(dx, dz) or 1.0
                tx, tz = dx / length, dz / length
    return best, best_d, qx, qz, math.atan2(tx, tz)


def obb_along_street(pts, yaw_street, grid, door_width):
    # Building local axes: X along street, Z depth. yaw is Unity Y rotation.
    # Street tangent angle from +Z: yaw_street = atan2(tx, tz)
    cos_a = math.cos(yaw_street)
    sin_a = math.sin(yaw_street)
    # local X (along street) world = (cos, -sin) if yaw around Y with street along +X when street east-west?
    # Use street tangent as local +X.
    ux, uz = math.sin(yaw_street), math.cos(yaw_street)  # tangent ~ +Z when yaw 0? 
    # Simpler: tangent from atan2(tx, tz) means tx=sin, tz=cos, so tangent world = (sin yaw, cos yaw) = +Z at yaw 0.
    # We want local +X along street, local -Z toward street.
    tx, tz = math.sin(yaw_street), math.cos(yaw_street)
    # Recreate tangent from the yaw we stored as atan2(tx, tz): tx=sin, tz=cos.
    rx, rz = tz, -tx  # rotate tangent -90 deg to get a right vector
    us = [p[0] * rx + p[1] * rz for p in pts]
    vs = [p[0] * tx + p[1] * tz for p in pts]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    width = max(grid * 3, snap(max_u - min_u, grid))
    depth = max(grid * 3, snap(max_v - min_v, grid))
    if width < door_width + 1.2:
        width = snap(door_width + 1.2, grid)
        if width < door_width + 1.2:
            width += grid
    cu = 0.5 * (min_u + max_u)
    cv = 0.5 * (min_v + max_v)
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    return cx, cz, width, depth, rx, rz, tx, tz


def build_layout(district_id: str, cache: Path) -> Path:
    cfg = load_district(district_id)
    osm = json.loads((cache / f"{district_id}_osm.json").read_text())
    city_path = cache / f"{district_id}_city.geojson"
    city = json.loads(city_path.read_text()) if city_path.exists() else None

    origin_lat, origin_lon = cfg["originLat"], cfg["originLon"]
    grid = float(cfg["gridMeters"])
    cell = float(cfg["cellSizeMeters"])
    door_w = float(cfg["doorWidth"])
    south, west, north, east = cfg["south"], cfg["west"], cfg["north"], cfg["east"]

    nodes = osm_nodes(osm)
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}

    roads = []
    fremont_pts = []
    for way in ways.values():
        tags = way.get("tags") or {}
        highway = tags.get("highway")
        if highway not in ROAD_KEEP:
            continue
        pts = way_points(way, nodes, origin_lat, origin_lon)
        if len(pts) < 2:
            continue
        road = {
            "id": f"way/{way['id']}",
            "name": tags.get("name") or "",
            "highway": highway,
            "width": ROAD_WIDTH.get(highway, 10.0),
            "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
        }
        roads.append(road)
        if (tags.get("name") or "") == "Fremont Street":
            fremont_pts.extend(pts)

    road_geom = []
    for r in roads:
        item = dict(r)
        item["points"] = [(p["x"], p["z"]) for p in r["points"]]
        road_geom.append(item)
    city_polys = city_features(city, origin_lat, origin_lon)

    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]]):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
        lat = origin_lat + cz / meters_per_degree(origin_lat)[0]
        lon = origin_lon + cx / meters_per_degree(origin_lat)[1]
        if not (south <= lat <= north and west <= lon <= east):
            return
        city_hit = match_city(cx, cz, city_polys)
        lucode = int(city_hit["lucode"]) if city_hit and city_hit.get("lucode") is not None else None
        if city_hit:
            used_city.add(city_hit["objectId"])
        stories_guess = 0
        height_guess = 0.0
        seed = seed_from_id(source_id)
        prelim = classify(tags, lucode, 0, 0, area)
        if prelim == "skip":
            return
        stories, height = parse_height(tags, stories_guess, prelim if prelim != "solid" else "commercial", seed)
        archetype = classify(tags, lucode, stories, height, area)
        if archetype == "skip":
            return
        road, dist, qx, qz, street_yaw = nearest_road(cx, cz, road_geom)
        # Face the nearest street: local -Z toward the street.
        to_street_x, to_street_z = qx - cx, qz - cz
        if math.hypot(to_street_x, to_street_z) < 0.05:
            to_street_x, to_street_z = math.sin(street_yaw), math.cos(street_yaw)
        # local -Z world = (-sin yaw, -cos yaw) => yaw = atan2(-dx, -dz)
        yaw = math.degrees(math.atan2(-to_street_x, -to_street_z))
        # Align OBB to street tangent when a road is nearby.
        align_yaw = street_yaw if road is not None else math.radians(yaw) + math.pi
        ocx, ocz, width, depth, *_ = obb_along_street(pts, align_yaw, grid, door_w)
        # Keep the street-facing yaw computed above so the doorway looks at the road.
        dist_fremont = 9999.0
        if fremont_pts:
            dist_fremont = min(math.hypot(cx - p[0], cz - p[1]) for p in fremont_pts)
        enterable = archetype in {"commercial", "tower", "resort"}
        cell_x = math.floor(ocx / cell)
        cell_z = math.floor(ocz / cell)
        buildings.append(
            {
                "id": source_id.replace("/", "_"),
                "sourceId": source_id,
                "name": parody_name(tags.get("name")),
                "archetype": archetype,
                "rentTier": rent_tier(archetype, dist_fremont),
                "seed": seed,
                "stories": stories,
                "height": height,
                "lucode": lucode if lucode is not None else -1,
                "centerX": round(ocx, 3),
                "centerZ": round(ocz, 3),
                "width": round(width, 3),
                "depth": round(depth, 3),
                "yawDeg": round(yaw, 3),
                "enterable": enterable,
                "cellX": int(cell_x),
                "cellZ": int(cell_z),
                "area": round(area, 2),
                "footprint": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
            }
        )

    for way in ways.values():
        tags = way.get("tags") or {}
        if "building" not in tags:
            continue
        add_building(f"way/{way['id']}", tags, way_points(way, nodes, origin_lat, origin_lon))

    for rel in osm["elements"]:
        if rel.get("type") != "relation":
            continue
        tags = rel.get("tags") or {}
        if "building" not in tags:
            continue
        add_building(f"relation/{rel['id']}", tags, relation_outer_points(rel, ways, nodes, origin_lat, origin_lon))

    # City-only footprints that OSM missed.
    osm_centroids = [(b["centerX"], b["centerZ"]) for b in buildings]
    for poly in city_polys:
        if poly["objectId"] in used_city:
            continue
        cx, cz = poly["centroid"]
        if any(math.hypot(cx - ox, cz - oz) < 12 for ox, oz in osm_centroids):
            continue
        tags = {"building": "yes"}
        lucode = poly.get("lucode")
        if lucode is not None and 100 <= int(lucode) < 200:
            tags["building"] = "apartments"
        add_building(f"city/{poly['objectId']}", tags, poly["points"])

    # Dedupe near-identical centroids, keep larger area.
    buildings.sort(key=lambda b: -b["area"])
    deduped = []
    for b in buildings:
        if any(math.hypot(b["centerX"] - o["centerX"], b["centerZ"] - o["centerZ"]) < 6 and abs(b["area"] - o["area"]) / max(b["area"], 1) < 0.45 for o in deduped):
            continue
        deduped.append(b)
    buildings = sorted(deduped, key=lambda b: b["id"])
    import sys
    pipeline = Path(__file__).resolve().parent
    if str(pipeline) not in sys.path:
        sys.path.insert(0, str(pipeline))
    from fabio_bot_17_residential.select import tag_buildings as tag_residential
    tag_residential(buildings, "")

    # Fast travel: sidewalk beside the Fremont Street point closest to the district origin.
    if fremont_pts:
        mid = min(fremont_pts, key=lambda p: p[0] * p[0] + p[1] * p[1])
        fx, fz = mid[0] + 10.0, mid[1] - 12.0
    else:
        fx, fz = 12.0, -10.0
    fast = {
        "id": "fremont_taxi_stand",
        "kind": "taxi",
        "name": "Downtown Taxi Stand",
        "x": round(fx, 3),
        "y": 0.15,
        "z": round(fz, 3),
        "yawDeg": 0.0,
    }

    xs = [b["centerX"] for b in buildings] or [0]
    zs = [b["centerZ"] for b in buildings] or [0]
    layout = {
        "districtId": cfg["id"],
        "displayName": cfg["displayName"],
        "units": "meters",
        "gridMeters": grid,
        "cellSizeMeters": cell,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkWidth": cfg["sidewalkWidth"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "originLat": origin_lat,
        "originLon": origin_lon,
        "south": south,
        "west": west,
        "north": north,
        "east": east,
        "minX": round(min(xs) - 40, 3),
        "maxX": round(max(xs) + 40, 3),
        "minZ": round(min(zs) - 40, 3),
        "maxZ": round(max(zs) + 40, 3),
        "attribution": "Building footprints and roads (c) OpenStreetMap contributors, ODbL. Land use enrichment from City of Las Vegas Building Footprints Landuse.",
        "widenHint": "Edit Tools/CityPipeline/districts/fremont.json bounds, then run python3 Tools/CityPipeline/rebuild_district.py --district fremont",
        "fastTravel": fast,
        "roads": roads,
        "buildings": buildings,
    }

    offsets = json.loads((Path(__file__).resolve().parent / "districts" / "offsets.json").read_text())
    offset = offsets["districts"].get(district_id, {"x": 0, "y": 0, "z": 0})
    cells = sorted({(b["cellX"], b["cellZ"]) for b in buildings})
    layout["worldOffset"] = offset
    layout["districtSceneName"] = f"{district_id.capitalize()}_District"
    layout["cells"] = [
        {
            "x": cx,
            "z": cz,
            "sceneName": f"{district_id.capitalize()}_Cell_{cx}_{cz}",
            "minX": cx * cell,
            "maxX": (cx + 1) * cell,
            "minZ": cz * cell,
            "maxZ": (cz + 1) * cell,
        }
        for cx, cz in cells
    ]

    out = ROOT / cfg["layoutPath"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(layout, indent=2) + "\n")
    print(
        f"Layout {district_id}: {len(buildings)} buildings, {len(roads)} roads, "
        f"enterable {sum(1 for b in buildings if b['enterable'])}"
    )
    return out
