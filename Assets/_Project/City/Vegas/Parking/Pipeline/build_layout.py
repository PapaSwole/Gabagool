#!/usr/bin/env python3
"""Build a clearance-checked Vegas parking and arrivals layout from OSM."""

from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.validation import make_valid

from georef import CACHE, resolve

ROOT = Path(__file__).resolve().parents[6]
DATA = ROOT / "Assets/_Project/City/Data/vegas/parking"

ROAD_WIDTH = {
    "motorway": 16.0,
    "motorway_link": 10.0,
    "trunk": 14.0,
    "trunk_link": 9.0,
    "primary": 12.0,
    "primary_link": 8.0,
    "secondary": 11.0,
    "secondary_link": 8.0,
    "tertiary": 10.0,
    "tertiary_link": 7.0,
    "unclassified": 8.0,
    "residential": 8.0,
    "living_street": 7.0,
    "service": 5.5,
}

MIN_LOT_AREA = 40.0
ROAD_CLEAR = 0.6
BUILDING_CLEAR = 0.4


def load_osm(name: str) -> dict:
    path = CACHE / f"osm_{name}.json"
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text())


def index_nodes(osm: dict) -> dict:
    return {el["id"]: el for el in osm["elements"] if el["type"] == "node"}


def way_coords(way, nodes, frame):
    pts = []
    for nid in way.get("nodes") or []:
        node = nodes.get(nid)
        if not node:
            return []
        pts.append(frame.to_local(node["lat"], node["lon"]))
    return pts


def as_polygon(pts):
    if len(pts) < 4:
        return None
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    try:
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = make_valid(poly)
        if poly.is_empty:
            return None
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        if poly.geom_type != "Polygon" or poly.area < 8:
            return None
        return poly
    except Exception:
        return None


def relation_polygon(rel, ways, nodes, frame):
    outers = []
    for mem in rel.get("members") or []:
        if mem.get("type") != "way" or mem.get("role") not in ("outer", ""):
            continue
        way = ways.get(mem["ref"])
        if not way:
            continue
        poly = as_polygon(way_coords(way, nodes, frame))
        if poly:
            outers.append(poly)
    if not outers:
        return None
    merged = unary_union(outers)
    if merged.geom_type == "MultiPolygon":
        merged = max(merged.geoms, key=lambda g: g.area)
    return merged if merged.geom_type == "Polygon" else None


def road_width(tags: dict) -> float:
    if "width" in tags:
        try:
            return max(3.5, float(str(tags["width"]).split()[0]))
        except ValueError:
            pass
    lanes = tags.get("lanes")
    if lanes:
        try:
            return max(3.5, float(lanes) * 3.3)
        except ValueError:
            pass
    return ROAD_WIDTH.get(tags.get("highway"), 8.0)


def heading_of(poly: Polygon) -> float:
    rect = poly.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    best = 0.0
    best_len = -1.0
    for i in range(4):
        x1, z1 = coords[i]
        x2, z2 = coords[i + 1]
        length = math.hypot(x2 - x1, z2 - z1)
        if length > best_len:
            best_len = length
            # Unity yaw: 0 = +Z north, 90 = +X east. Heading of local +Z.
            best = math.degrees(math.atan2(x2 - x1, z2 - z1))
    return best


def classify(tags: dict) -> str:
    parking = (tags.get("parking") or "").lower()
    building = (tags.get("building") or "").lower()
    if parking == "underground":
        return "underground"
    if parking in {"street_side", "lane", "on_street", "shoulder"}:
        return "skip"
    if parking in {"multi-storey", "multi-story", "rooftop"} or building == "parking":
        return "garage"
    return "surface"


def levels_of(tags: dict, area: float) -> int:
    for key in ("parking:levels", "building:levels", "levels"):
        if key in tags:
            try:
                return max(3, min(8, int(float(tags[key]))))
            except ValueError:
                pass
    if area > 8000:
        return 6
    if area > 3500:
        return 5
    return 4


def region_of(x, z, regions) -> str:
    pt = Point(x, z)
    for rid, geom in regions:
        if geom.contains(pt) or geom.intersects(pt.buffer(1)):
            return rid
    return "valley"


def load_regions(frame):
    path = CACHE / "vegas_regions.geojson"
    alt = ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson"
    src = alt if alt.exists() else path
    if not src.exists():
        return []
    data = json.loads(src.read_text())
    out = []
    for feat in data.get("features") or []:
        rid = (feat.get("properties") or {}).get("id") or feat.get("id")
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates")
        if not coords:
            continue
        polys = []
        if geom.get("type") == "Polygon":
            rings = [coords]
        elif geom.get("type") == "MultiPolygon":
            rings = coords
        else:
            continue
        for poly in rings:
            ring = [frame.to_local(lat, lon) for lon, lat in poly[0]]
            p = as_polygon(ring)
            if p:
                polys.append(p)
        if polys:
            out.append((rid, unary_union(polys)))
    return out


def largest_polygon(geom):
    if geom.is_empty:
        return None
    if geom.geom_type == "Polygon":
        return geom
    if geom.geom_type == "MultiPolygon":
        return max(geom.geoms, key=lambda g: g.area)
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type == "Polygon"]
        return max(polys, key=lambda g: g.area) if polys else None
    return None


def stall_layout(poly: Polygon, heading: float) -> list[dict]:
    """Place 2.6 x 5.2 m stalls on a local grid clipped to the lot."""
    stalls = []
    minx, minz, maxx, maxz = poly.bounds
    yaw = heading
    # Sample in world axes; cheap and stable.
    stall_w, stall_d = 2.6, 5.2
    aisle = 6.0
    z = minz + 1.2
    row = 0
    while z + stall_d < maxz - 1.0 and len(stalls) < 80:
        x = minx + 1.0
        while x + stall_w < maxx - 1.0 and len(stalls) < 80:
            cx, cz = x + stall_w * 0.5, z + stall_d * 0.5
            footprint = box(x, z, x + stall_w, z + stall_d)
            if poly.contains(footprint.buffer(-0.05)):
                stalls.append(
                    {
                        "x": round(cx, 3),
                        "z": round(cz, 3),
                        "w": stall_w,
                        "d": 0.12,
                        "yaw": 0.0,
                    }
                )
            x += stall_w
        z += stall_d + (aisle if row % 2 == 1 else 0.4)
        row += 1
    return stalls


def nearest_road_edge(poly: Polygon, roads_union):
    if roads_union is None or roads_union.is_empty:
        c = poly.centroid
        return c.x, c.y, 0.0
    # Point on lot boundary closest to roads.
    boundary = poly.exterior
    nearest = None
    best = 1e18
    for dist in [i * 2.0 for i in range(int(boundary.length / 2.0) + 1)]:
        p = boundary.interpolate(dist)
        d = p.distance(roads_union)
        if d < best:
            best = d
            nearest = p
    if nearest is None:
        c = poly.centroid
        return c.x, c.y, 0.0
    # Heading faces the road: from centroid to edge.
    c = poly.centroid
    heading = math.degrees(math.atan2(nearest.x - c.x, nearest.y - c.y))
    return nearest.x, nearest.y, heading


def build() -> dict:
    frame = resolve()
    parking_osm = load_osm("parking")
    buildings_osm = load_osm("buildings")
    roads_osm = load_osm("roads")
    regions = load_regions(frame)

    p_nodes = index_nodes(parking_osm)
    p_ways = {el["id"]: el for el in parking_osm["elements"] if el["type"] == "way"}
    b_nodes = index_nodes(buildings_osm)
    b_ways = {el["id"]: el for el in buildings_osm["elements"] if el["type"] == "way"}
    r_nodes = index_nodes(roads_osm)

    buildings = []
    parking_building_ids = set()
    for way in b_ways.values():
        tags = way.get("tags") or {}
        poly = as_polygon(way_coords(way, b_nodes, frame))
        if not poly:
            continue
        buildings.append((way["id"], tags, poly))
        if (tags.get("building") or "") == "parking" or (tags.get("amenity") or "") == "parking":
            parking_building_ids.add(way["id"])
    for rel in buildings_osm["elements"]:
        if rel["type"] != "relation":
            continue
        tags = rel.get("tags") or {}
        poly = relation_polygon(rel, b_ways, b_nodes, frame)
        if poly:
            buildings.append((rel["id"], tags, poly))

    building_union = unary_union([p.buffer(BUILDING_CLEAR) for _, tags, p in buildings if (tags.get("building") != "parking")])

    road_polys = []
    road_lines = []
    for way in roads_osm["elements"]:
        if way["type"] != "way":
            continue
        tags = way.get("tags") or {}
        pts = way_coords(way, r_nodes, frame)
        if len(pts) < 2:
            continue
        line = LineString(pts)
        road_lines.append((tags, line))
        road_polys.append(line.buffer(road_width(tags) * 0.5 + ROAD_CLEAR, cap_style=2, join_style=2))
    roads_union = unary_union(road_polys) if road_polys else None

    hotels = []
    taxis = []
    roofs = []
    lots = []

    def consider_parking(oid, tags, poly, source):
        kind = classify(tags)
        if kind in {"underground", "skip"}:
            return
        cleared = poly
        if building_union and kind != "garage":
            cleared = largest_polygon(cleared.difference(building_union))
        elif building_union and kind == "garage":
            # Keep the garage footprint; drop only if a non-parking building covers most of it.
            overlap = cleared.intersection(building_union).area
            if overlap > cleared.area * 0.55:
                cleared = largest_polygon(cleared.difference(building_union))
        if cleared is None:
            return
        if roads_union:
            cleared = largest_polygon(cleared.difference(roads_union))
        if cleared is None or cleared.area < MIN_LOT_AREA:
            return
        cx, cz = cleared.centroid.x, cleared.centroid.y
        heading = heading_of(cleared)
        minx, minz, maxx, maxz = cleared.bounds
        lots.append(
            {
                "id": f"park_{source}_{oid}",
                "osm_id": oid,
                "name": tags.get("name") or "",
                "kind": kind,
                "lat": frame.to_wgs84(cx, cz)[0],
                "lon": frame.to_wgs84(cx, cz)[1],
                "x": round(cx, 3),
                "z": round(cz, 3),
                "heading_deg": round(heading, 3),
                "area_m2": round(cleared.area, 2),
                "footprint_m": [round(maxx - minx, 2), round(maxz - minz, 2)],
                "height_m": round(levels_of(tags, cleared.area) * 3.15, 2) if kind == "garage" else 0.08,
                "levels": levels_of(tags, cleared.area) if kind == "garage" else 1,
                "region": region_of(cx, cz, regions),
                "polygon": [[round(x, 3), round(z, 3)] for x, z in cleared.exterior.coords],
                "clear_footprint_xz": [
                    {"x": round(x - cx, 3), "z": round(z - cz, 3)} for x, z in cleared.exterior.coords
                ],
                "stalls": stall_layout(cleared, heading) if kind == "surface" else [],
                "tags": {k: tags[k] for k in tags if k in ("amenity", "parking", "building", "access", "fee", "capacity")},
            }
        )

    for way in parking_osm["elements"]:
        if way["type"] != "way":
            continue
        tags = way.get("tags") or {}
        pts = way_coords(way, p_nodes, frame)
        if tags.get("amenity") == "taxi" or tags.get("highway") == "service" and tags.get("covered") == "yes":
            if tags.get("amenity") == "taxi":
                poly = as_polygon(pts) if pts and pts[0] == pts[-1] else None
                if poly:
                    taxis.append(("way", way["id"], tags, poly))
                elif len(pts) >= 2:
                    taxis.append(("line", way["id"], tags, LineString(pts)))
            elif tags.get("covered") == "yes":
                roofs.append((way["id"], tags, LineString(pts) if len(pts) >= 2 else None))
            continue
        if tags.get("building") == "roof":
            poly = as_polygon(pts)
            if poly:
                roofs.append((way["id"], tags, poly))
            continue
        if tags.get("tourism") == "hotel" or tags.get("amenity") == "casino" or tags.get("building") == "hotel":
            poly = as_polygon(pts)
            if poly:
                hotels.append((way["id"], tags, poly))
            continue
        if tags.get("amenity") == "parking" or tags.get("building") == "parking" or "parking" in tags:
            poly = as_polygon(pts)
            if poly:
                consider_parking(way["id"], tags, poly, "way")

    for rel in parking_osm["elements"]:
        if rel["type"] != "relation":
            continue
        tags = rel.get("tags") or {}
        poly = relation_polygon(rel, p_ways, p_nodes, frame)
        if not poly:
            continue
        if tags.get("tourism") == "hotel" or tags.get("building") == "hotel":
            hotels.append((rel["id"], tags, poly))
        elif tags.get("amenity") == "parking" or tags.get("building") == "parking":
            consider_parking(rel["id"], tags, poly, "rel")

    for node in parking_osm["elements"]:
        if node["type"] != "node":
            continue
        tags = node.get("tags") or {}
        if tags.get("amenity") == "taxi":
            x, z = frame.to_local(node["lat"], node["lon"])
            taxis.append(("node", node["id"], tags, Point(x, z)))

    # Arrivals: porte-cochere + taxi + rideshare on resort/hotel parking edges.
    arrivals = []
    hotel_union = unary_union([p for _, _, p in hotels]) if hotels else None
    poi_path = CACHE / "vegas_poi_manifest.json"
    pois = json.loads(poi_path.read_text()).get("pois") if poi_path.exists() else []
    poi_pts = []
    for poi in pois or []:
        if poi.get("key") == "N":
            x, z = frame.to_local(poi["lat"], poi["lon"])
            poi_pts.append((poi, Point(x, z)))

    used_arrivals = set()
    for lot in lots:
        poly = Polygon(lot["polygon"])
        near_hotel = bool(hotel_union and poly.distance(hotel_union) < 80)
        near_poi = any(poly.distance(pt) < 180 for _, pt in poi_pts)
        if not (near_hotel or near_poi or lot["kind"] == "garage"):
            continue
        ex, ez, heading = nearest_road_edge(poly, roads_union)
        # Sit the canopy inside the lot, 8 m back from the road-facing edge.
        rad = math.radians(heading)
        inward_x = -math.sin(rad)
        inward_z = -math.cos(rad)
        px = ex + inward_x * 10.0
        pz = ez + inward_z * 10.0
        if not poly.buffer(2).contains(Point(px, pz)):
            px, pz = lot["x"], lot["z"]
        canopy = box(px - 9, pz - 6, px + 9, pz + 6)
        if roads_union and canopy.intersects(roads_union):
            continue
        if building_union and canopy.intersects(building_union) and lot["kind"] != "garage":
            continue
        aid = f"arrive_{lot['id']}"
        if aid in used_arrivals:
            continue
        used_arrivals.add(aid)
        lat, lon = frame.to_wgs84(px, pz)
        arrivals.append(
            {
                "id": aid,
                "lot_id": lot["id"],
                "kind": "porte_cochere",
                "lat": lat,
                "lon": lon,
                "x": round(px, 3),
                "z": round(pz, 3),
                "heading_deg": round(heading, 3),
                "footprint_m": [18.0, 12.0],
                "height_m": 6.0,
                "region": lot["region"],
                "clear_footprint_xz": [
                    {"x": -9, "z": -6},
                    {"x": 9, "z": -6},
                    {"x": 9, "z": 6},
                    {"x": -9, "z": 6},
                ],
            }
        )
        # Taxi and rideshare lanes parallel to the frontage, still inside the lot.
        for kind, offset in (("taxi", -5.5), ("rideshare", 5.5)):
            lx = px + math.cos(rad) * offset
            lz = pz - math.sin(rad) * offset
            lane = {
                "id": f"{kind}_{lot['id']}",
                "lot_id": lot["id"],
                "kind": kind,
                "lat": frame.to_wgs84(lx, lz)[0],
                "lon": frame.to_wgs84(lx, lz)[1],
                "x": round(lx, 3),
                "z": round(lz, 3),
                "heading_deg": round(heading, 3),
                "footprint_m": [3.6, 16.0],
                "height_m": 0.08,
                "region": lot["region"],
                "clear_footprint_xz": [
                    {"x": -1.8, "z": -8},
                    {"x": 1.8, "z": -8},
                    {"x": 1.8, "z": 8},
                    {"x": -1.8, "z": 8},
                ],
            }
            lane_box = Point(lx, lz).buffer(2.2)
            if roads_union and lane_box.intersects(roads_union):
                continue
            arrivals.append(lane)

    # OSM taxi stands that survived road clearance.
    for kind, oid, tags, geom in taxis:
        if geom.geom_type == "Point":
            pt = geom
            poly = pt.buffer(6.0)
        elif geom.geom_type == "LineString":
            pt = geom.interpolate(0.5, normalized=True)
            poly = geom.buffer(2.0)
        else:
            pt = geom.centroid
            poly = geom
        if roads_union and pt.buffer(1.5).intersects(roads_union):
            # Keep the stand only if the centroid is off the carriageway.
            if roads_union.contains(pt):
                continue
        lat, lon = frame.to_wgs84(pt.x, pt.y)
        arrivals.append(
            {
                "id": f"taxi_osm_{oid}",
                "lot_id": "",
                "kind": "taxi",
                "lat": lat,
                "lon": lon,
                "x": round(pt.x, 3),
                "z": round(pt.y, 3),
                "heading_deg": 0.0,
                "footprint_m": [3.6, 12.0],
                "height_m": 0.08,
                "region": region_of(pt.x, pt.y, regions),
                "clear_footprint_xz": [
                    {"x": -1.8, "z": -6},
                    {"x": 1.8, "z": -6},
                    {"x": 1.8, "z": 6},
                    {"x": -1.8, "z": 6},
                ],
            }
        )

    layout = {
        "format": "gabagool.vegas.parking.v1",
        "georef": {
            "source": frame.source,
            "path": frame.path,
            "originLat": frame.origin_lat,
            "originLon": frame.origin_lon,
            "axis": "+X east, +Z north, 1 unit = 1 m",
            "projection": "equirectangular local tangent",
        },
        "counts": {
            "lots": len(lots),
            "surface": sum(1 for l in lots if l["kind"] == "surface"),
            "garages": sum(1 for l in lots if l["kind"] == "garage"),
            "arrivals": len(arrivals),
            "porte_cocheres": sum(1 for a in arrivals if a["kind"] == "porte_cochere"),
            "taxi": sum(1 for a in arrivals if a["kind"] == "taxi"),
            "rideshare": sum(1 for a in arrivals if a["kind"] == "rideshare"),
            "buildings_indexed": len(buildings),
            "roads_indexed": len(road_lines),
        },
        "lots": lots,
        "arrivals": arrivals,
    }
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "parking_layout.json").write_text(json.dumps(layout))
    print(json.dumps(layout["counts"], indent=2))
    return layout


if __name__ == "__main__":
    build()
