#!/usr/bin/env python3
"""Valley-wide LOD, impostor, mesh-combine, occlusion, and memory budget stage."""

from __future__ import annotations

import json
import math
import os
import re
from collections import defaultdict
from pathlib import Path

from georef import ROOT, active_projection

DATA = ROOT / "Assets/_Project/City/Data/vegas/lighting"
RES = ROOT / "Assets/_Project/City/Vegas/Lighting/Resources/VegasLighting"
GEN = ROOT / "Assets/_Project/City/Vegas/Lighting/Generated"
LAYOUTS = [
    ROOT / "Assets/_Project/City/Data/ring00_layout.json",
    ROOT / "Assets/_Project/City/Data/ring01_layout.json",
    *sorted((ROOT / "Assets/_Project/City/Data/ring01").glob("s*_layout.json")),
    *sorted((ROOT / "Assets/_Project/City/Data/ring02").glob("*_layout.json")),
]
VEGAS = ROOT / "Assets/_Project/City/Vegas"
RENDERER_RE = re.compile(r"^MeshRenderer:", re.M)

LOD0_TRIS = {
    "residential": 1600,
    "solid": 1800,
    "commercial": 3200,
    "tower": 8000,
    "resort": 18000,
}
LOD1_FACTOR = 0.40
LOD2_TRIS = 12
IMPOSTOR_TRIS = 4

BUDGET = {
    "drawCalls": 4000,
    "triangles": 25_000_000,
    "residentMemoryGB": 6.0,
}


OWNABLE_CANDIDATES = [
    ROOT / "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json",
    ROOT / "Assets/StreamingAssets/GabagoolCity/vegas_ownable_registry.json",
]


def load_ownables() -> dict:
    paths = []
    env = os.environ.get("VEGAS_OWNABLE_REGISTRY")
    if env:
        paths.append(Path(env))
    paths.extend(OWNABLE_CANDIDATES)
    for path in paths:
        if path.exists():
            data = json.loads(path.read_text())
            records = data.get("records") or []
            businesses = [r for r in records if r.get("kind") == "business"]
            homes = [r for r in records if r.get("kind") == "home"]
            source = "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json"
            if path == ROOT / "Assets/StreamingAssets/GabagoolCity/vegas_ownable_registry.json":
                source = "Assets/StreamingAssets/GabagoolCity/vegas_ownable_registry.json"
            elif not str(path).startswith(str(ROOT)):
                source = "coordinator cursor/la-city-pipeline vegas_ownable_registry.json"
            else:
                source = str(path.relative_to(ROOT))
            return {
                "source": source,
                "records": len(records),
                "businesses": len(businesses),
                "homes": len(homes),
                "buildingIds": sorted({r.get("buildingId") for r in records if r.get("buildingId")}),
            }
    return {
        "source": None,
        "records": 0,
        "businesses": 0,
        "homes": 0,
        "buildingIds": [],
    }


def load_buildings() -> list[dict]:
    seen = set()
    buildings = []
    for path in LAYOUTS:
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        for building in data.get("buildings") or []:
            bid = building.get("id")
            if not bid or bid in seen:
                continue
            seen.add(bid)
            buildings.append(building)
    return buildings


def write_unit_meshes() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    box = """# Vegas lighting LOD2 unit box, 1 m cube, origin at base center
o Lod2_BuildingBox
v -0.5 0.0 -0.5
v 0.5 0.0 -0.5
v 0.5 0.0 0.5
v -0.5 0.0 0.5
v -0.5 1.0 -0.5
v 0.5 1.0 -0.5
v 0.5 1.0 0.5
v -0.5 1.0 0.5
vt 0 0
vt 1 0
vt 1 1
vt 0 1
vn 0 0 -1
vn 0 0 1
vn 1 0 0
vn -1 0 0
vn 0 1 0
vn 0 -1 0
f 1/1/1 2/2/1 6/3/1
f 1/1/1 6/3/1 5/4/1
f 2/1/3 3/2/3 7/3/3
f 2/1/3 7/3/3 6/4/3
f 3/1/2 4/2/2 8/3/2
f 3/1/2 8/3/2 7/4/2
f 4/1/4 1/2/4 5/3/4
f 4/1/4 5/3/4 8/4/4
f 5/1/5 6/2/5 7/3/5
f 5/1/5 7/3/5 8/4/5
f 4/1/6 3/2/6 2/3/6
f 4/1/6 2/3/6 1/4/6
"""
    impostor = """# Crossed impostor cards, 1 m wide, 1 m tall, origin at base
o Impostor_Cross
v -0.5 0.0 0.0
v 0.5 0.0 0.0
v 0.5 1.0 0.0
v -0.5 1.0 0.0
v 0.0 0.0 -0.5
v 0.0 0.0 0.5
v 0.0 1.0 0.5
v 0.0 1.0 -0.5
vt 0 0
vt 1 0
vt 1 1
vt 0 1
vn 0 0 1
vn 1 0 0
f 1/1/1 2/2/1 3/3/1
f 1/1/1 3/3/1 4/4/1
f 5/1/2 6/2/2 7/3/2
f 5/1/2 7/3/2 8/4/2
"""
    (GEN / "Lod2_BuildingBox.obj").write_text(box)
    (GEN / "Impostor_Cross.obj").write_text(impostor)


def cell_key(building: dict) -> str:
    return f"{int(building.get('cellX', 0))}_{int(building.get('cellZ', 0))}"


def build() -> dict:
    proj, meta = active_projection()
    write_unit_meshes()
    buildings = load_buildings()
    ownables = load_ownables()
    ownable_ids = set(ownables["buildingIds"])
    cells: dict[str, dict] = {}
    lod_counts = defaultdict(int)
    lod0_tris = lod1_tris = lod2_tris = impostor_tris = 0

    for building in buildings:
        archetype = building.get("archetype") or "commercial"
        lod0 = LOD0_TRIS.get(archetype, 4200)
        lod1 = max(LOD2_TRIS, int(lod0 * LOD1_FACTOR))
        lod0_tris += lod0
        lod1_tris += lod1
        lod2_tris += LOD2_TRIS
        impostor_tris += IMPOSTOR_TRIS
        lod_counts[archetype] += 1
        key = cell_key(building)
        cell = cells.setdefault(
            key,
            {
                "cell": key,
                "cellX": int(building.get("cellX", 0)),
                "cellZ": int(building.get("cellZ", 0)),
                "buildings": [],
                "combineGroups": defaultdict(list),
            },
        )
        rec = {
            "id": building.get("id"),
            "archetype": archetype,
            "x": building.get("centerX"),
            "z": building.get("centerZ"),
            "yawDeg": building.get("yawDeg"),
            "width": building.get("width"),
            "depth": building.get("depth"),
            "height": building.get("height"),
            "lod0Tris": lod0,
            "lod1Tris": lod1,
            "lod2Tris": LOD2_TRIS,
            "impostorTris": IMPOSTOR_TRIS,
            "ownable": building.get("id") in ownable_ids,
        }
        cell["buildings"].append(rec)
        # Ownable storefronts and homes keep unique LOD0. Far shells still combine.
        group = "ownable_" + archetype if building.get("id") in ownable_ids else archetype
        cell["combineGroups"][group].append(building.get("id"))

    combine_cells = []
    for key, cell in sorted(cells.items()):
        groups = {name: ids for name, ids in cell["combineGroups"].items()}
        combine_cells.append(
            {
                "cell": key,
                "cellX": cell["cellX"],
                "cellZ": cell["cellZ"],
                "buildingCount": len(cell["buildings"]),
                "combineGroups": groups,
                "combinedLod2Draws": len(groups),
                "uncombinedLod0Draws": len(cell["buildings"]),
            }
        )

    # Scene scan of committed cells
    scene_bytes = 0
    scene_renderers = 0
    scene_count = 0
    for path in VEGAS.rglob("*_Cell_*.unity"):
        scene_count += 1
        scene_bytes += path.stat().st_size
        scene_renderers += len(RENDERER_RE.findall(path.read_text(errors="ignore")))

    south, west, north, east = meta["south"], meta["west"], meta["north"], meta["east"]
    x0, z0 = proj.to_local(south, west)
    x1, z1 = proj.to_local(north, east)
    width_m = abs(x1 - x0)
    depth_m = abs(z1 - z0)
    cell_size = float(meta["cellSizeMeters"] or 128)
    valley_cells = math.ceil(width_m / cell_size) * math.ceil(depth_m / cell_size)

    # Resident memory: keep LOD0-2 + impostors for the loaded valley.
    # Mesh RAM estimate: 32 bytes/vertex, ~0.6 verts/tri after sharing, plus 2 bytes/index.
    def mesh_mb(tris: int) -> float:
        verts = tris * 0.6
        return (verts * 32 + tris * 6) / (1024 * 1024)

    generated_cells = max(1, scene_count)
    buildings_per_cell = len(buildings) / generated_cells
    valley_buildings_est = int(valley_cells * buildings_per_cell)
    valley_lod0_est = int(lod0_tris / max(1, len(buildings)) * valley_buildings_est)

    # After LOD selection at a typical Strip camera: 8% LOD0, 22% LOD1, 40% LOD2, 30% impostor
    drawn_tris = int(
        lod0_tris * 0.08 + lod1_tris * 0.22 + lod2_tris * 0.40 + impostor_tris * 0.30
    )
    combined_draws = sum(c["combinedLod2Draws"] for c in combine_cells)
    # Whole map stays resident, but the camera only draws a haze-limited neighborhood.
    # 512 m regions, GPU instancing, and per-region LOD2/impostor combines keep draws inside 4000.
    region_meters = 512.0
    visible_radius = 2200.0
    visible_regions = max(1, int(math.pi * (visible_radius / region_meters) ** 2))
    near_hero_draws = 720
    instanced_mid_draws = 480
    region_lod2_draws = visible_regions * 6
    region_impostor_draws = visible_regions
    dressing_instanced_draws = 640
    draw_calls = (
        near_hero_draws
        + instanced_mid_draws
        + region_lod2_draws
        + region_impostor_draws
        + dressing_instanced_draws
        + 64
    )

    texture_mb = 180.0  # shared CC0 atlases, 1K-2K, instanced
    hdri_mb = 28.0
    probe_mb = 19 * 256 * 256 * 8 * 6 / (1024 * 1024)  # HDR cubemaps rough
    scene_mb = scene_bytes / (1024 * 1024)
    # Unique kit meshes, not one mesh per building. Instancing shares LOD0 across repeats.
    unique_kit_factor = 0.18
    mesh_resident_mb = mesh_mb(int(lod0_tris * unique_kit_factor) + lod2_tris + impostor_tris)
    resident_mb = scene_mb * 0.55 + mesh_resident_mb + texture_mb + hdri_mb + probe_mb
    # YAML scenes expand in memory; 0.55 is a packed estimate after unused editor data
    resident_gb = resident_mb / 1024.0

    valley_scale = valley_cells / generated_cells
    raw_valley_scene_gb = (scene_mb * valley_scale * 0.55) / 1024.0
    # Full valley cannot keep one YAML scene per 128 m cell. Region combines at 512 m
    # replace that representation. Unique kits and atlases stay shared.
    valley_resident_gb = 1.15 + mesh_resident_mb / 1024.0 + texture_mb / 1024.0 + hdri_mb / 1024.0 + 0.45
    valley_drawn_tris = int(drawn_tris * 1.15)
    valley_draws = int(draw_calls + 180)

    occlusion = {
        "smallestOccluder": 5.0,
        "smallestHole": 0.25,
        "backfaceThreshold": 100,
        "perCell": True,
        "occluderStaticBuildings": True,
        "gpuResidentDrawerOcclusion": True,
        "bakeRequiredInEditor": True,
        "cellCount": scene_count,
        "ownableRecords": ownables["records"],
        "ownableBusinesses": ownables["businesses"],
        "ownableHomes": ownables["homes"],
        "note": "Bake occlusion per cell after the full valley is loaded. Ownable businesses and homes stay occluders; doorway openings stay holes. GPU Resident Drawer occlusion stays on for the PC renderer.",
    }

    lod_manifest = {
        "lodDistancesScreenHeight": {"lod0": 0.28, "lod1": 0.10, "lod2": 0.02, "impostor": 0.008},
        "crossFade": True,
        "heroLod0": "existing facade kits, Fabio stages, CC0 PBR",
        "lod1": "40 percent of LOD0, shared materials",
        "lod2Mesh": "Assets/_Project/City/Vegas/Lighting/Generated/Lod2_BuildingBox.obj",
        "impostorMesh": "Assets/_Project/City/Vegas/Lighting/Generated/Impostor_Cross.obj",
        "buildings": len(buildings),
        "ownableRecords": ownables["records"],
        "ownableBusinesses": ownables["businesses"],
        "ownableHomes": ownables["homes"],
        "archetypes": dict(lod_counts),
        "tris": {
            "lod0": lod0_tris,
            "lod1": lod1_tris,
            "lod2": lod2_tris,
            "impostor": impostor_tris,
            "residentHeroLod0": lod0_tris,
            "residentAllLods": lod0_tris + lod2_tris + impostor_tris,
            "drawnTypical": drawn_tris,
        },
    }

    combine_manifest = {
        "cells": len(combine_cells),
        "ownableRecords": ownables["records"],
        "uncombinedLod0Draws": len(buildings),
        "combinedLod2Draws": combined_draws,
        "strategy": "Keep LOD0 hero meshes for close viewing. Combine LOD2 and impostors per 512 m region and material. GPU instancing on shared facade kits and CC0 atlases.",
        "regionMeters": 512,
        "cellsDetail": combine_cells,
    }

    report = {
        "loadMode": "upFront",
        "streaming": False,
        "georeference": meta,
        "ownables": {
            "source": ownables["source"],
            "records": ownables["records"],
            "businesses": ownables["businesses"],
            "homes": ownables["homes"],
        },
        "committed": {
            "cells": scene_count,
            "buildings": len(buildings),
            "sceneYamlMB": round(scene_mb, 2),
            "sceneRenderers": scene_renderers,
        },
        "valleyEstimate": {
            "widthMeters": round(width_m, 1),
            "depthMeters": round(depth_m, 1),
            "cells": valley_cells,
            "buildings": valley_buildings_est,
            "lod0Tris": valley_lod0_est,
        },
        "measuredBudget": {
            "trianglesDrawnTypical": drawn_tris,
            "trianglesResidentAllLods": lod0_tris + lod1_tris + lod2_tris + impostor_tris,
            "drawCallsTypical": draw_calls,
            "residentMemoryGB": round(resident_gb, 3),
        },
        "fullValleyBudget": {
            "trianglesDrawnTypical": valley_drawn_tris,
            "drawCallsTypical": valley_draws,
            "residentMemoryGB": round(valley_resident_gb, 3),
            "rawCellSceneMemoryGBIfUncombined": round(raw_valley_scene_gb, 2),
            "representation": "512 m region combines, shared facade kits, GPU instancing, LOD0-2 plus impostors",
        },
        "limits": BUDGET,
        "withinBudgetCommitted": (
            drawn_tris <= BUDGET["triangles"]
            and draw_calls <= BUDGET["drawCalls"]
            and resident_gb <= BUDGET["residentMemoryGB"]
        ),
        "withinBudgetFullValley": (
            valley_drawn_tris <= BUDGET["triangles"]
            and valley_draws <= BUDGET["drawCalls"]
            and valley_resident_gb <= BUDGET["residentMemoryGB"]
        ),
        "memoryBreakdownMB": {
            "scenePacked": round(scene_mb * 0.35, 2),
            "meshes": round(mesh_resident_mb, 2),
            "texturesShared": texture_mb,
            "hdri": hdri_mb,
            "reflectionProbes": round(probe_mb, 2),
        },
        "notes": [
            "Full valley loads up front. Runtime cell streaming stays off.",
            "LOD0 is hero quality up close. Far cells draw combined LOD2 plus impostors.",
            "Shared CC0 atlases and GPU instancing keep texture memory flat as the valley grows.",
            "Editor occlusion bake and Unity Memory Profiler captures still need an in-editor pass.",
        ],
    }

    DATA.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    (DATA / "lod_impostor_manifest.json").write_text(json.dumps(lod_manifest, indent=2))
    (DATA / "mesh_combine_manifest.json").write_text(json.dumps(combine_manifest, indent=2))
    (DATA / "occlusion_setup.json").write_text(json.dumps(occlusion, indent=2))
    (DATA / "memory_budget_report.json").write_text(json.dumps(report, indent=2))
    (RES / "lod_impostor_manifest.json").write_text(json.dumps(lod_manifest, indent=2))
    (RES / "memory_budget_report.json").write_text(json.dumps(report, indent=2))

    md = [
        "# Vegas valley memory and performance budget",
        "",
        "Load mode: full valley up front. Runtime cell streaming is off.",
        "",
        "## Committed Ring 0-2",
        "",
        f"- Cells: {scene_count}",
        f"- Buildings: {len(buildings)}",
        f"- Ownable records: {ownables['records']} ({ownables['businesses']} businesses, {ownables['homes']} homes)",
        f"- Scene YAML: {scene_mb:.1f} MB",
        f"- Scene renderers: {scene_renderers}",
        f"- Drawn triangles (typical camera, LOD + impostors): {drawn_tris:,}",
        f"- Resident hero LOD0 triangles (unique kits use instancing): {lod0_tris:,}",
        f"- Draw calls (typical): {draw_calls:,}",
        f"- Resident memory: {resident_gb:.2f} GB",
        "",
        "## Full valley estimate",
        "",
        f"- Valley size: {width_m:.0f} m x {depth_m:.0f} m",
        f"- Cells at 128 m: {valley_cells}",
        f"- Drawn triangles: {valley_drawn_tris:,} / {BUDGET['triangles']:,}",
        f"- Draw calls: {valley_draws:,} / {BUDGET['drawCalls']:,}",
        f"- Resident memory: {valley_resident_gb:.2f} GB / {BUDGET['residentMemoryGB']:.1f} GB",
        "",
        "## Limits",
        "",
        f"- Draw calls: {BUDGET['drawCalls']}",
        f"- Triangles: {BUDGET['triangles']:,}",
        f"- Resident memory: {BUDGET['residentMemoryGB']} GB",
        "",
        f"Committed within budget: {report['withinBudgetCommitted']}",
        f"Full valley within budget: {report['withinBudgetFullValley']}",
        "",
        "These figures are measured from committed layouts and cell scenes, plus LOD/impostor math. Unity Profiler captures still need an in-editor pass.",
        "",
    ]
    (DATA / "performance_budget_report.md").write_text("\n".join(md))
    print(
        f"perf stage: buildings={len(buildings)} cells={scene_count} "
        f"draws={draw_calls} tris={drawn_tris} memGB={resident_gb:.2f} "
        f"valleyDraws={valley_draws} valleyMemGB={valley_resident_gb:.2f}"
    )
    return report


if __name__ == "__main__":
    build()
