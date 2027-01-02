#!/usr/bin/env python3
"""Fill the uncovered Ring 2 south-east block east of the south half.

South half owns x [-30, -16], z [-74, -49].
The mid-Strip gap owns z [-48, -27] across x [-30, -10].
That leaves x [-15, -10], z [-74, -49] with no scenes, so the east edge
of the south Strip does not meet the gap. This helper builds only those
cells and restores any existing Ring 2 scenes.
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
from ring02_north import CELL, CELL_FOLDER, clean_layout, ensure_empty_cells, recount_overlaps  # noqa: E402

SE_X_MIN = -15
SE_X_MAX = -10
SE_Z_MIN = -74
SE_Z_MAX = -49
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring02/southeast_layout.json"
SOURCE_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02_layout.json"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"
NORTH_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/north_layout.json"
GAP_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/gap_layout.json"
SOUTH_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/south_layout.json"
WEST_LAYOUT = ROOT / "Assets/_Project/City/Data/ring02/west_layout.json"
CACHE = PIPELINE / ".cache" / "vegas"


def se_cells() -> list[tuple[int, int]]:
    return [(x, z) for x in range(SE_X_MIN, SE_X_MAX + 1) for z in range(SE_Z_MIN, SE_Z_MAX + 1)]


def in_se_aabb(x: float, z: float, pad: float = 80.0) -> bool:
    return (
        SE_X_MIN * CELL - pad <= x <= (SE_X_MAX + 1) * CELL + pad
        and SE_Z_MIN * CELL - pad <= z <= (SE_Z_MAX + 1) * CELL + pad
    )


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
    for path in (NORTH_LAYOUT, GAP_LAYOUT, SOUTH_LAYOUT, WEST_LAYOUT):
        if path.exists():
            buildings.extend(json.loads(path.read_text()).get("buildings") or [])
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
        if meta_src.exists():
            shutil.copy2(meta_src, Path(str(dst) + ".meta"))
    return restored


def prune_stray(before: set[tuple[int, int]], allowed: set[tuple[int, int]]) -> int:
    removed = 0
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
        removed += 1
    return removed


def prefix_ids(layout: dict) -> None:
    for building in layout.get("buildings") or []:
        raw = str(building["id"])
        if raw.startswith("r02e_"):
            continue
        for prefix in ("r02w_", "r02g_", "r02s_", "r02_"):
            if raw.startswith(prefix):
                raw = raw[len(prefix):]
                break
        building["id"] = "r02e_" + raw


def merge_southeast_osm() -> None:
    dest = CACHE / "ring02_osm.json"
    extra = CACHE / "ring02_southeast_osm.json"
    if not extra.exists():
        raise SystemExit("Missing southeast OSM cache")
    base = json.loads(dest.read_text()) if dest.exists() else {"elements": []}
    more = json.loads(extra.read_text())
    merged = {(el.get("type"), el.get("id")): el for el in base.get("elements") or []}
    for el in more.get("elements") or []:
        merged[(el.get("type"), el.get("id"))] = el
    dest.write_text(json.dumps({"elements": list(merged.values())}))
    print(f"Merged OSM elements: {len(merged)}")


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
        for cx, cz in se_cells():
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
        ring["southeastLayoutPath"] = "Assets/_Project/City/Data/ring02/southeast_layout.json"
        ring["southeastBoundary"] = layout["boundary"]
        ring["cells"] = [previous[k] for k in sorted(previous)]
        ring["cellCount"] = len(previous)
        break
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")


def add_build_settings() -> int:
    text = BUILD_SETTINGS.read_text()
    added = 0
    insert = []
    for cx, cz in se_cells():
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
    merge_southeast_osm()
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

    allowed = set(se_cells())
    before = existing_ring02_cells()
    overlap_existing = before & allowed
    if overlap_existing:
        raise SystemExit(f"South-east cells already exist, refusing to duplicate: {sorted(overlap_existing)[:8]}")

    source = build_ring("ring02", cells=se_cells())
    layout = json.loads(Path(source).read_text())
    cleaned = clean_layout(
        layout,
        allowed=allowed,
        aabb_fn=in_se_aabb,
        half="southeast",
        boundary={
            "owns": "Ring 2 south-east block east of the south half",
            "cellX": [SE_X_MIN, SE_X_MAX],
            "cellZ": [SE_Z_MIN, SE_Z_MAX],
            "westSeam": "south-half cells at x=-16, z in [-74, -49]",
            "northSeam": "gap cells at z=-48, x in [-15, -10]",
            "note": "South half stopped at x=-16 while the gap continued to x=-10.",
        },
    )
    cleaned = apply_clearance(cleaned, extra_obstacles=neighbor_buildings())
    prefix_ids(cleaned)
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
    LAYOUT_PATH.write_text(json.dumps(cleaned, separators=(",", ":")) + "\n")
    print(
        f"South-east layout: {len(cleaned['buildings'])} buildings {cleaned.get('buildingCounts')}, "
        f"{len(cleaned.get('roads') or [])} roads, {len(cleaned['dressing'])} dressing, "
        f"cleanup={cleaned.get('cleanup')} clearance={cleaned.get('clearanceStats')}"
    )

    snap = Path("/tmp/ring02-logs/existing-cells-se")
    snapshot_existing(before, snap)
    emit_ring("ring02", LAYOUT_PATH, cells=se_cells(), write_manifest=False, emit_shell=False)
    restored = restore_existing(before, snap)
    pruned = prune_stray(before, allowed)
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

    roads, walks = road_polygons(cleaned)
    pairs = intersecting_building_pairs(cleaned["buildings"])
    hits = building_road_hits(cleaned["buildings"], roads, walks)
    dress = dressing_violations(cleaned["dressing"], cleaned["buildings"], roads, walks)
    dups = duplicate_ids(cleaned["buildings"])
    overlaps = recount_overlaps(cleaned)
    disk = existing_ring02_cells()
    missing = sorted(allowed - disk)
    rewritten = []
    for cx, cz in sorted(before):
        src = snap / f"Vegas_R02_Cell_{cx}_{cz}.unity"
        dst = CELL_FOLDER / src.name
        if src.exists() and dst.exists() and src.read_bytes() != dst.read_bytes():
            rewritten.append((cx, cz))
    print(f"SE disk: {len(allowed)-len(missing)}/{len(allowed)} restored={restored} pruned={pruned} settings={added}")
    print(f"Existing rewritten: {len(rewritten)}")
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
    failed = missing or rewritten or pairs or hits["roadBuildings"] or hits["walkBuildings"] or dress["inBuilding"] or dress["inLane"] or dress["offSidewalk"] or dups
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
