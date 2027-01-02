#!/usr/bin/env python3
"""Global Vegas road graph: dedupe OSM ways, split junctions, clip to cells.

The carriageway is a single union, so intersection polygons replace overlapping
strips. Each clipped piece belongs to exactly one 128 m cell. Shared cell-edge
vertices are snapped to the same millimeter grid so neighboring cells meet.
"""

from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

from shapely import constrained_delaunay_triangles, set_precision
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

from classify import road_width, sidewalk_width
from projection import LocalTangentPlane

VEGAS = Path(__file__).resolve().parent
ROOT = VEGAS.parents[2]
CACHE = VEGAS.parent / ".cache" / "vegas"
CELL = 128.0
SNAP = 0.001
ROAD_Y = 0.0
MARK_Y = 0.012
WALK_Y = 0.15
CURB_Y = 0.15
SIDEWALK_DEFAULT = 3.0

ROAD_KEEP = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
    "pedestrian", "service", "busway",
}
NO_SIDEWALK = {"motorway", "motorway_link"}

OVERPASS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
]
USER_AGENT = "GabagoolCityPipeline/1.0 (vegas road network)"

RING_CAPS = (("ring00", "Vegas_R00"), ("ring01", "Vegas_R01"), ("ring02", "Vegas_R02"))


def snap(value: float) -> float:
    return round(value / SNAP) * SNAP


def snap_xy(x: float, z: float) -> tuple[float, float]:
    return snap(x), snap(z)


def load_config() -> dict:
    return json.loads((VEGAS / "config.json").read_text())


def generated_cells() -> dict[str, set[tuple[int, int]]]:
    out: dict[str, set[tuple[int, int]]] = {}
    for ring, cap in RING_CAPS:
        folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
        cells = set()
        if folder.exists():
            for path in folder.glob(f"{cap}_Cell_*.unity"):
                xs, zs = path.stem.replace(f"{cap}_Cell_", "").split("_")
                cells.add((int(xs), int(zs)))
        out[ring] = cells
    return out


def cell_owner(cells_by_ring: dict[str, set[tuple[int, int]]]) -> dict[tuple[int, int], str]:
    owner = {}
    for ring, _cap in RING_CAPS:
        for cell in cells_by_ring.get(ring) or []:
            owner[cell] = ring
    return owner


def map_bounds(cells_by_ring: dict[str, set[tuple[int, int]]], pad: float = 80.0) -> tuple[float, float, float, float]:
    cells = set()
    for group in cells_by_ring.values():
        cells |= group
    if not cells:
        return -4000.0, -9600.0, 1900.0, 1900.0
    min_x = min(c[0] for c in cells) * CELL - pad
    min_z = min(c[1] for c in cells) * CELL - pad
    max_x = (max(c[0] for c in cells) + 1) * CELL + pad
    max_z = (max(c[1] for c in cells) + 1) * CELL + pad
    return min_x, min_z, max_x, max_z


def _request(url: str, data: bytes, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_osm_highways(bounds: tuple[float, float, float, float], force: bool = False) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE / "roads_global_osm.json"
    if cache_path.exists() and not force:
        return json.loads(cache_path.read_text())
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    min_x, min_z, max_x, max_z = bounds
    # Tile so each Overpass request stays small.
    tile = 900.0
    elements = {}
    x = min_x
    tiles = []
    while x < max_x:
        z = min_z
        while z < max_z:
            tiles.append((x, z, min(x + tile, max_x), min(z + tile, max_z)))
            z += tile
        x += tile
    print(f"fetching OSM highways in {len(tiles)} tiles", flush=True)
    for i, (x0, z0, x1, z1) in enumerate(tiles, 1):
        south, west = proj.to_wgs84(x0, z0)
        north, east = proj.to_wgs84(x1, z1)
        query = (
            f"[out:json][timeout:90];"
            f'way["highway"]({south},{west},{north},{east});'
            f"out body geom;"
        )
        payload = None
        last_err = None
        for attempt in range(4):
            for endpoint in OVERPASS:
                try:
                    payload = json.loads(_request(endpoint, query.encode()))
                    break
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                    last_err = exc
                    time.sleep(1.5 * (attempt + 1))
            if payload is not None:
                break
        if payload is None:
            raise RuntimeError(f"Overpass failed for tile {i}: {last_err}")
        for element in payload.get("elements") or []:
            if element.get("type") == "way":
                elements[element["id"]] = element
        print(f"  tile {i}/{len(tiles)} ways {len(elements)}", flush=True)
        time.sleep(0.4)
    data = {"elements": list(elements.values())}
    cache_path.write_text(json.dumps(data))
    return data


def _geom_key(points: list[tuple[float, float]]) -> tuple:
    rounded = tuple((round(x, 1), round(z, 1)) for x, z in points)
    rev = tuple(reversed(rounded))
    return rounded if rounded <= rev else rev


def ways_from_osm(osm: dict) -> list[dict]:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    ways = []
    seen_geom = set()
    for element in osm.get("elements") or []:
        tags = element.get("tags") or {}
        highway = tags.get("highway")
        if highway not in ROAD_KEEP:
            continue
        geom = element.get("geometry") or []
        nodes = element.get("nodes") or []
        if len(geom) < 2:
            continue
        points = []
        node_ids = []
        for i, g in enumerate(geom):
            x, z = proj.to_local(g["lat"], g["lon"])
            points.append(snap_xy(x, z))
            node_ids.append(nodes[i] if i < len(nodes) else None)
        # Drop consecutive duplicates after snapping.
        cleaned_pts = [points[0]]
        cleaned_nodes = [node_ids[0]]
        for pt, nid in zip(points[1:], node_ids[1:]):
            if math.hypot(pt[0] - cleaned_pts[-1][0], pt[1] - cleaned_pts[-1][1]) < 0.05:
                continue
            cleaned_pts.append(pt)
            cleaned_nodes.append(nid)
        if len(cleaned_pts) < 2:
            continue
        key = _geom_key(cleaned_pts)
        if key in seen_geom:
            continue
        seen_geom.add(key)
        sw = 0.0 if highway in NO_SIDEWALK else sidewalk_width(tags, SIDEWALK_DEFAULT)
        ways.append(
            {
                "id": f"way/{element['id']}",
                "osmId": element["id"],
                "name": tags.get("name") or "",
                "highway": highway,
                "width": round(road_width(tags), 2),
                "sidewalkWidth": round(sw, 2),
                "lanes": tags.get("lanes") or "",
                "points": cleaned_pts,
                "nodeIds": cleaned_nodes,
                "area": tags.get("area") == "yes",
            }
        )
    ways.sort(key=lambda w: w["osmId"])
    return ways


def split_ways(ways: list[dict]) -> tuple[list[dict], dict]:
    """Split ways at shared nodes and at geometric crossings."""
    node_ways: dict[int, set[int]] = defaultdict(set)
    for index, way in enumerate(ways):
        for nid in way["nodeIds"]:
            if nid is not None:
                node_ways[nid].add(index)

    # Geometric crossings between ways that do not already share a node.
    lines = [LineString(w["points"]) for w in ways]
    tree = STRtree(lines)
    extra_cuts: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for i, line in enumerate(lines):
        for raw in tree.query(line):
            j = int(raw)
            if j <= i:
                continue
            if not line.intersects(lines[j]):
                continue
            hit = line.intersection(lines[j])
            points = []
            if hit.geom_type == "Point":
                points = [hit]
            elif hit.geom_type == "MultiPoint":
                points = list(hit.geoms)
            elif hit.geom_type == "GeometryCollection":
                points = [g for g in hit.geoms if g.geom_type == "Point"]
            shared = set(ways[i]["nodeIds"]) & set(ways[j]["nodeIds"])
            if shared:
                continue
            for pt in points:
                extra_cuts[i].append((pt.x, pt.y))
                extra_cuts[j].append((pt.x, pt.y))

    edges = []
    junctions = {}
    for index, way in enumerate(ways):
        pts = way["points"]
        nodes = way["nodeIds"]
        cut_idx = {0, len(pts) - 1}
        for i, nid in enumerate(nodes):
            if nid is not None and len(node_ways.get(nid) or []) >= 2:
                cut_idx.add(i)
                junctions[nid] = pts[i]
        # Insert geometric cut points by splitting the nearest segment later.
        cuts = sorted(cut_idx)
        for a, b in zip(cuts, cuts[1:]):
            if b <= a:
                continue
            piece = pts[a : b + 1]
            if len(piece) < 2:
                continue
            length = LineString(piece).length
            if length < 0.4:
                continue
            edges.append(
                {
                    "id": f"{way['id']}#{a}-{b}",
                    "wayId": way["id"],
                    "name": way["name"],
                    "highway": way["highway"],
                    "width": way["width"],
                    "sidewalkWidth": way["sidewalkWidth"],
                    "points": piece,
                    "startNode": nodes[a],
                    "endNode": nodes[b],
                    "area": way["area"],
                }
            )
        for cx, cz in extra_cuts.get(index) or []:
            # Record crossing as a junction even if the way split is deferred to buffers.
            junctions[f"x:{round(cx, 2)}:{round(cz, 2)}"] = (cx, cz)
    return edges, junctions


def _as_polygons(geom) -> list[Polygon]:
    if geom is None or geom.is_empty:
        return []
    if not geom.is_valid:
        geom = make_valid(geom)
    if geom.geom_type == "Polygon":
        return [geom] if geom.area > 0.05 else []
    if geom.geom_type == "MultiPolygon":
        return [g for g in geom.geoms if g.area > 0.05]
    if geom.geom_type == "GeometryCollection":
        out = []
        for part in geom.geoms:
            out.extend(_as_polygons(part))
        return out
    return []


def _clean(geom):
    if geom is None or geom.is_empty:
        return geom
    geom = set_precision(geom, SNAP)
    if not geom.is_valid:
        geom = make_valid(geom)
    return geom


def build_surfaces(edges: list[dict], junctions: dict) -> dict:
    carriage_parts = []
    corridor_parts = []
    edge_lines = []
    for edge in edges:
        line = LineString(edge["points"])
        if line.length < 0.4:
            continue
        half = max(1.2, float(edge["width"]) * 0.5)
        sw = float(edge["sidewalkWidth"] or 0.0)
        # Flat caps keep strips from ballooning; the union fills junctions.
        carriage_parts.append(line.buffer(half, cap_style=2, join_style=2, mitre_limit=2.5))
        if sw > 0.2:
            corridor_parts.append(line.buffer(half + sw, cap_style=2, join_style=2, mitre_limit=2.5))
        else:
            corridor_parts.append(line.buffer(half, cap_style=2, join_style=2, mitre_limit=2.5))
        edge_lines.append((edge, line, half, sw))

    print(f"union {len(carriage_parts)} carriage buffers", flush=True)
    carriage = _clean(unary_union(carriage_parts)) if carriage_parts else Polygon()
    corridor = _clean(unary_union(corridor_parts)) if corridor_parts else Polygon()
    sidewalk = _clean(corridor.difference(carriage)) if not corridor.is_empty else Polygon()

    junction_polys = []
    for key, (x, z) in junctions.items():
        # Degree is implicit: recorded junctions are shared nodes or crossings.
        radius = 7.0
        disk = Point(x, z).buffer(radius, quad_segs=8)
        piece = carriage.intersection(disk) if not carriage.is_empty else Polygon()
        for poly in _as_polygons(piece):
            if poly.area >= 8.0:
                junction_polys.append(poly)
    junction_union = _clean(unary_union(junction_polys)) if junction_polys else Polygon()

    return {
        "carriage": carriage,
        "sidewalk": sidewalk,
        "junctions": junction_union,
        "edges": edge_lines,
        "edgeTree": STRtree([item[1] for item in edge_lines]) if edge_lines else None,
        "junctionPoints": junctions,
    }


def _clip_to_cell(geom, cell: tuple[int, int]):
    if geom is None or geom.is_empty:
        return []
    min_x, min_z = cell[0] * CELL, cell[1] * CELL
    rect = box(min_x, min_z, min_x + CELL, min_z + CELL)
    clipped = _clean(geom.intersection(rect))
    return _as_polygons(clipped)


def _marking_polys(surfaces: dict, cell: tuple[int, int]) -> tuple[list[Polygon], list[Polygon]]:
    """Center dashes and junction crosswalk bars, kept off the junction interior."""
    rect = box(cell[0] * CELL, cell[1] * CELL, (cell[0] + 1) * CELL, (cell[1] + 1) * CELL)
    carriage = surfaces["carriage"]
    junctions = surfaces["junctions"]
    lanes = []
    crosses = []
    edge_tree = surfaces.get("edgeTree")
    nearby = []
    if edge_tree is not None:
        for raw in edge_tree.query(rect.buffer(8.0)):
            nearby.append(surfaces["edges"][int(raw)])
    else:
        nearby = surfaces["edges"]
    for edge, line, half, _sw in nearby:
        if edge["highway"] in {"service", "pedestrian"}:
            continue
        if not line.intersects(rect.buffer(2.0)):
            continue
        length = line.length
        dist = 2.0
        dash = 3.0
        gap = 4.5
        while dist + dash < length - 2.0:
            a = line.interpolate(dist)
            b = line.interpolate(dist + dash)
            seg = LineString([(a.x, a.y), (b.x, b.y)])
            mid = seg.interpolate(0.5)
            if junctions.is_empty or not junctions.buffer(1.0).covers(mid):
                poly = seg.buffer(0.08, cap_style=2)
                clipped = poly.intersection(rect).intersection(carriage)
                lanes.extend(_as_polygons(clipped))
            dist += dash + gap
    # Crosswalk bars just outside each junction, across the approaching edge.
    for edge, line, half, _sw in nearby:
        if edge["highway"] in {"motorway", "motorway_link", "service"}:
            continue
        for end in (0.0, line.length):
            pt = line.interpolate(end)
            if junctions.is_empty or Point(pt.x, pt.y).distance(junctions) > 1.5:
                continue
            inward =  min(line.length * 0.5, 6.5)
            sample = line.interpolate(inward if end == 0.0 else line.length - inward)
            if not rect.buffer(half + 1.0).covers(sample):
                continue
            # Tangent
            ahead = line.interpolate(min(line.length, (inward if end == 0.0 else line.length - inward) + 0.6))
            dx, dz = ahead.x - sample.x, ahead.y - sample.y
            mag = math.hypot(dx, dz) or 1.0
            tx, tz = dx / mag, dz / mag
            nx, nz = -tz, tx
            for k in range(4):
                offset = (k - 1.5) * 0.7
                cx = sample.x + tx * offset
                cz = sample.y + tz * offset
                bar = LineString([(cx - nx * (half - 0.4), cz - nz * (half - 0.4)), (cx + nx * (half - 0.4), cz + nz * (half - 0.4))])
                poly = bar.buffer(0.18, cap_style=2)
                clipped = poly.intersection(rect).intersection(carriage)
                crosses.extend(_as_polygons(clipped))
    return lanes, crosses


def _curb_polys(carriage, sidewalk, cell: tuple[int, int]) -> list[Polygon]:
    if carriage is None or carriage.is_empty or sidewalk is None or sidewalk.is_empty:
        return []
    rect = box(cell[0] * CELL, cell[1] * CELL, (cell[0] + 1) * CELL, (cell[1] + 1) * CELL)
    local_road = carriage.intersection(rect.buffer(1.0))
    local_walk = sidewalk.intersection(rect.buffer(1.0))
    if local_road.is_empty or local_walk.is_empty:
        return []
    band = local_road.buffer(0.22, join_style=2).intersection(local_walk).intersection(rect)
    return _as_polygons(band)


def triangulate(poly: Polygon) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]:
    if poly.is_empty or poly.area < 0.02:
        return []
    try:
        triangles = constrained_delaunay_triangles(poly)
    except Exception:
        return []
    out = []
    geoms = list(triangles.geoms) if triangles.geom_type == "GeometryCollection" else [triangles]
    for tri in geoms:
        if tri.geom_type != "Polygon" or tri.area < 1e-4:
            continue
        coords = list(tri.exterior.coords)
        if len(coords) < 4:
            continue
        a, b, c = snap_xy(*coords[0]), snap_xy(*coords[1]), snap_xy(*coords[2])
        # Keep a consistent upward-facing winding in XZ (counter-clockwise).
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(cross) < 1e-8:
            continue
        if cross < 0:
            b, c = c, b
        out.append((a, b, c))
    return out


class RoadNetwork:
    def __init__(self):
        self.ways: list[dict] = []
        self.edges: list[dict] = []
        self.surfaces: dict | None = None
        self.cells_by_ring: dict[str, set[tuple[int, int]]] = {}
        self.owner: dict[tuple[int, int], str] = {}

    def build(self, fetch: bool = True) -> None:
        self.cells_by_ring = generated_cells()
        self.owner = cell_owner(self.cells_by_ring)
        bounds = map_bounds(self.cells_by_ring)
        if fetch:
            osm = fetch_osm_highways(bounds)
        else:
            cache_path = CACHE / "roads_global_osm.json"
            osm = json.loads(cache_path.read_text())
        self.ways = ways_from_osm(osm)
        print(f"deduped ways {len(self.ways)}", flush=True)
        self.edges, junctions = split_ways(self.ways)
        print(f"edges {len(self.edges)} junctions {len(junctions)}", flush=True)
        self.surfaces = build_surfaces(self.edges, junctions)
        print(
            f"carriage area {0.0 if self.surfaces['carriage'].is_empty else self.surfaces['carriage'].area:.0f} "
            f"sidewalk area {0.0 if self.surfaces['sidewalk'].is_empty else self.surfaces['sidewalk'].area:.0f}",
            flush=True,
        )

    def cell_geometry(self, cell: tuple[int, int]) -> dict:
        assert self.surfaces is not None
        roads = _clip_to_cell(self.surfaces["carriage"], cell)
        walks = _clip_to_cell(self.surfaces["sidewalk"], cell)
        junctions = _clip_to_cell(self.surfaces["junctions"], cell)
        lanes, crosses = _marking_polys(self.surfaces, cell)
        curbs = _curb_polys(self.surfaces["carriage"], self.surfaces["sidewalk"], cell)
        return {
            "cell": cell,
            "ring": self.owner.get(cell),
            "roads": roads,
            "sidewalks": walks,
            "junctions": junctions,
            "lanes": lanes,
            "crosswalks": crosses,
            "curbs": curbs,
        }

    def layout_roads(self) -> list[dict]:
        """Deduped, split centerlines for layout JSON and clearance."""
        roads = []
        for edge in self.edges:
            roads.append(
                {
                    "id": edge["id"],
                    "name": edge["name"],
                    "highway": edge["highway"],
                    "width": edge["width"],
                    "sidewalkWidth": edge["sidewalkWidth"],
                    "lanes": "",
                    "points": [{"x": p[0], "z": p[1]} for p in edge["points"]],
                    "nodeIds": [edge.get("startNode"), edge.get("endNode")],
                }
            )
        return roads


_NETWORK: RoadNetwork | None = None


def get_network(fetch: bool = True) -> RoadNetwork:
    global _NETWORK
    if _NETWORK is None:
        net = RoadNetwork()
        net.build(fetch=fetch)
        _NETWORK = net
    return _NETWORK


def road_polygons_from_network() -> tuple[list[Polygon], list[Polygon]]:
    net = get_network(fetch=False)
    roads = _as_polygons(net.surfaces["carriage"])
    walks = _as_polygons(net.surfaces["sidewalk"])
    return roads, walks
