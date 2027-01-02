#!/usr/bin/env python3
"""Build non-overlapping Las Vegas valley regions with street-centerline borders.

Land regions V4-V11 partition the existing Vegas valley bbox so Ring 0-2 content
stays on the same origin. FREEWAYS is a network feature owned by the freeway helper.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import LineString, MultiLineString, MultiPolygon, box, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson"
CACHE = Path("/tmp/vegas_work/osm/major_roads.json")

# Same extent as Tools/CityPipeline/vegas/config.json so Ring 0-2 stays aligned.
BBOX = dict(south=36.0, west=-115.38, north=36.34, east=-115.02)

REGIONS = [
    ("V4", "SouthStrip", "South Strip: Russell Road to Tropicana Avenue", "Ricky-bot-4"),
    ("V5", "CenterStrip", "Center Strip: Tropicana Avenue to Spring Mountain Road", "Ricky-bot-5"),
    ("V6", "NorthStrip", "North Strip and Convention Center: Spring Mountain Road to Charleston Boulevard", "Ricky-bot-6"),
    ("V7", "Downtown", "Downtown, Arts District, Symphony Park, and Chinatown west of I-15", "Ricky-bot-7"),
    ("V8", "Eastside", "East side and Paradise: UNLV, Maryland Parkway, Boulder Highway, Sunrise Manor", "Ricky-bot-8"),
    ("V9", "West", "Summerlin, Red Rock, Spring Valley, the Lakes", "Ricky-bot-9"),
    ("V10", "Henderson", "Henderson, Green Valley, Harry Reid airport, south valley", "Ricky-bot-10"),
    ("V11", "NorthLasVegas", "North Las Vegas, Nellis, Aliante", "Ricky-bot-11"),
]


def load_osm():
    return json.loads(CACHE.read_text())["elements"]


def name_has(*parts):
    def pred(tags):
        name = tags.get("name") or ""
        return any(p.lower() in name.lower() for p in parts)
    return pred


def ref_has(*parts):
    def pred(tags):
        ref = tags.get("ref") or ""
        return any(p.lower() in ref.lower() for p in parts)
    return pred


def sample_border(elements, pred, south, west, north, east, axis):
    pts = []
    pad = 0.004
    for el in elements:
        if el.get("type") != "way" or not pred(el.get("tags") or {}):
            continue
        for p in el.get("geometry") or []:
            lon, lat = p["lon"], p["lat"]
            if (west - pad) <= lon <= (east + pad) and (south - pad) <= lat <= (north + pad):
                pts.append((lon, lat))
    if len(pts) < 4:
        raise RuntimeError(f"border missed {south, west, north, east} n={len(pts)}")
    bins = {}
    step = 0.0015
    coords = []
    if axis == "ew":
        for lon, lat in pts:
            bins.setdefault(int(math.floor(lon / step)), []).append(lat)
        for key in sorted(bins):
            vals = sorted(bins[key])
            coords.append(((key + 0.5) * step, vals[len(vals) // 2]))
        if coords[0][0] > coords[-1][0]:
            coords.reverse()
        return coords
    for lon, lat in pts:
        bins.setdefault(int(math.floor(lat / step)), []).append(lon)
    for key in sorted(bins):
        vals = sorted(bins[key])
        coords.append((vals[len(vals) // 2], (key + 0.5) * step))
    if coords[0][1] > coords[-1][1]:
        coords.reverse()
    return coords


def poly_from_ring(coords):
    ring = list(coords)
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    poly = __import__("shapely.geometry", fromlist=["Polygon"]).Polygon(ring)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def split_ew(chain, play, north_of, south, west, north, east):
    pts = chain
    ring = [(west, pts[0][1])] + pts + [(east, pts[-1][1])]
    ring += [(east, north), (west, north)] if north_of else [(east, south), (west, south)]
    return poly_from_ring(ring).intersection(play)


def split_ns(chain, play, east_of, south, west, north, east):
    pts = chain
    ring = [(pts[0][0], south)] + pts + [(pts[-1][0], north)]
    ring += [(east, north), (east, south)] if east_of else [(west, north), (west, south)]
    return poly_from_ring(ring).intersection(play)


def as_polygonal(geom):
    if geom.geom_type == "GeometryCollection":
        parts = [g for g in geom.geoms if g.geom_type in {"Polygon", "MultiPolygon"} and not g.is_empty]
        geom = unary_union(parts) if parts else geom
    if geom.geom_type == "Polygon":
        return geom
    if geom.geom_type == "MultiPolygon":
        return geom
    raise RuntimeError(f"not polygonal: {geom.geom_type}")


def build(elements):
    south, west, north, east = BBOX["south"], BBOX["west"], BBOX["north"], BBOX["east"]
    play = box(west, south, east, north)

    russell = sample_border(elements, name_has("Russell Road"), 36.07, -115.33, 36.10, -115.03, "ew")
    tropicana = sample_border(elements, name_has("Tropicana Avenue"), 36.09, -115.33, 36.11, -115.03, "ew")
    spring = sample_border(elements, name_has("Spring Mountain Road"), 36.12, -115.28, 36.13, -115.16, "ew")
    charleston = sample_border(elements, name_has("Charleston Boulevard"), 36.15, -115.36, 36.17, -115.03, "ew")
    lake_mead = sample_border(elements, name_has("Lake Mead Boulevard"), 36.19, -115.37, 36.21, -115.00, "ew")
    i15 = sample_border(elements, ref_has("I 15"), 36.00, -115.20, 36.22, -115.14, "ns")
    maryland = sample_border(elements, name_has("Maryland Parkway"), 36.00, -115.15, 36.19, -115.12, "ns")
    paradise = sample_border(elements, name_has("Paradise Road"), 36.08, -115.16, 36.15, -115.13, "ns")
    valley_view = sample_border(elements, name_has("Valley View Boulevard"), 36.07, -115.21, 36.11, -115.18, "ns")

    north_of_russell = split_ew(russell, play, True, south, west, north, east)
    south_of_russell = split_ew(russell, play, False, south, west, north, east)
    north_of_trop = split_ew(tropicana, play, True, south, west, north, east)
    south_of_trop = split_ew(tropicana, play, False, south, west, north, east)
    north_of_spring = split_ew(spring, play, True, south, west, north, east)
    south_of_spring = split_ew(spring, play, False, south, west, north, east)
    north_of_charleston = split_ew(charleston, play, True, south, west, north, east)
    south_of_charleston = split_ew(charleston, play, False, south, west, north, east)
    north_of_lake_mead = split_ew(lake_mead, play, True, south, west, north, east)
    south_of_lake_mead = split_ew(lake_mead, play, False, south, west, north, east)
    east_of_i15 = split_ns(i15, play, True, south, west, north, east)
    west_of_i15 = split_ns(i15, play, False, south, west, north, east)
    east_of_maryland = split_ns(maryland, play, True, south, west, north, east)
    west_of_maryland = split_ns(maryland, play, False, south, west, north, east)
    east_of_paradise = split_ns(paradise, play, True, south, west, north, east)
    west_of_paradise = split_ns(paradise, play, False, south, west, north, east)
    east_of_valley_view = split_ns(valley_view, play, True, south, west, north, east)

    # Chinatown pocket: Spring Mountain west of I-15, assigned to Downtown.
    chinatown = box(-115.230, 36.118, -115.175, 36.134).intersection(west_of_i15).intersection(play)

    claimed = None

    def take(geom):
        nonlocal claimed
        geom = as_polygonal(geom if claimed is None else geom.difference(claimed))
        claimed = geom if claimed is None else unary_union([claimed, geom])
        return geom

    # South Strip includes Allegiant west of I-15, out to Valley View, and the
    # Welcome sign just south of Russell Road.
    welcome_band = box(-115.178, 36.0795, -115.168, 36.0855).intersection(play)
    v4 = take(
        north_of_russell.intersection(south_of_trop).intersection(east_of_valley_view).intersection(west_of_paradise)
        .union(welcome_band)
    )
    v5 = take(
        north_of_trop.intersection(south_of_spring).intersection(east_of_i15).intersection(west_of_paradise)
    )
    # North Strip runs to Charleston so the STRAT, just north of Sahara, stays with bot-6.
    v6 = take(
        north_of_spring.intersection(south_of_charleston).intersection(east_of_i15).intersection(west_of_paradise)
    )
    v7 = take(
        north_of_charleston.intersection(south_of_lake_mead).intersection(east_of_i15).intersection(west_of_maryland)
        .union(chinatown)
    )
    v8 = take(
        north_of_russell.intersection(south_of_lake_mead).intersection(east_of_paradise)
    )
    v9 = take(
        north_of_russell.intersection(south_of_lake_mead).intersection(west_of_i15).difference(chinatown)
    )
    # Valley View to I-15 between Russell and Tropicana is South Strip, already claimed.
    v10 = take(south_of_russell)
    v11 = take(north_of_lake_mead)

    polys = {"V4": v4, "V5": v5, "V6": v6, "V7": v7, "V8": v8, "V9": v9, "V10": v10, "V11": v11}
    ids = list(polys)
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            inter = polys[a].intersection(polys[b])
            if inter.area > 1e-10:
                raise RuntimeError(f"overlap {a}/{b} {inter.area}")
    union = unary_union(list(polys.values()))
    gap = play.difference(union)
    if gap.area > 1e-8:
        polys["V10"] = as_polygonal(unary_union([polys["V10"], gap]))
        gap = play.difference(unary_union(list(polys.values())))
    if gap.area > 1e-8:
        raise RuntimeError(f"gap {gap.area}")

    borders = {
        "V4": ["West Russell Road", "West Tropicana Avenue", "South Valley View Boulevard", "Paradise Road", "Welcome sign band south of Russell"],
        "V5": ["West Tropicana Avenue", "Spring Mountain Road", "I-15", "Paradise Road"],
        "V6": ["Spring Mountain Road", "Charleston Boulevard", "I-15", "Paradise Road"],
        "V7": ["Charleston Boulevard", "Lake Mead Boulevard", "I-15", "Maryland Parkway", "Chinatown pocket west of I-15"],
        "V8": ["Paradise Road south of Charleston", "Maryland Parkway north of Charleston", "Russell Road", "Lake Mead Boulevard"],
        "V9": ["I-15", "Russell Road", "Lake Mead Boulevard"],
        "V10": ["Russell Road"],
        "V11": ["Lake Mead Boulevard"],
    }
    meta = {rid: (folder, title, owner) for rid, folder, title, owner in REGIONS}
    features = []
    for rid, geom in polys.items():
        geom = geom.simplify(0.00002, preserve_topology=True)
        folder, title, owner = meta[rid]
        features.append({
            "type": "Feature",
            "properties": {
                "id": rid,
                "folder": folder,
                "displayName": title,
                "owner": owner,
                "kind": "land",
                "buildInsideOnly": True,
                "sharedBorders": borders[rid],
                "sceneRoot": f"Assets/_Project/City/Vegas/{folder}/",
                "dataRoot": f"Assets/_Project/City/Data/vegas/{folder.lower()}/",
                "extendExistingRings": rid in {"V5", "V6", "V7"},
            },
            "geometry": mapping(geom),
        })

    motorways = []
    for el in elements:
        tags = el.get("tags") or {}
        if tags.get("highway") not in {"motorway", "motorway_link"}:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        line = LineString([(p["lon"], p["lat"]) for p in geom]).intersection(play)
        if line.is_empty:
            continue
        if line.geom_type == "LineString":
            motorways.append(line)
        elif line.geom_type == "MultiLineString":
            motorways.extend(list(line.geoms))
    features.append({
        "type": "Feature",
        "properties": {
            "id": "FREEWAYS",
            "folder": "Freeways",
            "displayName": "I-15, US-95, I-11/515, CC-215, Spaghetti Bowl",
            "owner": "Ricky-bot-12",
            "kind": "network",
            "landClaim": False,
            "sceneRoot": "Assets/_Project/City/Vegas/Freeways/",
            "dataRoot": "Assets/_Project/City/Data/vegas/freeways/",
        },
        "geometry": mapping(MultiLineString(motorways)),
    })
    return {
        "type": "FeatureCollection",
        "name": "vegas_regions",
        "crsNote": "WGS84 lon/lat. Origin remains Fremont Street 36.17005, -115.14155.",
        "bbox": BBOX,
        "features": features,
        "notes": [
            "North Strip north border is Charleston Boulevard so the STRAT, which sits just north of Sahara, stays in V6.",
            "South Strip west border is South Valley View Boulevard so Allegiant Stadium stays in V4.",
            "Chinatown on Spring Mountain west of I-15 is a Downtown MultiPolygon part.",
            "Existing Ring 0-2 scenes stay. Helpers extend them; they do not regenerate those cells.",
        ],
    }


def main():
    doc = build(load_osm())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc) + "\n")
    print("wrote", OUT)
    for feat in doc["features"]:
        print(feat["properties"]["id"], feat["geometry"]["type"])


if __name__ == "__main__":
    main()
