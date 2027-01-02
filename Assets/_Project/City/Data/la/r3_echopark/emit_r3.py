#!/usr/bin/env python3
"""Emit combined R3 cell meshes and additive scenes. Full map loads up front."""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
SCENE_DIR = ROOT / "Assets/_Project/City/LA/EchoPark/Cells"
MESH_DIR = ROOT / "Assets/_Project/City/LA/EchoPark/Meshes"
CELL = 128.0

# Reuse existing city materials already on main.
MAT_BUILDING = "cfacdb3ad7864ef682ab3755e190e2de"
MAT_STREET = "b5a302ff206c4e768052ee26cdacc738"
MAT_SIDEWALK = "17e366288bb54f298facf682d87355c8"

FREEWAY = {"motorway", "motorway_link", "trunk", "trunk_link"}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-r3:{path}".encode()).hexdigest()


def write_meta(rel: str, folder: bool = False) -> None:
    path = ROOT / (rel + ".meta")
    if path.exists():
        return
    guid = guid_for(rel)
    if folder:
        path.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
        return
    if rel.endswith(".unity"):
        path.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
        return
    path.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "ModelImporter:\n"
        "  serializedVersion: 22200\n"
        "  materials:\n"
        "    materialImportMode: 0\n"
        "  meshes:\n"
        "    globalScale: 1\n"
        "    meshCompression: 0\n"
        "    isReadable: 1\n"
        "    optimizeMeshForGPU: 1\n"
        "    weldVertices: 1\n"
        "    indexFormat: 0\n"
        "  tangentSpace:\n"
        "    normalSmoothAngle: 60\n"
        "  importAnimation: 0\n"
        "  meshGeneration: 0\n"
    )


def load_layout() -> tuple[dict, list[dict], list[dict]]:
    layout = json.loads((HERE / "r3_layout.json").read_text())
    buildings = []
    for rel in layout.get("buildingChunks") or []:
        buildings.extend(json.loads((HERE / rel).read_text()))
    roads = json.loads((HERE / "r3_roads.json").read_text())
    return layout, buildings, roads


class Mesh:
    def __init__(self) -> None:
        self.v: list[tuple[float, float, float]] = []
        self.f: list[tuple[int, int, int]] = []

    def add_tri(self, a, b, c) -> None:
        i = len(self.v) + 1
        self.v.extend((a, b, c))
        self.f.append((i, i + 1, i + 2))

    def add_quad(self, a, b, c, d) -> None:
        self.add_tri(a, b, c)
        self.add_tri(a, c, d)

    def write_obj(self, path: Path) -> int:
        lines = ["# R3 combined cell mesh"]
        for x, y, z in self.v:
            lines.append(f"v {x:.3f} {y:.3f} {z:.3f}")
        for a, b, c in self.f:
            lines.append(f"f {a} {b} {c}")
        path.write_text("\n".join(lines) + "\n")
        return len(self.f)


def extrude_building(mesh: Mesh, building: dict, origin_x: float, origin_z: float) -> None:
    pts = [(p["x"] - origin_x, p["z"] - origin_z) for p in building["footprint"]]
    if len(pts) < 3:
        return
    h = max(3.2, float(building["height"]))
    # walls
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        mesh.add_quad((x0, 0.15, z0), (x1, 0.15, z1), (x1, h, z1), (x0, h, z0))
    # roof fan
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        mesh.add_tri((cx, h, cz), (x0, h, z0), (x1, h, z1))


def add_road_ribbon(mesh: Mesh, road: dict, origin_x: float, origin_z: float, y: float, extra: float) -> None:
    pts = road["points"]
    half = 0.5 * float(road["width"]) + extra
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]["x"], pts[i]["z"]
        x1, z1 = pts[i + 1]["x"], pts[i + 1]["z"]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 0.4:
            continue
        nx, nz = -dz / length * half, dx / length * half
        a = (x0 + nx - origin_x, y, z0 + nz - origin_z)
        b = (x1 + nx - origin_x, y, z1 + nz - origin_z)
        c = (x1 - nx - origin_x, y, z1 - nz - origin_z)
        d = (x0 - nx - origin_x, y, z0 - nz - origin_z)
        mesh.add_quad(a, b, c, d)


def scene_yaml(name: str, mesh_guid: str, road_guid: str | None, building_count: int) -> str:
    road_block = ""
    road_child = ""
    if road_guid:
        road_child = "  - {fileID: 4000}\n"
        road_block = f"""
--- !u!1 &4001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 4000}}
  - component: {{fileID: 4002}}
  - component: {{fileID: 4003}}
  m_Layer: 0
  m_Name: Roads
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &4000
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 4001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 1000}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &4002
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 4001}}
  m_Mesh: {{fileID: 4300000, guid: {road_guid}, type: 2}}
--- !u!23 &4003
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 4001}}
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
  - {{fileID: 2100000, guid: {MAT_STREET}, type: 2}}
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
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!29 &1
OcclusionCullingSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_OcclusionBakeSettings:
    smallestOccluder: 5
    smallestHole: 0.25
    backfaceThreshold: 100
  m_SceneGUID: 00000000000000000000000000000000
  m_OcclusionCullingData: {{fileID: 0}}
--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 10
  m_Fog: 0
  m_FogColor: {{r: 0.5, g: 0.5, b: 0.5, a: 1}}
  m_FogMode: 3
  m_FogDensity: 0.01
  m_LinearFogStart: 0
  m_LinearFogEnd: 300
  m_AmbientSkyColor: {{r: 0.55, g: 0.58, b: 0.62, a: 1}}
  m_AmbientEquatorColor: {{r: 0.42, g: 0.42, b: 0.4, a: 1}}
  m_AmbientGroundColor: {{r: 0.22, g: 0.21, b: 0.19, a: 1}}
  m_AmbientIntensity: 1
  m_AmbientMode: 1
  m_SubtractiveShadowColor: {{r: 0.42, g: 0.478, b: 0.627, a: 1}}
  m_SkyboxMaterial: {{fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}}
  m_HaloStrength: 0.5
  m_FlareStrength: 1
  m_FlareFadeSpeed: 3
  m_HaloTexture: {{fileID: 0}}
  m_SpotCookie: {{fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 1
  m_CustomReflection: {{fileID: 0}}
  m_Sun: {{fileID: 0}}
  m_UseRadianceAmbientProbe: 0
--- !u!157 &3
LightmapSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 12
  m_GIWorkflowMode: 1
  m_GISettings:
    serializedVersion: 2
    m_BounceScale: 1
    m_IndirectOutputScale: 1
    m_AlbedoBoost: 1
    m_EnvironmentLightingMode: 0
    m_EnableBakedLightmaps: 0
    m_EnableRealtimeLightmaps: 0
  m_LightmapEditorSettings:
    serializedVersion: 12
    m_Resolution: 2
    m_BakeResolution: 40
    m_AtlasSize: 1024
    m_AO: 0
    m_AOMaxDistance: 1
    m_CompAOExponent: 1
    m_CompAOExponentDirect: 0
    m_ExtractAmbientOcclusion: 0
    m_Padding: 2
    m_LightmapParameters: {{fileID: 0}}
    m_LightmapsBakeMode: 1
    m_TextureCompression: 1
    m_FinalGather: 0
    m_FinalGatherFiltering: 1
    m_FinalGatherRayCount: 256
    m_ReflectionCompression: 2
    m_MixedBakeMode: 2
    m_BakeBackend: 1
    m_PVRSampling: 1
    m_PVRDirectSampleCount: 32
    m_PVRSampleCount: 512
    m_PVRBounces: 2
    m_PVREnvironmentSampleCount: 256
    m_PVREnvironmentReferencePointCount: 2048
    m_PVRFilteringMode: 1
    m_PVRDenoiserTypeDirect: 1
    m_PVRDenoiserTypeIndirect: 1
    m_PVRDenoiserTypeAO: 1
    m_PVRFilterTypeDirect: 0
    m_PVRFilterTypeIndirect: 0
    m_PVRFilterTypeAO: 0
    m_PVREnvironmentMIS: 1
    m_PVRCulling: 1
    m_PVRFilteringGaussRadiusDirect: 1
    m_PVRFilteringGaussRadiusIndirect: 5
    m_PVRFilteringGaussRadiusAO: 2
    m_PVRFilteringAtrousPositionSigmaDirect: 0.5
    m_PVRFilteringAtrousPositionSigmaIndirect: 2
    m_PVRFilteringAtrousPositionSigmaAO: 1
    m_ExportTrainingData: 0
    m_TrainingDataDestination: TrainingData
    m_LightProbeSampleCountMultiplier: 4
  m_LightingDataAsset: {{fileID: 0}}
  m_LightingSettings: {{fileID: 0}}
--- !u!196 &4
NavMeshSettings:
  serializedVersion: 2
  m_ObjectHideFlags: 0
  m_BuildSettings:
    serializedVersion: 3
    agentTypeID: 0
    agentRadius: 0.5
    agentHeight: 2
    agentSlope: 45
    agentClimb: 0.4
    ledgeDropHeight: 0
    maxJumpAcrossDistance: 0
    minRegionArea: 2
    manualCellSize: 0
    cellSize: 0.16666667
    manualTileSize: 0
    tileSize: 256
    buildHeightMesh: 0
    maxJobWorkers: 0
    preserveTilesOutsideBounds: 0
    debug:
      m_Flags: 0
  m_NavMeshData: {{fileID: 0}}
--- !u!1 &1001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 1000}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &1000
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 1001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
  - {{fileID: 2000}}
{road_child}  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!1 &2001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 2000}}
  - component: {{fileID: 2002}}
  - component: {{fileID: 2003}}
  m_Layer: 0
  m_Name: Buildings
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &2000
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 2001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 1000}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &2002
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 2001}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 2}}
--- !u!23 &2003
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 2001}}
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
  - {{fileID: 2100000, guid: {MAT_BUILDING}, type: 2}}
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
{road_block}"""


def main() -> None:
    layout, buildings, roads = load_layout()
    SCENE_DIR.mkdir(parents=True, exist_ok=True)
    MESH_DIR.mkdir(parents=True, exist_ok=True)
    for folder in (
        "Assets/_Project/City/LA",
        "Assets/_Project/City/LA/EchoPark",
        "Assets/_Project/City/LA/EchoPark/Cells",
        "Assets/_Project/City/LA/EchoPark/Meshes",
        "Assets/_Project/City/Data/la",
        "Assets/_Project/City/Data/la/r3_echopark",
        "Assets/_Project/City/Data/la/r3_echopark/chunks",
    ):
        write_meta(folder, folder=True)

    by_cell_b: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for b in buildings:
        by_cell_b[(int(b["cellX"]), int(b["cellZ"]))].append(b)
    by_cell_r: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for road in roads:
        if road.get("highway") in FREEWAY:
            continue
        pts = road["points"]
        if not pts:
            continue
        mx = sum(p["x"] for p in pts) / len(pts)
        mz = sum(p["z"] for p in pts) / len(pts)
        by_cell_r[(int(math.floor(mx / CELL)), int(math.floor(mz / CELL)))].append(road)

    cells = sorted(set(by_cell_b) | set(by_cell_r))
    tri_buildings = 0
    tri_roads = 0
    records = []
    tags = []
    for cx, cz in cells:
        origin_x = cx * CELL
        origin_z = cz * CELL
        bmesh = Mesh()
        for b in by_cell_b.get((cx, cz), []):
            extrude_building(bmesh, b, origin_x, origin_z)
            tags.append({
                "id": b["id"],
                "category": b["category"],
                "tenure": b["tenure"],
                "ownable": b["ownable"],
                "enterable": b["enterable"],
                "cellX": cx,
                "cellZ": cz,
                "name": b.get("name") or "",
            })
        brel = f"Assets/_Project/City/LA/EchoPark/Meshes/R3_Cell_{cx}_{cz}_Buildings.obj"
        btris = bmesh.write_obj(ROOT / brel)
        write_meta(brel)
        tri_buildings += btris

        rrel = None
        rguid = None
        rmesh = Mesh()
        for road in by_cell_r.get((cx, cz), []):
            add_road_ribbon(rmesh, road, origin_x, origin_z, 0.0, 0.0)
            if float(road.get("sidewalkWidth") or 0) > 0:
                add_road_ribbon(rmesh, road, origin_x, origin_z, 0.15, float(road["sidewalkWidth"]))
        if rmesh.f:
            rrel = f"Assets/_Project/City/LA/EchoPark/Meshes/R3_Cell_{cx}_{cz}_Roads.obj"
            rtris = rmesh.write_obj(ROOT / rrel)
            write_meta(rrel)
            rguid = guid_for(rrel)
            tri_roads += rtris

        srel = f"Assets/_Project/City/LA/EchoPark/Cells/LA_R3_Cell_{cx}_{cz}.unity"
        (ROOT / srel).write_text(scene_yaml(f"LA_R3_Cell_{cx}_{cz}", guid_for(brel), rguid, len(by_cell_b.get((cx, cz), []))))
        write_meta(srel)
        records.append({
            "x": cx,
            "z": cz,
            "scenePath": srel,
            "buildingCount": len(by_cell_b.get((cx, cz), [])),
            "minX": origin_x,
            "maxX": origin_x + CELL,
            "minZ": origin_z,
            "maxZ": origin_z + CELL,
        })

    (HERE / "r3_building_tags.json").write_text(json.dumps(tags, separators=(",", ":")) + "\n")
    occupied = len(records)
    perf = {
        "regionId": "r3_echopark",
        "cellsEmitted": occupied,
        "buildings": len(buildings),
        "trianglesBuildingsLOD0": tri_buildings,
        "trianglesRoadsLOD0": tri_roads,
        "trianglesTotalLOD0": tri_buildings + tri_roads,
        "drawCallsEstimate": occupied * 2,
        "drawCallNote": "One combined building mesh and one combined surface-road mesh per occupied cell. Shared materials. Full load, no streaming.",
        "memoryEstimateMB": round((tri_buildings + tri_roads) * 32 / (1024 * 1024) * 3, 1),
        "memoryNote": "Rough GPU mesh estimate at ~32 bytes/tri times a 3x CPU+GPU residency factor.",
        "lodPlan": "LOD0 combined footprints now. LOD1/LOD2 and impostors land after facade stage hookup. Coordinator road stage replaces provisional ribbons.",
        "freewayNote": "Motorway decks omitted; freeway helper owns decks and ramps. Surface streets stop at ramp mouths.",
    }
    (HERE / "r3_performance.json").write_text(json.dumps(perf, indent=2) + "\n")
    manifest = {
        "regionId": "r3_echopark",
        "displayName": layout["displayName"],
        "load": "full_upfront",
        "streaming": False,
        "cells": records,
        "buildingCounts": layout["buildingCounts"],
        "roadKm": layout["roadKm"],
        "junctionCount": layout["junctionCount"],
    }
    (HERE / "r3_region_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(perf, indent=2))


if __name__ == "__main__":
    main()
