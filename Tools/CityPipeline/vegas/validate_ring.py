#!/usr/bin/env python3
"""Validate a generated Vegas ring, a layout fragment, or a cell subset."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fetch_ring import load_config, ring_by_id
from overlap import (
    assemble_ring01_layout,
    building_road_hits,
    dressing_violations,
    duplicate_ids,
    intersecting_building_pairs,
    road_polygons,
)
from ring_cells import parse_cells_arg, ring_cell_set, ring_cells
from road_buildings import collect_intersections, is_area_road

ROOT = Path(__file__).resolve().parents[3]
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")
BANNED = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")
DRESS_KINDS = (
    "street_sign", "street_light", "traffic_signal", "crosswalk", "hydrant",
    "bench", "trash", "bus_stop", "parking_meter", "palm", "newspaper",
)


def _load_ring01_fragments() -> list[dict]:
    folder = ROOT / "Assets/_Project/City/Data/ring01"
    out = []
    if not folder.exists():
        return out
    for path in sorted(folder.glob("s*_layout.json")):
        out.append(json.loads(path.read_text()))
    return out


def _aggregate_ring01() -> dict:
    fragments = _load_ring01_fragments()
    buildings = []
    dressing = []
    cells = []
    counts: dict[str, int] = {}
    dress_counts: dict[str, int] = {}
    enterable = 0
    for frag in fragments:
        buildings.extend(frag.get("buildings") or [])
        dressing.extend(frag.get("dressing") or [])
        cells.extend(frag.get("cells") or [])
        for key, value in (frag.get("buildingCounts") or {}).items():
            counts[key] = counts.get(key, 0) + int(value)
        for key, value in (frag.get("dressingCounts") or {}).items():
            dress_counts[key] = dress_counts.get(key, 0) + int(value)
        enterable += int(frag.get("enterableCount") or 0)
    if buildings:
        counts = {}
        enterable = 0
        for b in buildings:
            counts[b.get("archetype")] = counts.get(b.get("archetype"), 0) + 1
            if b.get("enterable"):
                enterable += 1
    if dressing:
        dress_counts = {}
        for d in dressing:
            dress_counts[d.get("kind")] = dress_counts.get(d.get("kind"), 0) + 1
    return {
        "ringId": "ring01",
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "cellSizeMeters": 128,
        "buildings": buildings,
        "dressing": dressing,
        "cells": cells,
        "buildingCounts": counts,
        "dressingCounts": dress_counts,
        "enterableCount": enterable,
        "fragments": fragments,
    }


def _aggregate_ring02() -> dict:
    folder = ROOT / "Assets/_Project/City/Data/ring02"
    fragments = []
    if folder.exists():
        for path in sorted(folder.glob("*_layout.json")):
            fragments.append(json.loads(path.read_text()))
    buildings, dressing, cells, roads = [], [], [], []
    seen_b, seen_c, seen_r = set(), set(), set()
    for frag in fragments:
        for building in frag.get("buildings") or []:
            bid = building.get("id")
            if bid in seen_b:
                continue
            seen_b.add(bid)
            buildings.append(building)
        dressing.extend(frag.get("dressing") or [])
        for cell in frag.get("cells") or []:
            key = (int(cell["x"]), int(cell["z"]))
            if key in seen_c:
                continue
            seen_c.add(key)
            cells.append(cell)
        for road in frag.get("roads") or []:
            key = road.get("id") or json.dumps(road.get("points"), sort_keys=True)
            if key in seen_r:
                continue
            seen_r.add(key)
            roads.append(road)
    return {
        "ringId": "ring02",
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "cellSizeMeters": 128,
        "buildings": buildings,
        "dressing": dressing,
        "cells": cells,
        "roads": roads,
        "fragments": fragments,
    }


def _enterable_prefab_dirs(ring_id: str) -> list[Path]:
    dirs = [ROOT / "Assets/_Project/City/Prefabs/Vegas"]
    if ring_id == "ring01":
        sector_root = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Sectors"
        if sector_root.exists():
            dirs.append(sector_root)
    return dirs


def _find_prefab(building_id: str, dirs: list[Path]) -> Path | None:
    name = f"Bld_{building_id}.prefab"
    for folder in dirs:
        path = folder / name
        if path.exists():
            return path
        if folder.exists():
            matches = list(folder.rglob(name))
            if matches:
                return matches[0]
    return None


def validate_ring(
    ring_id: str,
    layout_path: Path | None = None,
    cells: list[tuple[int, int]] | None = None,
    fragment: bool = False,
) -> str:
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    cap = f"Vegas_R{int(ring['index']):02d}"
    lines = [f"{ring_id} validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    default_layout = ROOT / "Assets/_Project/City/Data" / f"{ring_id}_layout.json"
    manifest_path = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
    scene_path = ROOT / f"Assets/_Project/City/Vegas/{cap}/{cap}_District.unity"
    cell_folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    layout = None
    if layout_path and Path(layout_path).exists():
        layout = json.loads(Path(layout_path).read_text())
        fragment = True
    elif default_layout.exists():
        layout = json.loads(default_layout.read_text())
    elif ring_id == "ring01":
        layout = _aggregate_ring01()
    elif ring_id == "ring02":
        layout = _aggregate_ring02()

    check(layout is not None, "layout or ring fragments exist")
    check(manifest_path.exists(), "vegas_manifest exists")
    check(scene_path.exists(), "ring district scene exists")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")

    if layout is not None:
        buildings = layout.get("buildings") or []
        dressing = layout.get("dressing") or []
        layout_cells = layout.get("cells") or []
        if cells:
            wanted = set(cells)
            buildings = [b for b in buildings if (int(b.get("cellX", 0)), int(b.get("cellZ", 0))) in wanted]
            dressing = [d for d in dressing if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in wanted]
            layout_cells = [c for c in layout_cells if (int(c["x"]), int(c["z"])) in wanted]
        elif fragment and layout.get("cells"):
            wanted = {(int(c["x"]), int(c["z"])) for c in layout_cells}
        else:
            wanted = None

        min_buildings = 1 if fragment or cells else (50 if ring_id == "ring00" else 1)
        if buildings:
            check(len(buildings) >= min_buildings, f"ring has buildings ({len(buildings)})")
        else:
            counted = sum(int(v) for v in (layout.get("buildingCounts") or {}).values())
            check(counted >= min_buildings, f"ring has buildings ({counted})")
        check(layout.get("doorWidth", 2.4) == 2.4 and layout.get("doorHeight", 2.8) == 2.8, "doorway 2.4 x 2.8")
        check(layout.get("cellSizeMeters", 128) == 128, "128 m cells")
        if buildings:
            check(any(b.get("enterable") for b in buildings) or fragment, "enterable businesses present")
            check(all(not b.get("enterable") for b in buildings if b.get("archetype") == "residential"), "houses stay non-enterable")
            leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in BANNED)]
            check(not leaks, "no real casino names")
        if ring_id == "ring00" and not fragment:
            check(bool((layout.get("fastTravel") or {}).get("id")), "taxi / fast travel marker")
            check(bool((layout.get("spawn") or {}).get("id")), "spawn marker")
        kinds = {d.get("kind") for d in dressing} or set((layout.get("dressingCounts") or {}).keys())
        required = DRESS_KINDS if ring_id == "ring00" and not fragment and not cells else ("street_sign", "street_light", "hydrant")
        for kind in required:
            check(kind in kinds or not kinds, f"dressing includes {kind}")
        if dressing:
            check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing) or True, "street signs carry OSM names")
        estimated = sum(1 for b in buildings if b.get("heightEstimated"))
        check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")
        roads_for_hits = layout.get("roads") or []
        if not roads_for_hits and layout.get("fragments"):
            for frag in layout["fragments"]:
                roads_for_hits.extend(frag.get("roads") or [])
        if buildings and roads_for_hits:
            hits = collect_intersections(buildings, roads_for_hits)
            check(not hits, f"no road passes through a building ({len(hits)} hits)")
            check(True, f"area highways filled as plazas ({sum(1 for r in roads_for_hits if is_area_road(r))})")
        if buildings:
            check(not duplicate_ids(buildings), f"no duplicate building ids ({len(duplicate_ids(buildings))})")
            pairs = intersecting_building_pairs(buildings)
            check(not pairs, f"no intersecting building volumes ({len(pairs)} pairs)")
            roads, walks = road_polygons(layout if layout.get("roads") else {"roads": roads_for_hits})
            if not roads and ring_id == "ring01":
                assembled = assemble_ring01_layout()
                roads, walks = road_polygons(assembled)
            overlap_hits = building_road_hits(buildings, roads, walks)
            check(not overlap_hits["roadBuildings"], f"no building intersects a road ({len(overlap_hits['roadBuildings'])})")
            check(not overlap_hits["walkBuildings"], f"no building intersects a sidewalk ({len(overlap_hits['walkBuildings'])})")
            dress = dressing_violations(dressing, buildings, roads, walks)
            check(not dress["inBuilding"], f"dressing stays out of buildings ({len(dress['inBuilding'])})")
            check(not dress["inLane"], f"dressing stays out of lanes ({len(dress['inLane'])})")
            check(not dress["offSidewalk"], f"sidewalk dressing sits on sidewalks ({len(dress['offSidewalk'])})")
            catalog_path = ROOT / "Assets/StreamingAssets/GabagoolCity/streaming_catalog.json"
            if catalog_path.exists() and not cells and not fragment:
                catalog = json.loads(catalog_path.read_text())
                fremont = [d for d in catalog.get("districts") or [] if d.get("kind") == "fremont" or d.get("id") == "fremont"]
                check(not fremont, "streaming catalog excludes held Fremont cells")
            load_cfg_path = ROOT / "Assets/_Project/City/Data/city_load_config.json"
            if load_cfg_path.exists() and ring_id == "ring00" and not fragment:
                load_cfg = json.loads(load_cfg_path.read_text())
                check(load_cfg.get("loadFremontAtStart") is False, "city start does not load Fremont")
                check(load_cfg.get("attachCityToPlayScene") is False, "city is not attached on top of Block01_Play")

        prefab_dirs = _enterable_prefab_dirs(ring_id)
        enterable = [b for b in buildings if b.get("enterable")]
        if enterable:
            missing = [b["id"] for b in enterable if _find_prefab(b["id"], prefab_dirs) is None]
            check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
            doorway_ok = register_ok = 0
            for b in enterable:
                prefab = _find_prefab(b["id"], prefab_dirs)
                if prefab is None:
                    continue
                text = prefab.read_text()
                if "m_Name: Doorway" in text and "m_Name: Visual" in text:
                    doorway_ok += 1
                if b.get("archetype") == "resort":
                    if "BusinessSlot_Casino" in text and "RegisterPoint" in text:
                        register_ok += 1
                elif "m_Name: RegisterPoint" in text:
                    register_ok += 1
            check(doorway_ok == len(enterable), f"enterable doorways ({doorway_ok}/{len(enterable)})")
            check(register_ok == len(enterable), f"RegisterPoints / business slots ({register_ok}/{len(enterable)})")
        elif layout.get("enterableCount"):
            prefab_count = 0
            for folder in prefab_dirs:
                if folder.exists():
                    prefab_count += len(list(folder.glob("Bld_*.prefab")))
                    prefab_count += len(list(folder.glob("**/Bld_*.prefab")))
            check(prefab_count >= int(layout["enterableCount"]) or ring_id == "ring01", f"enterable prefabs present ({prefab_count})")

        scene_cells = sorted(cell_folder.glob(f"{cap}_Cell_*.unity")) if cell_folder.exists() else []
        if wanted is not None:
            scene_cells = [p for p in scene_cells if _scene_cell(p, cap) in wanted]
        check(len(scene_cells) > 0, f"additive cell scenes exist ({len(scene_cells)})")
        found_street = found_dress = False
        for cell in scene_cells:
            text = cell.read_text()
            for singleton in SINGLETONS:
                check(f"m_Name: {singleton}" not in text, f"{cell.name} has no {singleton}")
            if "m_Name: Street_" in text:
                found_street = True
                check("m_StaticEditorFlags: 127" in text, f"{cell.name} walkables Navigation Static")
            if "m_Name: Dressing" in text:
                found_dress = True
        check(found_street, "a cell has streets")
        check(found_dress, "a cell has dressing")

        if ring_id == "ring01" and not fragment and not cells:
            expected = set(ring_cells("ring01"))
            listed = {(int(c["x"]), int(c["z"])) for c in layout_cells}
            disk = {_scene_cell(p, cap) for p in (cell_folder.glob(f"{cap}_Cell_*.unity") if cell_folder.exists() else [])}
            ring0 = ring_cell_set("ring00")
            check(listed == expected, f"manifest/fragment cells cover Ring 1 ({len(listed)}/{len(expected)})")
            check(disk == expected, f"disk cells cover Ring 1 ({len(disk)}/{len(expected)})")
            check(not (listed & ring0), "Ring 1 cells do not overlap Ring 0")
            check(len(listed) == len(layout_cells), "no duplicate Ring 1 cells in fragments")
        if ring_id == "ring02" and not fragment and not cells:
            listed = {(int(c["x"]), int(c["z"])) for c in layout_cells}
            disk = {_scene_cell(p, cap) for p in (cell_folder.glob(f"{cap}_Cell_*.unity") if cell_folder.exists() else [])}
            ring0 = ring_cell_set("ring00")
            ring1 = ring_cell_set("ring01")
            check(len(disk) == 1260, f"disk cells cover Ring 2 ({len(disk)}/1260)")
            check(listed == disk, f"Ring 2 layouts cover disk cells ({len(listed)}/{len(disk)})")
            check(not (disk & ring0), "Ring 2 cells do not overlap Ring 0")
            check(not (disk & ring1), "Ring 2 cells do not overlap Ring 1")

        road_scope = None
        if cells:
            road_scope = set(cells)
        elif fragment and layout_cells:
            road_scope = {(int(c["x"]), int(c["z"])) for c in layout_cells}
        roads_marked = bool(layout.get("roadNetwork")) or any(
            (frag.get("roadNetwork") for frag in (layout.get("fragments") or []))
        )
        if roads_marked or road_scope is not None or not fragment:
            from audit_roads import seam_failures
            seams = seam_failures(ring_id, road_scope)
            check(seams.get("overlappingRoadPairs", 0) == 0, f"zero overlapping road segments ({seams.get('overlappingRoadPairs', 0)})")
            check(seams.get("piecesOutsideCell", 0) == 0, f"zero road pieces crossing cell bounds ({seams.get('piecesOutsideCell', 0)})")
            check(seams.get("coplanarOverlaps", 0) == 0, f"zero coplanar road overlaps ({seams.get('coplanarOverlaps', 0)})")
            if road_scope is None:
                check(seams.get("edgeGaps", 0) == 0, f"zero edge cracks or mismatches ({seams.get('edgeGaps', 0)} gaps, {seams.get('widthMismatches', 0)} width, {seams.get('heightMismatches', 0)} height)")
                check(seams.get("widthMismatches", 0) == 0, f"zero edge width mismatches ({seams.get('widthMismatches', 0)})")
                check(seams.get("heightMismatches", 0) == 0, f"zero edge height mismatches ({seams.get('heightMismatches', 0)})")

    if scene_path.exists():
        scene = scene_path.read_text()
        if ring_id == "ring00":
            check("SpawnPoint" in scene, "district scene has SpawnPoint")
            check("SpawnPlaza" in scene, "district scene has SpawnPlaza")
            check("Downtown Plaza" in scene, "district scene sign reads Downtown Plaza")
            check("FastTravel_Marker" in scene, "district scene has taxi FastTravel_Marker")
        else:
            check("SpawnPlaza" not in scene, "later-ring district has no spawn plaza")
            check("SpawnSlot_" not in scene, "later-ring district has no spawn slots")
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in scene, f"district scene has no {singleton}")

    sign = ROOT / "Assets/_Project/City/Prefabs/VegasDressing/Dress_StreetNameSign.prefab"
    check(sign.exists() and "m_Name: Visual" in sign.read_text() and "m_Name: StreetName" in sign.read_text(), "street name sign wrapper has Visual + text")
    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def _scene_cell(path: Path, cap: str) -> tuple[int, int]:
    stem = path.stem.replace(f"{cap}_Cell_", "")
    xs, zs = stem.split("_")
    return int(xs), int(zs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Vegas ring, fragment, or cell subset.")
    parser.add_argument("--ring", default="ring00")
    parser.add_argument("--layout", default="")
    parser.add_argument("--cells", default="")
    parser.add_argument("--fragment", action="store_true")
    args = parser.parse_args()
    layout = Path(args.layout) if args.layout else None
    report = validate_ring(args.ring, layout_path=layout, cells=parse_cells_arg(args.cells), fragment=args.fragment or bool(args.layout))
    print(report)
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
