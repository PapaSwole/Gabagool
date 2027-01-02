#!/usr/bin/env python3
"""Fill the Ring 2 mid-Strip gap between Flamingo Road and the merged north half.

Does not rewrite the north cells already on main (z in [-26, -15]).

Boundaries:
  PR #42 south half: x in [-30, -16], z in [-74, -49]
  This helper:       x in [-30, -10], z in [-48, -27]
  Main north half:   x in [-24, -10], z in [-26, -15]
  Flamingo Road is cell z = -48. Caesars sits just north of that seam.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HELPERS = Path(__file__).resolve().parent
VEGAS = HELPERS.parent
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(HELPERS))
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))

from emit_unity import SceneBuilder, guid_for, write_scene  # noqa: E402
from ring02_north import (  # noqa: E402
    CELL,
    CELL_FOLDER,
    HARD_ROADS,
    building_corners,
    clean_layout,
    obb_iou,
    obb_overlap,
    point_in_obb,
    priority,
    recount_overlaps,
)

GAP_X_MIN = -30
GAP_X_MAX = -10
GAP_Z_MIN = -48
GAP_Z_MAX = -27
NORTH_X_MIN = -24
NORTH_X_MAX = -10
NORTH_Z_MIN = -26
NORTH_Z_MAX = -15
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring02/gap_layout.json"
SOURCE_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02_layout.json"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"

MASSING_HEIGHTS = {
    "Kaiser Palace": 120.0,
    "Veneto": 150.0,
    "Palazzo Grande": 180.0,
    "Win Resort": 180.0,
    "Encorella": 150.0,
    "World Resort": 140.0,
    "Desert Mirage": 90.0,
    "Treasure Isle": 100.0,
    "Flamenco": 70.0,
    "Carnival Carnival": 90.0,
}


def gap_cells() -> list[tuple[int, int]]:
    return [
        (x, z)
        for x in range(GAP_X_MIN, GAP_X_MAX + 1)
        for z in range(GAP_Z_MIN, GAP_Z_MAX + 1)
    ]


def existing_north_cells() -> set[tuple[int, int]]:
    found = set()
    if not CELL_FOLDER.exists():
        return found
    for path in CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        key = (int(xs), int(zs))
        if NORTH_X_MIN <= key[0] <= NORTH_X_MAX and NORTH_Z_MIN <= key[1] <= NORTH_Z_MAX:
            found.add(key)
    return found


def in_gap_aabb(x: float, z: float, pad: float = 80.0) -> bool:
    min_x = GAP_X_MIN * CELL - pad
    max_x = (GAP_X_MAX + 1) * CELL + pad
    min_z = GAP_Z_MIN * CELL - pad
    max_z = (GAP_Z_MAX + 1) * CELL + pad
    return min_x <= x <= max_x and min_z <= z <= max_z


def gap_fetch_bbox(pad_m: float = 220.0) -> dict:
    from projection import LocalTangentPlane

    proj = LocalTangentPlane(36.17005, -115.14155)
    min_x = GAP_X_MIN * CELL - pad_m
    max_x = (GAP_X_MAX + 1) * CELL + pad_m
    min_z = GAP_Z_MIN * CELL - pad_m
    max_z = (GAP_Z_MAX + 1) * CELL + pad_m
    lats, lons = [], []
    for x, z in ((min_x, min_z), (min_x, max_z), (max_x, min_z), (max_x, max_z)):
        lat, lon = proj.to_wgs84(x, z)
        lats.append(lat)
        lons.append(lon)
    return {"south": min(lats), "west": min(lons), "north": max(lats), "east": max(lons)}


def fetch_gap() -> None:
    from fetch_ring import CACHE, CITY_HEIGHTS, CITY_LANDUSE, fetch_arcgis, fetch_ms_tiles, fetch_overpass

    CACHE.mkdir(parents=True, exist_ok=True)
    bbox = gap_fetch_bbox()
    (CACHE / "ring02_gap_bbox.json").write_text(json.dumps(bbox, indent=2) + "\n")
    (CACHE / "ring02_bbox.json").write_text(json.dumps(bbox, indent=2) + "\n")
    osm = fetch_overpass({"id": "ring02_gap_fetch", **bbox})
    (CACHE / "ring02_osm.json").write_text(json.dumps(osm))
    print(f"Fetched gap OSM elements: {len(osm.get('elements', []))}")
    land = fetch_arcgis(CITY_LANDUSE, bbox)
    (CACHE / "city_landuse.geojson").write_text(json.dumps(land))
    print(f"Fetched city landuse footprints: {len(land.get('features', []))}")
    try:
        heights = fetch_arcgis(CITY_HEIGHTS, bbox)
        (CACHE / "city_downtown_heights.geojson").write_text(json.dumps(heights))
        print(f"Fetched city downtown heights: {len(heights.get('features', []))}")
    except Exception as exc:  # noqa: BLE001
        print(f"City heights unreachable ({exc}); continuing without them.")
    tiles = fetch_ms_tiles(bbox)
    print(f"Fetched Microsoft tiles: {len(tiles)}")


def significant_pair(a: dict, b: dict) -> bool:
    if abs(a["centerX"] - b["centerX"]) > 180 or abs(a["centerZ"] - b["centerZ"]) > 180:
        return False
    ca, cb = building_corners(a), building_corners(b)
    if not obb_overlap(ca, cb, pad=-0.4):
        return False
    area_ratio = min(a["area"], b["area"]) / max(a["area"], b["area"], 1.0)
    contained = point_in_obb(a["centerX"], a["centerZ"], cb) or point_in_obb(b["centerX"], b["centerZ"], ca)
    return obb_iou(a, b) >= 0.18 or (contained and area_ratio >= 0.45)


def drop_remaining_overlaps(layout: dict) -> int:
    kept = sorted(layout["buildings"], key=priority, reverse=True)
    survivors = []
    dropped = 0
    for building in kept:
        if any(significant_pair(building, other) for other in survivors):
            dropped += 1
            continue
        survivors.append(building)
    survivors.sort(key=lambda item: item["id"])
    layout["buildings"] = survivors
    counts = {}
    for building in survivors:
        counts[building["archetype"]] = counts.get(building["archetype"], 0) + 1
    layout["buildingCounts"] = counts
    return dropped


def apply_massing(layout: dict) -> None:
    for building in layout.get("buildings") or []:
        name = building.get("name") or ""
        if name in MASSING_HEIGHTS and float(building.get("height") or 0) < MASSING_HEIGHTS[name] - 8:
            building["height"] = MASSING_HEIGHTS[name]
            building["stories"] = max(int(building.get("stories") or 1), int(round(MASSING_HEIGHTS[name] / 3.4)))
            building["heightEstimated"] = True
            building["heightSource"] = "gap-strip-massing"


def restore_north_cells() -> None:
    north = existing_north_cells()
    paths = []
    for cx, cz in sorted(north):
        rel = f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity"
        paths.append(rel)
        paths.append(rel + ".meta")
    if paths:
        subprocess.check_call(["git", "-C", str(ROOT), "checkout", "--", *paths])


def prune_to_kept(kept: set[tuple[int, int]]) -> None:
    if not CELL_FOLDER.exists():
        return
    for path in CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        key = (int(xs), int(zs))
        if key in kept:
            continue
        path.unlink()
        meta = Path(str(path) + ".meta")
        if meta.exists():
            meta.unlink()


def ensure_empty_gap_cells() -> None:
    CELL_FOLDER.mkdir(parents=True, exist_ok=True)
    for cx, cz in gap_cells():
        path = CELL_FOLDER / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        if path.exists():
            continue
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_R02_Cell_{cx}_{cz}", 0)
        scene.empty("Roads", root)
        scene.empty("Sidewalks", root)
        scene.empty("Curbs", root)
        scene.empty("LaneMarkings", root)
        scene.empty("Buildings", root)
        scene.empty("Dressing", root)
        write_scene(f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity", scene.dump())


def update_manifest(layout: dict) -> None:
    manifest = json.loads(MANIFEST_PATH.read_text())
    buildings_by_cell: dict[tuple[int, int], int] = Counter()
    dressing_by_cell: dict[tuple[int, int], int] = Counter()
    for b in layout["buildings"]:
        buildings_by_cell[(int(b["cellX"]), int(b["cellZ"]))] += 1
    for d in layout["dressing"]:
        dressing_by_cell[(int(d["cellX"]), int(d["cellZ"]))] += 1
    for ring in manifest["rings"]:
        if ring.get("id") != "ring02":
            continue
        previous = {(int(c["x"]), int(c["z"])): c for c in ring.get("cells") or []}
        for cx, cz in gap_cells():
            previous[(cx, cz)] = {
                "x": cx,
                "z": cz,
                "sceneName": f"Vegas_R02_Cell_{cx}_{cz}",
                "scenePath": f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity",
                "minX": cx * CELL,
                "maxX": (cx + 1) * CELL,
                "minZ": cz * CELL,
                "maxZ": (cz + 1) * CELL,
                "buildingCount": int(buildings_by_cell[(cx, cz)]),
                "dressingCount": int(dressing_by_cell[(cx, cz)]),
            }
        ring["status"] = "partial"
        ring["gapLayoutPath"] = "Assets/_Project/City/Data/ring02/gap_layout.json"
        ring["gapBoundary"] = layout["boundary"]
        ring["cells"] = [previous[k] for k in sorted(previous)]
        break
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")


def add_build_settings() -> int:
    text = BUILD_SETTINGS.read_text()
    added = 0
    insert = []
    for cx, cz in gap_cells():
        rel = f"Assets/_Project/City/Vegas/Vegas_R02/Cells/Vegas_R02_Cell_{cx}_{cz}.unity"
        if rel in text:
            continue
        meta = ROOT / (rel + ".meta")
        guid = guid_for(rel)
        if meta.exists():
            for line in meta.read_text().splitlines():
                if line.startswith("guid:"):
                    guid = line.split(":", 1)[1].strip()
                    break
        insert.append(f"  - enabled: 1\n    path: {rel}\n    guid: {guid}\n")
        added += 1
    if insert:
        BUILD_SETTINGS.write_text(text.replace("  m_configObjects:", "".join(insert) + "  m_configObjects:", 1))
    return added


def render_preview(layout: dict, out_path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    from ring02_north import building_corners

    buildings = layout["buildings"]
    roads = layout["roads"]
    xs = [p["x"] for r in roads for p in r["points"]] + [b["centerX"] for b in buildings]
    zs = [p["z"] for r in roads for p in r["points"]] + [b["centerZ"] for b in buildings]
    min_x, max_x = min(xs) - 40, max(xs) + 40
    min_z, max_z = min(zs) - 40, max(zs) + 40
    width, height = 1600, 1800
    scale = min((width - 40) / max(1.0, max_x - min_x), (height - 80) / max(1.0, max_z - min_z))

    def xy(x, z):
        return 20 + (x - min_x) * scale, height - 40 - (z - min_z) * scale

    img = Image.new("RGB", (width, height), (28, 26, 24))
    draw = ImageDraw.Draw(img)
    draw.line([(0, xy(0, -48 * CELL)[1]), (width, xy(0, -48 * CELL)[1])], fill=(220, 90, 90), width=2)
    draw.line([(0, xy(0, -26 * CELL)[1]), (width, xy(0, -26 * CELL)[1])], fill=(80, 160, 220), width=2)
    for road in roads:
        pts = [xy(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        highway = road.get("highway") or ""
        color, w = (110, 110, 114), 2
        if highway in {"primary", "primary_link"}:
            color, w = (210, 180, 70), 4
        elif highway in {"secondary", "secondary_link", "tertiary"}:
            color, w = (150, 150, 150), 3
        elif highway not in HARD_ROADS:
            color, w = (60, 60, 64), 1
        draw.line(pts, fill=color, width=w)
    palette = {
        "resort": (196, 72, 92),
        "tower": (220, 190, 80),
        "commercial": (80, 150, 190),
        "residential": (120, 120, 110),
        "solid": (90, 90, 100),
    }
    for b in buildings:
        draw.polygon([xy(x, z) for x, z in building_corners(b)], fill=palette.get(b["archetype"], (140, 140, 140)))
    font = ImageFont.load_default()
    draw.text((20, 16), "Ring 2 mid-Strip gap  |  z=-48 Flamingo (red)  |  z=-26 north-half seam (blue)", fill=(230, 230, 230), font=font)
    draw.text((20, 34), f"{len(buildings)} buildings, {len(roads)} roads, cells x[-30,-10] z[-48,-27]", fill=(200, 200, 200), font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main() -> int:
    fetch_gap()
    sys.modules.pop("geom", None)
    sys.path.insert(0, str(VEGAS))
    from build_ring import build_ring
    from emit_ring import emit_ring

    source = build_ring("ring02", cells=gap_cells())
    layout = json.loads(Path(source).read_text())
    apply_massing(layout)
    cleaned = clean_layout(
        layout,
        allowed=set(gap_cells()),
        aabb_fn=in_gap_aabb,
        half="gap",
        boundary={
            "owns": "Ring 2 mid Strip from Flamingo Road to the merged north half",
            "cellX": [GAP_X_MIN, GAP_X_MAX],
            "cellZ": [GAP_Z_MIN, GAP_Z_MAX],
            "flamingoCellZ": -48,
            "southSeam": "PR #42 northern edge at z=-49, x in [-30, -16]",
            "northSeam": "main north-half cells at z=-26, x in [-24, -10]",
            "note": "x widened to [-30, -10] so Flamingo meets #42 and Sahara/north seam meets main.",
        },
    )
    extra_dropped = drop_remaining_overlaps(cleaned)
    cleaned.setdefault("cleanup", {})["finalOverlapDrops"] = extra_dropped
    for building in cleaned["buildings"]:
        raw = str(building["id"])
        if raw.startswith("r02_") and not raw.startswith("r02g_"):
            building["id"] = "r02g_" + raw[4:]
        elif not raw.startswith("r02g_"):
            building["id"] = "r02g_" + raw
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(cleaned, separators=(",", ":")) + "\n")
    print(
        f"Cleaned gap layout: {len(cleaned['buildings'])} buildings {cleaned['buildingCounts']}, "
        f"{len(cleaned['roads'])} roads, {len(cleaned['dressing'])} dressing, cleanup={cleaned['cleanup']}"
    )
    north_before = existing_north_cells()
    emit_ring("ring02", LAYOUT_PATH, cells=gap_cells(), write_manifest=False, emit_shell=False)
    restore_north_cells()
    prune_to_kept(north_before | set(gap_cells()))
    ensure_empty_gap_cells()
    update_manifest(cleaned)
    added = add_build_settings()
    from build_streaming_catalog import main as build_streaming_catalog
    build_streaming_catalog()
    if SOURCE_LAYOUT.exists():
        SOURCE_LAYOUT.unlink()
        meta = Path(str(SOURCE_LAYOUT) + ".meta")
        if meta.exists():
            meta.unlink()
    overlaps = recount_overlaps(cleaned)
    disk_gap = []
    for path in CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        if (int(xs), int(zs)) in set(gap_cells()):
            disk_gap.append(path)
    north_after = existing_north_cells()
    print(f"Gap disk cells: {len(disk_gap)}  north cells kept: {len(north_after)}  build settings added: {added}")
    print(f"Overlap check: roadHits={len(overlaps['roadHits'])} buildingPairs={overlaps['buildingPairs']}")
    render_preview(cleaned, Path("/opt/cursor/artifacts/ring02_gap_overview.png"))
    named = [b for b in cleaned["buildings"] if b.get("name")]
    print("Named buildings:")
    for b in sorted(named, key=lambda item: -item["area"])[:25]:
        print(f"  {b['name']} h={b['height']} cell=({b['cellX']},{b['cellZ']})")
    if overlaps["roadHits"] or overlaps["buildingPairs"] or len(disk_gap) != len(gap_cells()) or north_after != north_before:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
