#!/usr/bin/env python3
"""Place a quality-first V11 set: Vegas home prefabs and detailed storefronts with interiors."""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))

from emit_unity import SceneBuilder, ensure_folder, load_city_materials, write_scene  # noqa: E402
from facade_gen import build_lod_mesh  # noqa: E402
from geom import BUILDING_SLOTS, MAT_GLASS, MAT_WALL, MeshBuf  # noqa: E402

LAYOUT = json.loads((HERE / "layout.json").read_text())
SCENE_DIR = "Assets/_Project/City/Vegas/NorthLasVegas/Cells"
MESH_DIR = "Assets/_Project/City/Vegas/NorthLasVegas/Meshes"
MAT = json.loads((ROOT / "Assets/_Project/City/Materials/material_guids.json").read_text())
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
REGISTRY_GUID = "3b2fa8e7aaa14c85cd77da39f098a1bf"
CATEGORY = {"Bank": 0, "SyndicateBackroom": 1, "Nightclub": 2, "Bar": 3, "Restaurant": 4, "Retail": 5, "Office": 6, "Warehouse": 7, "SupplyHub": 8}

HOMES = [
    ("Home_Ranch_A", "8844bc1a4eca5a088a4efeeae88fa03d", 100001, 100002, "mid_century_ranch"),
    ("Home_Ranch_B", "4b52aef1979e5616a3112a14194f5bb7", 100001, 100002, "mid_century_ranch"),
    ("Home_Summerlin_A", "c5839327483d594a8e6f5286cba97351", 100001, 100002, "summerlin_tract"),
    ("Home_Summerlin_B", "a5e7867ce3c35069bd65e9689bcfa5c6", 100001, 100002, "summerlin_tract"),
    ("Home_Summerlin_C", "d396f95a714f501e9a7693e722f294b3", 100001, 100002, "summerlin_tract"),
]
HOME_W, HOME_D = 20.0, 24.0

# Lake Mead south edge and Craig corridor, in local meters.
ORIGIN_LAT, ORIGIN_LON = 36.17005, -115.14155
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(ORIGIN_LAT)) + 1.175 * math.cos(4 * math.radians(ORIGIN_LAT))


def local_z(lat: float) -> float:
    return (lat - ORIGIN_LAT) * M_LAT


LAKE_MEAD_Z = local_z(36.198)
CRAIG_Z = local_z(36.240)


def corridor_dist(b: dict) -> float:
    return min(abs(b["centerZ"] - LAKE_MEAD_Z), abs(b["centerZ"] - CRAIG_Z))


def obb(cx, cz, w, d, yaw) -> Polygon:
    rad = math.radians(yaw)
    tx, tz = math.sin(rad), math.cos(rad)
    rx, rz = tz, -tx
    corners = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((cx + rx * w * 0.5 * su + tx * d * 0.5 * sv, cz + rz * w * 0.5 * su + tz * d * 0.5 * sv))
    return Polygon(corners)


def pick() -> tuple[list, list]:
    homes = []
    for b in LAYOUT["buildings"]:
        if b["archetype"] != "residential":
            continue
        short, long = sorted([b["width"], b["depth"]])
        if short < 16 or long < 18:
            continue
        homes.append(b)
    homes.sort(key=lambda b: (corridor_dist(b), b["id"]))

    chosen_homes = []
    placed = []
    for b in homes:
        poly = obb(b["centerX"], b["centerZ"], HOME_W, HOME_D, b["yawDeg"])
        if any(poly.intersects(prev) and poly.intersection(prev).area > 1.0 for prev in placed):
            continue
        # Avoid cloning the previous neighbor's prefab.
        prefab = HOMES[b["seed"] % len(HOMES)]
        if chosen_homes:
            prev = chosen_homes[-1]
            if math.hypot(prev["centerX"] - b["centerX"], prev["centerZ"] - b["centerZ"]) < 40 and prev["homePrefab"] == prefab[0]:
                prefab = HOMES[(b["seed"] + 1) % len(HOMES)]
        rec = dict(b)
        rec["homePrefab"] = prefab[0]
        rec["homeStyle"] = prefab[4]
        rec["archetype"] = "residential"
        chosen_homes.append(rec)
        placed.append(poly)
        if len(chosen_homes) >= 800:
            break

    businesses = []
    for b in LAYOUT["buildings"]:
        if b["archetype"] not in {"commercial", "resort", "tower"}:
            continue
        if min(b["width"], b["depth"]) < 8 or max(b["width"], b["depth"]) < 10:
            continue
        businesses.append(b)
    businesses.sort(key=lambda b: (corridor_dist(b), -b["area"], b["id"]))
    chosen_biz = []
    biz_polys = []
    home_tree = STRtree(placed) if placed else None
    for b in businesses:
        poly = obb(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"])
        if home_tree is not None and any(poly.intersects(placed[int(i)]) for i in home_tree.query(poly)):
            continue
        if any(poly.intersects(prev) and poly.intersection(prev).area > 1.0 for prev in biz_polys):
            continue
        rec = dict(b)
        # Vary interior category by seed so neighboring shops are not clones.
        cats = ["Retail", "Restaurant", "Office", "Bar", "Warehouse"]
        if rec["archetype"] == "resort":
            rec["interiorCategory"] = "Nightclub"
        else:
            rec["interiorCategory"] = cats[rec["seed"] % len(cats)]
        chosen_biz.append(rec)
        biz_polys.append(poly)
        if len(chosen_biz) >= 140:
            break
    return chosen_homes, chosen_biz


def rotate_point(x, y, z, yaw_deg, cx, cz):
    yaw = math.radians(yaw_deg)
    s, c = math.sin(yaw), math.cos(yaw)
    return x * c + z * s + cx, y, -x * s + z * c + cz


def append_mesh(dst: MeshBuf, src: MeshBuf, building: dict) -> None:
    for mat, group in src.groups.items():
        for a, b, c in group["f"]:
            pts, uvs = [], []
            nrm = (0, 1, 0)
            for idx in (a, b, c):
                x, y, z = group["v"][idx]
                pts.append(rotate_point(x, y + 0.15, z, building["yawDeg"], building["centerX"], building["centerZ"]))
                uvs.append(group["uv"][idx])
                nx, ny, nz = group["n"][idx]
                rx, _, rz = rotate_point(nx, 0, nz, building["yawDeg"], 0, 0)
                nrm = (rx, ny, rz)
            dst.add_tri(mat, pts[0], pts[1], pts[2], nrm, uvs[0], uvs[1], uvs[2])


def add_ground_interior(mesh: MeshBuf, b: dict) -> None:
    """A lit ground-floor room behind the storefront glass so the lobby is not a black void."""
    w = max(4.0, b["width"] - 0.8)
    d = max(4.0, min(b["depth"] - 0.8, 12.0))
    # Local room sits just inside the front facade (local -Z).
    cx, cz, yaw = b["centerX"], b["centerZ"], b["yawDeg"]
    def P(x, y, z):
        return rotate_point(x, y, z, yaw, cx, cz)
    y0, y1 = 0.2, 3.4
    # floor, ceiling, back wall
    corners = [(-w/2, -b["depth"]/2 + 0.4), (w/2, -b["depth"]/2 + 0.4), (w/2, -b["depth"]/2 + d), (-w/2, -b["depth"]/2 + d)]
    floor = [P(x, y0, z) for x, z in corners]
    ceil = [P(x, y1, z) for x, z in corners]
    mesh.add_tri("interior", floor[0], floor[1], floor[2], (0, 1, 0), (0, 0), (1, 0), (1, 1))
    mesh.add_tri("interior", floor[0], floor[2], floor[3], (0, 1, 0), (0, 0), (1, 1), (0, 1))
    mesh.add_tri("interior", ceil[0], ceil[2], ceil[1], (0, -1, 0), (0, 0), (1, 1), (1, 0))
    mesh.add_tri("interior", ceil[0], ceil[3], ceil[2], (0, -1, 0), (0, 0), (0, 1), (1, 1))
    back = [P(-w/2, y0, -b["depth"]/2 + d), P(w/2, y0, -b["depth"]/2 + d), P(w/2, y1, -b["depth"]/2 + d), P(-w/2, y1, -b["depth"]/2 + d)]
    mesh.add_tri("interior", back[0], back[1], back[2], (0, 0, 1), (0, 0), (1, 0), (1, 1))
    mesh.add_tri("interior", back[0], back[2], back[3], (0, 0, 1), (0, 0), (1, 1), (0, 1))
    # counter
    counter = [P(-1.2, 0.95, -b["depth"]/2 + 2.2), P(1.2, 0.95, -b["depth"]/2 + 2.2), P(1.2, 0.95, -b["depth"]/2 + 2.8), P(-1.2, 0.95, -b["depth"]/2 + 2.8)]
    mesh.add_tri("trim", counter[0], counter[1], counter[2], (0, 1, 0), (0, 0), (1, 0), (1, 1))
    mesh.add_tri("trim", counter[0], counter[2], counter[3], (0, 1, 0), (0, 0), (1, 1), (0, 1))


def mesh_yaml(name, guid, mats, parent, start):
    go, tr, mf, mr = start, start + 1, start + 2, start + 3
    mat_lines = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in mats)
    yaml = f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mf}}}
  - component: {{fileID: {mr}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {parent}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {guid}, type: 3}}
--- !u!23 &{mr}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_CastShadows: 1
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
{mat_lines}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
    return yaml, tr


def door_yaml(b, parent, start):
    go, tr, mb = start, start + 1, start + 2
    yaw = math.radians(b["yawDeg"])
    fx, fz = math.sin(yaw), math.cos(yaw)
    # Front facade is local -Z.
    x = b["centerX"] - fx * b["depth"] * 0.5
    z = b["centerZ"] - fz * b["depth"] * 0.5
    inward = b["yawDeg"] % 360.0
    half = math.radians(inward) * 0.5
    cat = CATEGORY.get(b.get("interiorCategory") or "Retail", 5)
    yaml = f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mb}}}
  m_Layer: 0
  m_Name: Door_{b['id']}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: {math.sin(half):.6f}, z: 0, w: {math.cos(half):.6f}}}
  m_LocalPosition: {{x: {x:.3f}, y: 0.15, z: {z:.3f}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {parent}}}
  m_LocalEulerAnglesHint: {{x: 0, y: {inward:.3f}, z: 0}}
--- !u!114 &{mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  category: {cat}
  availableFootprint: {{x: {min(16, max(6, b['width']-0.6)):.2f}, y: 3.6, z: {min(14, max(8, b['depth']-1.8)):.2f}}}
  seed: {int(b['seed'])}
  registry: {{fileID: 11400000, guid: {REGISTRY_GUID}, type: 2}}
  interiorParent: {{fileID: 0}}
  snapOnLoad: 1
"""
    return yaml, tr


def main() -> None:
    homes, businesses = pick()
    print(f"picked homes {len(homes)} businesses {len(businesses)}", flush=True)
    if len(homes) < 800 or len(businesses) < 140:
        raise SystemExit("quota shortfall")
    quota = {
        "city": "vegas",
        "region": "V11",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": 128,
        "buildings": homes + businesses,
        "roads": [],
    }
    (HERE / "quota_layout.json").write_text(json.dumps(quota))

    load_city_materials()
    for folder in ["Assets/_Project/City/Vegas/NorthLasVegas", SCENE_DIR, MESH_DIR]:
        ensure_folder(folder)

    by_cell = defaultdict(lambda: {"homes": [], "biz": []})
    for b in homes:
        by_cell[(b["cellX"], b["cellZ"])]["homes"].append(b)
    for b in businesses:
        by_cell[(int(b["cellX"]), int(b["cellZ"]))]["biz"].append(b)

    prefab = {h[0]: h[1:] for h in HOMES}
    perf = {"cells": 0, "homes": len(homes), "businesses": len(businesses), "lod0Tris": 0, "drawCalls": 0}
    for (cx, cz), group in sorted(by_cell.items()):
        scene = SceneBuilder()
        root = scene.empty(f"V11_Cell_{cx}_{cz}", 0)
        home_root = scene.empty("Homes", root)
        for b in group["homes"]:
            guid, go, tr, _style = prefab[b["homePrefab"]]
            scene.add_prefab(home_root, guid, go, tr, f"Home_{b['id']}", (b["centerX"], 0.15, b["centerZ"]), b["yawDeg"])
        shell = MeshBuf()
        interior = MeshBuf()
        for b in group["biz"]:
            spec = {
                "seed": int(b["seed"]),
                "archetype": "resort" if b["archetype"] == "resort" else "commercial",
                "width": float(b["width"]),
                "depth": float(b["depth"]),
                "height": float(max(4.2, b["height"])),
                "stories": int(b.get("stories") or 1),
                "enterable": True,
            }
            append_mesh(shell, build_lod_mesh(spec, 0, 2.4, 2.8), b)
            add_ground_interior(interior, b)
        yaml = scene.dump()
        parent = None
        for line in yaml.splitlines():
            if line.startswith("--- !u!4 &"):
                parent = int(line.split("&", 1)[1])
                break
        extra = []
        children = []
        next_id = 700000
        if shell.tri_count():
            rel = f"{MESH_DIR}/Storefront_{cx}_{cz}.obj"
            guid = shell.write_obj(rel, BUILDING_SLOTS)
            slots = [s for s in BUILDING_SLOTS if s in shell.groups]
            mats = []
            for slot in slots:
                if slot == MAT_WALL:
                    mats.append(MAT["M_Pbr_Stucco_Cream"])
                elif slot == MAT_GLASS:
                    mats.append(MAT["M_Pbr_Glass_Curtain"])
                else:
                    mats.append(MAT["M_City_Trim"])
            block, tr = mesh_yaml("Storefronts", guid, mats, parent, next_id)
            extra.append(block)
            children.append(tr)
            next_id += 4
            perf["lod0Tris"] += shell.tri_count()
            perf["drawCalls"] += 1
        if interior.tri_count():
            rel = f"{MESH_DIR}/Lobby_{cx}_{cz}.obj"
            guid = interior.write_obj(rel, ["interior", "trim"])
            block, tr = mesh_yaml("Lobbies", guid, [MAT["M_City_Interior"], MAT["M_City_Trim"]], parent, next_id)
            extra.append(block)
            children.append(tr)
            next_id += 4
            perf["lod0Tris"] += interior.tri_count()
            perf["drawCalls"] += 1
        for b in group["biz"]:
            block, tr = door_yaml(b, parent, next_id)
            extra.append(block)
            children.append(tr)
            next_id += 3
        if children:
            old = "  m_Children:\n" 
            # Root already lists Homes. Append mesh children to the root transform.
            marker = "  m_Father: {fileID: 0}"
            insert = "".join(f"  - {{fileID: {c}}}\n" for c in children)
            # Only the first father-0 transform is the cell root.
            idx = yaml.find(marker)
            # Find the children block immediately before that father.
            child_at = yaml.rfind("  m_Children:", 0, idx)
            if "m_Children: []" in yaml[child_at:idx]:
                yaml = yaml[:child_at] + "  m_Children:\n" + insert + yaml[idx:]
            else:
                yaml = yaml[:idx] + insert + yaml[idx:]
        yaml += "".join(extra)
        write_scene(f"{SCENE_DIR}/V11_Cell_{cx}_{cz}.unity", yaml)
        perf["cells"] += 1

    (HERE / "quality_performance.json").write_text(json.dumps(perf, indent=2) + "\n")
    print(json.dumps(perf, indent=2))


if __name__ == "__main__":
    main()
