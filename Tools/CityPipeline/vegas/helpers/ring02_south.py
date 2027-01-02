#!/usr/bin/env python3
"""Ring 2 south-half Strip layout (south of Flamingo Road).

Boundary with the north half / Fabio-bot-5:
  - Split at Flamingo Road (approx. lat 36.1147, cell z = -48).
  - This helper owns cells x in [-30, -16], z in [-74, -49].
  - North half owns Flamingo Road, Caesars, and the Strip north toward the Strat
    (cell z >= -48).
  - South edge is Russell Road / south of Mandala Bay (cell z = -74).

Uses the shared Ring 1 pipeline (OSM roads, footprints, facades, dressing).
Does not rewrite the planned Ring 2 north-grid bounds in config.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parents[1]
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from fetch_ring import (  # noqa: E402
    CACHE,
    CITY_HEIGHTS,
    CITY_LANDUSE,
    fetch_arcgis,
    fetch_ms_tiles,
    fetch_overpass,
)
from projection import LocalTangentPlane  # noqa: E402

CELL = 128.0
# South of Flamingo Road through Mandala Bay / Russell Road.
CELL_MIN_X = -30
CELL_MAX_X = -16
CELL_MIN_Z = -74
CELL_MAX_Z = -49
FLAMINGO_CELL_Z = -48

SOUTH_CELLS = [
    (x, z)
    for x in range(CELL_MIN_X, CELL_MAX_X + 1)
    for z in range(CELL_MIN_Z, CELL_MAX_Z + 1)
]

LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring02/south_layout.json"
PUBLIC_HIGHWAYS = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary",
    "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential",
}

# OSM heights that are clearly podium/casino-floor values for the main mass.
MASSING_HEIGHTS = {
    "Aura": 183.0,
    "Vedara": 169.0,
    "Gotham Gotham": 107.0,
    "Seine Casino": 100.0,
    "Excelsior": 110.0,
    "Four Seasons Hotel Las Vegas": 111.0,
    "T-Mobile Arena": 40.0,
}


def south_bbox(pad_m: float = 220.0) -> dict:
    proj = LocalTangentPlane(36.17005, -115.14155)
    min_x = CELL_MIN_X * CELL - pad_m
    max_x = (CELL_MAX_X + 1) * CELL + pad_m
    min_z = CELL_MIN_Z * CELL - pad_m
    max_z = (CELL_MAX_Z + 1) * CELL + pad_m
    lats, lons = [], []
    for x, z in ((min_x, min_z), (min_x, max_z), (max_x, min_z), (max_x, max_z)):
        lat, lon = proj.to_wgs84(x, z)
        lats.append(lat)
        lons.append(lon)
    return {"south": min(lats), "west": min(lons), "north": max(lats), "east": max(lons)}


def fetch_south(skip_fetch: bool = False) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    bbox = south_bbox()
    (CACHE / "ring02_south_bbox.json").write_text(json.dumps(bbox, indent=2) + "\n")
    osm_path = CACHE / "ring02_osm.json"
    land_path = CACHE / "city_landuse.geojson"
    height_path = CACHE / "city_downtown_heights.geojson"
    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
        return
    ring = {"id": "ring02_south_fetch", **bbox}
    osm = fetch_overpass(ring)
    osm_path.write_text(json.dumps(osm))
    print(f"Fetched south OSM elements: {len(osm.get('elements', []))}")
    land = fetch_arcgis(CITY_LANDUSE, bbox)
    land_path.write_text(json.dumps(land))
    print(f"Fetched city landuse footprints: {len(land.get('features', []))}")
    try:
        heights = fetch_arcgis(CITY_HEIGHTS, bbox)
        height_path.write_text(json.dumps(heights))
        print(f"Fetched city downtown heights: {len(heights.get('features', []))}")
    except Exception as exc:  # noqa: BLE001
        print(f"City heights unreachable ({exc}); continuing without them.")
        height_path.write_text(json.dumps({"type": "FeatureCollection", "features": []}))
    tiles = fetch_ms_tiles(bbox)
    print(f"Fetched Microsoft tiles: {len(tiles)}")


def obb_corners(building: dict) -> list[tuple[float, float]]:
    yaw = math.radians(float(building["yawDeg"]))
    cosine, sine = math.cos(yaw), math.sin(yaw)
    half_w = float(building["width"]) * 0.5
    half_d = float(building["depth"]) * 0.5
    corners = []
    for dx, dz in ((-half_w, -half_d), (half_w, -half_d), (half_w, half_d), (-half_w, half_d)):
        x = float(building["centerX"]) + dx * cosine + dz * sine
        z = float(building["centerZ"]) - dx * sine + dz * cosine
        corners.append((x, z))
    return corners


def sat_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]], pad: float = 0.0) -> bool:
    def axes(corners: list[tuple[float, float]]) -> list[tuple[float, float]]:
        out = []
        for i in range(4):
            x1, z1 = corners[i]
            x2, z2 = corners[(i + 1) % 4]
            ex, ez = x2 - x1, z2 - z1
            length = math.hypot(ex, ez) or 1.0
            out.append((-ez / length, ex / length))
        return out

    for ax, az in axes(a) + axes(b):
        pa = [p[0] * ax + p[1] * az for p in a]
        pb = [p[0] * ax + p[1] * az for p in b]
        if max(pa) + pad < min(pb) or max(pb) + pad < min(pa):
            return False
    return True


def dist_point_seg(px, pz, ax, az, bx, bz) -> float:
    dx, dz = bx - ax, bz - az
    length2 = dx * dx + dz * dz
    if length2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / length2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def road_segments(layout: dict) -> list[tuple[float, float, float, float, float]]:
    segs = []
    for road in layout.get("roads") or []:
        if road.get("highway") not in PUBLIC_HIGHWAYS:
            continue
        half = float(road.get("width") or 10.0) * 0.5
        pts = road.get("points") or []
        for i in range(len(pts) - 1):
            segs.append((pts[i]["x"], pts[i]["z"], pts[i + 1]["x"], pts[i + 1]["z"], half))
    return segs


def building_hits_road(building: dict, segs: list[tuple[float, float, float, float, float]]) -> bool:
    corners = obb_corners(building)
    samples = corners + [(building["centerX"], building["centerZ"])]
    for mx, mz in samples:
        for ax, az, bx, bz, half in segs:
            if dist_point_seg(mx, mz, ax, az, bx, bz) < half + 0.6:
                return True
    # Road centerline crossing the OBB.
    for ax, az, bx, bz, half in segs:
        if sat_overlap(corners, _segment_obb(ax, az, bx, bz, half)):
            return True
    return False


def _segment_obb(ax, az, bx, bz, half) -> list[tuple[float, float]]:
    dx, dz = bx - ax, bz - az
    length = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / length * half, dx / length * half
    return [(ax + nx, az + nz), (bx + nx, bz + nz), (bx - nx, bz - nz), (ax - nx, az - nz)]


def point_in_obb(building: dict, x: float, z: float) -> bool:
    yaw = math.radians(float(building["yawDeg"]))
    cosine, sine = math.cos(yaw), math.sin(yaw)
    dx = x - float(building["centerX"])
    dz = z - float(building["centerZ"])
    local_x = dx * cosine - dz * sine
    local_z = dx * sine + dz * cosine
    return abs(local_x) <= float(building["width"]) * 0.5 and abs(local_z) <= float(building["depth"]) * 0.5


def obb_iou(a: dict, b: dict) -> float:
    ca, cb = obb_corners(a), obb_corners(b)
    if not sat_overlap(ca, cb):
        return 0.0
    xs = [p[0] for p in ca + cb]
    zs = [p[1] for p in ca + cb]
    min_x, max_x, min_z, max_z = min(xs), max(xs), min(zs), max(zs)
    hit = only_a = only_b = 0
    steps = 24
    for i in range(steps):
        for j in range(steps):
            x = min_x + (max_x - min_x) * (i + 0.5) / steps
            z = min_z + (max_z - min_z) * (j + 0.5) / steps
            ina, inb = point_in_obb(a, x, z), point_in_obb(b, x, z)
            if ina and inb:
                hit += 1
            elif ina:
                only_a += 1
            elif inb:
                only_b += 1
    union = hit + only_a + only_b
    return hit / union if union else 0.0


def significant_overlap(a: dict, b: dict) -> bool:
    if not sat_overlap(obb_corners(a), obb_corners(b)):
        return False
    iou = obb_iou(a, b)
    same_name = (a.get("name") or "") and a.get("name") == b.get("name")
    named_resorts = (
        a.get("archetype") in {"resort", "tower"} and b.get("archetype") in {"resort", "tower"}
        and a.get("name") and b.get("name") and not same_name
    )
    if named_resorts and iou < 0.28:
        return False
    if iou >= 0.18:
        return True
    smaller, larger = (a, b) if float(a["area"]) <= float(b["area"]) else (b, a)
    if float(smaller["area"]) < 0.35 * float(larger["area"]) and point_in_obb(larger, smaller["centerX"], smaller["centerZ"]):
        return True
    return False


def apply_massing(building: dict) -> None:
    name = building.get("name") or ""
    area = float(building.get("area") or 0.0)
    height = float(building.get("height") or 0.0)
    if building.get("archetype") == "solid":
        if name == "T-Mobile Arena" and height < 32:
            building["height"] = 40.0
            building["stories"] = 8
            building["heightEstimated"] = True
            building["heightSource"] = "south-strip-massing"
            building["archetype"] = "tower"
        return
    if name in MASSING_HEIGHTS and height < MASSING_HEIGHTS[name] - 8.0 and area >= 800:
        building["height"] = MASSING_HEIGHTS[name]
        building["stories"] = max(int(building.get("stories") or 1), int(round(MASSING_HEIGHTS[name] / 3.4)))
        building["heightEstimated"] = True
        building["heightSource"] = "south-strip-massing"
    # Large resort campuses tagged with casino-floor levels.
    if building.get("archetype") == "resort" and area >= 20000 and float(building.get("height") or 0.0) < 40:
        target = 90.0
        if name == "Mandala Bay":
            target = 146.0
        elif name == "Metro Grand":
            target = 90.0
        elif name == "Bella Vista":
            target = 120.0
        elif name == "Park Metro":
            target = 110.0
        building["height"] = target
        building["stories"] = max(int(building.get("stories") or 1), int(round(target / 3.4)))
        building["heightEstimated"] = True
        building["heightSource"] = "south-strip-massing"


def priority(building: dict) -> tuple:
    named = 1 if building.get("name") else 0
    osm = 1 if building.get("source") in {"way", "relation"} else 0
    resort = 1 if building.get("archetype") in {"resort", "tower"} else 0
    return (named, osm, resort, float(building.get("area") or 0.0), float(building.get("height") or 0.0))


def clean_layout(layout: dict) -> dict:
    allowed = set(SOUTH_CELLS)
    buildings = []
    for building in layout.get("buildings") or []:
        if (int(building["cellX"]), int(building["cellZ"])) not in allowed:
            continue
        if building.get("source") == "ms" and float(building.get("area") or 0.0) > 40000:
            continue
        apply_massing(building)
        if building.get("source") == "ms" and not str(building["id"]).startswith("r02s_"):
            building["id"] = "r02s_" + str(building["id"])
        building["_width0"] = float(building["width"])
        building["_depth0"] = float(building["depth"])
        buildings.append(building)

    segs = road_segments(layout)
    buildings.sort(key=priority, reverse=True)
    kept: list[dict] = []
    kept_corners: list[list[tuple[float, float]]] = []
    dropped_overlap = dropped_road = 0
    for building in buildings:
        corners = obb_corners(building)
        if any(significant_overlap(building, other) for other in kept):
            dropped_overlap += 1
            continue
        # Large OSM resort footprints often kiss the Strip; only drop unnamed
        # filler whose center sits in a public road.
        unnamed = not building.get("name")
        if unnamed and building_hits_road(building, segs):
            dropped_road += 1
            continue
        kept.append(building)
        kept_corners.append(corners)

    # Emitted buildings are OBBs, so shrink remaining kisses until boxes clear.
    for _ in range(28):
        changed = False
        for i, a in enumerate(kept):
            for b in kept[i + 1 :]:
                if not sat_overlap(obb_corners(a), obb_corners(b)):
                    continue
                smaller = a if float(a["area"]) <= float(b["area"]) else b
                larger = b if smaller is a else a
                target = smaller
                if smaller.get("name") and smaller.get("archetype") in {"resort", "tower"}:
                    target = larger if not (larger.get("name") and larger.get("archetype") in {"resort", "tower"}) else smaller
                if float(target["width"]) <= 8.0 or float(target["depth"]) <= 8.0:
                    target = larger if target is smaller else smaller
                min_w = max(8.0, 0.78 * float(target.get("_width0") or target["width"]))
                min_d = max(8.0, 0.78 * float(target.get("_depth0") or target["depth"]))
                if float(target["width"]) <= min_w or float(target["depth"]) <= min_d:
                    continue
                target["width"] = round(max(min_w, float(target["width"]) * 0.96), 3)
                target["depth"] = round(max(min_d, float(target["depth"]) * 0.96), 3)
                target["area"] = round(float(target["width"]) * float(target["depth"]), 2)
                if (
                    a.get("name") and b.get("name")
                    and a.get("archetype") in {"resort", "tower"}
                    and b.get("archetype") in {"resort", "tower"}
                    and float(larger["width"]) > 8.0 and float(larger["depth"]) > 8.0
                ):
                    larger["width"] = round(float(larger["width"]) * 0.98, 3)
                    larger["depth"] = round(float(larger["depth"]) * 0.98, 3)
                    larger["area"] = round(float(larger["width"]) * float(larger["depth"]), 2)
                changed = True
        if not changed:
            break
    kept = [
        b for b in kept
        if b.get("name") or not any(
            other is not b and sat_overlap(obb_corners(b), obb_corners(other))
            for other in kept
        )
    ]
    protected = {
        "Bella Vista", "Seine Casino", "Aura", "Planet Cinema", "Gotham Gotham",
        "Metro Grand", "Excelsior", "Luxar", "Mandala Bay", "Lucky Shoe",
        "Park Metro", "Metropolitan", "Vedara",
    }
    survivors = []
    for building in sorted(
        kept,
        key=lambda b: (
            1 if (b.get("name") or "") in protected else 0,
            1 if b.get("archetype") in {"resort", "tower"} else 0,
            float(b["area"]),
        ),
        reverse=True,
    ):
        overlaps = any(sat_overlap(obb_corners(building), obb_corners(other)) for other in survivors)
        if overlaps and (building.get("name") or "") not in protected:
            continue
        survivors.append(building)
    kept = survivors
    for building in kept:
        building.pop("_width0", None)
        building.pop("_depth0", None)

    kept.sort(key=lambda b: b["id"])
    dressing = [
        d for d in (layout.get("dressing") or [])
        if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in allowed
    ]
    roads = []
    for road in layout.get("roads") or []:
        pts = road.get("points") or []
        if any(
            CELL_MIN_X * CELL - 64 <= p["x"] <= (CELL_MAX_X + 1) * CELL + 64
            and CELL_MIN_Z * CELL - 64 <= p["z"] <= (CELL_MAX_Z + 1) * CELL + 64
            for p in pts
        ):
            roads.append(road)

    counts: dict[str, int] = {}
    enterable = 0
    for building in kept:
        counts[building["archetype"]] = counts.get(building["archetype"], 0) + 1
        if building.get("enterable"):
            enterable += 1
    dress_counts: dict[str, int] = {}
    for item in dressing:
        dress_counts[item["kind"]] = dress_counts.get(item["kind"], 0) + 1

    layout = dict(layout)
    layout["displayName"] = "Ring 2 south Strip (south of Flamingo Road)"
    layout["half"] = "south"
    layout["boundary"] = {
        "split": "Flamingo Road",
        "flamingoCellZ": FLAMINGO_CELL_Z,
        "southOwnsMaxCellZ": CELL_MAX_Z,
        "northOwnsMinCellZ": FLAMINGO_CELL_Z,
        "cellMinX": CELL_MIN_X,
        "cellMaxX": CELL_MAX_X,
        "cellMinZ": CELL_MIN_Z,
        "cellMaxZ": CELL_MAX_Z,
        "note": "South half starts immediately south of Flamingo Road. Caesars / Flamingo stay with the north half.",
    }
    layout["buildings"] = kept
    layout["dressing"] = dressing
    layout["roads"] = roads
    layout["buildingCounts"] = counts
    layout["dressingCounts"] = dress_counts
    layout["enterableCount"] = enterable
    layout["buildingCount"] = len(kept)
    layout["dressingCount"] = len(dressing)
    layout["cells"] = [
        {
            "x": cx,
            "z": cz,
            "sceneName": f"Vegas_R02_Cell_{cx}_{cz}",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
        }
        for cx, cz in SOUTH_CELLS
    ]
    print(
        f"cleaned south layout: {len(kept)} buildings {counts}, "
        f"dropped overlap={dropped_overlap} road={dropped_road}, "
        f"{len(roads)} roads, {len(dressing)} dressing"
    )
    return layout


def write_layout(layout: dict) -> Path:
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    return LAYOUT_PATH


def prune_stray_cells() -> int:
    folder = ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Cells"
    if not folder.exists():
        return 0
    allowed = set(SOUTH_CELLS)
    removed = 0
    for path in folder.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        key = (int(xs), int(zs))
        if key in allowed:
            continue
        path.unlink()
        meta = Path(str(path) + ".meta")
        if meta.exists():
            meta.unlink()
        removed += 1
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Ring 2 south Strip half.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--from-layout", action="store_true")
    args = parser.parse_args()

    if not args.from_layout:
        fetch_south(skip_fetch=args.skip_fetch)
        sys.path.insert(0, str(VEGAS))
        from build_ring import build_ring
        built = build_ring("ring02", cells=SOUTH_CELLS)
        layout = json.loads(Path(built).read_text())
        layout = clean_layout(layout)
        write_layout(layout)
        stray = ROOT / "Assets/_Project/City/Data/ring02_layout.json"
        if stray.exists():
            stray.unlink()
            meta = Path(str(stray) + ".meta")
            if meta.exists():
                meta.unlink()
    else:
        layout = json.loads(LAYOUT_PATH.read_text())

    if not args.skip_emit:
        sys.modules.pop("geom", None)
        sys.path.insert(0, str(PIPELINE))
        from emit_ring import emit_ring
        emit_ring("ring02", LAYOUT_PATH, cells=SOUTH_CELLS, write_manifest=False, emit_shell=True)
        removed = prune_stray_cells()
        print(f"pruned {removed} cells outside the south-half boundary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
