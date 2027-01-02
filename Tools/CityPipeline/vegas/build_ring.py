#!/usr/bin/env python3
"""Build a compact Ring layout JSON from OSM + city + Microsoft footprints."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from classify import classify, parody_name, parse_height, road_width, sidewalk_width
from fetch_ring import CACHE, load_config, ring_by_id
from geom import centroid, hash_cell, nearest_road, point_in_poly, polygon_area, seed_from_id
from road_buildings import fit_obb_to_facing, mark_area_roads_from_osm_tags, resolve_layout
from projection import LocalTangentPlane
from ring_cells import cell_of, meters_fit, palms_fit, ring_cell_set
from spawn_plaza import build_spawn_plaza, default_spawn_from_plaza

ROOT = Path(__file__).resolve().parents[3]
PIPELINE = Path(__file__).resolve().parents[1]
ROAD_KEEP = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
    "pedestrian", "service", "busway",
}


def way_points(way: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    pts = []
    for g in way.get("geometry") or []:
        pts.append(proj.to_local(g["lat"], g["lon"]))
    return pts


def relation_points(rel: dict, ways: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    if rel.get("geometry"):
        return [(proj.to_local(g["lat"], g["lon"])) for g in rel["geometry"]]
    for member in rel.get("members", []):
        if member.get("type") == "way" and member.get("role") in ("outer", ""):
            way = ways.get(member.get("ref"))
            if way:
                return way_points(way, proj)
            geom = member.get("geometry") or []
            if geom:
                return [proj.to_local(g["lat"], g["lon"]) for g in geom]
    return []


def in_ring(x: float, z: float, ring: dict, proj: LocalTangentPlane, allowed: set[tuple[int, int]] | None = None) -> bool:
    if allowed:
        return cell_of(x, z) in allowed
    lat, lon = proj.to_wgs84(x, z)
    if ring.get("south") is not None and not (ring["south"] <= lat <= ring["north"] and ring["west"] <= lon <= ring["east"]):
        return False
    if ring.get("shape") == "radius":
        return math.hypot(x, z) <= float(ring["radiusMeters"]) + 32.0
    if ring.get("shape") == "annulus":
        r = math.hypot(x, z)
        return float(ring["innerRadiusMeters"]) < r <= float(ring["outerRadiusMeters"]) + 32.0
    if ring.get("shape") in {"cell_grid", "cells"}:
        return True
    return True


def load_city_index(proj: LocalTangentPlane, ring: dict, allowed: set[tuple[int, int]] | None = None) -> tuple[list[dict], dict]:
    path = CACHE / "city_landuse.geojson"
    heights_path = CACHE / "city_downtown_heights.geojson"
    city = []
    height_pts = []
    if heights_path.exists():
        heights = json.loads(heights_path.read_text())
        for feat in heights.get("features", []):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring_ll = geom["coordinates"][0]
            pts = [proj.to_local(lat, lon) for lon, lat in ring_ll]
            cx, cz = centroid(pts)
            if not in_ring(cx, cz, ring, proj, allowed):
                continue
            props = feat.get("properties") or {}
            height_pts.append({"points": pts, "centroid": (cx, cz), "stories": props.get("STORIES"), "height": props.get("HEIGHT"), "lucode": props.get("LUCODE")})
    if path.exists():
        data = json.loads(path.read_text())
        for feat in data.get("features", []):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring_ll = geom["coordinates"][0]
            pts = [proj.to_local(lat, lon) for lon, lat in ring_ll]
            area = polygon_area(pts)
            if area < 12 or area > 40000:
                continue
            cx, cz = centroid(pts)
            if not in_ring(cx, cz, ring, proj, allowed):
                continue
            props = feat.get("properties") or {}
            city.append({
                "objectId": props.get("OBJECTID"),
                "lucode": props.get("LUCODE"),
                "points": pts,
                "centroid": (cx, cz),
                "area": area,
            })
    buckets: dict[tuple[int, int], list] = {}
    for poly in city:
        buckets.setdefault(hash_cell(*poly["centroid"]), []).append(poly)
    h_buckets: dict[tuple[int, int], list] = {}
    for poly in height_pts:
        h_buckets.setdefault(hash_cell(*poly["centroid"]), []).append(poly)
    return city, {"land": buckets, "height": h_buckets}


def nearby(buckets: dict, x: float, z: float) -> list:
    cx, cz = hash_cell(x, z)
    out = []
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            out.extend(buckets.get((cx + dx, cz + dz), []))
    return out


def match_poly(x: float, z: float, buckets: dict) -> dict | None:
    for poly in nearby(buckets, x, z):
        if point_in_poly(x, z, poly["points"]):
            return poly
    best = None
    best_d = 10.0
    for poly in nearby(buckets, x, z):
        d = math.hypot(x - poly["centroid"][0], z - poly["centroid"][1])
        if d < best_d:
            best_d = d
            best = poly
    return best


def load_ms_gap(proj: LocalTangentPlane, ring: dict, allowed: set[tuple[int, int]] | None = None) -> list[dict]:
    import gzip
    out = []
    for path in sorted(CACHE.glob("ms_*.csv.gz")):
        with gzip.open(path, "rt") as fh:
            for line in fh:
                feat = json.loads(line)
                geom = feat.get("geometry") or {}
                if geom.get("type") != "Polygon":
                    continue
                ring_ll = geom["coordinates"][0]
                lon = sum(p[0] for p in ring_ll) / len(ring_ll)
                lat = sum(p[1] for p in ring_ll) / len(ring_ll)
                if not allowed and ring.get("south") is not None and not (ring["south"] <= lat <= ring["north"] and ring["west"] <= lon <= ring["east"]):
                    continue
                pts = [proj.to_local(p[1], p[0]) for p in ring_ll]
                area = polygon_area(pts)
                if area < 18 or area > 40000:
                    continue
                cx, cz = centroid(pts)
                if not in_ring(cx, cz, ring, proj, allowed):
                    continue
                props = feat.get("properties") or {}
                out.append({
                    "id": f"ms/{ring.get('id') or 'ring'}/{path.stem}/{round(cx, 2)}_{round(cz, 2)}_{round(area, 1)}",
                    "points": pts,
                    "centroid": (cx, cz),
                    "area": area,
                    "height": props.get("height"),
                })
    return out


def build_ring(ring_id: str, cells: list[tuple[int, int]] | None = None) -> Path:
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    print(f"{ring_id}: loading GIS", flush=True)
    osm = json.loads((CACHE / f"{ring_id}_osm.json").read_text())
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    cell = float(cfg["cellSizeMeters"])
    sidewalk_default = float(cfg["sidewalkWidthDefault"])
    allowed = set(cells) if cells else ring_cell_set(ring_id)
    if ring_id == "ring00" and not cells:
        # Ring 0 is the original downtown grid. Do not inherit a polluted manifest
        # cell list that accidentally absorbed later-ring coordinates.
        disk = []
        folder = ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells"
        if folder.exists():
            for path in folder.glob("Vegas_R00_Cell_*.unity"):
                xs, zs = path.stem.replace("Vegas_R00_Cell_", "").split("_")
                disk.append((int(xs), int(zs)))
        if disk:
            allowed = set(disk)
    if not allowed and ring_id == "ring00":
        allowed = None

    roads = []
    sidewalks = []
    named_nodes: dict[int, set] = {}
    for way in ways.values():
        tags = way.get("tags") or {}
        highway = tags.get("highway")
        pts = way_points(way, proj)
        if len(pts) < 2:
            continue
        if highway in ROAD_KEEP:
            road = {
                "id": f"way/{way['id']}",
                "name": tags.get("name") or "",
                "highway": highway,
                "width": round(road_width(tags), 2),
                "sidewalkWidth": round(sidewalk_width(tags, sidewalk_default), 2),
                "lanes": tags.get("lanes") or "",
                "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
                "nodeIds": way.get("nodes") or [],
            }
            mark_area_roads_from_osm_tags(road, tags, pts)
            roads.append(road)
            if road["name"]:
                for nid in road["nodeIds"]:
                    named_nodes.setdefault(nid, set()).add(road["name"])
        if highway in {"footway", "path", "pedestrian"} or tags.get("footway") == "sidewalk":
            sidewalks.append({
                "id": f"way/{way['id']}",
                "width": round(sidewalk_width(tags, sidewalk_default), 2),
                "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
            })

    road_geom = [{**r, "points": [(p["x"], p["z"]) for p in r["points"]]} for r in roads]
    city_polys, indexes = load_city_index(proj, ring, allowed)

    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]], extra_height=None):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
        if not in_ring(cx, cz, ring, proj, allowed):
            return
        city_hit = match_poly(cx, cz, indexes["land"])
        height_hit = match_poly(cx, cz, indexes["height"])
        lucode = None
        if city_hit and city_hit.get("lucode") is not None:
            lucode = int(city_hit["lucode"])
            used_city.add(city_hit["objectId"])
        elif height_hit and height_hit.get("lucode") is not None:
            lucode = int(height_hit["lucode"])
        seed = seed_from_id(source_id)
        prelim = classify(tags, lucode, 0, 0)
        if prelim == "skip":
            return
        stories, height, estimated, height_source = parse_height(
            tags,
            None if not height_hit else height_hit.get("stories"),
            None if not height_hit else height_hit.get("height"),
            extra_height,
            prelim if prelim != "solid" else "commercial",
            seed,
        )
        archetype = classify(tags, lucode, stories, height)
        if archetype == "skip":
            return
        road, dist, qx, qz, street_yaw = nearest_road(cx, cz, road_geom)
        to_street_x, to_street_z = qx - cx, qz - cz
        if math.hypot(to_street_x, to_street_z) < 0.05:
            to_street_x, to_street_z = math.sin(street_yaw), math.cos(street_yaw)
        yaw = math.degrees(math.atan2(-to_street_x, -to_street_z))
        # Measure the OBB in the same facing yaw used to place the building.
        # Street-tangent OBBs swap width/depth once the doorway is rotated to the road.
        ocx, ocz, width, depth = fit_obb_to_facing(pts, yaw, cfg["doorWidth"])
        enterable = archetype in {"commercial", "tower", "resort"}
        buildings.append({
            "id": source_id.replace("/", "_"),
            "sourceId": source_id,
            "name": parody_name(tags.get("name")),
            "archetype": archetype,
            "seed": seed,
            "stories": stories,
            "height": height,
            "heightEstimated": estimated,
            "heightSource": height_source,
            "lucode": lucode if lucode is not None else -1,
            "centerX": round(ocx, 3),
            "centerZ": round(ocz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "yawDeg": round(yaw, 3),
            "enterable": enterable,
            "streetFacing": dist < 40.0,
            "cellX": int(math.floor(ocx / cell)),
            "cellZ": int(math.floor(ocz / cell)),
            "area": round(area, 2),
            "source": source_id.split("/")[0],
            "footprint": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in (pts[:-1] if pts and pts[0] == pts[-1] else pts)],
        })

    relation_member_ways = set()
    for rel in osm["elements"]:
        if rel.get("type") != "relation":
            continue
        tags = rel.get("tags") or {}
        if "building" not in tags:
            continue
        for member in rel.get("members") or []:
            if member.get("type") == "way" and member.get("ref") is not None:
                relation_member_ways.add(member.get("ref"))

    for way in ways.values():
        tags = way.get("tags") or {}
        if "building" not in tags:
            continue
        if way["id"] in relation_member_ways:
            continue
        add_building(f"way/{way['id']}", tags, way_points(way, proj))

    for rel in osm["elements"]:
        if rel.get("type") != "relation":
            continue
        tags = rel.get("tags") or {}
        if "building" not in tags:
            continue
        add_building(f"relation/{rel['id']}", tags, relation_points(rel, ways, proj))

    print(f"{ring_id}: OSM buildings {len(buildings)}", flush=True)
    from overlap import source_polygon, polygons_intersect
    from shapely.strtree import STRtree

    def overlaps_existing(shape, polys, tree) -> bool:
        if tree is None or shape.is_empty:
            return False
        for idx in tree.query(shape):
            other = polys[int(idx)]
            if polygons_intersect(shape, other):
                return True
            inter = shape.intersection(other).area
            if inter / max(min(shape.area, other.area), 1.0) >= 0.28:
                return True
        return False

    osm_polys = [source_polygon(b) for b in buildings]
    osm_tree = STRtree(osm_polys) if osm_polys else None
    for poly in city_polys:
        if poly["objectId"] in used_city:
            continue
        city_shape = source_polygon({"footprint": [{"x": p[0], "z": p[1]} for p in poly["points"]], "centerX": poly["centroid"][0], "centerZ": poly["centroid"][1], "width": 4, "depth": 4, "yawDeg": 0})
        if overlaps_existing(city_shape, osm_polys, osm_tree):
            continue
        tags = {"building": "yes"}
        lucode = poly.get("lucode")
        if lucode is not None and 100 <= int(lucode) < 200:
            tags["building"] = "apartments"
        add_building(f"city/{poly['objectId']}", tags, poly["points"])

    have_polys = [source_polygon(b) for b in buildings]
    have_tree = STRtree(have_polys) if have_polys else None
    for poly in load_ms_gap(proj, ring, allowed):
        ms_shape = source_polygon({"footprint": [{"x": p[0], "z": p[1]} for p in poly["points"]], "centerX": poly["centroid"][0], "centerZ": poly["centroid"][1], "width": 4, "depth": 4, "yawDeg": 0})
        if overlaps_existing(ms_shape, have_polys, have_tree):
            continue
        add_building(poly["id"], {"building": "yes"}, poly["points"], extra_height=poly.get("height"))
        if buildings:
            have_polys.append(source_polygon(buildings[-1]))
            have_tree = STRtree(have_polys)

    buildings = sorted(buildings, key=lambda b: b["id"])

    # Fabio-bot-16: tag off-core commercial strip malls without changing gameplay archetype.
    _strip_dir = Path(__file__).resolve().parents[1] / "fabio_bot_16"
    if str(_strip_dir) not in sys.path:
        sys.path.insert(0, str(_strip_dir))
    from select_commercial_strip import tag_buildings as tag_commercial_strip_buildings
    tag_commercial_strip_buildings(buildings, roads)

    node_lookup = {e["id"]: e for e in osm["elements"] if e["type"] == "node"}
    for way in ways.values():
        nodes = way.get("nodes") or []
        geom = way.get("geometry") or []
        for nid, g in zip(nodes, geom):
            if nid not in node_lookup:
                node_lookup[nid] = {"id": nid, "lat": g["lat"], "lon": g["lon"], "tags": {}}
    dressing = []

    def add_dress(kind: str, source_id: str, lat: float, lon: float, extra: dict | None = None):
        x, z = proj.to_local(lat, lon)
        if not in_ring(x, z, ring, proj, allowed):
            return
        item = {
            "id": source_id.replace("/", "_"),
            "kind": kind,
            "x": round(x, 3),
            "z": round(z, 3),
            "yawDeg": 0.0,
            "cellX": int(math.floor(x / cell)),
            "cellZ": int(math.floor(z / cell)),
            "seed": seed_from_id(source_id),
        }
        if extra:
            item.update(extra)
        dressing.append(item)

    for node in node_lookup.values():
        tags = node.get("tags") or {}
        nid = f"node/{node['id']}"
        if tags.get("highway") == "traffic_signals":
            add_dress("traffic_signal", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "stop":
            add_dress("stop_sign", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "crossing" or "crossing" in tags:
            add_dress("crosswalk", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "bus_stop" or tags.get("public_transport") == "platform":
            add_dress("bus_stop", nid, node["lat"], node["lon"], {"name": parody_name(tags.get("name"))})
        elif tags.get("emergency") == "fire_hydrant":
            add_dress("hydrant", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "bench":
            add_dress("bench", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "waste_basket":
            add_dress("trash", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "vending_machine":
            add_dress("newspaper", nid, node["lat"], node["lon"])

    # Intersection street-name signs from shared named-road nodes.
    node_degree: dict[int, int] = {}
    for road in roads:
        for nid in road["nodeIds"]:
            node_degree[nid] = node_degree.get(nid, 0) + 1
    for nid, names in named_nodes.items():
        if node_degree.get(nid, 0) < 2 or len(names) < 2:
            continue
        node = node_lookup.get(nid)
        if not node:
            continue
        add_dress(
            "street_sign",
            f"intersection/{nid}",
            node["lat"],
            node["lon"],
            {"names": sorted(names), "label": " / ".join(sorted(names)[:2])},
        )

    # Procedural dressing along OSM roads when tags are sparse.
    lamp_i = hyd_i = bench_i = trash_i = palm_i = meter_i = news_i = 0
    for road in roads:
        if road["highway"] in {"motorway", "motorway_link", "service"}:
            continue
        pts = [(p["x"], p["z"]) for p in road["points"]]
        walked = 0.0
        next_lamp = 8.0
        next_prop = 14.0
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1:
                continue
            yaw = math.degrees(math.atan2(dx, dz))
            nx, nz = dz / length, -dx / length
            side = road["width"] * 0.5 + road["sidewalkWidth"] * 0.55
            while next_lamp <= walked + length:
                t = (next_lamp - walked) / length
                px, pz = ax + dx * t, az + dz * t
                for sign, suffix in ((1.0, "L"), (-1.0, "R")):
                    lamp_i += 1
                    lx, lz = px + nx * side * sign, pz + nz * side * sign
                    if in_ring(lx, lz, ring, proj, allowed):
                        dressing.append({
                            "id": f"lamp_{lamp_i}_{suffix}",
                            "kind": "street_light",
                            "x": round(lx, 3),
                            "z": round(lz, 3),
                            "yawDeg": round(yaw + (90 if sign > 0 else -90), 3),
                            "cellX": int(math.floor(lx / cell)),
                            "cellZ": int(math.floor(lz / cell)),
                            "seed": lamp_i,
                        })
                next_lamp += 36.0
            while next_prop <= walked + length:
                t = (next_prop - walked) / length
                px, pz = ax + dx * t + nx * side, az + dz * t + nz * side
                if in_ring(px, pz, ring, proj, allowed):
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(px - 1.6, 3), "z": round(pz + 0.4, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if meters_fit(road["highway"]) and seed % 2 == 1:
                        meter_i += 1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(px, 3), "z": round(pz - 1.1, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if palms_fit(road["highway"]) and seed % 4 == 0:
                        palm_i += 1
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(px + nx * 0.8, 3), "z": round(pz + nz * 0.8, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(px + 1.1, 3), "z": round(pz - 0.6, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                next_prop += 48.0
            walked += length

    def marker(spec: dict) -> dict:
        x, z = proj.to_local(spec["lat"], spec["lon"])
        return {
            "id": spec["id"],
            "kind": spec.get("kind", "spawn"),
            "name": spec.get("name", spec["id"]),
            "x": round(x, 3),
            "y": 0.15,
            "z": round(z, 3),
            "yawDeg": 0.0,
        }

    occupied_cells = sorted({(b["cellX"], b["cellZ"]) for b in buildings} | {(d["cellX"], d["cellZ"]) for d in dressing})
    kept = []
    if allowed:
        kept = sorted(allowed)
    else:
        for cx, cz in occupied_cells:
            mx, mz = (cx + 0.5) * cell, (cz + 0.5) * cell
            if in_ring(mx, mz, ring, proj, allowed) or any(b["cellX"] == cx and b["cellZ"] == cz for b in buildings):
                kept.append((cx, cz))

    if ring_id == "ring00":
        import sys
        if str(PIPELINE) not in sys.path:
            sys.path.insert(0, str(PIPELINE))
        from fabio_bot_15_downtown.select import tag_buildings
        tag_buildings(buildings, ring_id)

    import sys
    if str(PIPELINE) not in sys.path:
        sys.path.insert(0, str(PIPELINE))
    from fabio_bot_17_residential.select import tag_buildings as tag_residential
    tag_residential(buildings, ring_id)

    counts = {}
    for b in buildings:
        counts[b["archetype"]] = counts.get(b["archetype"], 0) + 1
    dress_counts = {}
    for d in dressing:
        dress_counts[d["kind"]] = dress_counts.get(d["kind"], 0) + 1

    layout = {
        "ringId": ring_id,
        "displayName": ring["displayName"],
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": cell,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "south": ring["south"],
        "west": ring["west"],
        "north": ring["north"],
        "east": ring["east"],
        "radiusMeters": ring.get("radiusMeters"),
        "buildingCounts": counts,
        "dressingCounts": dress_counts,
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "fastTravel": marker(cfg["fastTravel"]),
        "transitStop": marker(cfg["transitStop"]),
        "spawn": marker(cfg["spawn"]),
        "spawnPlaza": None,
        "cells": [
            {
                "x": cx,
                "z": cz,
                "sceneName": f"Vegas_R{ring['index']:02d}_Cell_{cx}_{cz}",
                "minX": cx * cell,
                "maxX": (cx + 1) * cell,
                "minZ": cz * cell,
                "maxZ": (cz + 1) * cell,
            }
            for cx, cz in kept
        ],
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
    }
    resolve_layout(layout)
    from clearance import apply_clearance
    extra = None
    if ring_id != "ring00":
        ring0_path = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
        if ring0_path.exists():
            extra = json.loads(ring0_path.read_text()).get("buildings") or []
    print(f"{ring_id}: applying clearance to {len(layout['buildings'])} buildings", flush=True)
    layout = apply_clearance(layout, extra_obstacles=extra)
    print(f"{ring_id}: clearance {layout.get('clearanceStats')}", flush=True)
    allowed_cells = {(int(c["x"]), int(c["z"])) for c in layout.get("cells") or []}
    if allowed_cells:
        layout["buildings"] = [b for b in layout["buildings"] if (int(b["cellX"]), int(b["cellZ"])) in allowed_cells]
        layout["dressing"] = [d for d in layout["dressing"] if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in allowed_cells]
        from clearance import refresh_counts
        layout = refresh_counts(layout)
        # Cell filtering can drop a neighbor that was holding a trimmed volume off the sidewalk.
        layout = apply_clearance(layout, extra_obstacles=extra)
        layout["buildings"] = [b for b in layout["buildings"] if (int(b["cellX"]), int(b["cellZ"])) in allowed_cells]
        layout["dressing"] = [d for d in layout["dressing"] if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in allowed_cells]
        layout = refresh_counts(layout)
    buildings = layout["buildings"]
    dressing = layout["dressing"]
    counts = layout["buildingCounts"]
    dress_counts = layout["dressingCounts"]
    if ring_id == "ring00":
        plaza = build_spawn_plaza(layout)
        layout["spawnPlaza"] = plaza
        layout["spawn"] = default_spawn_from_plaza(plaza)
    out = ROOT / "Assets/_Project/City/Data" / f"{ring_id}_layout.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    print(
        f"{ring_id}: {len(buildings)} buildings {counts}, {len(roads)} roads, "
        f"{len(dressing)} dressing {dress_counts}, {len(kept)} cells"
    )
    return out
