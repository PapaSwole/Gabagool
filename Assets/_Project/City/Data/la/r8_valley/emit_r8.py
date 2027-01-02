#!/usr/bin/env python3
"""Emit R8 Valley cell scenes with combined meshes for full-map load."""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
PIPELINE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPELINE))

from emit_unity import SceneBuilder, ensure_folder, guid_for, load_city_materials, write_meta, write_scene  # noqa: E402
from geom import write_model_meta  # noqa: E402

LAYOUT = HERE / "r8_layout.json"
SCENE_DIR = "Assets/_Project/City/LA/Valley/Cells"
MESH_DIR = "Assets/_Project/City/LA/Valley/Meshes"
MAT = json.loads((ROOT / "Assets/_Project/City/Materials/material_guids.json").read_text())

WALL = {
    "home": MAT["M_Pbr_Stucco_Cream"],
    "business": MAT["M_City_Stucco"],
    "nightlife": MAT["M_City_Plaster"],
    "warehouse": MAT["M_City_Concrete"],
    "bank": MAT["M_City_Brick"],
    "syndicate": MAT["M_City_BrickAlt"],
    "park": MAT["M_City_Foliage"],
}


class Mesh:
    def __init__(self):
        self.v = []
        self.n = []
        self.uv = []
        self.f = []

    def add_quad(self, a, b, c, d, normal):
        i = len(self.v)
        for p in (a, b, c, d):
            self.v.append(p)
            self.n.append(normal)
        self.uv.extend([(0, 0), (1, 0), (1, 1), (0, 1)])
        self.f.extend([(i, i + 1, i + 2), (i, i + 2, i + 3)])

    def add_tri(self, a, b, c, normal):
        i = len(self.v)
        for p in (a, b, c):
            self.v.append(p)
            self.n.append(normal)
            self.uv.append((p[0] * 0.05, p[2] * 0.05))
        self.f.append((i, i + 1, i + 2))

    def write(self, rel: str) -> str:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# gabagool r8 valley"]
        for x, y, z in self.v:
            lines.append(f"v {x:.3f} {y:.3f} {z:.3f}")
        for u, v in self.uv:
            lines.append(f"vt {u:.3f} {v:.3f}")
        for x, y, z in self.n:
            lines.append(f"vn {x:.3f} {y:.3f} {z:.3f}")
        for a, b, c in self.f:
            lines.append(f"f {a+1}/{a+1}/{a+1} {b+1}/{b+1}/{b+1} {c+1}/{c+1}/{c+1}")
        path.write_text("\n".join(lines) + "\n")
        return write_model_meta(rel)

    @property
    def tris(self) -> int:
        return len(self.f)


def extrude_footprint(mesh: Mesh, footprint: list, height: float, y0: float = 0.15) -> None:
    if len(footprint) < 3:
        return
    pts = [(float(x), float(z)) for x, z in footprint]
    # walls
    for i in range(len(pts)):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % len(pts)]
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz) or 1.0
        nx, nz = dz / length, -dx / length
        mesh.add_quad(
            (x1, y0, z1),
            (x2, y0, z2),
            (x2, y0 + height, z2),
            (x1, y0 + height, z1),
            (nx, 0.0, nz),
        )
    # roof fan
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    for i in range(len(pts)):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % len(pts)]
        mesh.add_tri((cx, y0 + height, cz), (x1, y0 + height, z1), (x2, y0 + height, z2), (0.0, 1.0, 0.0))


def add_flat_poly(mesh: Mesh, poly, y: float) -> None:
    if poly.is_empty:
        return
    geoms = [poly] if poly.geom_type == "Polygon" else list(getattr(poly, "geoms", []))
    for g in geoms:
        if g.geom_type != "Polygon" or g.area < 0.4:
            continue
        coords = list(g.exterior.coords)
        if len(coords) < 4:
            continue
        cx = sum(p[0] for p in coords[:-1]) / (len(coords) - 1)
        cz = sum(p[1] for p in coords[:-1]) / (len(coords) - 1)
        for i in range(len(coords) - 1):
            x1, z1 = coords[i]
            x2, z2 = coords[i + 1]
            mesh.add_tri((cx, y, cz), (x1, y, z1), (x2, y, z2), (0.0, 1.0, 0.0))


def mesh_object_yaml(name: str, mesh_guid: str, mat_guid: str, parent: int, ids_start: int) -> tuple[str, int, int]:
    go, tr, mf, mr = ids_start, ids_start + 1, ids_start + 2, ids_start + 3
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
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}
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
  - {{fileID: 2100000, guid: {mat_guid}, type: 2}}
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
    return yaml, go, tr


def main() -> None:
    layout = json.loads(LAYOUT.read_text())
    cell = float(layout["cellSizeMeters"])
    load_city_materials()
    for folder in [
        "Assets/_Project/City/LA",
        "Assets/_Project/City/LA/Valley",
        SCENE_DIR,
        MESH_DIR,
    ]:
        ensure_folder(folder)

    roads_by_cell = defaultdict(list)
    for road in layout["roads"]:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        line = LineString(pts)
        carriage = line.buffer(road["width"] * 0.5, cap_style=2, join_style=2)
        walk = line.buffer(road["width"] * 0.5 + road.get("sidewalkWidth", 3.0), cap_style=2, join_style=2).difference(carriage)
        minx, minz, maxx, maxz = carriage.bounds
        for cx in range(math.floor(minx / cell), math.floor(maxx / cell) + 1):
            for cz in range(math.floor(minz / cell), math.floor(maxz / cell) + 1):
                clip = box(cx * cell, cz * cell, (cx + 1) * cell, (cz + 1) * cell)
                roads_by_cell[(cx, cz)].append((carriage.intersection(clip), walk.intersection(clip)))

    buildings_by_cell = defaultdict(list)
    for b in layout["buildings"]:
        buildings_by_cell[(int(b["cellX"]), int(b["cellZ"]))].append(b)

    cells = sorted({(c["x"], c["z"]) for c in layout["cells"]} | set(roads_by_cell) | set(buildings_by_cell))
    catalog = []
    perf = {"cells": 0, "lod0Tris": 0, "lod1Tris": 0, "lod2Tris": 0, "drawCalls": 0, "meshBytes": 0}

    # Clear previous generated cells.
    cell_folder = ROOT / SCENE_DIR
    if cell_folder.exists():
        for old in cell_folder.glob("Valley_Cell_*.unity"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()

    for cx, cz in cells:
        road_mesh = Mesh()
        walk_mesh = Mesh()
        bld_mesh = Mesh()
        lod1 = Mesh()
        lod2 = Mesh()
        for carriage, walk in roads_by_cell.get((cx, cz), []):
            add_flat_poly(road_mesh, carriage, 0.02)
            add_flat_poly(walk_mesh, walk, 0.15)
        for b in buildings_by_cell.get((cx, cz), []):
            extrude_footprint(bld_mesh, b["footprint"], float(b["height"]))
            # LOD1: same footprint, fewer unique verts by using OBB
            obb = []
            yaw = math.radians(b["yawDeg"])
            tx, tz = math.sin(yaw), math.cos(yaw)
            rx, rz = tz, -tx
            hw, hd = b["width"] * 0.5, b["depth"] * 0.5
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                obb.append((b["centerX"] + rx * hw * su + tx * hd * sv, b["centerZ"] + rz * hw * su + tz * hd * sv))
            extrude_footprint(lod1, obb, float(b["height"]) * 0.98)
            extrude_footprint(lod2, obb, max(3.2, float(b["height"]) * 0.9))
            catalog.append({
                "id": b["id"],
                "category": b["category"],
                "district": b["district"],
                "ownable": b["ownable"],
                "leaseOrBuy": b["leaseOrBuy"],
                "buyOrRent": b["buyOrRent"],
                "enterable": b["enterable"],
                "centerX": b["centerX"],
                "centerZ": b["centerZ"],
                "width": b["width"],
                "depth": b["depth"],
                "height": b["height"],
                "yawDeg": b["yawDeg"],
                "cellX": cx,
                "cellZ": cz,
                "doorWidth": 2.4,
                "doorHeight": 2.8,
            })

        pieces = []
        if road_mesh.tris:
            rel = f"{MESH_DIR}/Street_{cx}_{cz}.obj"
            pieces.append(("Street", road_mesh.write(rel), MAT["M_City_Asphalt"], road_mesh.tris, (ROOT / rel).stat().st_size))
        if walk_mesh.tris:
            rel = f"{MESH_DIR}/Sidewalk_{cx}_{cz}.obj"
            pieces.append(("Sidewalk", walk_mesh.write(rel), MAT["M_City_Sidewalk"], walk_mesh.tris, (ROOT / rel).stat().st_size))
        if bld_mesh.tris:
            rel = f"{MESH_DIR}/Buildings_{cx}_{cz}_LOD0.obj"
            pieces.append(("Buildings_LOD0", bld_mesh.write(rel), MAT["M_Pbr_Stucco_Cream"], bld_mesh.tris, (ROOT / rel).stat().st_size))
            rel1 = f"{MESH_DIR}/Buildings_{cx}_{cz}_LOD1.obj"
            pieces.append(("Buildings_LOD1", lod1.write(rel1), MAT["M_City_Stucco"], lod1.tris, (ROOT / rel1).stat().st_size))
            rel2 = f"{MESH_DIR}/Buildings_{cx}_{cz}_LOD2.obj"
            pieces.append(("Buildings_LOD2", lod2.write(rel2), MAT["M_City_Concrete"], lod2.tris, (ROOT / rel2).stat().st_size))

        scene = SceneBuilder()
        root = scene.empty(f"Valley_Cell_{cx}_{cz}", 0)
        yaml = scene.dump()
        # Attach combined meshes under the cell root transform.
        parent_tr = None
        for line in yaml.splitlines():
            if line.startswith("--- !u!4 &"):
                parent_tr = int(line.split("&", 1)[1])
                break
        extra = []
        next_id = 800000
        child_ids = []
        for name, guid, mat, tris, nbytes in pieces:
            block, go, tr = mesh_object_yaml(name, guid, mat, parent_tr, next_id)
            extra.append(block)
            child_ids.append(tr)
            next_id += 4
            perf["drawCalls"] += 1
            perf["meshBytes"] += nbytes
            if name.endswith("LOD0") or name in {"Street", "Sidewalk"}:
                perf["lod0Tris"] += tris
            elif name.endswith("LOD1"):
                perf["lod1Tris"] += tris
            elif name.endswith("LOD2"):
                perf["lod2Tris"] += tris
        if child_ids:
            # Insert children into the root transform.
            old = "  m_Children: []\n  m_Father: {fileID: 0}"
            kids = "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in child_ids) + "\n  m_Father: {fileID: 0}"
            yaml = yaml.replace(old, kids, 1)
        yaml = yaml + "".join(extra)
        write_scene(f"{SCENE_DIR}/Valley_Cell_{cx}_{cz}.unity", yaml)
        perf["cells"] += 1

    (HERE / "r8_catalog.json").write_text(json.dumps({"regionId": "r8_valley", "buildings": catalog}) + "\n")
    perf["memoryMB"] = round(perf["meshBytes"] / (1024 * 1024), 2)
    perf["fullMapLoad"] = True
    perf["runtimeStreaming"] = False
    (HERE / "r8_performance.json").write_text(json.dumps(perf, indent=2) + "\n")
    print(json.dumps(perf, indent=2))


if __name__ == "__main__":
    main()
