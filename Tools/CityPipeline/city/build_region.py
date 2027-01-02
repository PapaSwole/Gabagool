#!/usr/bin/env python3
"""Build a region layout from clipped OSM and LARIAC footprints."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from shapely.geometry import Point, Polygon, box, shape
from shapely.strtree import STRtree

CITY = Path(__file__).resolve().parent
ROOT = CITY.parents[2]
sys.path.insert(0, str(CITY))
sys.path.insert(0, str(CITY.parent / "vegas"))

from config import load_city, region_feature, region_polygon  # noqa: E402
from interiors import (  # noqa: E402
    available_footprint,
    can_hold_small_kit,
    category_from_key,
    category_from_tags,
    door_anchor,
    is_residential,
    stable_seed,
)
from projection import LocalTangentPlane  # noqa: E402

FEET_TO_M = 0.3048


def landmark_boxes(cfg: dict, proj: LocalTangentPlane, region_id: str):
    manifest = json.loads((ROOT / cfg["poiManifest"]).read_text())
    boxes = []
    for item in manifest.get("landmarkReservations") or []:
        if item.get("region") != region_id:
            continue
        x, z = proj.to_local(item["lat"], item["lon"])
        w = item["footprintMeters"]["width"]
        d = item["footprintMeters"]["depth"]
        boxes.append((item["id"], box(x - w / 2, z - d / 2, x + w / 2, z + d / 2)))
    return boxes


def ring_local(coords, proj):
    pts = []
    for lon, lat in coords:
        pts.append(proj.to_local(lat, lon))
    if pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


def height_m(props: dict) -> float:
    raw = props.get("HEIGHT", props.get("height", props.get("HGT")))
    try:
        feet = float(raw)
    except (TypeError, ValueError):
        return 8.0
    if feet <= 0:
        return 8.0
    return round(feet * FEET_TO_M, 2)


def osm_building_polys(osm: dict, proj: LocalTangentPlane):
    polys = []
    for el in osm.get("elements") or []:
        tags = el.get("tags") or {}
        if not tags.get("building") or el.get("type") != "way":
            continue
        geom = el.get("geometry") or []
        if len(geom) < 4:
            continue
        ring = [proj.to_local(p["lat"], p["lon"]) for p in geom]
        poly = Polygon(ring)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty:
            continue
        polys.append((poly, tags))
    return polys


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="la")
    parser.add_argument("--region", required=True)
    args = parser.parse_args()

    cfg = load_city(args.city)
    feat = region_feature(cfg, args.region)
    data = ROOT / feat["properties"]["dataRoot"]
    lariac = json.loads((data / "lariac_clipped.geojson").read_text())
    osm = json.loads((data / "osm_clipped.json").read_text())
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    poly_ll = region_polygon(cfg, args.region)
    landmarks = landmark_boxes(cfg, proj, args.region)
    landmark_geoms = [g for _, g in landmarks]

    buildings = []
    for i, feat_b in enumerate(lariac.get("features") or []):
        geom = shape(feat_b["geometry"])
        if geom.is_empty:
            continue
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        if geom.geom_type != "Polygon":
            continue
        if not poly_ll.contains(geom.centroid):
            continue
        local = ring_local(list(geom.exterior.coords), proj)
        footprint = Polygon(local)
        if not footprint.is_valid:
            footprint = footprint.buffer(0)
        if footprint.is_empty or footprint.area < 20:
            continue
        if any(footprint.intersects(lg) for lg in landmark_geoms):
            continue
        cx, cz = footprint.centroid.x, footprint.centroid.y
        props = feat_b.get("properties") or {}
        bid = str(props.get("BLD_ID") or props.get("OBJECTID") or i)
        buildings.append(
            {
                "id": f"la.{args.region.lower()}.{bid}",
                "source": "lariac",
                "centerX": round(cx, 3),
                "centerZ": round(cz, 3),
                "height": height_m(props),
                "area": round(footprint.area, 2),
                "footprint": [{"x": round(x, 3), "z": round(z, 3)} for x, z in local],
                "cellX": math.floor(cx / cfg["cellSizeMeters"]),
                "cellZ": math.floor(cz / cfg["cellSizeMeters"]),
            }
        )

    roads = []
    for el in osm.get("elements") or []:
        tags = el.get("tags") or {}
        if not tags.get("highway") or el.get("type") != "way":
            continue
        pts = [proj.to_local(p["lat"], p["lon"]) for p in el.get("geometry") or []]
        if len(pts) < 2:
            continue
        roads.append(
            {
                "id": f"osm.{el.get('id')}",
                "highway": tags.get("highway"),
                "name": tags.get("name"),
                "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in pts],
            }
        )

    # Drop buildings whose footprint covers a road centerline.
    road_lines = []
    for road in roads:
        road_lines.append(shape({"type": "LineString", "coordinates": [(p["x"], p["z"]) for p in road["points"]]}))
    tree = STRtree(road_lines) if road_lines else None
    kept = []
    for b in buildings:
        fp = Polygon([(p["x"], p["z"]) for p in b["footprint"]])
        hit = False
        if tree is not None:
            for idx in tree.query(fp):
                if fp.intersects(road_lines[int(idx)]):
                    hit = True
                    break
        if not hit:
            kept.append(b)

    osm_polys = osm_building_polys(osm, proj)
    osm_tree = STRtree([p for p, _ in osm_polys]) if osm_polys else None
    manifest = json.loads((ROOT / cfg["poiManifest"]).read_text())
    pois = []
    for poi in manifest.get("pois") or []:
        if poi.get("region") != args.region:
            continue
        if poi.get("key") not in {"B", "N", "W", "$", "!"}:
            continue
        px, pz = proj.to_local(poi["lat"], poi["lon"])
        pois.append((px, pz, poi))

    for b in kept:
        tags = {}
        if osm_tree is not None:
            probe = Point(b["centerX"], b["centerZ"])
            for idx in osm_tree.query(probe.buffer(8.0)):
                poly, candidate = osm_polys[int(idx)]
                if poly.buffer(2.0).contains(probe) or poly.distance(probe) < 6.0:
                    tags = candidate
                    break
        category = category_from_tags(tags)
        nearest = None
        nearest_d = 45.0
        for px, pz, poi in pois:
            dist = math.hypot(px - b["centerX"], pz - b["centerZ"])
            if dist < nearest_d:
                nearest_d = dist
                nearest = poi
        if nearest is not None:
            category = category_from_key(nearest["key"], nearest.get("subtitle") or "") or category
        residential = is_residential(tags) and nearest is None
        storefront = (not residential) and category is not None and can_hold_small_kit(b)
        if category is None and can_hold_small_kit(b) and not residential and b["height"] >= 4.0:
            # Untagged shells that can hold a size-S kit still get a Retail slot
            # so the storefront stays enterable. Homes tagged residential do not.
            category = "Retail"
            storefront = True
        b["osmTags"] = {k: tags[k] for k in ("building", "amenity", "shop", "office") if k in tags}
        b["storefront"] = bool(storefront)
        if storefront:
            b["interiorCategory"] = category
            b["interiorSeed"] = stable_seed(b["id"])
            b["availableFootprint"] = available_footprint(b)
            b["doorAnchor"] = door_anchor(b, roads)

    layout = {
        "city": args.city,
        "region": args.region,
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": cfg["cellSizeMeters"],
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "buildings": kept,
        "roads": roads,
        "landmarks": [{"id": lid} for lid, _ in landmarks],
        "load": "up-front",
    }
    (data / "layout.json").write_text(json.dumps(layout))
    print(f"{args.region}: buildings {len(kept)} roads {len(roads)}")


if __name__ == "__main__":
    main()
