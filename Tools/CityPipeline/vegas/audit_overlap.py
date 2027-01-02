#!/usr/bin/env python3
"""Audit stacked city layers, duplicate buildings, and road/building clearance."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from overlap import (  # noqa: E402
    ROOT,
    assemble_ring01_layout,
    building_polygon,
    building_road_hits,
    dressing_violations,
    duplicate_ids,
    intersecting_building_pairs,
    load_json,
    parse_scene_buildings,
    parse_scene_dressing,
    parse_scene_roads,
    ring00_layout,
    road_polygons,
)
from projection import LocalTangentPlane, wgs84_to_utm11n  # noqa: E402

BUILD_SETTINGS = ROOT / "ProjectSettings/EditorBuildSettings.asset"
CATALOG = ROOT / "Assets/StreamingAssets/GabagoolCity/streaming_catalog.json"
LOAD_CFG = ROOT / "Assets/_Project/City/Data/city_load_config.json"
CONFIG = VEGAS / "config.json"


def parse_build_settings() -> list[dict]:
    scenes = []
    current = None
    if not BUILD_SETTINGS.exists():
        return scenes
    for line in BUILD_SETTINGS.read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith("- enabled:"):
            current = {"enabled": stripped.split(":", 1)[1].strip() == "1"}
        elif current is not None and stripped.startswith("path:"):
            current["path"] = stripped.split(":", 1)[1].strip()
            scenes.append(current)
            current = None
    return scenes


def scene_roots_at_origin(path: Path) -> bool:
    if not path.exists():
        return False
    text = path.read_text()
    # First Transform after the root GameObject is the scene root.
    marker = "--- !u!4 &"
    idx = text.find(marker)
    if idx < 0:
        return False
    block = text[idx : idx + 500]
    return "m_LocalPosition: {x: 0, y: 0, z: 0}" in block and "m_Father: {fileID: 0}" in block


def duplicate_cell_files() -> list[str]:
    names: dict[str, list[str]] = defaultdict(list)
    city = ROOT / "Assets/_Project/City"
    for path in city.rglob("*.unity"):
        names[path.stem].append(str(path.relative_to(ROOT)))
    return [f"{name}: {paths}" for name, paths in sorted(names.items()) if len(paths) > 1]


def projection_report() -> dict:
    cfg = load_json(CONFIG)
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    # Cross-check a downtown point against UTM 11N deltas. Local tangent plane
    # should stay within a couple of meters of UTM over the Ring 0 radius.
    samples = [
        (cfg["originLat"], cfg["originLon"]),
        (36.1715, -115.1390),
        (36.1680, -115.1450),
    ]
    utm0 = wgs84_to_utm11n(cfg["originLat"], cfg["originLon"])
    deltas = []
    for lat, lon in samples:
        x, z = proj.to_local(lat, lon)
        e, n = wgs84_to_utm11n(lat, lon)
        dx, dz = (e - utm0[0]) - x, (n - utm0[1]) - z
        deltas.append({"lat": lat, "lon": lon, "local": [round(x, 3), round(z, 3)], "utmDeltaM": round(math.hypot(dx, dz), 3)})
    fremont = load_json(ROOT / "Tools/CityPipeline/districts/fremont.json")
    r0 = ring00_layout()
    web_mercator_like = any(abs(b["centerX"]) > 100000 or abs(b["centerZ"]) > 100000 for b in r0.get("buildings") or [])
    return {
        "anchor": [cfg["originLat"], cfg["originLon"]],
        "ring00Origin": [r0.get("originLat"), r0.get("originLon")],
        "fremontOrigin": [fremont.get("originLat"), fremont.get("originLon")],
        "sameAnchor": [cfg["originLat"], cfg["originLon"]] == [r0.get("originLat"), r0.get("originLon")] == [fremont.get("originLat"), fremont.get("originLon")],
        "utmCrossCheck": deltas,
        "webMercatorLikeCoords": web_mercator_like,
        "projection": cfg.get("projection"),
    }


def layer_report() -> dict:
    settings = parse_build_settings()
    enabled = [s["path"] for s in settings if s["enabled"]]
    catalog = load_json(CATALOG) if CATALOG.exists() else {}
    load_cfg = load_json(LOAD_CFG) if LOAD_CFG.exists() else {}
    districts = catalog.get("districts") or []
    return {
        "buildSettingsEnabled": {
            "block01": [p for p in enabled if "Block01" in p],
            "bootstrap": [p for p in enabled if p.endswith("City_Bootstrap.unity")],
            "fremont": [p for p in enabled if "/Fremont/" in p],
            "vegasR00": [p for p in enabled if "/Vegas_R00/" in p],
            "vegasR01": [p for p in enabled if "/Vegas_R01/" in p],
            "vegasR02": [p for p in enabled if "/Vegas_R02/" in p],
            "firstScene": enabled[0] if enabled else None,
        },
        "catalogDistricts": [
            {
                "id": d.get("id"),
                "kind": d.get("kind"),
                "includeByDefault": d.get("includeByDefault"),
                "cells": len(d.get("cells") or []),
            }
            for d in districts
        ],
        "loadConfig": {
            "startDistrict": load_cfg.get("startDistrict"),
            "loadRing0AtStart": load_cfg.get("loadRing0AtStart"),
            "loadFremontAtStart": load_cfg.get("loadFremontAtStart"),
            "attachCityToPlayScene": load_cfg.get("attachCityToPlayScene"),
        },
        "duplicateCellScenes": duplicate_cell_files(),
        "fremontRootAtOrigin": scene_roots_at_origin(ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity"),
        "ring0RootAtOrigin": scene_roots_at_origin(ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity"),
        "ring1RootAtOrigin": scene_roots_at_origin(ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity"),
    }


def ring_overlap_report(layout: dict, label: str) -> dict:
    buildings = layout.get("buildings") or []
    dressing = layout.get("dressing") or []
    roads, walks = road_polygons(layout)
    pairs = intersecting_building_pairs(buildings, gap=0.0)
    hits = building_road_hits(buildings, roads, walks)
    dress = dressing_violations(dressing, buildings, roads, walks)
    widths = [float(r.get("width") or 0) for r in layout.get("roads") or []]
    sidewalks = [float(r.get("sidewalkWidth") or 0) for r in layout.get("roads") or []]
    return {
        "label": label,
        "buildings": len(buildings),
        "duplicateIds": duplicate_ids(buildings),
        "intersectingBuildingPairs": len(pairs),
        "pairSamples": pairs[:12],
        "roadHitBuildings": len(hits["roadBuildings"]),
        "roadHitPairs": hits["roadPairs"],
        "sidewalkHitBuildings": len(hits["walkBuildings"]),
        "sidewalkHitPairs": hits["walkPairs"],
        "dressing": len(dressing),
        "dressingInBuilding": len(dress["inBuilding"]),
        "dressingInLane": len(dress["inLane"]),
        "dressingOffSidewalk": len(dress["offSidewalk"]),
        "roadWidthMinMax": [min(widths), max(widths)] if widths else None,
        "sidewalkWidthMinMax": [min(sidewalks), max(sidewalks)] if sidewalks else None,
        "roadCount": len(layout.get("roads") or []),
    }


def cross_ring_pairs(a: list[dict], b: list[dict]) -> int:
    from overlap import PolyIndex, polygons_intersect

    polys_b = [building_polygon(x) for x in b]
    index = PolyIndex(polys_b)
    count = 0
    for building in a:
        poly = building_polygon(building)
        count += len(index.hits(poly))
    return count


def scene_instance_report() -> dict:
    report = {}
    for cap in ("Vegas_R00", "Vegas_R01"):
        folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
        ids = []
        dup_in_cell = 0
        roots_offset = 0
        for scene in sorted(folder.glob(f"{cap}_Cell_*.unity")):
            text = scene.read_text()
            buildings = parse_scene_buildings(text)
            names = [b["id"] for b in buildings]
            if len(names) != len(set(names)):
                dup_in_cell += 1
            ids.extend(names)
            if "m_LocalPosition: {x: 0, y: 0, z: 0}" not in text.split("m_Name: " + scene.stem, 1)[-1][:400]:
                # Cell roots are emitted at origin; world positions live on children.
                roots_offset += 0
        report[cap] = {
            "cells": len(list(folder.glob(f"{cap}_Cell_*.unity"))),
            "buildingInstances": len(ids),
            "duplicateIdsAcrossCells": len(ids) - len(set(ids)),
            "cellsWithDuplicateIds": dup_in_cell,
        }
    fremont_ids = []
    for scene in (ROOT / "Assets/_Project/City/Fremont/Cells").glob("Fremont_Cell_*.unity"):
        text = scene.read_text()
        fremont_ids.extend(parse_scene_buildings(text))
    report["Fremont"] = {"buildingInstances": len(fremont_ids)}
    return report


def audit() -> dict:
    r0 = ring00_layout()
    r1 = assemble_ring01_layout()
    r2_buildings = []
    r2_reports = {}
    r2_dir = ROOT / "Assets/_Project/City/Data/ring02"
    if r2_dir.exists():
        for path in sorted(r2_dir.glob("*_layout.json")):
            layout = load_json(path)
            r2_reports[path.stem] = ring_overlap_report(layout, path.stem)
            r2_buildings.extend(layout.get("buildings") or [])
    hall = next((b for b in r0.get("buildings") or [] if b.get("id") == "relation_18772105"), None)
    raw_r1_ids = []
    for frag in r1.get("fragments") or []:
        raw_r1_ids.extend(b.get("id") for b in frag.get("buildings") or [])
    if not raw_r1_ids:
        from overlap import ring01_fragments
        for frag in ring01_fragments():
            raw_r1_ids.extend(b.get("id") for b in frag.get("buildings") or [])
    fremont = load_json(ROOT / "Assets/_Project/City/Data/fremont_layout.json")
    r0_cells = {(int(c["x"]), int(c["z"])) for c in r0.get("cells") or []}
    r1_cells = {(int(c["x"]), int(c["z"])) for c in r1.get("cells") or []}
    report = {
        "projection": projection_report(),
        "layers": layer_report(),
        "ring00": ring_overlap_report(r0, "ring00"),
        "ring01": ring_overlap_report(r1, "ring01"),
        "ring02": r2_reports,
        "businessHall": None if hall is None else {
            "id": hall.get("id"),
            "centerX": hall.get("centerX"),
            "centerZ": hall.get("centerZ"),
            "width": hall.get("width"),
            "depth": hall.get("depth"),
            "present": True,
        },
        "crossRingBuildingPairs": cross_ring_pairs(r0.get("buildings") or [], r1.get("buildings") or []),
        "ring02VsRing1Pairs": cross_ring_pairs(r2_buildings, r1.get("buildings") or []),
        "fremontVsRing0Pairs": cross_ring_pairs(fremont.get("buildings") or [], r0.get("buildings") or []),
        "ringCellOverlap": sorted(r0_cells & r1_cells),
        "scenes": scene_instance_report(),
    }
    layers = report["layers"]["buildSettingsEnabled"]
    overlapping_scenes = 0
    if layers["fremont"] and layers["vegasR00"]:
        overlapping_scenes += len(layers["fremont"])
    if layers["block01"] and report["layers"]["loadConfig"].get("attachCityToPlayScene"):
        overlapping_scenes += 1
    report["overlappingScenesAtStart"] = overlapping_scenes
    report["summary"] = {
        "duplicateBuildings": len(report["ring00"]["duplicateIds"]) + len(duplicate_ids([{"id": i} for i in raw_r1_ids])) + len(report["ring01"]["duplicateIds"]),
        "intersectingPairs": report["ring00"]["intersectingBuildingPairs"]
        + report["ring01"]["intersectingBuildingPairs"]
        + report["crossRingBuildingPairs"],
        "roadBuildingHits": report["ring00"]["roadHitBuildings"] + report["ring01"]["roadHitBuildings"] + sum(r["roadHitBuildings"] for r in r2_reports.values()),
        "sidewalkBuildingHits": report["ring00"]["sidewalkHitBuildings"] + report["ring01"]["sidewalkHitBuildings"] + sum(r["sidewalkHitBuildings"] for r in r2_reports.values()),
        "overlappingScenes": overlapping_scenes,
        "fremontScenesEnabled": len(layers["fremont"]),
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Vegas city overlap and clearance.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    report = audit()
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n")
    if args.json:
        print(text)
    else:
        s = report["summary"]
        print("Vegas overlap audit")
        print(f"  duplicate building ids: {s['duplicateBuildings']}")
        print(f"  intersecting building pairs: {s['intersectingPairs']}")
        print(f"  buildings intersecting roads: {s['roadBuildingHits']}")
        print(f"  buildings intersecting sidewalks: {s['sidewalkBuildingHits']}")
        print(f"  overlapping scenes: {s['overlappingScenes']}")
        print(f"  Fremont scenes enabled in Build Settings: {s['fremontScenesEnabled']}")
        print(f"  ring00 pairs {report['ring00']['intersectingBuildingPairs']} road {report['ring00']['roadHitBuildings']} sidewalk {report['ring00']['sidewalkHitBuildings']}")
        print(f"  ring01 pairs {report['ring01']['intersectingBuildingPairs']} road {report['ring01']['roadHitBuildings']} sidewalk {report['ring01']['sidewalkHitBuildings']}")
        for name, rep in (report.get("ring02") or {}).items():
            print(f"  ring02 {name} pairs {rep['intersectingBuildingPairs']} road {rep['roadHitBuildings']} sidewalk {rep['sidewalkHitBuildings']}")
        hall = report.get("businessHall") or {}
        print(f"  business hall present: {bool(hall.get('present'))} id {hall.get('id')}")
        print(f"  dressing r0 in building/lane/offwalk {report['ring00']['dressingInBuilding']}/{report['ring00']['dressingInLane']}/{report['ring00']['dressingOffSidewalk']}")
        print(f"  dressing r1 in building/lane/offwalk {report['ring01']['dressingInBuilding']}/{report['ring01']['dressingInLane']}/{report['ring01']['dressingOffSidewalk']}")
        print(f"  projection same anchor: {report['projection']['sameAnchor']} webMercatorLike: {report['projection']['webMercatorLikeCoords']}")
        print(f"  ring cell overlap: {len(report['ringCellOverlap'])}")
        print(f"  fremont vs ring0 pairs: {report['fremontVsRing0Pairs']}")
        if report["layers"]["duplicateCellScenes"]:
            print("  duplicate cell scenes:", report["layers"]["duplicateCellScenes"][:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
