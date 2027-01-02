#!/usr/bin/env python3
"""Individual Vegas QA checks. Findings never rewrite other bots' folders."""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import Point
from shapely.ops import unary_union

from collect import (
    collect_layout_entities,
    guid_index,
    list_building_prefabs,
    list_cell_scenes,
    region_claims,
    scan_text_ids,
)
from geom import geojson_polygons, obb_corners, obb_polygon, sat_overlap
from georef import load_bundle, project

KNOWN_RING0_OVERLAP = {frozenset({"way_864027291", "ms_ms_023013100.csv_127"})}
INTERIOR_SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
DOOR_W = 2.4
DOOR_H = 2.8
CLEAR_D = 1.5
POI_COVER_M = 80.0
LANDMARK_COVER_M = 120.0

NAME_POS_RE = re.compile(
    r"m_Name: ([^\n]+)\n(?:.*\n){0,24}?"
    r"  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
    re.M,
)
TEX_RE = re.compile(
    r"- (_BaseMap|_MainTex|_BumpMap|_MaskMap|_MetallicGlossMap|_OcclusionMap|_Cc0Albedo|_Cc0BumpMap|_Cc0MaskMap):\n"
    r"        m_Texture: \{fileID: (\d+)(?:, guid: ([0-9a-f]{32}))?"
)
MAT_GUID_RE = re.compile(r"guid: ([0-9a-f]{32}), type: 2")
MESH_BUILTIN_RE = re.compile(r"m_Mesh: \{fileID: 10202, guid: 0000000000000000e000000000000000")


def finding(severity: str, check: str, message: str, **extra) -> dict:
    rec = {"severity": severity, "check": check, "message": message}
    rec.update(extra)
    return rec


def run_script(root: Path, rel: str, extra: list[str] | None = None) -> dict:
    script = root / rel
    if not script.exists():
        return {"ok": False, "missing": True, "stdout": f"missing {rel}", "code": 2}
    cmd = [sys.executable, str(script)] + (extra or [])
    proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
    out = (proc.stdout or "") + (proc.stderr or "")
    return {"ok": proc.returncode == 0, "missing": False, "stdout": out, "code": proc.returncode}


def check_overlap_62(root: Path) -> dict:
    result = run_script(root, "Tools/CityPipeline/vegas/validate_overlaps.py")
    findings = []
    text = result["stdout"]
    if result["missing"]:
        findings.append(finding("FAIL", "overlap62", "validate_overlaps.py is missing"))
    elif "FAIL:" in text or not result["ok"]:
        pairs = re.findall(r"buildings (\S+) x (\S+)", text)
        unknown = []
        known = []
        for a, b in pairs:
            key = frozenset({a, b})
            if key in KNOWN_RING0_OVERLAP:
                known.append((a, b))
            else:
                unknown.append((a, b))
        road_fail = "FAIL: " in text and "intersect a road" in text
        if unknown or road_fail:
            findings.append(
                finding(
                    "FAIL",
                    "overlap62",
                    f"#62 overlap validator failed ({len(unknown)} new building pairs)",
                    pairs=unknown[:20],
                    report=text[-2000:],
                )
            )
        elif known:
            findings.append(
                finding(
                    "WARN",
                    "overlap62",
                    "Known Ring 0 pair way_864027291 x ms_ms_023013100.csv_127 remains",
                    pairs=known,
                )
            )
        else:
            findings.append(finding("FAIL", "overlap62", "overlap validator failed", report=text[-2000:]))
    else:
        findings.append(finding("PASS", "overlap62", "no building or road overlaps in ring cells"))
    buildings = 0
    m = re.search(r"buildings: (\d+)", text)
    if m:
        buildings = int(m.group(1))
    return {"name": "overlap62", "findings": findings, "buildings": buildings, "raw": text}


def check_road_blockage(root: Path) -> dict:
    layouts = run_script(root, "Tools/CityPipeline/vegas/validate_road_buildings.py", ["--layouts-only"])
    findings = []
    text = layouts["stdout"]
    if layouts["missing"]:
        findings.append(finding("FAIL", "road", "validate_road_buildings.py is missing"))
    elif "FAIL:" in text or not layouts["ok"]:
        findings.append(finding("FAIL", "road", "roads pass through buildings in layouts", report=text[-2000:]))
    else:
        findings.append(finding("PASS", "road", "layout roads do not pass through buildings"))

    extra = check_new_layout_roads(root)
    findings.extend(extra)
    return {"name": "road", "findings": findings, "raw": text}


def _building_poly(b: dict):
    if "centerX" in b and "width" in b:
        return obb_polygon(
            float(b["centerX"]),
            float(b["centerZ"]),
            float(b.get("width") or 8),
            float(b.get("depth") or 8),
            float(b.get("yawDeg") or 0),
        )
    fp = b.get("footprint") or b.get("clear_footprint_xz") or b.get("clearFootprint")
    if fp and len(fp) >= 3:
        pts = []
        for p in fp:
            if isinstance(p, dict):
                pts.append((float(p.get("x", 0)), float(p.get("z", 0))))
            else:
                pts.append((float(p[0]), float(p[1])))
        return obb_polygon(0, 0, 1, 1, 0) if len(pts) < 3 else __import__("shapely.geometry", fromlist=["Polygon"]).Polygon(pts)
    return None


def check_new_layout_roads(root: Path) -> list[dict]:
    findings = []
    data = root / "Assets/_Project/City/Data/vegas"
    if not data.exists():
        findings.append(finding("INFO", "road", "no new vegas layout folder yet"))
        return findings
    hits = 0
    checked = 0
    for path in data.rglob("*.json"):
        try:
            payload = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        buildings = payload.get("buildings") or []
        roads = payload.get("roads") or []
        if not buildings or not roads:
            continue
        checked += 1
        bpolys = []
        for b in buildings:
            poly = _building_poly(b)
            if poly is not None and not poly.is_empty:
                bpolys.append((b.get("id") or b.get("name"), poly))
        for road in roads:
            pts = road.get("points") or []
            width = float(road.get("width") or 8.0)
            if len(pts) < 2:
                continue
            xy = []
            for p in pts:
                if isinstance(p, dict):
                    xy.append((float(p["x"]), float(p["z"])))
                else:
                    xy.append((float(p[0]), float(p[1])))
            from shapely.geometry import LineString

            line = LineString(xy).buffer(width * 0.5, cap_style=2, join_style=2)
            for bid, poly in bpolys:
                if line.intersects(poly) and line.intersection(poly).area > 0.2:
                    hits += 1
                    if hits <= 12:
                        findings.append(
                            finding(
                                "FAIL",
                                "road",
                                f"road {road.get('id')} intersects building {bid}",
                                file=str(path.relative_to(root)),
                            )
                        )
    if checked == 0:
        findings.append(finding("INFO", "road", "new vegas layouts have no building+road pairs yet"))
    elif hits == 0:
        findings.append(finding("PASS", "road", f"new vegas layouts clear of roads ({checked} files)"))
    return findings


def check_region_overlaps(root: Path, bundle: dict) -> dict:
    findings = []
    cfg = bundle["config"]
    regions = bundle.get("regions")
    origin_lat = cfg["originLat"]
    origin_lon = cfg["originLon"]

    def proj(lat, lon):
        return project(lat, lon, origin_lat, origin_lon)

    land = []
    if regions and regions.get("features"):
        for feat in regions["features"]:
            props = feat.get("properties") or {}
            rid = props.get("id") or props.get("folder")
            if rid == "FREEWAYS" or (feat.get("geometry") or {}).get("type") in {"LineString", "MultiLineString"}:
                continue
            polys = geojson_polygons(feat, proj)
            if not polys:
                continue
            land.append((rid, unary_union(polys), props))
        findings.append(
            finding(
                "INFO",
                "regions",
                f"loaded {len(land)} land regions from {bundle.get('regionsPath')}",
            )
        )
        for i, (ida, pa, _) in enumerate(land):
            for idb, pb, _ in land[i + 1 :]:
                if pa.intersects(pb):
                    area = pa.intersection(pb).area
                    if area > 25.0:
                        # Draft street-centerline borders can leave thin slivers.
                        sev = "WARN" if area < 250.0 else "FAIL"
                        findings.append(
                            finding(
                                sev,
                                "regions",
                                f"coordinator regions {ida} and {idb} overlap by {area:.1f} m^2",
                            )
                        )
        if not any(f["severity"] in {"FAIL", "WARN"} and "overlap" in f["message"] for f in findings):
            findings.append(finding("PASS", "regions", "coordinator land regions do not overlap"))
    else:
        findings.append(finding("WARN", "regions", "vegas_regions.geojson is not on this checkout"))

    claims = region_claims(root)
    helper_polys = []
    for claim in claims:
        payload = claim["payload"]
        path = claim["path"]
        if path.endswith("vegas_regions.geojson") or path.endswith("vegas_poi_manifest.json") or path.endswith(
            "vegas_georeference.json"
        ):
            continue
        polys = []
        if isinstance(payload, dict) and payload.get("type") == "FeatureCollection":
            for feat in payload.get("features") or []:
                polys.extend(geojson_polygons(feat, proj))
        elif isinstance(payload, dict) and payload.get("bboxWgs84"):
            bb = payload["bboxWgs84"]
            from geom import bbox_polygon

            polys.append(bbox_polygon(bb["south"], bb["west"], bb["north"], bb["east"], proj))
        elif isinstance(payload, dict) and all(k in payload for k in ("south", "west", "north", "east")):
            from geom import bbox_polygon

            polys.append(bbox_polygon(payload["south"], payload["west"], payload["north"], payload["east"], proj))
        if not polys:
            continue
        union = unary_union(polys)
        helper_polys.append((path, union))
        if land:
            assigned = None
            for rid, rpoly, props in land:
                folder = str(props.get("folder") or "")
                if folder and folder.lower() in path.lower():
                    assigned = (rid, rpoly)
                    break
                if rid and rid.lower() in path.lower():
                    assigned = (rid, rpoly)
                    break
            if assigned:
                outside = union.difference(assigned[1].buffer(8.0))
                if outside.area > 500.0:
                    findings.append(
                        finding(
                            "FAIL",
                            "regions",
                            f"{path} extends {outside.area:.0f} m^2 outside {assigned[0]}",
                        )
                    )
            # valley bbox
            if cfg.get("south") is not None:
                from geom import bbox_polygon

                valley = bbox_polygon(cfg["south"], cfg["west"], cfg["north"], cfg["east"], proj)
                extra = union.difference(valley.buffer(50.0))
                if extra.area > 1000.0:
                    findings.append(
                        finding(
                            "WARN",
                            "regions",
                            f"{path} extends {extra.area:.0f} m^2 outside the valley bbox",
                        )
                    )

    for i, (pa, ga) in enumerate(helper_polys):
        for pb, gb in helper_polys[i + 1 :]:
            if ga.intersects(gb):
                area = ga.intersection(gb).area
                if area > 50.0:
                    findings.append(
                        finding("FAIL", "regions", f"helper claims {pa} and {pb} overlap by {area:.1f} m^2")
                    )

    # buildings vs assigned region when layouts exist
    layouts = collect_layout_entities(root)
    if land and layouts["buildings"]:
        outside = 0
        for b in layouts["buildings"]:
            if "centerX" not in b:
                continue
            pt = Point(float(b["centerX"]), float(b["centerZ"]))
            if not any(poly.buffer(12.0).contains(pt) for _, poly, _ in land):
                # Ring 0-2 sit inside V4-V7; skip if inside valley
                outside += 1
        if outside:
            findings.append(
                finding("INFO", "regions", f"{outside} layout buildings sit outside published land polygons")
            )

    return {"name": "regions", "findings": findings, "helperClaims": [p for p, _ in helper_polys]}


def _placed_points(root: Path, bundle: dict) -> list[tuple[str, float, float]]:
    pts = []
    layouts = collect_layout_entities(root)
    for b in layouts["buildings"]:
        if "centerX" in b:
            pts.append((str(b.get("id") or b.get("name")), float(b["centerX"]), float(b["centerZ"])))
    # landmark / home manifests
    cfg = bundle["config"]
    for folder in (
        root / "Assets/_Project/Landmarks/Vegas",
        root / "Assets/_Project/Homes/Vegas",
        root / "Assets/_Project/Landmarks/LA",
    ):
        if not folder.exists():
            continue
        for path in folder.rglob("*.json"):
            try:
                payload = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            items = []
            if isinstance(payload, dict):
                items = payload.get("landmarks") or payload.get("items") or payload.get("homes") or []
                if payload.get("lat") is not None:
                    items = [payload]
            elif isinstance(payload, list):
                items = payload
            for item in items:
                if not isinstance(item, dict) or item.get("lat") is None:
                    continue
                x, z = project(float(item["lat"]), float(item["lon"]), cfg["originLat"], cfg["originLon"])
                pts.append((str(item.get("id") or item.get("name")), x, z))
    return pts


def check_poi_coverage(root: Path, bundle: dict) -> dict:
    findings = []
    pois = bundle.get("pois")
    if not pois:
        findings.append(finding("WARN", "poi", "vegas_poi_manifest.json is not available"))
        return {"name": "poi", "findings": findings, "covered": 0, "total": 0}

    cfg = bundle["config"]
    placed = _placed_points(root, bundle)
    targets = []
    for poi in pois.get("pois") or []:
        targets.append(("poi", poi))
    for lm in pois.get("landmarkReservations") or []:
        targets.append(("landmark", lm))

    covered = 0
    missing = []
    for kind, item in targets:
        lat, lon = float(item["lat"]), float(item["lon"])
        x, z = project(lat, lon, cfg["originLat"], cfg["originLon"])
        radius = LANDMARK_COVER_M if kind == "landmark" else POI_COVER_M
        hit = None
        for pid, px, pz in placed:
            if math.hypot(px - x, pz - z) <= radius:
                hit = pid
                break
            if item.get("id") and item["id"] in pid:
                hit = pid
                break
        if hit:
            covered += 1
        else:
            missing.append(item.get("id") or item.get("name") or item.get("label"))

    total = len(targets)
    if total == 0:
        findings.append(finding("WARN", "poi", "POI manifest has no pois or landmark reservations"))
    elif missing:
        findings.append(
            finding(
                "WARN",
                "poi",
                f"{covered}/{total} POIs/landmarks have nearby placed content; missing {len(missing)}",
                missing=missing[:40],
            )
        )
    else:
        findings.append(finding("PASS", "poi", f"all {total} POIs/landmarks are covered"))
    return {"name": "poi", "findings": findings, "covered": covered, "total": total, "missing": missing}


def _parse_named_boxes(text: str) -> list[dict]:
    boxes = []
    for match in NAME_POS_RE.finditer(text):
        boxes.append(
            {
                "name": match.group(1),
                "x": float(match.group(2)),
                "y": float(match.group(3)),
                "z": float(match.group(4)),
                "sx": float(match.group(5)),
                "sy": float(match.group(6)),
                "sz": float(match.group(7)),
            }
        )
    return boxes


def check_door_clear_zones(root: Path) -> dict:
    findings = []
    prefabs = list_building_prefabs(root)
    enterable = 0
    blocked = 0
    slots = 0
    missing_slot = 0
    samples = []
    for path in prefabs:
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        if INTERIOR_SLOT_GUID in text or "LAStorefrontInteriorSlot" in text:
            slots += 1
        boxes = _parse_named_boxes(text)
        doors = [b for b in boxes if b["name"] in {"Doorway", "DoorAnchor", "DoorSocket"} or b["name"].startswith("Door")]
        if not doors:
            continue
        enterable += 1
        if INTERIOR_SLOT_GUID not in text and "LAStorefrontInteriorSlot" not in text:
            missing_slot += 1
        door = doors[0]
        # Existing Vegas shells put the door on the -Z face; +Z points inside.
        inward = 1.0 if door["z"] <= 0 else -1.0
        zone_z0 = door["z"]
        zone_z1 = door["z"] + inward * CLEAR_D
        zmin, zmax = min(zone_z0, zone_z1), max(zone_z0, zone_z1)
        xmin, xmax = door["x"] - DOOR_W * 0.5, door["x"] + DOOR_W * 0.5
        blockers = []
        for box in boxes:
            if box["name"] in {
                "Doorway",
                "DoorAnchor",
                "DoorSocket",
                "Floor",
                "Roof",
                "Visual",
                "ArtSwapPoint",
                "RegisterPoint",
                path.stem,
            }:
                continue
            if box["name"].startswith(("Wall_", "Bld_", "LOD", "Impostor")):
                continue
            # Roof and upper shells sit above the walking clear zone.
            if box["y"] - abs(box["sy"]) * 0.5 > DOOR_H:
                continue
            hx, hz = abs(box["sx"]) * 0.5, abs(box["sz"]) * 0.5
            if box["x"] + hx < xmin or box["x"] - hx > xmax:
                continue
            if box["z"] + hz < zmin or box["z"] - hz > zmax:
                continue
            # ignore tiny markers
            if abs(box["sx"]) < 0.2 and abs(box["sz"]) < 0.2:
                continue
            blockers.append(box["name"])
        if blockers:
            blocked += 1
            if len(samples) < 15:
                samples.append({"prefab": str(path.relative_to(root)), "blockers": blockers})

    if enterable == 0:
        findings.append(finding("WARN", "doors", "no Doorway anchors found in Vegas prefabs"))
    elif blocked:
        findings.append(
            finding(
                "FAIL",
                "doors",
                f"{blocked}/{enterable} enterable prefabs have props inside the 1.5 m door clear zone",
                samples=samples,
            )
        )
    else:
        findings.append(finding("PASS", "doors", f"{enterable} doorways keep a 1.5 m x 2.4 m clear zone"))

    if slots == 0:
        findings.append(
            finding(
                "WARN",
                "doors",
                "no LAStorefrontInteriorSlot components found; interiors cannot snap yet",
            )
        )
    else:
        findings.append(finding("INFO", "doors", f"{slots} prefabs carry LAStorefrontInteriorSlot"))
        if missing_slot:
            findings.append(
                finding(
                    "WARN",
                    "doors",
                    f"{missing_slot} enterable prefabs still lack LAStorefrontInteriorSlot",
                )
            )
    return {
        "name": "doors",
        "findings": findings,
        "enterable": enterable,
        "blocked": blocked,
        "slots": slots,
    }


def check_business_ids(root: Path) -> dict:
    findings = []
    layouts = collect_layout_entities(root)
    scanned = scan_text_ids(
        root,
        [
            root / "Assets/_Project/City",
            root / "Assets/_Project/Landmarks/Vegas",
            root / "Assets/_Project/Homes/Vegas",
            root / "Assets/_Project/Interiors",
        ],
    )
    indexes = defaultdict(list)
    stables = defaultdict(list)
    for rec in layouts["businesses"] + scanned:
        if "businessIndex" in rec:
            indexes[int(rec["businessIndex"])].append(rec.get("source"))
        sid = rec.get("stableId") or rec.get("businessId") or rec.get("slotId") or rec.get("id")
        if sid and not str(sid).isdigit():
            stables[str(sid)].append(rec.get("source"))

    dup_idx = {k: v for k, v in indexes.items() if len(v) > 1}
    dup_sid = {k: v for k, v in stables.items() if len(set(v)) > 1}
    reserved = [i for i in indexes if 0 <= i <= 3]
    overflow = [i for i in indexes if i > 1023 or i < 0]

    if not indexes and not stables:
        findings.append(
            finding(
                "WARN",
                "business",
                "no businessIndex or stable business ids found yet; rivals/saves need unique ids",
            )
        )
    if dup_idx:
        findings.append(
            finding("FAIL", "business", f"{len(dup_idx)} duplicate businessIndex values", sample=list(dup_idx)[:20])
        )
    if dup_sid:
        findings.append(
            finding("FAIL", "business", f"{len(dup_sid)} duplicate stable business ids", sample=list(dup_sid)[:20])
        )
    if reserved:
        findings.append(finding("FAIL", "business", f"businessIndex reuses Block01 ids 0-3: {reserved}"))
    if overflow:
        findings.append(
            finding(
                "FAIL",
                "business",
                f"{len(overflow)} businessIndex values sit outside 0..1023 (rival pack uses 10 bits)",
            )
        )
    if indexes and not dup_idx and not reserved and not overflow:
        findings.append(finding("PASS", "business", f"{len(indexes)} unique businessIndex values"))
    if stables and not dup_sid:
        findings.append(finding("PASS", "business", f"{len(stables)} unique stable business ids"))
    return {
        "name": "business",
        "findings": findings,
        "indexCount": len(indexes),
        "stableCount": len(stables),
        "duplicates": len(dup_idx) + len(dup_sid),
    }


def check_navmesh(root: Path) -> dict:
    findings = []
    scenes = list_cell_scenes(root)
    sidewalk_scenes = 0
    nav_surfaces = 0
    mesh_colliders = 0
    box_colliders = 0
    sample_n = min(len(scenes), 80)
    step = max(1, len(scenes) // sample_n) if scenes else 1
    sampled = scenes[::step][:sample_n]
    for path in sampled:
        text = path.read_text(errors="ignore")
        if "m_Name: Sidewalks" in text or "Sidewalk" in text:
            sidewalk_scenes += 1
        if "NavMeshSurface" in text:
            nav_surfaces += 1
        mesh_colliders += text.count("MeshCollider:")
        box_colliders += text.count("BoxCollider:")

    prefabs = list_building_prefabs(root)
    door_prefabs = 0
    static_walk = 0
    prefab_sample = prefabs[:: max(1, len(prefabs) // 60)][:60] if prefabs else []
    for path in prefab_sample:
        text = path.read_text(errors="ignore")
        if "m_Name: Doorway" in text:
            door_prefabs += 1
        if "m_Name: Floor" in text and "m_StaticEditorFlags: 127" in text:
            static_walk += 1
        mesh_colliders += text.count("MeshCollider:")
        box_colliders += text.count("BoxCollider:")

    baked = list((root / "Assets/_Project/City").rglob("*NavMesh*")) if (root / "Assets/_Project/City").exists() else []
    if not scenes:
        findings.append(finding("WARN", "navmesh", "no Vegas cell scenes on this checkout"))
    else:
        if sidewalk_scenes == 0:
            findings.append(finding("FAIL", "navmesh", "sampled cell scenes have no sidewalk geometry"))
        else:
            findings.append(
                finding(
                    "PASS",
                    "navmesh",
                    f"{sidewalk_scenes}/{len(sampled)} sampled cells contain sidewalks",
                )
            )
        if nav_surfaces == 0 and not baked:
            findings.append(
                finding(
                    "WARN",
                    "navmesh",
                    "no NavMeshSurface or baked NavMesh assets in sampled Vegas cells; bake is an in-editor step",
                )
            )
        if mesh_colliders > box_colliders and mesh_colliders > 20:
            findings.append(
                finding(
                    "WARN",
                    "navmesh",
                    f"mesh colliders ({mesh_colliders}) outnumber box colliders ({box_colliders}); bake cost will rise",
                )
            )
        else:
            findings.append(
                finding("INFO", "navmesh", f"colliders in sample: box {box_colliders}, mesh {mesh_colliders}")
            )
    if prefab_sample and door_prefabs < len(prefab_sample) * 0.2:
        findings.append(finding("WARN", "navmesh", "few sampled building prefabs expose a Doorway for interior pathing"))
    return {
        "name": "navmesh",
        "findings": findings,
        "cells": len(scenes),
        "sampled": len(sampled),
        "sidewalkScenes": sidewalk_scenes,
        "navSurfaces": nav_surfaces,
    }


def _material_maps(path: Path) -> dict:
    text = path.read_text(errors="ignore")
    maps = {}
    for match in TEX_RE.finditer(text):
        maps[match.group(1)] = match.group(2) != "0"
    instancing = "m_EnableInstancingVariants: 1" in text
    return {"maps": maps, "instancing": instancing, "textured": any(maps.get(k) for k in ("_BaseMap", "_MainTex", "_Cc0Albedo"))}


def check_quality(root: Path) -> dict:
    findings = []
    index = guid_index(root)
    prefabs = [p for p in list_building_prefabs(root) if p.name.startswith("Bld_")]
    cube_shells = 0
    lod_groups = 0
    facade_runtime = (root / "Assets/_Project/City/Runtime/FabioBot11_Facade/FacadeMeshBuilder.cs").exists()
    untextured_mats = set()
    missing_normal = set()
    missing_mask = set()
    instanced = 0
    mats_seen = set()
    sample = prefabs[:: max(1, len(prefabs) // 120)][:120] if prefabs else []
    for path in sample:
        text = path.read_text(errors="ignore")
        if "LODGroup" in text or "m_Name: LOD0" in text:
            lod_groups += 1
        if MESH_BUILTIN_RE.search(text) and "Wall_Front_Header" in text:
            cube_shells += 1
        for guid in MAT_GUID_RE.findall(text):
            mats_seen.add(guid)
            mat_path = index.get(guid)
            if not mat_path or not mat_path.exists() or mat_path.suffix != ".mat":
                continue
            info = _material_maps(mat_path)
            if info["instancing"]:
                instanced += 1
            if not info["textured"]:
                untextured_mats.add(mat_path.name)
            maps = info["maps"]
            if info["textured"] and not (maps.get("_BumpMap") or maps.get("_Cc0BumpMap")):
                missing_normal.add(mat_path.name)
            if info["textured"] and not (
                maps.get("_MaskMap") or maps.get("_MetallicGlossMap") or maps.get("_Cc0MaskMap") or maps.get("_OcclusionMap")
            ):
                missing_mask.add(mat_path.name)

    if sample:
        findings.append(
            finding(
                "WARN" if cube_shells else "PASS",
                "quality",
                f"{cube_shells}/{len(sample)} sampled building prefabs are still cube-shell YAML"
                + ("; FacadeMeshBuilder adds recessed windows at runtime" if facade_runtime else ""),
            )
        )
        if lod_groups == 0:
            findings.append(
                finding(
                    "FAIL",
                    "quality",
                    "sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them",
                )
            )
        else:
            findings.append(finding("PASS", "quality", f"{lod_groups}/{len(sample)} sampled prefabs have LOD groups"))
    if untextured_mats:
        findings.append(
            finding(
                "FAIL",
                "quality",
                f"{len(untextured_mats)} sampled materials have no albedo map",
                sample=sorted(untextured_mats)[:20],
            )
        )
    if missing_normal:
        findings.append(
            finding(
                "WARN",
                "quality",
                f"{len(missing_normal)} sampled materials lack a normal map",
                sample=sorted(missing_normal)[:20],
            )
        )
    if missing_mask:
        findings.append(
            finding(
                "WARN",
                "quality",
                f"{len(missing_mask)} sampled materials lack mask/ORM/occlusion",
                sample=sorted(missing_mask)[:20],
            )
        )
    if mats_seen:
        findings.append(
            finding(
                "INFO",
                "quality",
                f"{instanced} material slots on sampled prefabs use instancing-enabled materials",
            )
        )
    pbr_lib = root / "Assets/_Project/Art/FabioPbrWeathered"
    cc0 = root / "Assets/_Project/Art/CC0"
    if pbr_lib.exists():
        findings.append(finding("PASS", "quality", "Fabio weathered PBR library is present"))
    else:
        findings.append(finding("WARN", "quality", "Fabio weathered PBR library is missing"))
    if cc0.exists():
        findings.append(finding("PASS", "quality", "CC0 pack from #61 is present"))
    else:
        findings.append(finding("WARN", "quality", "CC0 pack is missing"))
    return {
        "name": "quality",
        "findings": findings,
        "sampledPrefabs": len(sample),
        "cubeShells": cube_shells,
        "lodGroups": lod_groups,
        "untextured": len(untextured_mats),
    }


def check_performance(root: Path) -> dict:
    findings = []
    scenes = list_cell_scenes(root)
    prefabs = list_building_prefabs(root)
    renderers = 0
    cube_meshes = 0
    unique_mats = set()
    bytes_total = 0
    sample_scenes = scenes[:: max(1, len(scenes) // 40)][:40] if scenes else []
    for path in sample_scenes + prefabs[:: max(1, len(prefabs) // 80)][:80]:
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        renderers += text.count("MeshRenderer:")
        cube_meshes += len(MESH_BUILTIN_RE.findall(text))
        unique_mats.update(MAT_GUID_RE.findall(text))
        bytes_total += path.stat().st_size

    # Disk for the committed city.
    city = root / "Assets/_Project/City"
    disk = 0
    if city.exists():
        for path in city.rglob("*"):
            if path.is_file() and path.suffix.lower() not in {".meta"}:
                disk += path.stat().st_size

    est_tris_sample = cube_meshes * 12
    # Extrapolate from sample ratios.
    scene_factor = (len(scenes) / max(1, len(sample_scenes))) if sample_scenes else 1
    prefab_factor = (len(prefabs) / max(1, min(80, len(prefabs)))) if prefabs else 1
    est_draw = int(renderers * max(scene_factor, 1) * 0.35)
    findings.append(
        finding(
            "INFO",
            "perf",
            f"cells {len(scenes)}, prefabs {len(prefabs)}, sampled renderers {renderers}, "
            f"unique materials in sample {len(unique_mats)}, city disk {disk / (1024 ** 2):.1f} MiB",
        )
    )
    findings.append(
        finding(
            "INFO",
            "perf",
            f"sample cube meshes {cube_meshes} (~{est_tris_sample} tris at 12 tris/cube); "
            f"runtime facades add recessed window tris on top of this shell",
        )
    )
    load_cfg = root / "Assets/_Project/City/Data/city_load_config.json"
    streaming = False
    if load_cfg.exists():
        try:
            cfg = json.loads(load_cfg.read_text())
            streaming = not bool(cfg.get("loadRing0AtStart", True)) or True
            if (root / "Assets/_Project/City/Runtime/CityCellStreamer.cs").exists():
                findings.append(
                    finding(
                        "WARN",
                        "perf",
                        "CityCellStreamer still ships; swarm budget wants the full valley loaded up front",
                    )
                )
        except json.JSONDecodeError:
            pass
    lod_missing = True
    return {
        "name": "perf",
        "findings": findings,
        "cells": len(scenes),
        "prefabs": len(prefabs),
        "sampledRenderers": renderers,
        "uniqueMaterialsSample": len(unique_mats),
        "estimatedSampleTris": est_tris_sample,
        "estimatedDrawCalls": est_draw,
        "cityDiskBytes": disk,
        "streamingPresent": streaming,
        "lodMissing": lod_missing,
    }


EXPECTED_CATEGORIES = {
    "Bank": 0,
    "SyndicateBackroom": 1,
    "Nightclub": 2,
    "Bar": 3,
    "Restaurant": 4,
    "Retail": 5,
    "Office": 6,
    "Warehouse": 7,
    "SupplyHub": 8,
    "Casino": 9,
    "Showroom": 10,
    "Buffet": 11,
    "WeddingChapel": 12,
    "PawnShop": 13,
}
REGISTRY_PATHS = (
    "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset",
    "Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset",
)
KIT_GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")
ENUM_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(-?\d+)\s*,?\s*$", re.M)


def _registry_guids(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(errors="ignore")
    # First guid is the registry script; remaining guids are kit assets.
    guids = KIT_GUID_RE.findall(text)
    return guids[1:] if guids else []


def _kit_index(root: Path) -> dict[str, dict]:
    index = {}
    interiors = root / "Assets/_Project/Interiors"
    if not interiors.exists():
        return index
    guid_by_asset = {}
    for meta in interiors.rglob("*.asset.meta"):
        match = re.search(r"^guid: ([0-9a-f]{32})", meta.read_text(errors="ignore"), re.M)
        if match:
            guid_by_asset[match.group(1)] = Path(str(meta)[:-5])
    for guid, asset in guid_by_asset.items():
        if not asset.exists():
            continue
        text = asset.read_text(errors="ignore")
        if "variantId:" not in text and "category:" not in text:
            continue
        cat = re.search(r"^\s*category:\s*(-?\d+)", text, re.M)
        variant = re.search(r"^\s*variantId:\s*(.*)$", text, re.M)
        size = re.search(r"^\s*size:\s*(-?\d+)", text, re.M)
        name = re.search(r"^\s*m_Name:\s*(.*)$", text, re.M)
        index[guid] = {
            "path": str(asset.relative_to(root)),
            "name": (name.group(1).strip() if name else asset.stem),
            "category": int(cat.group(1)) if cat else None,
            "size": int(size.group(1)) if size else None,
            "variantId": variant.group(1).strip() if variant else "",
        }
    return index


def check_interior_registries(root: Path) -> dict:
    findings = []
    enum_path = root / "Assets/_Project/Interiors/LA/Core/LAInteriorCategory.cs"
    enum_map = {}
    if not enum_path.exists():
        findings.append(finding("FAIL", "registry", "LAInteriorCategory.cs is missing"))
    else:
        for name, value in ENUM_RE.findall(enum_path.read_text(errors="ignore")):
            enum_map[name] = int(value)
        missing = [name for name in EXPECTED_CATEGORIES if name not in enum_map]
        extra = [name for name in enum_map if name not in EXPECTED_CATEGORIES]
        drifted = [
            f"{name}={enum_map[name]} expected {EXPECTED_CATEGORIES[name]}"
            for name in EXPECTED_CATEGORIES
            if name in enum_map and enum_map[name] != EXPECTED_CATEGORIES[name]
        ]
        values = list(enum_map.values())
        dup_values = sorted({v for v in values if values.count(v) > 1})
        if missing or drifted or dup_values:
            findings.append(
                finding(
                    "FAIL",
                    "registry",
                    "LAInteriorCategory enum conflicts with the shared 0-13 contract",
                    missing=missing,
                    drifted=drifted,
                    duplicateValues=dup_values,
                )
            )
        else:
            findings.append(finding("PASS", "registry", "LAInteriorCategory keeps stable values 0-13"))
        if extra:
            findings.append(finding("WARN", "registry", f"extra interior categories: {extra}"))

    registries = []
    for rel in REGISTRY_PATHS:
        path = root / rel
        guids = _registry_guids(path)
        registries.append((rel, guids, path.exists()))
        if not path.exists():
            findings.append(finding("FAIL", "registry", f"missing {rel}"))

    if all(exists for _, _, exists in registries):
        a = registries[0][1]
        b = registries[1][1]
        if a != b:
            only_a = [g for g in a if g not in b]
            only_b = [g for g in b if g not in a]
            findings.append(
                finding(
                    "FAIL",
                    "registry",
                    "Core and Resources LAInteriorRegistry copies disagree",
                    onlyCore=only_a[:12],
                    onlyResources=only_b[:12],
                    coreCount=len(a),
                    resourcesCount=len(b),
                )
            )
        else:
            findings.append(finding("PASS", "registry", f"both registry copies list the same {len(a)} kits"))

        dup = sorted({g for g in a if a.count(g) > 1})
        if dup:
            findings.append(finding("FAIL", "registry", f"{len(dup)} kit GUIDs are registered more than once", sample=dup[:12]))

        kits = _kit_index(root)
        missing_kits = [g for g in a if g not in kits]
        if missing_kits:
            findings.append(
                finding("FAIL", "registry", f"{len(missing_kits)} registered kit GUIDs do not resolve", sample=missing_kits[:12])
            )
        unregistered = [info["path"] for guid, info in kits.items() if guid not in a]
        if unregistered:
            findings.append(
                finding(
                    "FAIL",
                    "registry",
                    f"{len(unregistered)} interior kit assets are not in the shared registry",
                    sample=unregistered[:12],
                )
            )
        bad_cat = []
        variant_keys = defaultdict(list)
        for guid in a:
            info = kits.get(guid)
            if not info:
                continue
            cat = info.get("category")
            if cat is None or cat not in EXPECTED_CATEGORIES.values():
                bad_cat.append(info["path"])
            variant_keys[(cat, info.get("size"), info.get("variantId"))].append(info["name"])
        if bad_cat:
            findings.append(finding("FAIL", "registry", f"{len(bad_cat)} kits use a category outside the enum", sample=bad_cat[:12]))
        collisions = {k: v for k, v in variant_keys.items() if k[1] and len(v) > 1}
        if collisions:
            findings.append(
                finding(
                    "WARN",
                    "registry",
                    f"{len(collisions)} category+size+variantId keys are shared by more than one kit",
                    sample=[
                        {"category": k[0], "size": k[1], "variantId": k[2], "kits": v}
                        for k, v in list(collisions.items())[:8]
                    ],
                )
            )
        covered = sorted({kits[g]["category"] for g in a if g in kits and kits[g]["category"] is not None})
        missing_cats = [name for name, value in EXPECTED_CATEGORIES.items() if value not in covered]
        if missing_cats:
            findings.append(finding("WARN", "registry", f"registry has no kits for: {missing_cats}"))
        else:
            findings.append(finding("PASS", "registry", "every shared interior category has at least one registered kit"))

    return {
        "name": "registry",
        "findings": findings,
        "enum": enum_map,
        "registryCounts": {rel: len(guids) for rel, guids, _ in registries},
    }


def check_buildings_audit(root: Path) -> dict:
    findings = []
    script_candidates = [
        root / "tools/validate_buildings.py",
        Path(__file__).resolve().parents[6] / "tools/validate_buildings.py",
    ]
    script = next((p for p in script_candidates if p.exists()), None)
    if script is None:
        findings.append(finding("WARN", "buildings", "tools/validate_buildings.py (#92) is not available"))
        return {"name": "buildings", "findings": findings}

    proc = subprocess.run(
        [sys.executable, str(script), "--repo", str(root), "--no-write"],
        cwd=str(root),
        capture_output=True,
        text=True,
    )
    text = (proc.stdout or "") + (proc.stderr or "")
    dup_names = 0
    orphans = 0
    broken = 0
    dup_guids = 0
    m = re.search(r"(\d+) prefab filenames exist in more than one folder", text)
    if m:
        dup_names = int(m.group(1))
    m = re.search(r"(\d+) building prefabs/kits have no GUID or path references", text)
    if m:
        orphans = int(m.group(1))
    if "No broken project GUID references" in text:
        broken = 0
    else:
        m = re.search(r"(\d+) broken", text)
        broken = int(m.group(1)) if m else (1 if "broken" in text.lower() and proc.returncode else 0)
    if "No duplicate .meta GUIDs" in text:
        dup_guids = 0
    else:
        m = re.search(r"(\d+) duplicate", text)
        dup_guids = int(m.group(1)) if m else 0

    if proc.returncode not in (0, 1) and "Gabagool building audit" not in text:
        findings.append(finding("FAIL", "buildings", "validate_buildings.py failed to run", report=text[-1500:]))
    if broken or dup_guids or proc.returncode == 1:
        findings.append(
            finding(
                "FAIL",
                "buildings",
                f"#92 audit hard failure: broken GUID refs {broken}, duplicate GUIDs {dup_guids}",
                report=text[-1500:],
            )
        )
    else:
        findings.append(finding("PASS", "buildings", "no broken project GUIDs or duplicate .meta GUIDs"))
    if dup_names:
        findings.append(finding("WARN", "buildings", f"{dup_names} duplicate prefab filename groups"))
    if orphans:
        findings.append(finding("WARN", "buildings", f"{orphans} building prefabs/kits have no GUID or path users"))
    if "two LAInteriorRegistry.asset copies currently match" in text:
        findings.append(finding("PASS", "buildings", "building audit agrees the two interior registries match"))
    elif "LAInteriorRegistry" in text:
        findings.append(finding("WARN", "buildings", "building audit reported a registry mismatch"))

    return {
        "name": "buildings",
        "findings": findings,
        "duplicatePrefabNames": dup_names,
        "orphans": orphans,
        "brokenGuids": broken,
        "duplicateGuids": dup_guids,
        "exitCode": proc.returncode,
        "raw": text,
    }


def summarize(findings: list[dict]) -> dict:
    counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "INFO": 0}
    for item in findings:
        counts[item["severity"]] = counts.get(item["severity"], 0) + 1
    status = "FAIL" if counts["FAIL"] else ("WARN" if counts["WARN"] else "PASS")
    return {"status": status, "counts": counts}
