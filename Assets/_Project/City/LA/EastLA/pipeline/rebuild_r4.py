#!/usr/bin/env python3
"""Build LA R4 Boyle Heights / East LA / Industrial / Vernon.

Reads cached GIS, clips to the coordinator region polygon when present,
emits combined cell meshes, and writes gameplay tags. Does not edit shared
pipeline code or Assets/_Project/Scripts.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[5]
DATA = ROOT / "Assets/_Project/City/Data/la/r4_eastla"
REGION_DIR = ROOT / "Assets/_Project/City/LA/EastLA"
CACHE_CANDIDATES = [
    Path("/tmp/r4_cache"),
    ROOT / "Tools/CityPipeline/.cache/la/r4",
]
CELL = 128.0
ANCHOR_LAT = 34.0483
ANCHOR_LON = -118.2517
ROAD_CLEAR = 0.45
SIDEWALK = 3.0
BUILDING_GAP = 0.5
MIN_AREA = 18.0

MAT = {
    "asphalt": "7f8a2ac33f50f9fe00c76b37f979fb6a",
    "sidewalk": "834cc327ff0a698e71c7d0bfd9a27236",
    "curb": "7ee495872d5135011d5f842283f44372",
    "stucco": "2b0e6d3163301f54346820b573f76891",
    "plaster": "a3d842f00a7da555615938ee5adc3faf",
    "brick": "27015aa55a71cabb5dadf969331f6912",
    "concrete": "6c6bd8b6257f0954d93b1bf25aae0252",
    "roof": "6ceca8640a76aa66307dd57fee7063d2",
    "metal": "fd9aa3058116b801e88d5114242b8cf3",
    "glass": "09260523a4a30758a387afe4d0b5dfe4",
    "ground": "8cc0c54e9bed0c64104f36ba9aba0c14",
    "lane": "d6bb474300a122f11851d6c7c7494da0",
}

ROAD_WIDTH = {
    "motorway": 22.0, "motorway_link": 10.0, "trunk": 18.0, "trunk_link": 10.0,
    "primary": 16.0, "primary_link": 10.0, "secondary": 14.0, "secondary_link": 9.0,
    "tertiary": 12.0, "tertiary_link": 8.0, "unclassified": 11.0, "residential": 10.0,
    "living_street": 8.0, "service": 6.0, "pedestrian": 8.0,
}
SURFACE_KEEP = set(ROAD_WIDTH) - {"motorway", "trunk"}
FREEWAY = {"motorway", "motorway_link", "trunk", "trunk_link"}

POI_ANCHORS = [
    {"name": "BOYLE HEIGHTS", "category": "home", "lat": 34.0339, "lon": -118.2117},
    {"name": "EAST LA", "category": "business", "lat": 34.0239, "lon": -118.1720},
    {"name": "EASTSIDE AUTO SHOP", "category": "syndicate", "lat": 34.0210, "lon": -118.1680},
    {"name": "INDUSTRIAL CORRIDOR", "category": "warehouse", "lat": 34.0080, "lon": -118.2200},
]


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


M_LAT, M_LON = meters_per_degree(ANCHOR_LAT)


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ANCHOR_LON) * M_LON, (lat - ANCHOR_LAT) * M_LAT


def cache_dir() -> Path:
    for path in CACHE_CANDIDATES:
        if (path / "r4_osm_roads.json").exists() or (path / "r4_lariac.geojson").exists():
            return path
    raise FileNotFoundError("R4 GIS cache missing")


def load_json(path: Path):
    return json.loads(path.read_text())


def write_meta(rel: str, kind: str = "folder") -> None:
    path = ROOT / (rel + ".meta")
    if path.exists():
        return
    guid = guid_for(rel)
    if kind == "folder":
        path.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "text":
        path.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextScriptImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "scene":
        path.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def write_model_meta(rel: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "ModelImporter:\n"
        "  serializedVersion: 22200\n"
        "  materials:\n"
        "    materialImportMode: 0\n"
        "  meshes:\n"
        "    globalScale: 1\n"
        "    meshCompression: 1\n"
        "    addColliders: 0\n"
        "    useFileUnits: 1\n"
        "    isReadable: 1\n"
        "  tangentSpace:\n"
        "    normalSmoothAngle: 60\n"
    )
    return guid


def region_polygon():
    geo = ROOT / "Assets/_Project/City/Data/la/la_regions.geojson"
    if geo.exists():
        data = load_json(geo)
        for feat in data.get("features") or []:
            props = feat.get("properties") or {}
            rid = str(props.get("id") or props.get("region") or props.get("name") or "").lower()
            if rid in {"r4", "r4_eastla", "eastla", "boyle heights"} or "boyle" in rid or "east la" in rid or "r4" in rid:
                geom = shape(feat["geometry"])
                return geom, "coordinator"
    prov = load_json(DATA / "r4_region_provisional.json")
    ring = [(lon, lat) for lon, lat in prov["polygonWgs84"]]
    return Polygon(ring), "provisional"


def project_geom(geom):
    def _proj(coords):
        out = []
        for lon, lat, *rest in coords:
            x, z = to_local(lat, lon)
            out.append((x, z))
        return out

    if geom.geom_type == "Polygon":
        return Polygon(_proj(geom.exterior.coords), [_proj(r.coords) for r in geom.interiors])
    if geom.geom_type == "MultiPolygon":
        return MultiPolygon([project_geom(g) for g in geom.geoms])
    if geom.geom_type == "LineString":
        return LineString(_proj(geom.coords))
    if geom.geom_type == "MultiLineString":
        return [LineString(_proj(g.coords)) for g in geom.geoms]
    return geom


def as_polygons(geom):
    if geom is None or geom.is_empty:
        return []
    geom = make_valid(geom)
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type == "MultiPolygon":
        return [g for g in geom.geoms if not g.is_empty]
    if geom.geom_type == "GeometryCollection":
        out = []
        for g in geom.geoms:
            out.extend(as_polygons(g))
        return out
    return []


def osm_way_line(el) -> LineString | None:
    geom = el.get("geometry") or []
    if len(geom) < 2:
        return None
    coords = [to_local(p["lat"], p["lon"]) for p in geom]
    try:
        line = LineString(coords)
    except Exception:
        return None
    if line.length < 1.0:
        return None
    return line


def load_region_local():
    poly_wgs, source = region_polygon()
    local = project_geom(poly_wgs)
    local = make_valid(local)
    return local, source, poly_wgs


def load_roads(cache: Path, region):
    raw = load_json(cache / "r4_osm_roads.json")
    surface = []
    freeway_centerlines = []
    junctions = defaultdict(int)
    road_km = 0.0
    for el in raw.get("elements") or []:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if not highway:
            continue
        line = osm_way_line(el)
        if line is None:
            continue
        clipped = line.intersection(region)
        if clipped.is_empty:
            continue
        parts = []
        if clipped.geom_type == "LineString":
            parts = [clipped]
        elif clipped.geom_type == "MultiLineString":
            parts = list(clipped.geoms)
        for part in parts:
            if part.length < 1.0:
                continue
            if highway in FREEWAY and tags.get("bridge") in {"yes", "true", "1"}:
                freeway_centerlines.append({"highway": highway, "name": tags.get("name"), "length": part.length})
                continue
            if highway not in SURFACE_KEEP and highway not in FREEWAY:
                continue
            if highway in {"motorway", "trunk"} and tags.get("bridge") != "yes":
                # Grade-separated decks belong to the freeway helper; keep at-grade connectors only as ramps.
                if highway == "motorway":
                    freeway_centerlines.append({"highway": highway, "name": tags.get("name"), "length": part.length})
                    continue
            width = ROAD_WIDTH.get(highway, 10.0)
            if tags.get("lanes"):
                try:
                    width = max(width, float(str(tags["lanes"]).split(";")[0]) * 3.5)
                except ValueError:
                    pass
            surface.append({
                "line": part,
                "width": width,
                "highway": highway,
                "name": tags.get("name") or "",
                "bridge": tags.get("bridge") == "yes",
            })
            road_km += part.length / 1000.0
            nodes = el.get("nodes") or []
            if nodes:
                junctions[nodes[0]] += 1
                junctions[nodes[-1]] += 1
    junction_count = sum(1 for n, c in junctions.items() if c >= 3)
    return surface, freeway_centerlines, road_km, junction_count


def road_polygons(roads):
    lanes = []
    walks = []
    for road in roads:
        lane = road["line"].buffer(road["width"] * 0.5, cap_style=2, join_style=2)
        walk = road["line"].buffer(road["width"] * 0.5 + SIDEWALK, cap_style=2, join_style=2)
        lanes.append(lane)
        walks.append(walk)
    lane_u = unary_union(lanes) if lanes else Polygon()
    walk_u = unary_union(walks) if walks else Polygon()
    sidewalk_u = walk_u.difference(lane_u) if not walk_u.is_empty else Polygon()
    return lane_u, sidewalk_u, walk_u


def lariac_height_m(props: dict) -> float:
    raw = props.get("HEIGHT")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return 6.5
    # LA County LARIAC HEIGHT is feet.
    if value > 8.0:
        return max(3.2, value * 0.3048)
    return max(3.2, value)


def load_buildings(cache: Path, region, walk_u, osm_pois):
    buildings = []
    lariac_path = cache / "r4_lariac.geojson"
    if lariac_path.exists():
        feats = load_json(lariac_path).get("features") or []
        for i, feat in enumerate(feats):
            geom = feat.get("geometry")
            if not geom:
                continue
            try:
                poly = shape(geom)
            except Exception:
                continue
            if poly.is_empty:
                continue
            local = project_geom(poly)
            local = make_valid(local)
            if local.is_empty or not local.intersects(region):
                continue
            clipped = local.intersection(region)
            for part in as_polygons(clipped):
                if part.area < MIN_AREA:
                    continue
                buildings.append({
                    "id": f"lariac_{(feat.get('properties') or {}).get('BLD_ID') or i}",
                    "poly": part,
                    "height": lariac_height_m(feat.get("properties") or {}),
                    "source": "lariac",
                    "tags": {},
                })
    if not buildings:
        osm_path = cache / "r4_osm_buildings.json"
        if osm_path.exists():
            for el in load_json(osm_path).get("elements") or []:
                line = osm_way_line(el)
                if line is None or not line.is_ring:
                    geom = el.get("geometry") or []
                    if len(geom) < 4:
                        continue
                    coords = [to_local(p["lat"], p["lon"]) for p in geom]
                    if coords[0] != coords[-1]:
                        coords.append(coords[0])
                    try:
                        poly = Polygon(coords)
                    except Exception:
                        continue
                else:
                    poly = Polygon(line.coords)
                poly = make_valid(poly)
                if poly.is_empty or not poly.intersects(region):
                    continue
                tags = el.get("tags") or {}
                height = 6.5
                if tags.get("height"):
                    try:
                        height = float(str(tags["height"]).replace("m", "").strip())
                    except ValueError:
                        pass
                elif tags.get("building:levels"):
                    try:
                        height = float(str(tags["building:levels"]).split(";")[0]) * 3.2
                    except ValueError:
                        pass
                for part in as_polygons(poly.intersection(region)):
                    if part.area < MIN_AREA:
                        continue
                    buildings.append({
                        "id": f"osm_{el.get('id')}",
                        "poly": part,
                        "height": max(3.2, height),
                        "source": "osm",
                        "tags": tags,
                    })
    # Clear roads / sidewalks.
    keep_out = walk_u.buffer(ROAD_CLEAR) if not walk_u.is_empty else Polygon()
    cleared = []
    for b in buildings:
        poly = b["poly"]
        if not keep_out.is_empty:
            poly = poly.difference(keep_out)
        for part in as_polygons(poly):
            if part.area < MIN_AREA:
                continue
            nb = dict(b)
            nb["poly"] = part
            cleared.append(nb)
    # Resolve building-building overlaps: keep larger.
    cleared.sort(key=lambda b: b["poly"].area, reverse=True)
    kept = []
    tree_geoms = []
    for b in cleared:
        poly = b["poly"]
        if tree_geoms:
            tree = STRtree(tree_geoms)
            hits = tree.query(poly)
            for idx in hits:
                other = tree_geoms[int(idx)]
                if poly.intersects(other) and poly.intersection(other).area > 0.05:
                    poly = poly.difference(other.buffer(BUILDING_GAP))
            parts = as_polygons(poly)
            if not parts:
                continue
            poly = max(parts, key=lambda p: p.area)
            if poly.area < MIN_AREA:
                continue
        b = dict(b)
        b["poly"] = poly
        kept.append(b)
        tree_geoms.append(poly)
    return kept


def district_for(x: float, z: float) -> str:
    lat = ANCHOR_LAT + z / M_LAT
    lon = ANCHOR_LON + x / M_LON
    if lat < 34.012 and lon < -118.200:
        return "vernon"
    if lon < -118.200 and lat < 34.030:
        return "industrial"
    if lon >= -118.185:
        return "eastLA"
    return "boyleHeights"


def categorize(building, pois) -> str:
    tags = building.get("tags") or {}
    amenity = tags.get("amenity") or ""
    shop = tags.get("shop") or ""
    building_tag = tags.get("building") or ""
    cx, cz = building["poly"].centroid.x, building["poly"].centroid.y
    # Named map POIs win nearby buildings.
    for poi in POI_ANCHORS:
        px, pz = to_local(poi["lat"], poi["lon"])
        if (cx - px) ** 2 + (cz - pz) ** 2 <= 90.0 ** 2:
            if poi["category"] == "home" and building["poly"].area < 400:
                return "home"
            if poi["category"] != "home":
                return poi["category"]
    if amenity == "bank":
        return "bank"
    if amenity in {"nightclub", "bar", "cinema", "theatre"}:
        return "nightlife"
    if building_tag in {"warehouse", "industrial"} or tags.get("industrial"):
        return "warehouse"
    if shop or amenity in {"restaurant", "cafe", "fast_food", "marketplace", "fuel"} or building_tag in {"commercial", "retail", "supermarket"}:
        return "business"
    if building_tag in {"house", "residential", "apartments", "detached", "terrace"}:
        return "home"
    district = district_for(cx, cz)
    if district in {"industrial", "vernon"}:
        return "warehouse" if building["poly"].area >= 280 else "business"
    if district == "eastLA":
        return "business" if building["poly"].area >= 160 else "home"
    if building["height"] >= 14 or building["poly"].area >= 350:
        return "business"
    return "home"


def wall_slot(category: str, district: str) -> str:
    if category == "warehouse":
        return "concrete"
    if category in {"business", "nightlife", "bank", "syndicate"}:
        return "stucco" if district != "industrial" else "brick"
    if district == "boyleHeights":
        return "plaster"
    return "stucco"


class MeshBuf:
    def __init__(self):
        self.groups = defaultdict(lambda: {"v": [], "n": [], "uv": [], "f": []})

    def add_tri(self, mat, p0, p1, p2, n, uv0, uv1, uv2):
        g = self.groups[mat]
        base = len(g["v"])
        for p, uv in ((p0, uv0), (p1, uv1), (p2, uv2)):
            g["v"].append(p)
            g["n"].append(n)
            g["uv"].append(uv)
        g["f"].append((base, base + 1, base + 2))

    def add_quad(self, mat, p0, p1, p2, p3, n, uv_scale=2.0):
        self.add_tri(mat, p0, p1, p2, n, (0, 0), (uv_scale, 0), (uv_scale, uv_scale))
        self.add_tri(mat, p0, p2, p3, n, (0, 0), (uv_scale, uv_scale), (0, uv_scale))

    def tri_count(self) -> int:
        return sum(len(g["f"]) for g in self.groups.values())

    def write_obj(self, rel: str) -> str:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# Gabagool LA R4 mesh, 1 unit = 1 meter, Y-up\n"]
        v_off = 1
        for mat, g in self.groups.items():
            if not g["f"]:
                continue
            lines.append(f"g {mat}\n")
            lines.append(f"usemtl {mat}\n")
            for v in g["v"]:
                lines.append(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            for uv in g["uv"]:
                lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}\n")
            for n in g["n"]:
                lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for a, b, c in g["f"]:
                ia, ib, ic = v_off + a, v_off + b, v_off + c
                lines.append(f"f {ia}/{ia}/{ia} {ib}/{ib}/{ib} {ic}/{ic}/{ic}\n")
            v_off += len(g["v"])
        path.write_text("".join(lines))
        return write_model_meta(rel)


def extrude_building(mesh: MeshBuf, poly: Polygon, height: float, wall: str, lod: int, origin):
    ox, oz = origin
    coords = list(poly.exterior.coords)
    if len(coords) < 4:
        return
    if lod >= 2 and len(coords) > 8:
        poly = poly.simplify(1.2, preserve_topology=True)
        coords = list(poly.exterior.coords)
    h = height if lod == 0 else (height * 0.98 if lod == 1 else max(3.0, height * 0.9))
    # walls
    for i in range(len(coords) - 1):
        x0, z0 = coords[i]
        x1, z1 = coords[i + 1]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) or 1.0
        nx, nz = dz / length, -dx / length
        p0 = (x0 - ox, 0.0, z0 - oz)
        p1 = (x1 - ox, 0.0, z1 - oz)
        p2 = (x1 - ox, h, z1 - oz)
        p3 = (x0 - ox, h, z0 - oz)
        mesh.add_quad(wall, p0, p1, p2, p3, (nx, 0.0, nz), uv_scale=max(1.0, length / 4.0))
        if lod == 0 and h > 4.0:
            # simple glass band
            gy0, gy1 = 1.1, min(h - 0.4, 2.6)
            q0 = (x0 - ox, gy0, z0 - oz)
            q1 = (x1 - ox, gy0, z1 - oz)
            q2 = (x1 - ox, gy1, z1 - oz)
            q3 = (x0 - ox, gy1, z0 - oz)
            mesh.add_quad("glass", q0, q1, q2, q3, (nx, 0.0, nz), uv_scale=1.0)
    # roof
    try:
        roof = poly.simplify(0.8 if lod else 0.2, preserve_topology=True)
        tris = list(roof.buffer(0).exterior.coords)
    except Exception:
        tris = coords
    if len(tris) >= 4:
        cx, cz = poly.centroid.x, poly.centroid.y
        for i in range(len(tris) - 1):
            x0, z0 = tris[i]
            x1, z1 = tris[i + 1]
            mesh.add_tri(
                "roof" if lod < 2 else wall,
                (cx - ox, h, cz - oz),
                (x0 - ox, h, z0 - oz),
                (x1 - ox, h, z1 - oz),
                (0, 1, 0),
                (0.5, 0.5),
                (0, 0),
                (1, 0),
            )


def fill_polygon(mesh: MeshBuf, geom, y: float, mat: str, origin):
    ox, oz = origin
    for poly in as_polygons(geom):
        if poly.area < 0.4:
            continue
        simple = poly.simplify(0.35, preserve_topology=True)
        coords = list(simple.exterior.coords)
        if len(coords) < 4:
            continue
        cx, cz = simple.centroid.x, simple.centroid.y
        for i in range(len(coords) - 1):
            x0, z0 = coords[i]
            x1, z1 = coords[i + 1]
            mesh.add_tri(
                mat,
                (cx - ox, y, cz - oz),
                (x0 - ox, y, z0 - oz),
                (x1 - ox, y, z1 - oz),
                (0, 1, 0),
                (cx / 8.0, cz / 8.0),
                (x0 / 8.0, z0 / 8.0),
                (x1 / 8.0, z1 / 8.0),
            )


def cell_of(x: float, z: float) -> tuple[int, int]:
    return math.floor(x / CELL), math.floor(z / CELL)


def scene_yaml(cell_name: str, objects: list[dict]) -> str:
    lines = [
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n",
        "--- !u!29 &1\nOcclusionCullingSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_OcclusionBakeSettings:\n    smallestOccluder: 5\n    smallestHole: 0.25\n    backfaceThreshold: 100\n  m_SceneGUID: 00000000000000000000000000000000\n  m_OcclusionCullingData: {fileID: 0}\n",
        "--- !u!104 &2\nRenderSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 10\n  m_Fog: 0\n  m_AmbientMode: 0\n  m_SkyboxMaterial: {fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}\n",
        "--- !u!157 &3\nLightmapSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 12\n  m_GISettings:\n    serializedVersion: 2\n    m_EnableBakedLightmaps: 0\n    m_EnableRealtimeLightmaps: 0\n",
        "--- !u!196 &4\nNavMeshSettings:\n  serializedVersion: 2\n  m_ObjectHideFlags: 0\n  m_BuildSettings:\n    serializedVersion: 3\n    agentTypeID: 0\n    agentRadius: 0.5\n    agentHeight: 2\n    agentSlope: 45\n    agentClimb: 0.4\n  m_NavMeshData: {fileID: 0}\n",
    ]
    roots = []
    fid = 1000
    parent_go = fid
    parent_tr = fid + 1
    fid += 2
    child_trs = []
    lines.append(
        f"--- !u!1 &{parent_go}\nGameObject:\n  m_ObjectHideFlags: 0\n  serializedVersion: 6\n  m_Component:\n  - component: {{fileID: {parent_tr}}}\n  m_Layer: 0\n  m_Name: {cell_name}\n  m_TagString: Untagged\n  m_IsActive: 1\n"
    )
    # children later
    child_blocks = []
    for obj in objects:
        go, tr, mf, mr = fid, fid + 1, fid + 2, fid + 3
        fid += 4
        child_trs.append(tr)
        mats = "".join(f"  - {{fileID: 2100000, guid: {MAT[m]}, type: 2}}\n" for m in obj["mats"])
        child_blocks.append(
            f"--- !u!1 &{go}\nGameObject:\n  m_ObjectHideFlags: 0\n  serializedVersion: 6\n  m_Component:\n  - component: {{fileID: {tr}}}\n  - component: {{fileID: {mf}}}\n  - component: {{fileID: {mr}}}\n  m_Layer: 0\n  m_Name: {obj['name']}\n  m_TagString: Untagged\n  m_StaticEditorFlags: 127\n  m_IsActive: 1\n"
            f"--- !u!4 &{tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n  m_LocalPosition: {{x: {obj['x']:.3f}, y: 0, z: {obj['z']:.3f}}}\n  m_LocalScale: {{x: 1, y: 1, z: 1}}\n  m_Children: []\n  m_Father: {{fileID: {parent_tr}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_GameObject: {{fileID: {go}}}\n  m_Mesh: {{fileID: 4300000, guid: {obj['guid']}, type: 3}}\n"
            f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_Materials:\n{mats}  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n"
        )
    children = "".join(f"  - {{fileID: {tr}}}\n" for tr in child_trs) or "  []\n"
    if child_trs:
        children_block = "  m_Children:\n" + "".join(f"  - {{fileID: {tr}}}\n" for tr in child_trs)
    else:
        children_block = "  m_Children: []\n"
    lines.append(
        f"--- !u!4 &{parent_tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_GameObject: {{fileID: {parent_go}}}\n  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n  m_LocalPosition: {{x: 0, y: 0, z: 0}}\n  m_LocalScale: {{x: 1, y: 1, z: 1}}\n{children_block}  m_Father: {{fileID: 0}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
    )
    lines.extend(child_blocks)
    lines.append(f"--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n  - {{fileID: {parent_tr}}}\n")
    return "".join(lines)


def copy_cache_into_repo(cache: Path) -> None:
    dest = ROOT / "Tools/CityPipeline/.cache/la/r4"
    dest.mkdir(parents=True, exist_ok=True)
    for name in [
        "r4_osm_roads.json", "r4_osm_landuse.json", "r4_osm_pois.json",
        "r4_osm_buildings.json", "r4_osm.json", "r4_lariac.geojson",
        "r4_lariac_source.txt", "r4_bbox.json",
    ]:
        src = cache / name
        if src.exists():
            shutil.copy2(src, dest / name)


def main() -> int:
    cache = cache_dir()
    copy_cache_into_repo(cache)
    region, region_source, region_wgs = load_region_local()
    print(f"Region source: {region_source} area_m2={region.area:.0f}")
    roads, freeway, road_km, junctions = load_roads(cache, region)
    print(f"Surface roads: {len(roads)} km={road_km:.2f} junctions={junctions}")
    lane_u, sidewalk_u, walk_u = road_polygons(roads)
    pois = []
    poi_path = cache / "r4_osm_pois.json"
    if poi_path.exists():
        pois = load_json(poi_path).get("elements") or []
    buildings = load_buildings(cache, region, walk_u, pois)
    print(f"Buildings after clearance: {len(buildings)}")

    tagged = []
    counts = defaultdict(int)
    for b in buildings:
        cat = categorize(b, pois)
        cx, cz = b["poly"].centroid.x, b["poly"].centroid.y
        district = district_for(cx, cz)
        rec = {
            "id": b["id"],
            "category": cat,
            "district": district,
            "ownable": True,
            "leaseOrBuy": cat != "park",
            "rentOrBuy": cat == "home",
            "height": round(b["height"], 2),
            "area": round(b["poly"].area, 2),
            "centroid": [round(cx, 3), round(cz, 3)],
            "cell": list(cell_of(cx, cz)),
            "wall": wall_slot(cat, district),
            "source": b["source"],
            "ring": [[round(x, 3), round(z, 3)] for x, z in list(b["poly"].exterior.coords)[:-1]],
        }
        tagged.append(rec)
        counts[cat] += 1

    # Occupied cells
    cells = set()
    buildings_by_cell = defaultdict(list)
    for rec, b in zip(tagged, buildings):
        cell = tuple(rec["cell"])
        cells.add(cell)
        buildings_by_cell[cell].append((rec, b))
    if not lane_u.is_empty:
        minx, minz, maxx, maxz = lane_u.bounds
        for ix in range(math.floor(minx / CELL), math.floor(maxx / CELL) + 1):
            for iz in range(math.floor(minz / CELL), math.floor(maxz / CELL) + 1):
                cell_box = box(ix * CELL, iz * CELL, (ix + 1) * CELL, (iz + 1) * CELL)
                if lane_u.intersects(cell_box) or sidewalk_u.intersects(cell_box):
                    cells.add((ix, iz))

    mesh_dir = REGION_DIR / "Meshes"
    cell_dir = REGION_DIR / "Cells"
    mesh_dir.mkdir(parents=True, exist_ok=True)
    cell_dir.mkdir(parents=True, exist_ok=True)
    for folder in [
        "Assets/_Project/City/LA",
        "Assets/_Project/City/LA/EastLA",
        "Assets/_Project/City/LA/EastLA/Cells",
        "Assets/_Project/City/LA/EastLA/Meshes",
        "Assets/_Project/City/LA/EastLA/pipeline",
        "Assets/_Project/City/Data/la",
        "Assets/_Project/City/Data/la/r4_eastla",
    ]:
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
        write_meta(folder, "folder")

    tris = {"lod0": 0, "lod1": 0, "lod2": 0, "roads": 0}
    cell_reports = []
    for ix, iz in sorted(cells):
        origin = (ix * CELL, iz * CELL)
        cell_box = box(origin[0], origin[1], origin[0] + CELL, origin[1] + CELL)
        objects = []
        # roads
        road_mesh = MeshBuf()
        fill_polygon(road_mesh, lane_u.intersection(cell_box), 0.02, "asphalt", origin)
        fill_polygon(road_mesh, sidewalk_u.intersection(cell_box), 0.15, "sidewalk", origin)
        if road_mesh.tri_count():
            rel = f"Assets/_Project/City/LA/EastLA/Meshes/R4_Cell_{ix}_{iz}_Roads.obj"
            guid = road_mesh.write_obj(rel)
            objects.append({"name": f"Roads_{ix}_{iz}", "guid": guid, "mats": ["asphalt", "sidewalk"], "x": origin[0], "z": origin[1]})
            tris["roads"] += road_mesh.tri_count()
        for lod in (0, 1, 2):
            bmesh = MeshBuf()
            for rec, b in buildings_by_cell.get((ix, iz), []):
                extrude_building(bmesh, b["poly"], rec["height"], rec["wall"], lod, origin)
            if bmesh.tri_count():
                rel = f"Assets/_Project/City/LA/EastLA/Meshes/R4_Cell_{ix}_{iz}_Bld_LOD{lod}.obj"
                guid = bmesh.write_obj(rel)
                mats = [m for m in ["stucco", "plaster", "brick", "concrete", "glass", "roof"] if m in bmesh.groups]
                objects.append({"name": f"Buildings_{ix}_{iz}_LOD{lod}", "guid": guid, "mats": mats or ["stucco"], "x": origin[0], "z": origin[1]})
                tris[f"lod{lod}"] += bmesh.tri_count()
        scene_name = f"EastLA_Cell_{ix}_{iz}"
        rel_scene = f"Assets/_Project/City/LA/EastLA/Cells/{scene_name}.unity"
        (ROOT / rel_scene).write_text(scene_yaml(scene_name, objects))
        write_meta(rel_scene, "scene")
        cell_reports.append({"x": ix, "z": iz, "buildings": len(buildings_by_cell.get((ix, iz), [])), "objects": len(objects)})

    # shell
    shell = (
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
        "--- !u!1 &1000\nGameObject:\n  serializedVersion: 6\n  m_Component:\n  - component: {fileID: 1001}\n  m_Name: EastLA_District\n  m_IsActive: 1\n"
        "--- !u!4 &1001\nTransform:\n  m_GameObject: {fileID: 1000}\n  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}\n  m_LocalPosition: {x: 0, y: 0, z: 0}\n  m_LocalScale: {x: 1, y: 1, z: 1}\n  m_Children: []\n  m_Father: {fileID: 0}\n"
        "--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_Roots:\n  - {fileID: 1001}\n"
    )
    (REGION_DIR / "EastLA_District.unity").write_text(shell)
    write_meta("Assets/_Project/City/LA/EastLA/EastLA_District.unity", "scene")

    layout = {
        "region": "r4_eastla",
        "regionSource": region_source,
        "anchor": {"lat": ANCHOR_LAT, "lon": ANCHOR_LON},
        "cellSizeMeters": CELL,
        "roadKm": round(road_km, 3),
        "junctions": junctions,
        "freewaySegmentsDeferred": len(freeway),
        "buildingCount": len(tagged),
        "categoryCounts": dict(counts),
        "cells": cell_reports,
        "buildings": tagged,
        "mapPois": load_json(DATA / "r4_map_pois.json"),
        "loadContract": "full_map_up_front_no_runtime_streaming",
    }
    (DATA / "r4_layout.json").write_text(json.dumps(layout))
    write_meta("Assets/_Project/City/Data/la/r4_eastla/r4_layout.json", "text")
    ownable = {k: v for k, v in counts.items() if k != "home"}
    perf = {
        "cells": len(cell_reports),
        "buildings": len(tagged),
        "triangles": tris,
        "drawCallsEstimate": len(cell_reports) * 4,
        "memoryMBEstimate": round((tris["lod0"] + tris["roads"]) * 32 / (1024 * 1024) * 3.2, 1),
        "notes": "Combined meshes per cell, shared city materials, LOD0-2. Impostors deferred to coordinator atlas.",
    }
    (DATA / "r4_performance.json").write_text(json.dumps(perf, indent=2) + "\n")
    summary = {
        "cells": len(cell_reports),
        "buildings": len(tagged),
        "homes": counts.get("home", 0),
        "ownableBusinesses": ownable,
        "roadKm": round(road_km, 3),
        "junctions": junctions,
        "regionSource": region_source,
        "performance": perf,
    }
    (DATA / "r4_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
