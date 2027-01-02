#!/usr/bin/env python3
"""Fill the uncovered Ring 2 west seam west of the north half.

Main already has:
  north half  x [-24, -10], z [-26, -15]
  mid-Strip   x [-30, -10], z [-48, -27]
  original planned Ring 2 x [-24, -10], z [-37, -15]

The gap helper widened x to -30, but the north half stayed at x >= -24.
That leaves 72 cells at x [-30, -25], z [-26, -15] with no scenes.
This helper builds only those cells and restores any existing Ring 2
scenes the emitter might rewrite. It does not touch Ring 0 or Ring 1.
"""

from __future__ import annotations

import json
import shutil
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

from emit_unity import guid_for  # noqa: E402
from ring02_north import (  # noqa: E402
    CELL,
    CELL_FOLDER,
    clean_layout,
    ensure_empty_cells,
    recount_overlaps,
)

WEST_X_MIN = -30
WEST_X_MAX = -25
WEST_Z_MIN = -26
WEST_Z_MAX = -15
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring02/west_layout.json"
SOURCE_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02_layout.json"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"
NORTH_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/north_layout.json"
GAP_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/gap_layout.json"
SOUTH_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/south_layout.json"
CACHE = PIPELINE / ".cache" / "vegas"


def west_cells() -> list[tuple[int, int]]:
    return [
        (x, z)
        for x in range(WEST_X_MIN, WEST_X_MAX + 1)
        for z in range(WEST_Z_MIN, WEST_Z_MAX + 1)
    ]


def in_west_aabb(x: float, z: float, pad: float = 80.0) -> bool:
    min_x = WEST_X_MIN * CELL - pad
    max_x = (WEST_X_MAX + 1) * CELL + pad
    min_z = WEST_Z_MIN * CELL - pad
    max_z = (WEST_Z_MAX + 1) * CELL + pad
    return min_x <= x <= max_x and min_z <= z <= max_z


def existing_ring02_cells() -> set[tuple[int, int]]:
    found = set()
    if not CELL_FOLDER.exists():
        return found
    for path in CELL_FOLDER.glob("Vegas_R02_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        found.add((int(xs), int(zs)))
    return found


def neighbor_buildings() -> list[dict]:
    buildings = []
    for path in (NORTH_LAYOUT, GAP_LAYOUT, SOUTH_LAYOUT):
        if not path.exists():
            continue
        layout = json.loads(path.read_text())
        buildings.extend(layout.get("buildings") or [])
    return buildings


def snapshot_existing(keep_out: set[tuple[int, int]], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for cx, cz in sorted(keep_out):
        src = CELL_FOLDER / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        if src.exists():
            shutil.copy2(src, dest / src.name)
            meta = Path(str(src) + ".meta")
            if meta.exists():
                shutil.copy2(meta, dest / meta.name)


def restore_existing(keep_out: set[tuple[int, int]], dest: Path) -> int:
    restored = 0
    for cx, cz in sorted(keep_out):
        src = dest / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        dst = CELL_FOLDER / src.name
        if not src.exists():
            continue
        if (not dst.exists()) or dst.read_bytes() != src.read_bytes():
            shutil.copy2(src, dst)
            restored += 1
        meta_src = dest / (src.name + ".meta")
        meta_dst = Path(str(dst) + ".meta")
        if meta_src.exists():
            shutil.copy2(meta_src, meta_dst)
    return restored


def prefix_ids(layout: dict) -> None:
    for building in layout.get("buildings") or []:
        raw = str(building["id"])
        if raw.startswith("r02w_"):
            continue
        if raw.startswith("r02g_"):
            raw = raw[5:]
        elif raw.startswith("r02_"):
            raw = raw[4:]
        building["id"] = "r02w_" + raw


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
        for cx, cz in west_cells():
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
        ring["westLayoutPath"] = "Assets/_Project/City/Data/ring02/west_layout.json"
        ring["westBoundary"] = layout["boundary"]
        ring["cells"] = [previous[k] for k in sorted(previous)]
        ring["cellCount"] = len(previous)
        break
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")


def add_build_settings() -> int:
    text = BUILD_SETTINGS.read_text()
    added = 0
    insert = []
    for cx, cz in west_cells():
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


def main() -> int:
    if not (CACHE / "ring02_osm.json").exists():
        raise SystemExit("Missing cached Ring 2 OSM. Fetch GIS before building.")
    sys.modules.pop("geom", None)
    sys.path.insert(0, str(VEGAS))
    from build_ring import build_ring
    from clearance import apply_clearance
    from emit_ring import emit_ring
    from overlap import (
        building_road_hits,
        dressing_violations,
        duplicate_ids,
        intersecting_building_pairs,
        road_polygons,
    )

    allowed = set(west_cells())
    before = existing_ring02_cells()
    overlap_existing = before & allowed
    if overlap_existing:
        raise SystemExit(f"West cells already exist, refusing to duplicate: {sorted(overlap_existing)[:8]}")

    source = build_ring("ring02", cells=west_cells())
    layout = json.loads(Path(source).read_text())
    cleaned = clean_layout(
        layout,
        allowed=allowed,
        aabb_fn=in_west_aabb,
        half="west",
        boundary={
            "owns": "Ring 2 west seam west of the north half",
            "cellX": [WEST_X_MIN, WEST_X_MAX],
            "cellZ": [WEST_Z_MIN, WEST_Z_MAX],
            "eastSeam": "north-half cells at x=-24, z in [-26, -15]",
            "southSeam": "gap cells at z=-27, x in [-30, -25]",
            "note": "Fills the hole left when the mid-Strip gap widened to x=-30 while the north half stayed at x>=-24.",
        },
    )
    cleaned = apply_clearance(cleaned, extra_obstacles=neighbor_buildings())
    prefix_ids(cleaned)
    # Keep buildings whose trimmed centroid stayed in the west cells.
    kept = []
    for building in cleaned["buildings"]:
        cx = int(building["centerX"] // CELL)
        cz = int(building["centerZ"] // CELL)
        building["cellX"] = cx
        building["cellZ"] = cz
        if (cx, cz) in allowed:
            kept.append(building)
    cleaned["buildings"] = kept
    cleaned["dressing"] = [d for d in cleaned.get("dressing") or [] if (int(d["cellX"]), int(d["cellZ"])) in allowed]
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(cleaned, separators=(",", ":")) + "\n")
    print(
        f"West layout: {len(cleaned['buildings'])} buildings {cleaned.get('buildingCounts')}, "
        f"{len(cleaned.get('roads') or [])} roads, {len(cleaned['dressing'])} dressing, "
        f"cleanup={cleaned.get('cleanup')} clearance={cleaned.get('clearanceStats')}"
    )

    snap = Path("/tmp/ring02-logs/existing-cells")
    snapshot_existing(before, snap)
    emit_ring("ring02", LAYOUT_PATH, cells=west_cells(), write_manifest=False, emit_shell=False)
    restored = restore_existing(before, snap)
    # emit_ring buckets road midpoints into every touched cell, including neighbors
    # that did not previously exist. Drop those stray scenes.
    for path in list(CELL_FOLDER.glob("Vegas_R02_Cell_*.unity")):
        stem = path.stem.replace("Vegas_R02_Cell_", "")
        xs, zs = stem.split("_")
        key = (int(xs), int(zs))
        if key in before or key in allowed:
            continue
        path.unlink()
        meta = Path(str(path) + ".meta")
        if meta.exists():
            meta.unlink()
    ensure_empty_cells(allowed)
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
    roads, walks = road_polygons(cleaned)
    pairs = intersecting_building_pairs(cleaned["buildings"])
    hits = building_road_hits(cleaned["buildings"], roads, walks)
    dress = dressing_violations(cleaned["dressing"], cleaned["buildings"], roads, walks)
    dups = duplicate_ids(cleaned["buildings"])
    disk = existing_ring02_cells()
    missing = sorted(allowed - disk)
    rewritten = []
    for cx, cz in sorted(before):
        src = snap / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        dst = CELL_FOLDER / src.name
        if src.exists() and dst.exists() and src.read_bytes() != dst.read_bytes():
            rewritten.append((cx, cz))
    print(f"West disk cells: {len(allowed) - len(missing)}/{len(allowed)}  restored existing: {restored}  settings added: {added}")
    print(f"Existing Ring 2 cells rewritten: {len(rewritten)}")
    print(
        "Overlap check: "
        f"pairs={len(pairs)} roadHits={len(hits['roadBuildings'])} walkHits={len(hits['walkBuildings'])} "
        f"dressInBuilding={len(dress['inBuilding'])} dressInLane={len(dress['inLane'])} "
        f"dressOffSidewalk={len(dress['offSidewalk'])} dups={len(dups)} "
        f"helperRoadHits={len(overlaps['roadHits'])} helperPairs={overlaps['buildingPairs']}"
    )
    named = [b for b in cleaned["buildings"] if b.get("name")]
    print("Named buildings:")
    for b in sorted(named, key=lambda item: -float(item.get("area") or 0))[:20]:
        print(f"  {b['name']} h={b['height']} cell=({b['cellX']},{b['cellZ']})")
    failed = (
        missing
        or rewritten
        or pairs
        or hits["roadBuildings"]
        or hits["walkBuildings"]
        or dress["inBuilding"]
        or dress["inLane"]
        or dress["offSidewalk"]
        or dups
        or disk != (before | allowed)
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
