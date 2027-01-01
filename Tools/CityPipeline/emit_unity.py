#!/usr/bin/env python3
"""Emit deterministic Unity YAML scenes, wrapper prefabs, and .meta files."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Dict, Tuple

from fetch_district import load_district

ROOT = Path(__file__).resolve().parents[2]

MAT = {
    "ground": "6aeb9e8180b148ffab3fefdf6f7ffcee",
    "street": "b5a302ff206c4e768052ee26cdacc738",
    "sidewalk": "17e366288bb54f298facf682d87355c8",
    "building": "cfacdb3ad7864ef682ab3755e190e2de",
    "interior": "8fb203aad84b4baaa6c61cccb8a9eee8",
    "counter": "5923f315511b44ad94a7dffa7e3477a3",
    "roof": "e2084ed437f9417eb0edf624c5b2e899",
    "marker": "00ba2cbf345e4d68aa4f35f78b9bc9d3",
}
CUBE = "{fileID: 10202, guid: 0000000000000000e000000000000000, type: 0}"
WALKABLE = 127
OBSTACLE = 119
# BatchingStatic (8) on top of obstacle flags so regenerated dressing/buildings
# stay eligible for static batching when GPU Resident Drawer is unavailable.
OBSTACLE_BATCHED = 127
WALL = 0.3
FLOOR_T = 0.2
ROOF_T = 0.3
COUNTER_W = 3.0
COUNTER_H = 1.05
COUNTER_D = 0.7
GROUND_FLOOR_H = 4.2


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    text = f"{v:.6f}".rstrip("0").rstrip(".")
    return text if text != "-0" else "0"


def yaw_quat(yaw_deg: float) -> tuple[float, float, float, float]:
    half = math.radians(yaw_deg) * 0.5
    return 0.0, math.sin(half), 0.0, math.cos(half)


class Ids:
    def __init__(self, start: int = 100000):
        self.n = start

    def next(self) -> int:
        self.n += 1
        return self.n


def write_meta(path: Path, guid: str, kind: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = path.with_suffix(path.suffix + ".meta") if path.suffix else Path(str(path) + ".meta")
    if kind == "folder":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
        meta = Path(str(path) + ".meta")
    elif kind == "prefab":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "PrefabImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "scene":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "cs":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "MonoImporter:\n"
            "  externalObjects: {}\n"
            "  serializedVersion: 2\n"
            "  defaultReferences: []\n"
            "  executionOrder: 0\n"
            "  icon: {instanceID: 0}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    else:
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    meta.write_text(body)


def ensure_folder(rel: str) -> None:
    path = ROOT / rel
    path.mkdir(parents=True, exist_ok=True)
    write_meta(path, guid_for(rel.replace("\\", "/")), "folder")


class YamlDoc:
    def __init__(self):
        self.parts: list[str] = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
        self.ids = Ids()

    def add(self, text: str) -> None:
        self.parts.append(text)

    def dump(self) -> str:
        return "".join(self.parts)


def go_block(fid, comps, name, static_flags, tag="Untagged") -> str:
    comp_lines = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
    return (
        f"--- !u!1 &{fid}\n"
        "GameObject:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        "  serializedVersion: 6\n"
        "  m_Component:\n"
        f"{comp_lines}\n"
        "  m_Layer: 0\n"
        f"  m_Name: {name}\n"
        f"  m_TagString: {tag}\n"
        "  m_Icon: {fileID: 0}\n"
        "  m_NavMeshLayer: 0\n"
        f"  m_StaticEditorFlags: {static_flags}\n"
        "  m_IsActive: 1\n"
    )


def transform_block(fid, go, parent, children, pos, rot, scale, euler) -> str:
    child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else ""
    children_yaml = "  m_Children:\n" + child_lines + ("\n" if child_lines else " []\n")
    if not children:
        children_yaml = "  m_Children: []\n"
    qx, qy, qz, qw = rot
    return (
        f"--- !u!4 &{fid}\n"
        "Transform:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        "  serializedVersion: 2\n"
        f"  m_LocalRotation: {{x: {fmt(qx)}, y: {fmt(qy)}, z: {fmt(qz)}, w: {fmt(qw)}}}\n"
        f"  m_LocalPosition: {{x: {fmt(pos[0])}, y: {fmt(pos[1])}, z: {fmt(pos[2])}}}\n"
        f"  m_LocalScale: {{x: {fmt(scale[0])}, y: {fmt(scale[1])}, z: {fmt(scale[2])}}}\n"
        "  m_ConstrainProportionsScale: 0\n"
        f"{children_yaml}"
        f"  m_Father: {{fileID: {parent}}}\n"
        f"  m_LocalEulerAnglesHint: {{x: {fmt(euler[0])}, y: {fmt(euler[1])}, z: {fmt(euler[2])}}}\n"
    )


def mesh_filter(fid, go) -> str:
    return (
        f"--- !u!33 &{fid}\n"
        "MeshFilter:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        f"  m_Mesh: {CUBE}\n"
    )


def mesh_renderer(fid, go, mat_guid) -> str:
    return (
        f"--- !u!23 &{fid}\n"
        "MeshRenderer:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        "  m_Enabled: 1\n"
        "  m_CastShadows: 1\n"
        "  m_ReceiveShadows: 1\n"
        "  m_DynamicOccludee: 1\n"
        "  m_StaticShadowCaster: 0\n"
        "  m_MotionVectors: 1\n"
        "  m_LightProbeUsage: 1\n"
        "  m_ReflectionProbeUsage: 1\n"
        "  m_RayTracingMode: 2\n"
        "  m_RayTraceProcedural: 0\n"
        "  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
        "  m_RayTracingAccelStructBuildFlags: 1\n"
        "  m_SmallMeshCulling: 1\n"
        "  m_ForceMeshLod: -1\n"
        "  m_MeshLodSelectionBias: 0\n"
        "  m_RenderingLayerMask: 1\n"
        "  m_RendererPriority: 0\n"
        "  m_Materials:\n"
        f"  - {{fileID: 2100000, guid: {mat_guid}, type: 2}}\n"
        "  m_StaticBatchInfo:\n"
        "    firstSubMesh: 0\n"
        "    subMeshCount: 0\n"
        "  m_StaticBatchRoot: {fileID: 0}\n"
        "  m_ProbeAnchor: {fileID: 0}\n"
        "  m_LightProbeVolumeOverride: {fileID: 0}\n"
        "  m_ScaleInLightmap: 1\n"
        "  m_ReceiveGI: 1\n"
        "  m_PreserveUVs: 0\n"
        "  m_IgnoreNormalsForChartDetection: 0\n"
        "  m_ImportantGI: 0\n"
        "  m_StitchLightmapSeams: 1\n"
        "  m_SelectedEditorRenderState: 3\n"
        "  m_MinimumChartSize: 4\n"
        "  m_AutoUVMaxDistance: 0.5\n"
        "  m_AutoUVMaxAngle: 89\n"
        "  m_LightmapParameters: {fileID: 0}\n"
        "  m_GlobalIlluminationMeshLod: 0\n"
        "  m_SortingLayerID: 0\n"
        "  m_SortingLayer: 0\n"
        "  m_SortingOrder: 0\n"
        "  m_MaskInteraction: 0\n"
        "  m_AdditionalVertexStreams: {fileID: 0}\n"
    )


def box_collider(fid, go) -> str:
    return (
        f"--- !u!65 &{fid}\n"
        "BoxCollider:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        "  m_Material: {fileID: 0}\n"
        "  m_IncludeLayers:\n"
        "    serializedVersion: 2\n"
        "    m_Bits: 0\n"
        "  m_ExcludeLayers:\n"
        "    serializedVersion: 2\n"
        "    m_Bits: 0\n"
        "  m_LayerOverridePriority: 0\n"
        "  m_IsTrigger: 0\n"
        "  m_ProvidesContacts: 0\n"
        "  m_Enabled: 1\n"
        "  serializedVersion: 3\n"
        "  m_Size: {x: 1, y: 1, z: 1}\n"
        "  m_Center: {x: 0, y: 0, z: 0}\n"
    )


class PrefabBuilder:
    def __init__(self, name: str):
        self.name = name
        self.doc = YamlDoc()
        self.nodes = {}  # name path -> transform id
        self.root_go = None
        self.root_tr = None

    def empty(self, name, parent_tr, pos=(0, 0, 0), yaw=0.0, static=0):
        go = self.doc.ids.next()
        tr = self.doc.ids.next()
        rot = yaw_quat(yaw) if yaw else (0, 0, 0, 1)
        euler = (0, yaw, 0) if yaw else (0, 0, 0)
        node = {
            "name": name,
            "go": go,
            "tr": tr,
            "parent": parent_tr,
            "children": [],
            "pos": pos,
            "rot": rot,
            "scale": (1, 1, 1),
            "euler": euler,
            "static": static,
            "comps": [tr],
            "mesh": None,
        }
        self.nodes[tr] = node
        if parent_tr:
            self.nodes[parent_tr]["children"].append(tr)
        else:
            self.root_go = go
            self.root_tr = tr
        return tr

    def box(self, name, parent_tr, pos, scale, mat, static):
        go = self.doc.ids.next()
        tr = self.doc.ids.next()
        mf = self.doc.ids.next()
        mr = self.doc.ids.next()
        bc = self.doc.ids.next()
        node = {
            "name": name,
            "go": go,
            "tr": tr,
            "parent": parent_tr,
            "children": [],
            "pos": pos,
            "rot": (0, 0, 0, 1),
            "scale": scale,
            "euler": (0, 0, 0),
            "static": static,
            "comps": [tr, mf, mr, bc],
            "mesh": (mf, mr, bc, mat),
        }
        self.nodes[tr] = node
        self.nodes[parent_tr]["children"].append(tr)
        return tr

    def emit(self) -> tuple[str, int, int]:
        # GameObjects first, then components, matching Block01 loosely.
        for node in self.nodes.values():
            self.doc.add(go_block(node["go"], node["comps"], node["name"], node["static"]))
            self.doc.add(
                transform_block(
                    node["tr"],
                    node["go"],
                    node["parent"] or 0,
                    node["children"],
                    node["pos"],
                    node["rot"],
                    node["scale"],
                    node["euler"],
                )
            )
            if node["mesh"]:
                mf, mr, bc, mat = node["mesh"]
                self.doc.add(mesh_filter(mf, node["go"]))
                self.doc.add(mesh_renderer(mr, node["go"], MAT[mat]))
                self.doc.add(box_collider(bc, node["go"]))
        return self.doc.dump(), self.root_go, self.root_tr


def add_counter_and_register(pb: PrefabBuilder, parent, prefix, x, z, door_local_z_sign=-1):
    counter_name = "Counter" if not prefix else f"{prefix}_Counter"
    register_name = "RegisterPoint" if not prefix else f"{prefix}_RegisterPoint"
    pb.box(counter_name, parent, (x, COUNTER_H * 0.5, z), (COUNTER_W, COUNTER_H, COUNTER_D), "counter", OBSTACLE)
    # +Z of RegisterPoint faces the doorway. Doorway is on local -Z, so yaw 180.
    yaw = 180.0 if door_local_z_sign < 0 else 0.0
    pb.empty(register_name, parent, (x, COUNTER_H, z), yaw=yaw)


def build_enterable_visual(pb, visual, width, depth, height, archetype, door_w, door_h):
    half_w, half_d = width * 0.5, depth * 0.5
    wall_h = GROUND_FLOOR_H if archetype in ("tower", "resort") else max(GROUND_FLOOR_H, min(height, 8.0))
    if archetype == "commercial":
        wall_h = max(3.2, min(height, 8.0))
    interior_h = wall_h - ROOF_T
    pb.box("Floor", visual, (0, -FLOOR_T * 0.5, 0), (width, FLOOR_T, depth), "interior", WALKABLE)
    pb.box("Roof", visual, (0, interior_h + ROOF_T * 0.5, 0), (width, ROOF_T, depth), "roof", OBSTACLE)
    pb.box("Wall_Back", visual, (0, interior_h * 0.5, half_d - WALL * 0.5), (width, interior_h, WALL), "building", OBSTACLE)
    pb.box("Wall_Left", visual, (-half_w + WALL * 0.5, interior_h * 0.5, 0), (WALL, interior_h, max(0.2, depth - WALL * 2)), "building", OBSTACLE)
    pb.box("Wall_Right", visual, (half_w - WALL * 0.5, interior_h * 0.5, 0), (WALL, interior_h, max(0.2, depth - WALL * 2)), "building", OBSTACLE)
    side = max(0.2, half_w - door_w * 0.5)
    front_z = -half_d + WALL * 0.5
    pb.box("Wall_Front_Left", visual, (-half_w + side * 0.5, interior_h * 0.5, front_z), (side, interior_h, WALL), "building", OBSTACLE)
    pb.box("Wall_Front_Right", visual, (half_w - side * 0.5, interior_h * 0.5, front_z), (side, interior_h, WALL), "building", OBSTACLE)
    header_h = max(0.2, interior_h - door_h)
    pb.box("Wall_Front_Header", visual, (0, door_h + header_h * 0.5, front_z), (door_w, header_h, WALL), "building", OBSTACLE)
    if archetype in ("tower", "resort") and height > wall_h + 0.5:
        upper_h = height - wall_h
        pb.box("UpperFacade", visual, (0, wall_h + upper_h * 0.5, 0), (width, upper_h, depth), "building", OBSTACLE)
    return interior_h


def build_solid_visual(pb, visual, width, depth, height):
    pb.box("Body", visual, (0, height * 0.5, 0), (width, height, depth), "building", OBSTACLE)
    pb.box("Roof", visual, (0, height + ROOF_T * 0.5, 0), (width, ROOF_T, depth), "roof", OBSTACLE)


def build_building_prefab(building: dict, door_w: float, door_h: float) -> tuple[str, int, int]:
    name = f"Bld_{building['id']}"
    pb = PrefabBuilder(name)
    root = pb.empty(name, 0, static=OBSTACLE_BATCHED)
    visual = pb.empty("Visual", root)
    pb.empty("ArtSwapPoint", root)
    w, d, h = building["width"], building["depth"], building["height"]
    arch = building["archetype"]
    half_d = d * 0.5
    if building["enterable"]:
        build_enterable_visual(pb, visual, w, d, h, arch, door_w, door_h)
        pb.empty("Doorway", root, (0, door_h * 0.5, -half_d))
        if arch == "resort":
            slots = [
                ("BusinessSlot_Casino", -w * 0.25, d * 0.5 - WALL - 0.45 - COUNTER_D * 0.5),
                ("BusinessSlot_HotelDesk", w * 0.25, d * 0.5 - WALL - 0.45 - COUNTER_D * 0.5),
                ("BusinessSlot_Restaurant", -w * 0.25, 0.0),
                ("BusinessSlot_Shop", w * 0.25, 0.0),
            ]
            for slot_name, sx, sz in slots:
                slot = pb.empty(slot_name, root, (sx, 0, sz))
                add_counter_and_register(pb, slot, "", 0.0, 0.0)
        else:
            cz = half_d - WALL - 0.45 - COUNTER_D * 0.5
            add_counter_and_register(pb, root, "", 0.0, cz)
    else:
        build_solid_visual(pb, visual, w, d, max(3.2, h))
    return pb.emit()


def build_wrapper_template(kind: str) -> tuple[str, int, int]:
    dummy = {
        "id": kind,
        "width": 12.6,
        "depth": 10.8,
        "height": 28.0 if kind in ("Building_Tower", "Building_Resort") else 8.0,
        "archetype": {
            "Building_Commercial": "commercial",
            "Building_Residential": "residential",
            "Building_Tower": "tower",
            "Building_Resort": "resort",
            "Building_Solid": "solid",
        }[kind],
        "enterable": kind in ("Building_Commercial", "Building_Tower", "Building_Resort"),
    }
    yaml, go, tr = build_building_prefab(dummy, 2.4, 2.8)
    yaml = yaml.replace(f"Bld_{kind}", kind)
    return yaml, go, tr


def build_fast_travel_prefab() -> tuple[str, int, int]:
    pb = PrefabBuilder("FastTravel_Marker")
    root = pb.empty("FastTravel_Marker", 0, static=OBSTACLE)
    visual = pb.empty("Visual", root)
    pb.box("Base", visual, (0, 0.15, 0), (3.6, 0.3, 1.8), "sidewalk", WALKABLE)
    pb.box("Kiosk", visual, (0, 1.3, 0), (1.2, 2.2, 0.6), "marker", OBSTACLE)
    pb.box("Sign", visual, (0, 2.6, 0), (2.4, 0.5, 0.2), "marker", OBSTACLE)
    pb.empty("FastTravelPoint", root, (0, 0.3, 1.2))
    pb.empty("ArtSwapPoint", root)
    return pb.emit()


def scene_header() -> str:
    return """%YAML 1.1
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
  m_OcclusionCullingData: {fileID: 0}
--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 10
  m_Fog: 0
  m_FogColor: {r: 0.5, g: 0.5, b: 0.5, a: 1}
  m_FogMode: 3
  m_FogDensity: 0.01
  m_LinearFogStart: 0
  m_LinearFogEnd: 300
  m_AmbientSkyColor: {r: 0.55, g: 0.58, b: 0.62, a: 1}
  m_AmbientEquatorColor: {r: 0.42, g: 0.42, b: 0.4, a: 1}
  m_AmbientGroundColor: {r: 0.22, g: 0.21, b: 0.19, a: 1}
  m_AmbientIntensity: 1
  m_AmbientMode: 1
  m_SubtractiveShadowColor: {r: 0.42, g: 0.478, b: 0.627, a: 1}
  m_SkyboxMaterial: {fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}
  m_HaloStrength: 0.5
  m_FlareStrength: 1
  m_FlareFadeSpeed: 3
  m_HaloTexture: {fileID: 0}
  m_SpotCookie: {fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 1
  m_CustomReflection: {fileID: 0}
  m_Sun: {fileID: 0}
  m_IndirectSpecularColor: {r: 0.18028378, g: 0.22571412, b: 0.30692285, a: 1}
  m_UseRadianceAmbientProbe: 0
--- !u!157 &3
LightmapSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 12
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
    m_LightmapParameters: {fileID: 0}
    m_LightmapsBakeMode: 1
    m_TextureCompression: 1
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
    m_PVRFilterTypeAO: 2
    m_PVREnvironmentMIS: 1
    m_PVRCulling: 1
    m_PVRFilteringGaussRadiusDirect: 0.5
    m_PVRFilteringGaussRadiusIndirect: 5
    m_PVRFilteringGaussRadiusAO: 2
    m_ExportTrainingData: 0
    m_TrainingDataDestination: TrainingData
    m_LightProbeSampleCountMultiplier: 4
  m_LightingDataAsset: {fileID: 20201, guid: 0000000000000000f000000000000000, type: 0}
  m_LightingSettings: {fileID: 0}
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
  m_NavMeshData: {fileID: 0}
"""


class SceneBuilder:
    def __init__(self):
        self.ids = Ids(200000)
        self.chunks: list[str] = [scene_header()]
        self.nodes = {}
        self.roots = []
        self.prefab_instances = []

    def empty(self, name, parent_tr, pos=(0, 0, 0), yaw=0.0, static=0, tag="Untagged"):
        go = self.ids.next()
        tr = self.ids.next()
        rot = yaw_quat(yaw) if yaw else (0.0, 0.0, 0.0, 1.0)
        node = {
            "name": name,
            "go": go,
            "tr": tr,
            "parent": parent_tr,
            "children": [],
            "pos": pos,
            "rot": rot,
            "scale": (1, 1, 1),
            "euler": (0, yaw, 0),
            "static": static,
            "tag": tag,
            "comps": [tr],
            "mesh": None,
            "light": None,
            "camera": False,
            "volume": False,
        }
        self.nodes[tr] = node
        if parent_tr:
            self.nodes[parent_tr]["children"].append(tr)
        else:
            self.roots.append(tr)
        return tr

    def box(self, name, parent_tr, pos, scale, mat, static, yaw=0.0):
        go = self.ids.next()
        tr = self.ids.next()
        mf = self.ids.next()
        mr = self.ids.next()
        bc = self.ids.next()
        rot = yaw_quat(yaw) if yaw else (0.0, 0.0, 0.0, 1.0)
        node = {
            "name": name,
            "go": go,
            "tr": tr,
            "parent": parent_tr,
            "children": [],
            "pos": pos,
            "rot": rot,
            "scale": scale,
            "euler": (0, yaw, 0),
            "static": static,
            "tag": "Untagged",
            "comps": [tr, mf, mr, bc],
            "mesh": (mf, mr, bc, mat),
            "light": None,
            "camera": False,
            "volume": False,
        }
        self.nodes[tr] = node
        self.nodes[parent_tr]["children"].append(tr)
        return tr

    def add_prefab(self, parent_tr, prefab_guid, root_go, root_tr, name, pos, yaw):
        inst = self.ids.next()
        stripped = self.ids.next()
        qx, qy, qz, qw = yaw_quat(yaw)
        self.prefab_instances.append(
            {
                "inst": inst,
                "stripped": stripped,
                "parent": parent_tr,
                "guid": prefab_guid,
                "root_go": root_go,
                "root_tr": root_tr,
                "name": name,
                "pos": pos,
                "rot": (qx, qy, qz, qw),
                "euler": (0, yaw, 0),
            }
        )
        self.nodes[parent_tr]["children"].append(stripped)
        return stripped

    def emit_nodes(self):
        for node in self.nodes.values():
            self.chunks.append(go_block(node["go"], node["comps"], node["name"], node["static"], node["tag"]))
            self.chunks.append(
                transform_block(
                    node["tr"],
                    node["go"],
                    node["parent"] or 0,
                    node["children"],
                    node["pos"],
                    node["rot"],
                    node["scale"],
                    node["euler"],
                )
            )
            if node["mesh"]:
                mf, mr, bc, mat = node["mesh"]
                self.chunks.append(mesh_filter(mf, node["go"]))
                self.chunks.append(mesh_renderer(mr, node["go"], MAT[mat]))
                self.chunks.append(box_collider(bc, node["go"]))
            if node["light"] == "dir":
                self.chunks.append(directional_light(node["light_id"], node["go"]))
                self.chunks.append(urp_light(node["urp_id"], node["go"]))
            if node["camera"]:
                self.chunks.append(camera_block(node["cam_id"], node["go"]))
                self.chunks.append(audio_block(node["audio_id"], node["go"]))
                self.chunks.append(urp_camera(node["urp_id"], node["go"]))
            if node["volume"]:
                self.chunks.append(volume_block(node["vol_id"], node["go"]))

    def emit_prefabs(self):
        for p in self.prefab_instances:
            qx, qy, qz, qw = p["rot"]
            self.chunks.append(
                f"--- !u!1001 &{p['inst']}\n"
                "PrefabInstance:\n"
                "  m_ObjectHideFlags: 0\n"
                "  serializedVersion: 2\n"
                "  m_Modification:\n"
                "    serializedVersion: 3\n"
                f"    m_TransformParent: {{fileID: {p['parent']}}}\n"
                "    m_Modifications:\n"
                f"    - target: {{fileID: {p['root_go']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_Name\n"
                f"      value: {p['name']}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalPosition.x\n"
                f"      value: {fmt(p['pos'][0])}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalPosition.y\n"
                f"      value: {fmt(p['pos'][1])}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalPosition.z\n"
                f"      value: {fmt(p['pos'][2])}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalRotation.x\n"
                f"      value: {fmt(qx)}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalRotation.y\n"
                f"      value: {fmt(qy)}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalRotation.z\n"
                f"      value: {fmt(qz)}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalRotation.w\n"
                f"      value: {fmt(qw)}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalEulerAnglesHint.x\n"
                "      value: 0\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalEulerAnglesHint.y\n"
                f"      value: {fmt(p['euler'][1])}\n"
                "      objectReference: {fileID: 0}\n"
                f"    - target: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                "      propertyPath: m_LocalEulerAnglesHint.z\n"
                "      value: 0\n"
                "      objectReference: {fileID: 0}\n"
                "    m_RemovedComponents: []\n"
                "    m_RemovedGameObjects: []\n"
                "    m_AddedGameObjects: []\n"
                "    m_AddedComponents: []\n"
                f"  m_SourcePrefab: {{fileID: 100100000, guid: {p['guid']}, type: 3}}\n"
                f"--- !u!4 &{p['stripped']} stripped\n"
                "Transform:\n"
                f"  m_CorrespondingSourceObject: {{fileID: {p['root_tr']}, guid: {p['guid']}, type: 3}}\n"
                f"  m_PrefabInstance: {{fileID: {p['inst']}}}\n"
                "  m_PrefabAsset: {fileID: 0}\n"
            )

    def dump(self) -> str:
        self.emit_nodes()
        self.emit_prefabs()
        roots = "\n".join(f"  - {{fileID: {tr}}}" for tr in self.roots)
        self.chunks.append(
            "--- !u!1660057539 &9223372036854775807\n"
            "SceneRoots:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_Roots:\n"
            f"{roots}\n"
        )
        return "".join(self.chunks)


def directional_light(fid, go) -> str:
    return f"""--- !u!108 &{fid}
Light:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  serializedVersion: 11
  m_Type: 1
  m_Color: {{r: 1, g: 0.96, b: 0.9, a: 1}}
  m_Intensity: 1.6
  m_Range: 10
  m_SpotAngle: 30
  m_InnerSpotAngle: 21.80208
  m_CookieSize: 10
  m_Shadows:
    m_Type: 2
    m_Resolution: -1
    m_CustomResolution: -1
    m_Strength: 1
    m_Bias: 0.05
    m_NormalBias: 0.4
    m_NearPlane: 0.2
    m_CullingMatrixOverride:
      e00: 1
      e01: 0
      e02: 0
      e03: 0
      e10: 0
      e11: 1
      e12: 0
      e13: 0
      e20: 0
      e21: 0
      e22: 1
      e23: 0
      e30: 0
      e31: 0
      e32: 0
      e33: 1
    m_UseCullingMatrixOverride: 0
  m_Cookie: {{fileID: 0}}
  m_DrawHalo: 0
  m_Flare: {{fileID: 0}}
  m_RenderMode: 0
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingLayerMask: 1
  m_Lightmapping: 4
  m_LightShadowCasterMode: 0
  m_AreaSize: {{x: 1, y: 1}}
  m_BounceIntensity: 1
  m_ColorTemperature: 5000
  m_UseColorTemperature: 1
  m_BoundingSphereOverride: {{x: 0, y: 0, z: 0, w: 0}}
  m_UseBoundingSphereOverride: 0
  m_UseViewFrustumForShadowCasterCull: 1
  m_ForceVisible: 0
  m_ShadowRadius: 0
  m_ShadowAngle: 0
"""


def urp_light(fid, go) -> str:
    return f"""--- !u!114 &{fid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: 474bcb49853aa07438625e644c072ee6, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  m_Version: 3
  m_UsePipelineSettings: 1
  m_AdditionalLightsShadowResolutionTier: 2
  m_LightLayerMask: 1
  m_RenderingLayers: 1
  m_CustomShadowLayers: 0
  m_ShadowLayerMask: 1
  m_ShadowRenderingLayers: 1
  m_LightCookieSize: {{x: 1, y: 1}}
  m_LightCookieOffset: {{x: 0, y: 0}}
  m_SoftShadowQuality: 1
"""


def camera_block(fid, go) -> str:
    return f"""--- !u!20 &{fid}
Camera:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  serializedVersion: 2
  m_ClearFlags: 1
  m_BackGroundColor: {{r: 0.19215687, g: 0.3019608, b: 0.4745098, a: 0}}
  m_projectionMatrixMode: 1
  m_GateFitMode: 2
  m_FOVAxisMode: 0
  m_Iso: 200
  m_ShutterSpeed: 0.005
  m_Aperture: 16
  m_FocusDistance: 10
  m_FocalLength: 50
  m_BladeCount: 5
  m_Curvature: {{x: 2, y: 11}}
  m_BarrelClipping: 0.25
  m_Anamorphism: 0
  m_SensorSize: {{x: 36, y: 24}}
  m_LensShift: {{x: 0, y: 0}}
  m_NormalizedViewPortRect:
    serializedVersion: 2
    x: 0
    y: 0
    width: 1
    height: 1
  near clip plane: 0.3
  far clip plane: 2000
  field of view: 60
  orthographic: 0
  orthographic size: 5
  m_Depth: -1
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingPath: -1
  m_TargetTexture: {{fileID: 0}}
  m_TargetDisplay: 0
  m_TargetEye: 3
  m_HDR: 1
  m_AllowMSAA: 1
  m_AllowDynamicResolution: 0
  m_ForceIntoRT: 0
  m_OcclusionCulling: 1
  m_StereoConvergence: 10
  m_StereoSeparation: 0.022
"""


def audio_block(fid, go) -> str:
    return f"""--- !u!81 &{fid}
AudioListener:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
"""


def urp_camera(fid, go) -> str:
    return f"""--- !u!114 &{fid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: a79441f348de89743a2939f4d699eac1, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  m_RenderShadows: 1
  m_RequiresDepthTextureOption: 2
  m_RequiresOpaqueTextureOption: 2
  m_CameraType: 0
  m_Cameras: []
  m_RendererIndex: -1
  m_VolumeLayerMask:
    serializedVersion: 2
    m_Bits: 1
  m_VolumeTrigger: {{fileID: 0}}
  m_VolumeFrameworkUpdateModeOption: 2
  m_RenderPostProcessing: 1
  m_Antialiasing: 0
  m_AntialiasingQuality: 2
  m_StopNaN: 0
  m_Dithering: 0
  m_ClearDepth: 1
  m_AllowXRRendering: 1
  m_AllowHDROutput: 1
  m_UseScreenCoordOverride: 0
  m_ScreenSizeOverride: {{x: 0, y: 0, z: 0, w: 0}}
  m_ScreenCoordScaleBias: {{x: 0, y: 0, z: 0, w: 0}}
  m_RequiresDepthTexture: 0
  m_RequiresColorTexture: 0
  m_Version: 2
  m_TaaSettings:
    quality: 3
    frameInfluence: 0.1
    jitterScale: 1
    mipBias: 0
    varianceClampScale: 0.9
    contrastAdaptiveSharpening: 0
"""


def volume_block(fid, go) -> str:
    return f"""--- !u!114 &{fid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: 172515602e62fb746b5d573b38a5fe58, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  m_IsGlobal: 1
  priority: 0
  blendDistance: 0
  weight: 1
  sharedProfile: {{fileID: 11400000, guid: 10fc4df2da32a41aaa32d77bc913491c, type: 2}}
"""


def write_prefab(rel_path: str, yaml: str) -> str:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml)
    guid = guid_for(rel_path)
    write_meta(path, guid, "prefab")
    return guid


def emit_district(district_id: str, layout_path: Path) -> None:
    cfg = load_district(district_id)
    layout = json.loads(Path(layout_path).read_text())
    door_w = float(layout["doorWidth"])
    door_h = float(layout["doorHeight"])

    for folder in [
        "Assets/_Project/City",
        "Assets/_Project/City/Data",
        "Assets/_Project/City/Editor",
        "Assets/_Project/City/Fremont",
        "Assets/_Project/City/Prefabs",
        "Assets/_Project/City/Prefabs/Wrappers",
        "Assets/_Project/City/Prefabs/Fremont",
    ]:
        ensure_folder(folder)

    write_meta(ROOT / layout_path, guid_for(str(layout_path).replace("\\", "/")), "text")

    wrapper_ids = {}
    for kind in [
        "Building_Commercial",
        "Building_Residential",
        "Building_Tower",
        "Building_Resort",
        "Building_Solid",
    ]:
        yaml, go, tr = build_wrapper_template(kind)
        rel = f"{cfg['wrapperFolder']}/{kind}.prefab"
        guid = write_prefab(rel, yaml)
        wrapper_ids[kind] = (guid, go, tr)

    ft_yaml, ft_go, ft_tr = build_fast_travel_prefab()
    ft_rel = f"{cfg['wrapperFolder']}/FastTravel_Marker.prefab"
    ft_guid = write_prefab(ft_rel, ft_yaml)

    prefab_folder = ROOT / cfg["prefabFolder"]
    if prefab_folder.exists():
        for old in prefab_folder.glob("Bld_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()

    building_prefabs = {}
    for b in layout["buildings"]:
        yaml, go, tr = build_building_prefab(b, door_w, door_h)
        rel = f"{cfg['prefabFolder']}/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        building_prefabs[b["id"]] = (guid, go, tr)

    offset = layout.get("worldOffset") or {"x": 0.0, "y": 0.0, "z": 0.0}
    ox, oy, oz = float(offset["x"]), float(offset["y"]), float(offset["z"])
    cell_size = float(layout["cellSizeMeters"])
    sidewalk_w = float(layout["sidewalkWidth"])
    sidewalk_h = float(layout["sidewalkHeight"])
    cap = district_id.capitalize()

    for folder in [
        cfg.get("cellSceneFolder", f"Assets/_Project/City/{cap}/Cells"),
        f"Assets/_Project/City/{cap}",
    ]:
        ensure_folder(folder)

    # District shell: offset root, ground, fast travel. No camera/lights/volumes.
    district = SceneBuilder()
    env = district.empty(f"{cap}_District", 0, pos=(ox, oy, oz))
    min_x, max_x = layout["minX"], layout["maxX"]
    min_z, max_z = layout["minZ"], layout["maxZ"]
    district.box(
        "Ground",
        env,
        ((min_x + max_x) * 0.5, -0.35, (min_z + max_z) * 0.5),
        (max_x - min_x, 0.4, max_z - min_z),
        "ground",
        OBSTACLE,
    )
    ft = layout["fastTravel"]
    district.add_prefab(env, ft_guid, ft_go, ft_tr, "FastTravel_Marker", (ft["x"], ft["y"], ft["z"]), ft["yawDeg"])
    write_scene(cfg["scenePath"], district.dump())

    # Collect cell contents in local meters, then emit one additive scene per cell.
    cells: dict[tuple[int, int], dict] = {}

    def cell_bucket(cx: int, cz: int) -> dict:
        key = (cx, cz)
        if key not in cells:
            cells[key] = {"streets": [], "walks": [], "buildings": []}
        return cells[key]

    street_i = 0
    walk_i = 0
    for road in layout["roads"]:
        pts = road["points"]
        width = float(road["width"])
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1.0:
                continue
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            yaw = math.degrees(math.atan2(dx, dz))
            cx, cz = math.floor(mx / cell_size), math.floor(mz / cell_size)
            street_i += 1
            cell_bucket(cx, cz)["streets"].append((f"Street_{street_i:03d}", mx, mz, width, length, yaw))
            nx, nz = dz / length, -dx / length
            side_off = width * 0.5 + sidewalk_w * 0.5
            for side, sign in (("L", 1.0), ("R", -1.0)):
                walk_i += 1
                sx = mx + nx * side_off * sign
                sz = mz + nz * side_off * sign
                wcx, wcz = math.floor(sx / cell_size), math.floor(sz / cell_size)
                cell_bucket(wcx, wcz)["walks"].append(
                    (f"Sidewalk_{walk_i:03d}_{side}", sx, sz, sidewalk_w, length, yaw)
                )

    for b in layout["buildings"]:
        cell_bucket(b["cellX"], b["cellZ"])["buildings"].append(b)

    cell_folder = ROOT / cfg.get("cellSceneFolder", f"Assets/_Project/City/{cap}/Cells")
    if cell_folder.exists():
        for old in cell_folder.glob(f"{cap}_Cell_*.unity"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()

    cell_records = []
    for (cx, cz), content in sorted(cells.items()):
        cell_scene = SceneBuilder()
        root = cell_scene.empty(f"{cap}_Cell_{cx}_{cz}", 0, pos=(ox, oy, oz))
        roads_root = cell_scene.empty("Roads", root)
        walks_root = cell_scene.empty("Sidewalks", root)
        bld_root = cell_scene.empty("Buildings", root)
        for name, mx, mz, width, length, yaw in content["streets"]:
            cell_scene.box(name, roads_root, (mx, -0.1, mz), (width, 0.2, length), "street", WALKABLE, yaw=yaw)
        for name, sx, sz, sw, length, yaw in content["walks"]:
            cell_scene.box(name, walks_root, (sx, sidewalk_h * 0.5, sz), (sw, sidewalk_h, length), "sidewalk", WALKABLE, yaw=yaw)
        for b in content["buildings"]:
            guid, go, tr = building_prefabs[b["id"]]
            cell_scene.add_prefab(
                bld_root,
                guid,
                go,
                tr,
                f"Bld_{b['id']}",
                (b["centerX"], sidewalk_h, b["centerZ"]),
                b["yawDeg"],
            )
        rel = f"{cfg.get('cellSceneFolder', f'Assets/_Project/City/{cap}/Cells')}/{cap}_Cell_{cx}_{cz}.unity"
        write_scene(rel, cell_scene.dump())
        cell_records.append(
            {
                "x": cx,
                "z": cz,
                "sceneName": f"{cap}_Cell_{cx}_{cz}",
                "scenePath": rel,
                "minX": cx * cell_size + ox,
                "maxX": (cx + 1) * cell_size + ox,
                "minZ": cz * cell_size + oz,
                "maxZ": (cz + 1) * cell_size + oz,
                "buildingCount": len(content["buildings"]),
            }
        )

    write_bootstrap(cfg.get("bootstrapScenePath", "Assets/_Project/City/City_Bootstrap.unity"), ox, oz)
    write_manifest(cfg, layout, cell_records, ox, oy, oz)
    print(
        f"Emitted {cfg['scenePath']} + {len(cell_records)} additive cells, "
        f"{len(layout['buildings'])} buildings, {street_i} streets, {walk_i} sidewalks"
    )


def write_scene(rel: str, yaml: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml)
    write_meta(path, guid_for(rel), "scene")


def write_bootstrap(rel: str, look_x: float, look_z: float) -> None:
    scene = SceneBuilder()
    lighting = scene.empty("Lighting", 0)
    sun = scene.empty("Directional Light", lighting)
    scene.nodes[sun]["rot"] = (0.408218, -0.23457, 0.109382, 0.875426)
    scene.nodes[sun]["euler"] = (50, -30, 0)
    light_id = scene.ids.next()
    urp_id = scene.ids.next()
    scene.nodes[sun]["comps"] = [sun, light_id, urp_id]
    scene.nodes[sun]["light"] = "dir"
    scene.nodes[sun]["light_id"] = light_id
    scene.nodes[sun]["urp_id"] = urp_id

    cam = scene.empty("Main Camera", 0, pos=(look_x + 40, 55, look_z - 90), tag="MainCamera")
    scene.nodes[cam]["rot"] = (0.185092, -0.140024, 0.026655, 0.972329)
    scene.nodes[cam]["euler"] = (21.555, -16.389, 0)
    cam_id = scene.ids.next()
    audio_id = scene.ids.next()
    cam_urp = scene.ids.next()
    scene.nodes[cam]["comps"] = [cam, cam_id, audio_id, cam_urp]
    scene.nodes[cam]["camera"] = True
    scene.nodes[cam]["cam_id"] = cam_id
    scene.nodes[cam]["audio_id"] = audio_id
    scene.nodes[cam]["urp_id"] = cam_urp

    vol = scene.empty("Global Volume", 0)
    vol_id = scene.ids.next()
    scene.nodes[vol]["comps"] = [vol, vol_id]
    scene.nodes[vol]["volume"] = True
    scene.nodes[vol]["vol_id"] = vol_id
    write_scene(rel, scene.dump())


def write_manifest(cfg: dict, layout: dict, cells: list, ox: float, oy: float, oz: float) -> None:
    path = ROOT / cfg.get("manifestPath", "Assets/_Project/City/Data/city_manifest.json")
    existing = {"bootstrapScene": cfg.get("bootstrapScenePath", "Assets/_Project/City/City_Bootstrap.unity"), "districts": []}
    if path.exists():
        try:
            existing = json.loads(path.read_text())
        except json.JSONDecodeError:
            pass
    districts = [d for d in existing.get("districts", []) if d.get("id") != layout["districtId"]]
    districts.append(
        {
            "id": layout["districtId"],
            "displayName": layout["displayName"],
            "districtSceneName": layout.get("districtSceneName"),
            "districtScenePath": cfg["scenePath"],
            "layoutPath": cfg["layoutPath"],
            "worldOffset": {"x": ox, "y": oy, "z": oz},
            "cellSizeMeters": layout["cellSizeMeters"],
            "localBounds": {
                "minX": layout["minX"],
                "maxX": layout["maxX"],
                "minZ": layout["minZ"],
                "maxZ": layout["maxZ"],
            },
            "worldBounds": {
                "minX": layout["minX"] + ox,
                "maxX": layout["maxX"] + ox,
                "minZ": layout["minZ"] + oz,
                "maxZ": layout["maxZ"] + oz,
            },
            "cells": cells,
        }
    )
    existing["bootstrapScene"] = cfg.get("bootstrapScenePath", "Assets/_Project/City/City_Bootstrap.unity")
    existing["districts"] = sorted(districts, key=lambda d: d["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(existing, indent=2) + "\n")
    write_meta(path, guid_for(str(path.relative_to(ROOT)).replace("\\", "/")), "text")
