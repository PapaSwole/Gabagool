#!/usr/bin/env python3
"""Build the V8 Eastside layout from cached OSM, city, and Microsoft footprints."""

from __future__ import annotations

import csv
import gzip
import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
VEGAS = HERE.parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE / "city"))
sys.path.insert(0, str(HERE))

from classify import classify, parse_height, parody_name, road_width, sidewalk_width  # noqa: E402
import importlib.util as _ilu
_geom_spec = _ilu.spec_from_file_location("vegas_geom", Path(__file__).resolve().parents[1] / "geom.py")
_vegas_geom = _ilu.module_from_spec(_geom_spec)
_geom_spec.loader.exec_module(_vegas_geom)
seed_from_id = _vegas_geom.seed_from_id
from interiors import (  # noqa: E402
    available_footprint,
    can_hold_small_kit,
    category_from_tags,
    door_anchor,
    stable_seed,
)
from region import CACHE, CELL, DATA, Region, cell_of  # noqa: E402

ROAD_KEEP = {
    "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
    "unclassified", "residential", "living_street", "pedestrian", "service", "busway",
    "motorway_link",
}
SKIP_BUILDING = {"roof", "bridge", "carport", "ruins", "construction", "garage", "shed"}
HEROES = (
    ("hard rock", "Hard Fret Hotel", "resort"),
    ("virgin hotel", "Velvet Hotel", "resort"),
    ("sam's town", "Sam's Gulch", "resort"),
    ("sams town", "Sam's Gulch", "resort"),
    ("boulder station", "Boulder Depot", "resort"),
    ("eastside cannery", "East Cannery", "resort"),
    ("arizona charlie", "Arizona Charlie", "resort"),
)
PARODY_EXTRA = {
    "hard rock hotel": "Hard Fret Hotel",
    "hard rock": "Hard Fret Hotel",
    "virgin hotels las vegas": "Velvet Hotel",
    "virgin hotel": "Velvet Hotel",
}


def log(msg: str) -> None:
    print(msg, flush=True)


def ring_pts(coords) -> list[tuple[float, float]]:
    pts = [(float(x), float(z)) for x, z in coords]
    if pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


def poly_from_local(pts: list[tuple[float, float]]) -> Polygon | None:
    if len(pts) < 4:
        return None
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.is_empty or poly.area < 12:
        return None
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.geom_type != "Polygon":
        return None
    return poly


def load_osm(name: str) -> list[dict]:
    path = CACHE / f"osm_{name}.json"
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text()).get("elements") or []


def osm_building_records(region: Region) -> list[dict]:
    frame = region.frame
    out = []
    for el in load_osm("buildings"):
        tags = el.get("tags") or {}
        if (tags.get("building") or "yes") in SKIP_BUILDING:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 4:
            continue
        pts = [frame.to_local(g["lat"], g["lon"]) for g in geom]
        poly = poly_from_local(ring_pts(pts))
        if poly is None:
            continue
        cx, cz = poly.centroid.x, poly.centroid.y
        if not region.contains_xz(cx, cz):
            continue
        if cell_of(cx, cz) in region.skip_cells:
            continue
        out.append({
            "source": "osm",
            "sourceId": f"{el.get('type')}/{el.get('id')}",
            "tags": tags,
            "poly": poly,
            "name": tags.get("name") or "",
        })
    return out


def city_records(region: Region) -> list[dict]:
    path = CACHE / "city_landuse.geojson"
    if not path.exists():
        return []
    frame = region.frame
    data = json.loads(path.read_text())
    out = []
    for feat in data.get("features") or []:
        geom = feat.get("geometry") or {}
        if geom.get("type") != "Polygon":
            continue
        ring = geom["coordinates"][0]
        pts = [frame.to_local(lat, lon) for lon, lat in ring]
        poly = poly_from_local(ring_pts(pts))
        if poly is None:
            continue
        cx, cz = poly.centroid.x, poly.centroid.y
        if not region.contains_xz(cx, cz):
            continue
        if cell_of(cx, cz) in region.skip_cells:
            continue
        props = feat.get("properties") or {}
        out.append({
            "source": "city",
            "sourceId": f"city/{props.get('OBJECTID') or props.get('BLDG_ID') or len(out)}",
            "tags": {},
            "poly": poly,
            "name": props.get("NAME") or props.get("BLDG_NAME") or "",
            "cityHeightFt": props.get("HEIGHT") or props.get("BLDG_HEIGHT") or props.get("height"),
            "cityStories": props.get("STORIES") or props.get("NUM_STORIES"),
            "lucode": props.get("LUCODE") or props.get("lucode"),
        })
    return out


def parse_ms_ring(text: str, frame) -> list[tuple[float, float]] | None:
    raw = (text or "").strip()
    if not raw:
        return None
    if raw.startswith("{"):
        try:
            geom = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if geom.get("type") == "Polygon":
            ring = geom["coordinates"][0]
            return [frame.to_local(lat, lon) for lon, lat in ring]
        return None
    if raw.upper().startswith("POLYGON"):
        body = raw[raw.find("(") + 1 : raw.rfind(")")]
        body = body.replace("(", " ").replace(")", " ")
        pts = []
        for pair in body.split(","):
            bits = pair.split()
            if len(bits) < 2:
                continue
            lon, lat = float(bits[0]), float(bits[1])
            pts.append(frame.to_local(lat, lon))
        return pts
    return None


def ms_records(region: Region) -> list[dict]:
    frame = region.frame
    out = []
    for path in sorted(CACHE.glob("ms_*.csv.gz")):
        with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                geom_txt = row.get("geometry") or row.get("Geometry") or ""
                pts = parse_ms_ring(geom_txt, frame)
                if not pts:
                    continue
                poly = poly_from_local(ring_pts(pts))
                if poly is None:
                    continue
                cx, cz = poly.centroid.x, poly.centroid.y
                if not region.contains_xz(cx, cz):
                    continue
                if cell_of(cx, cz) in region.skip_cells:
                    continue
                out.append({
                    "source": "ms",
                    "sourceId": f"ms/{path.stem}/{len(out)}",
                    "tags": {"building": "yes"},
                    "poly": poly,
                    "name": "",
                    "msHeight": row.get("height") or row.get("Height"),
                })
    return out


def road_records(region: Region) -> list[dict]:
    frame = region.frame
    roads = []
    for el in load_osm("roads"):
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if highway not in ROAD_KEEP:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        pts = [frame.to_local(g["lat"], g["lon"]) for g in geom]
        if not any(region.contains_xz(x, z) for x, z in pts):
            continue
        roads.append({
            "id": f"way/{el.get('id')}",
            "name": tags.get("name") or "",
            "highway": highway,
            "width": road_width(tags),
            "sidewalkWidth": 0.0 if highway == "motorway_link" else sidewalk_width(tags, 3.0),
            "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in pts],
            "line": LineString(pts),
        })
    return roads


def yaw_facing_road(cx: float, cz: float, roads: list[dict]) -> float:
    best_d = 1e18
    qx, qz = cx, cz - 8.0
    found = False
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            if l2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((cx - ax) * dx + (cz - az) * dz) / l2))
            px, pz = ax + t * dx, az + t * dz
            d = (px - cx) ** 2 + (pz - cz) ** 2
            if d < best_d:
                best_d = d
                qx, qz = px, pz
                found = True
    if not found:
        return 0.0
    vx, vz = qx - cx, qz - cz
    return math.degrees(math.atan2(-vx, -vz))


def obb(poly: Polygon, yaw_deg: float) -> tuple[float, float, float, float]:
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    coords = list(poly.exterior.coords)
    us = [p[0] * rx + p[1] * rz for p in coords]
    vs = [p[0] * tx + p[1] * tz for p in coords]
    width = max(4.0, max(us) - min(us))
    depth = max(4.2, max(vs) - min(vs))
    cu = 0.5 * (min(us) + max(us))
    cv = 0.5 * (min(vs) + max(vs))
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    return cx, cz, width, depth


def obb_poly(cx, cz, width, depth, yaw_deg) -> Polygon:
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    hw, hd = width * 0.5, depth * 0.5
    corners = []
    for su, sv in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)):
        corners.append((cx + su * rx + sv * tx, cz + su * rz + sv * tz))
    return Polygon(corners)


def hero_of(name: str):
    key = (name or "").lower()
    for needle, parody, kind in HEROES:
        if needle in key:
            return parody, kind
    return None


RESIDENTIAL_TAGS = {
    "house", "residential", "detached", "semidetached_house", "terrace",
    "bungalow", "apartments", "dormitory",
}
COMMERCIAL_HINTS = {"commercial", "retail", "office", "supermarket", "hotel", "motel", "warehouse", "industrial"}


def east_archetype(tags: dict, rec: dict, archetype: str, height: float) -> str:
    """V8 is mostly houses. Untagged footprints default to homes unless they read as shops."""
    building = (tags.get("building") or "").lower()
    if building in RESIDENTIAL_TAGS:
        return "tower" if height >= 28 else "residential"
    if tags.get("shop") or tags.get("amenity") or tags.get("tourism") or building in COMMERCIAL_HINTS:
        return archetype if archetype != "residential" else "commercial"
    area = float(rec["poly"].area)
    lucode = rec.get("lucode")
    try:
        lucode = int(lucode) if lucode is not None else None
    except (TypeError, ValueError):
        lucode = None
    if lucode is not None and 100 <= lucode < 200:
        return "residential"
    if lucode is not None and 300 <= lucode < 400:
        return "commercial"
    # Microsoft and untagged city footprints: houses are the small, low stock.
    if building in {"", "yes"} and area <= 320 and height <= 9.5:
        return "residential"
    if building in {"", "yes"} and area <= 900 and height <= 12:
        return "residential"
    return archetype


def style_for(building: dict) -> str:
    if building.get("hero"):
        return "resort_hero"
    arch = building["archetype"]
    if arch == "resort":
        return "resort"
    if arch == "tower":
        return "tower"
    if arch == "residential":
        return "apartments" if building.get("height", 0) >= 12 else "desert_ranch"
    if arch == "commercial":
        return "strip_mall"
    if building.get("height", 0) >= 10:
        return "tilt_up"
    return "solid"


def category_key(tags: dict, archetype: str, interior: str | None) -> str:
    if interior == "Bank":
        return "$"
    if interior == "SyndicateBackroom":
        return "!"
    if archetype == "resort" or interior in {"Nightclub", "Bar"}:
        return "N"
    if interior in {"Warehouse", "SupplyHub"} or (tags.get("building") or "") in {"warehouse", "industrial"}:
        return "W"
    if archetype == "residential":
        return "H"
    if interior:
        return "B"
    return "B" if archetype in {"commercial", "tower"} else "P"


def dedup(records: list[dict]) -> list[dict]:
    rank = {"osm": 0, "city": 1, "ms": 2}
    records = sorted(records, key=lambda r: (rank.get(r["source"], 9), -r["poly"].area))
    kept = []
    geoms = []
    tree = None
    for rec in records:
        poly = rec["poly"]
        if tree is not None:
            overlap = False
            for idx in tree.query(poly):
                other = geoms[int(idx)]
                inter = poly.intersection(other).area
                if inter > 0.35 * min(poly.area, other.area):
                    overlap = True
                    break
            if overlap:
                continue
        kept.append(rec)
        geoms.append(poly)
        tree = STRtree(geoms)
    return kept


def clear_roads(buildings: list[dict], roads: list[dict]) -> None:
    buffers = []
    for road in roads:
        if road["highway"] == "motorway_link":
            continue
        buffers.append(road["line"].buffer(road["width"] * 0.5 + 1.6, cap_style=2, join_style=2))
    if not buffers:
        return
    tree = STRtree(buffers)
    for b in buildings:
        poly = obb_poly(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"])
        if not any(poly.intersects(buffers[int(i)]) for i in tree.query(poly)):
            continue
        blocked = True
        for _ in range(8):
            b["depth"] = max(4.2, b["depth"] - 0.8)
            b["width"] = max(4.0, b["width"] - 0.3)
            poly = obb_poly(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"])
            if not any(poly.intersects(buffers[int(i)]) for i in tree.query(poly)):
                blocked = False
                break
        b["roadCleared"] = not blocked
        if blocked:
            b["drop"] = True


def separate_buildings(buildings: list[dict]) -> None:
    live = [b for b in buildings if not b.get("drop")]
    polys = [obb_poly(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"]) for b in live]
    if not polys:
        return
    tree = STRtree(polys)
    for i, b in enumerate(live):
        for idx in tree.query(polys[i]):
            j = int(idx)
            if j <= i:
                continue
            if polys[i].intersection(polys[j]).area <= 0.05:
                continue
            victim = b if b["width"] * b["depth"] <= live[j]["width"] * live[j]["depth"] else live[j]
            victim["width"] = max(4.0, victim["width"] * 0.92)
            victim["depth"] = max(4.2, victim["depth"] * 0.92)


def dressing_for(roads: list[dict], region: Region) -> list[dict]:
    items = []
    n = 0
    for road in roads:
        if road["highway"] not in {"primary", "secondary", "tertiary"}:
            continue
        pts = road["points"]
        dist = 0.0
        next_at = 18.0
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            seg = math.hypot(bx - ax, bz - az)
            if seg < 1:
                continue
            dx, dz = (bx - ax) / seg, (bz - az) / seg
            nx, nz = dz, -dx
            while next_at <= dist + seg:
                t = next_at - dist
                mx, mz = ax + dx * t, az + dz * t
                side = 1.0 if (n % 2 == 0) else -1.0
                off = road["width"] * 0.5 + max(1.6, road["sidewalkWidth"] * 0.55)
                x, z = mx + nx * off * side, mz + nz * off * side
                if region.contains_xz(x, z) and cell_of(x, z) not in region.skip_cells:
                    n += 1
                    cx, cz = cell_of(x, z)
                    items.append({
                        "id": f"palm_{n}",
                        "kind": "palm",
                        "x": round(x, 3),
                        "z": round(z, 3),
                        "yawDeg": round(math.degrees(math.atan2(dx, dz)), 2),
                        "cellX": cx,
                        "cellZ": cz,
                    })
                next_at += 28.0
            dist += seg
    return items


def main() -> None:
    region = Region()
    DATA.mkdir(parents=True, exist_ok=True)
    log("loading roads")
    roads = road_records(region)
    log(f"roads {len(roads)}")
    raw = osm_building_records(region)
    log(f"osm buildings in V8 {len(raw)}")
    raw.extend(city_records(region))
    log(f"plus city {len(raw)}")
    raw.extend(ms_records(region))
    log(f"plus microsoft {len(raw)}")
    kept = dedup(raw)
    log(f"deduped {len(kept)}")

    buildings = []
    for rec in kept:
        tags = rec.get("tags") or {}
        seed = seed_from_id(rec["sourceId"])
        name = rec.get("name") or ""
        hero = hero_of(name)
        stories, height, estimated, source = parse_height(
            tags, rec.get("cityStories"), rec.get("cityHeightFt"), rec.get("msHeight"), "solid", seed
        )
        archetype = classify(tags, rec.get("lucode"), stories, height)
        archetype = east_archetype(tags, rec, archetype, height)
        if hero:
            archetype = "resort"
            name = hero[0]
        cx0, cz0 = rec["poly"].centroid.x, rec["poly"].centroid.y
        yaw = yaw_facing_road(cx0, cz0, roads)
        cx, cz, width, depth = obb(rec["poly"], yaw)
        if rec["poly"].area < 18:
            continue
        interior = category_from_tags(tags)
        if archetype == "resort":
            interior = interior or "Nightclub"
        key = category_key(tags, archetype, interior)
        display = parody_name(name) if name else ""
        for real, fake in PARODY_EXTRA.items():
            if real in (rec.get("name") or "").lower():
                display = fake
        bid = rec["sourceId"].replace("/", "_")
        footprint = [{"x": round(x, 3), "z": round(z, 3)} for x, z in rec["poly"].exterior.coords]
        enterable = archetype in {"commercial", "resort", "tower"} or interior is not None
        if archetype == "residential":
            enterable = False
            key = "H"
        b = {
            "id": bid,
            "stableId": f"vegas.v8.{bid}",
            "source": rec["source"],
            "sourceId": rec["sourceId"],
            "name": display,
            "archetype": archetype,
            "centerX": round(cx, 3),
            "centerZ": round(cz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "height": height,
            "stories": stories,
            "heightEstimated": estimated,
            "heightSource": source,
            "yawDeg": round(yaw, 3),
            "area": round(rec["poly"].area, 2),
            "footprint": footprint,
            "cellX": cell_of(cx, cz)[0],
            "cellZ": cell_of(cx, cz)[1],
            "seed": seed,
            "enterable": bool(enterable and can_hold_small_kit({"footprint": footprint, "height": height})),
            "hero": bool(hero),
            "mapKey": key,
            "leasable": key in {"B", "N", "W", "$", "!", "H"},
            "purchasable": key in {"B", "N", "W", "$", "!", "H"},
            "playableFloors": "ground_lobby" if archetype in {"tower", "resort"} else "ground",
        }
        b["style"] = style_for(b)
        if b["enterable"]:
            if interior is None:
                interior = "Nightclub" if key == "N" else "Retail"
            b["interiorCategory"] = interior
            b["casinoCategoryPending"] = archetype == "resort"
            b["availableFootprint"] = available_footprint(b)
            b["interiorSeed"] = stable_seed(b["stableId"])
            b["doorAnchor"] = door_anchor(b, roads)
        buildings.append(b)

    log(f"buildings before clearance {len(buildings)}")
    clear_roads(buildings, roads)
    buildings = [b for b in buildings if not b.get("drop")]
    separate_buildings(buildings)
    next_index = 10
    for b in buildings:
        if b.get("enterable") or b.get("mapKey") == "H":
            b["businessIndex"] = next_index
            if b.get("mapKey") == "H":
                b["home"] = True
            next_index += 1
    dressing = dressing_for(roads, region)
    cells = {(b["cellX"], b["cellZ"]) for b in buildings}
    cells.update((d["cellX"], d["cellZ"]) for d in dressing)
    for road in roads:
        for p in road["points"]:
            cell = cell_of(p["x"], p["z"])
            if cell not in region.skip_cells and region.contains_xz(p["x"], p["z"]):
                cells.add(cell)
    cells = sorted(cells)

    road_m = 0.0
    junctions = 0
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            road_m += math.hypot(pts[i + 1]["x"] - pts[i]["x"], pts[i + 1]["z"] - pts[i]["z"])
        junctions += max(0, len(pts) - 2)

    by_key = {}
    for b in buildings:
        by_key[b["mapKey"]] = by_key.get(b["mapKey"], 0) + 1
    counts = {
        "buildings": len(buildings),
        "homes": sum(1 for b in buildings if b.get("mapKey") == "H"),
        "enterable": sum(1 for b in buildings if b.get("enterable")),
        "heroes": sum(1 for b in buildings if b.get("hero")),
        "roads": len(roads),
        "roadKm": round(road_m / 1000.0, 3),
        "junctions": junctions,
        "dressing": len(dressing),
        "cells": len(cells),
        "businessIndexMax": next_index - 1,
        "byKey": by_key,
    }
    layout = {
        "region": "V8",
        "owner": "Ricky-bot-8",
        "originLat": region.frame.origin_lat,
        "originLon": region.frame.origin_lon,
        "cellSizeMeters": CELL,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "buildings": buildings,
        "roads": [{k: v for k, v in r.items() if k != "line"} for r in roads],
        "dressing": dressing,
        "cells": [{"x": x, "z": z} for x, z in cells],
        "counts": counts,
    }
    (DATA / "eastside_layout.json").write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    (DATA / "eastside_counts.json").write_text(json.dumps(counts, indent=2) + "\n")
    log(json.dumps(counts))


if __name__ == "__main__":
    main()
