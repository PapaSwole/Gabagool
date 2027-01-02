#!/usr/bin/env python3
"""Emit PBR materials, meshes, prefabs, scene, and parking manifest."""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from meshkit import (
    MeshBuf,
    add_polygon_slab,
    add_stall_stripes,
    build_garage_mesh,
    build_impostor,
    build_lane_mesh,
    build_porte_mesh,
)

ROOT = Path(__file__).resolve().parents[6]
PARK = ROOT / "Assets/_Project/City/Vegas/Parking"
DATA = ROOT / "Assets/_Project/City/Data/vegas/parking"
SHADER = "afecd65ccb16eb6d33920c649a03036f"

# Existing CC0 maps from PR #61. Referenced, not copied.
TEX = {
    "asphalt": {
        "albedo": "3d684372e25f4537a9b72e0b43589d12",
        "normal": "2bd3e9e044af4322a1c0a61d7427e26f",
        "mask": "1421a438b7af483483013159340075b0",
        "tile": 2.0,
        "metal": 0.0,
    },
    "asphalt_aged": {
        "albedo": "be21b7bc84a242afb876e34e9a6dfcaf",
        "normal": "ca25e3bb3a7346cda601c7e379eaf4ab",
        "mask": "a70891ea2dbd416687ede7f93c5d3dd7",
        "tile": 2.0,
        "metal": 0.0,
    },
    "concrete": {
        "albedo": "fdb32858ea7442c3a14c74b797be38d4",
        "normal": "3131f051faae4f0d92577d898ad5fb78",
        "mask": "29e41742d21b41a79a6cb9704312e325",
        "tile": 2.4,
        "metal": 0.0,
    },
    "travertine": {
        "albedo": "96171c3cd8b64ce68b65c20649a43de5",
        "normal": "317c5f0293944aae97d1b4bef9b4ec72",
        "mask": "6d9b425649814e15b13173dd54ef7266",
        "tile": 1.6,
        "metal": 0.0,
    },
    "stucco": {
        "albedo": "d8005069e87e4980b72655b3525e4cc1",
        "normal": "d1534cd6c2f74528868b6243e1bc7327",
        "mask": "c470aaa5e27e41d49bf415bc3e4cdf89",
        "tile": 2.2,
        "metal": 0.0,
    },
    "metal": {
        "albedo": "143b62e4561645a9b0d279ec1afa61de",
        "normal": "12d760bea626409690ea7e9c6c824f82",
        "mask": "383f9ef762bc4830b43a5f093f97aa67",
        "tile": 1.2,
        "metal": 0.85,
    },
    "bronze": {
        "albedo": "143b62e4561645a9b0d279ec1afa61de",
        "normal": "12d760bea626409690ea7e9c6c824f82",
        "mask": "383f9ef762bc4830b43a5f093f97aa67",
        "tile": 1.0,
        "metal": 0.9,
        "tint": (0.72, 0.52, 0.28),
    },
    "roof": {
        "albedo": "3fe087d27b2c4085affc6d3703171fdc",
        "normal": "7d8af5d0db10495e8a8f646007941ccb",
        "mask": "3fa66684f8aa435f961f6351322bc1a8",
        "tile": 2.8,
        "metal": 0.0,
    },
    "paint": {
        "albedo": "bac4c85a4f0d45f68a3b27de2831dee2",
        "normal": "2b271b464b2c4fadba893d4d0f889437",
        "mask": "067e0bf3df3042c2848d8223c8ff8d1f",
        "tile": 1.0,
        "metal": 0.0,
        "tint": (0.92, 0.90, 0.82),
    },
    "taxi": {
        "albedo": "bac4c85a4f0d45f68a3b27de2831dee2",
        "normal": "2b271b464b2c4fadba893d4d0f889437",
        "mask": "067e0bf3df3042c2848d8223c8ff8d1f",
        "tile": 1.0,
        "metal": 0.0,
        "tint": (0.95, 0.78, 0.12),
    },
    "rideshare": {
        "albedo": "bac4c85a4f0d45f68a3b27de2831dee2",
        "normal": "2b271b464b2c4fadba893d4d0f889437",
        "mask": "067e0bf3df3042c2848d8223c8ff8d1f",
        "tile": 1.0,
        "metal": 0.0,
        "tint": (0.15, 0.55, 0.85),
    },
    "sign": {
        "albedo": "143b62e4561645a9b0d279ec1afa61de",
        "normal": "12d760bea626409690ea7e9c6c824f82",
        "mask": "383f9ef762bc4830b43a5f093f97aa67",
        "tile": 1.0,
        "metal": 0.2,
        "tint": (0.12, 0.18, 0.28),
    },
    "lamp": {
        "albedo": "d8005069e87e4980b72655b3525e4cc1",
        "normal": "d1534cd6c2f74528868b6243e1bc7327",
        "mask": "c470aaa5e27e41d49bf415bc3e4cdf89",
        "tile": 1.0,
        "metal": 0.0,
        "tint": (1.0, 0.92, 0.7),
    },
    "shadow": {
        "albedo": "3fe087d27b2c4085affc6d3703171fdc",
        "normal": "7d8af5d0db10495e8a8f646007941ccb",
        "mask": "3fa66684f8aa435f961f6351322bc1a8",
        "tile": 2.0,
        "metal": 0.0,
        "tint": (0.18, 0.18, 0.2),
    },
}

MAT_GUIDS: dict[str, str] = {}
MESH_GUIDS: dict[str, str] = {}
PREFAB_GUIDS: dict[str, str] = {}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-vegas-parking:{path}".encode()).hexdigest()


def write_meta(path: Path, guid: str, kind: str) -> None:
    meta = Path(str(path) + ".meta") if path.suffix == "" or kind == "folder" else path.with_suffix(path.suffix + ".meta")
    if kind == "folder":
        meta = Path(str(path) + ".meta")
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
    elif kind == "model":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "ModelImporter:\n"
            "  serializedVersion: 22200\n"
            "  materials:\n"
            "    materialImportMode: 0\n"
            "  meshes:\n"
            "    globalScale: 1\n"
            "    meshCompression: 1\n"
            "    addColliders: 0\n"
            "    useFileScale: 1\n"
            "  importAnimation: 0\n"
            "  meshOptimizationFlags: -1\n"
        )
    elif kind == "mat":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 2100000\n"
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


def ensure_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    write_meta(path, guid_for(rel), "folder")


def write_material(name: str, spec: dict) -> str:
    rel = f"Assets/_Project/City/Vegas/Parking/Materials/{name}.mat"
    path = ROOT / rel
    guid = guid_for(rel)
    MAT_GUIDS[name] = guid
    tint = spec.get("tint", (1, 1, 1))
    path.write_text(
        f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  m_Shader: {{fileID: 4800000, guid: {SHADER}, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap:
    RenderType: Opaque
  disabledShaderPasses: []
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _BaseMap:
        m_Texture: {{fileID: 2800000, guid: {spec['albedo']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {spec['normal']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MaskMap:
        m_Texture: {{fileID: 2800000, guid: {spec['mask']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0Albedo:
        m_Texture: {{fileID: 2800000, guid: {spec['albedo']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0BumpMap:
        m_Texture: {{fileID: 2800000, guid: {spec['normal']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0MaskMap:
        m_Texture: {{fileID: 2800000, guid: {spec['mask']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Cc0Blend: 1.0
    - _BumpScale: 1.2
    - _Cull: 2
    - _Metallic: {spec['metal']}
    - _Smoothness: 1.0
    - _TileMeters: {spec['tile']}
    m_Colors:
    - _BaseColor: {{r: {tint[0]}, g: {tint[1]}, b: {tint[2]}, a: 1}}
  m_BuildTextureStacks: []
"""
    )
    write_meta(path, guid, "mat")
    return guid


def write_mesh(rel: str, buf: MeshBuf) -> str:
    buf.write_obj(rel)
    guid = guid_for(rel)
    MESH_GUIDS[rel] = guid
    write_meta(ROOT / rel, guid, "model")
    return guid


def yaw_quat(yaw_deg: float):
    half = math.radians(yaw_deg) * 0.5
    return 0.0, math.sin(half), 0.0, math.cos(half)


def prefab_lod(name: str, lod_guids: list[str], mats: list[str], size, collider=True) -> str:
    rel = f"Assets/_Project/City/Vegas/Parking/Prefabs/{name}.prefab"
    path = ROOT / rel
    guid = guid_for(rel)
    PREFAB_GUIDS[name] = guid
    mat_lines = "\n".join(f"  - {{fileID: 2100000, guid: {MAT_GUIDS[m]}, type: 2}}" for m in mats)
    # Root + Visual LODGroup + 3 LOD children + optional collider
    children_visual = [100101, 100111, 100121]
    yaml = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!1 &100001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 100002}}
  - component: {{fileID: 100003}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &100002
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
  - {{fileID: 100011}}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!65 &100003
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: {1 if collider else 0}
  serializedVersion: 3
  m_Size: {{x: {size[0]}, y: {size[1]}, z: {size[2]}}}
  m_Center: {{x: 0, y: {size[1] * 0.5}, z: 0}}
--- !u!1 &100010
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 100011}}
  - component: {{fileID: 100012}}
  m_Layer: 0
  m_Name: Visual
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &100011
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
  - {{fileID: 100101}}
  - {{fileID: 100111}}
  - {{fileID: 100121}}
  m_Father: {{fileID: 100002}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!205 &100012
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {max(size)}
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: 0.28
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100103}}
  - screenRelativeHeight: 0.1
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100113}}
  - screenRelativeHeight: 0.02
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100123}}
  m_Enabled: 1
"""
    lod_ids = [(100100, 100101, 100102, 100103, lod_guids[0], "LOD0"),
               (100110, 100111, 100112, 100113, lod_guids[1], "LOD1"),
               (100120, 100121, 100122, 100123, lod_guids[2], "LOD2")]
    for go, tr, mf, mr, mesh_guid, lod_name in lod_ids:
        yaml += f"""--- !u!1 &{go}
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
  m_Name: {lod_name}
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
  m_Father: {{fileID: 100011}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 2}}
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
  m_RayTracingAccelStructBuildFlagsOverride: 0
  m_RayTracingAccelStructBuildFlags: 1
  m_SmallMeshCulling: 1
  m_ForceMeshLod: -1
  m_MeshLodSelectionBias: 0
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
  m_GlobalIlluminationMeshLod: 0
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_MaskInteraction: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
    path.write_text(yaml)
    write_meta(path, guid, "prefab")
    return guid


def emit() -> dict:
    layout = json.loads((DATA / "parking_layout.json").read_text())
    for folder in (
        PARK,
        PARK / "Materials",
        PARK / "Meshes",
        PARK / "Prefabs",
        PARK / "Scenes",
        PARK / "Pipeline",
        PARK / "Editor",
        PARK / "Docs",
        PARK / "Previews",
        PARK / "Textures",
        DATA,
    ):
        ensure_folder(folder)

    mat_names = {
        "asphalt": "M_VegasPark_Asphalt",
        "asphalt_aged": "M_VegasPark_AsphaltAged",
        "concrete": "M_VegasPark_Concrete",
        "travertine": "M_VegasPark_Travertine",
        "stucco": "M_VegasPark_Stucco",
        "metal": "M_VegasPark_Metal",
        "bronze": "M_VegasPark_Bronze",
        "roof": "M_VegasPark_Roof",
        "paint": "M_VegasPark_Paint",
        "taxi": "M_VegasPark_TaxiPaint",
        "rideshare": "M_VegasPark_RidesharePaint",
        "sign": "M_VegasPark_Sign",
        "lamp": "M_VegasPark_Lamp",
        "shadow": "M_VegasPark_Shadow",
    }
    for key, name in mat_names.items():
        write_material(name, TEX[key])
        MAT_GUIDS[key] = MAT_GUIDS[name]

    tris = {"lod0": 0, "lod1": 0, "lod2": 0}
    # Shared kits
    kits = {}
    for lod in (0, 1, 2):
        porte = build_porte_mesh(18, 12, lod)
        taxi = build_lane_mesh("taxi", 16, lod)
        ride = build_lane_mesh("rideshare", 16, lod)
        write_mesh(f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Porte_LOD{lod}.obj", porte)
        write_mesh(f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Taxi_LOD{lod}.obj", taxi)
        write_mesh(f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Rideshare_LOD{lod}.obj", ride)
        tris[f"lod{lod}"] += porte.tri_count() + taxi.tri_count() + ride.tri_count()
    kits["porte"] = prefab_lod(
        "Kit_PorteCochere",
        [MESH_GUIDS[f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Porte_LOD{i}.obj"] for i in range(3)],
        ["stucco", "travertine", "bronze", "asphalt", "lamp"],
        (19.2, 6.0, 13.0),
        collider=True,
    )
    kits["taxi"] = prefab_lod(
        "Kit_TaxiLane",
        [MESH_GUIDS[f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Taxi_LOD{i}.obj"] for i in range(3)],
        ["asphalt", "taxi", "sign"],
        (4.4, 2.8, 16.0),
        collider=False,
    )
    kits["rideshare"] = prefab_lod(
        "Kit_RideshareLane",
        [MESH_GUIDS[f"Assets/_Project/City/Vegas/Parking/Meshes/Kit_Rideshare_LOD{i}.obj"] for i in range(3)],
        ["asphalt", "rideshare", "sign"],
        (4.2, 2.8, 16.0),
        collider=False,
    )

    garage_prefabs = {}
    for lot in layout["lots"]:
        if lot["kind"] != "garage":
            continue
        w, d = lot["footprint_m"]
        w = max(18.0, min(w, 90.0))
        d = max(16.0, min(d, 80.0))
        seed = abs(hash(lot["id"])) % 10000
        lod_guids = []
        for lod in (0, 1, 2):
            buf = build_garage_mesh(w, d, lot["levels"], lod, seed)
            rel = f"Assets/_Project/City/Vegas/Parking/Meshes/{lot['id']}_LOD{lod}.obj"
            lod_guids.append(write_mesh(rel, buf))
            tris[f"lod{lod}"] += buf.tri_count()
        impostor = build_impostor(w, lot["height_m"], d)
        write_mesh(f"Assets/_Project/City/Vegas/Parking/Meshes/{lot['id']}_Impostor.obj", impostor)
        prefab_name = f"Garage_{lot['id']}"
        garage_prefabs[lot["id"]] = prefab_lod(
            prefab_name,
            lod_guids,
            ["concrete", "asphalt", "metal", "stucco", "bronze", "sign", "roof", "lamp", "shadow"],
            (w, lot["height_m"], d),
            collider=True,
        )
        lot["prefab"] = f"Assets/_Project/City/Vegas/Parking/Prefabs/{prefab_name}.prefab"

    # Combined surface lots per 512 m cell
    cells = defaultdict(lambda: {"asphalt": MeshBuf(), "paint": MeshBuf(), "lots": []})
    for lot in layout["lots"]:
        if lot["kind"] != "surface":
            lot["prefab"] = lot.get("prefab") or ""
            continue
        cx = int(math.floor(lot["x"] / 512.0))
        cz = int(math.floor(lot["z"] / 512.0))
        cell = cells[(cx, cz)]
        poly = [(p[0], p[1]) for p in lot["polygon"]]
        add_polygon_slab(cell["asphalt"], "asphalt", poly, 0.02, 2.0)
        add_stall_stripes(cell["paint"], lot["stalls"], 0.035)
        cell["lots"].append(lot["id"])
        lot["prefab"] = f"Assets/_Project/City/Vegas/Parking/Scenes/Vegas_Parking.unity"

    cell_records = []
    for (cx, cz), cell in cells.items():
        asphalt_rel = f"Assets/_Project/City/Vegas/Parking/Meshes/Lots_{cx}_{cz}_asphalt.obj"
        paint_rel = f"Assets/_Project/City/Vegas/Parking/Meshes/Lots_{cx}_{cz}_paint.obj"
        write_mesh(asphalt_rel, cell["asphalt"])
        write_mesh(paint_rel, cell["paint"])
        tris["lod0"] += cell["asphalt"].tri_count() + cell["paint"].tri_count()
        cell_records.append(
            {
                "cell": [cx, cz],
                "asphalt": asphalt_rel,
                "paint": paint_rel,
                "lots": cell["lots"],
                "tris": cell["asphalt"].tri_count() + cell["paint"].tri_count(),
            }
        )

    # Scene
    scene_rel = "Assets/_Project/City/Vegas/Parking/Scenes/Vegas_Parking.unity"
    scene_guid = guid_for(scene_rel)
    parts = [
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n",
        "--- !u!29 &1\nOcclusionCullingSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_OcclusionBakeSettings:\n    smallestOccluder: 5\n    smallestHole: 0.25\n    backfaceThreshold: 100\n  m_SceneGUID: 00000000000000000000000000000000\n  m_OcclusionCullingData: {fileID: 0}\n",
        "--- !u!104 &2\nRenderSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 9\n  m_Fog: 0\n  m_FogColor: {r: 0.5, g: 0.5, b: 0.5, a: 1}\n  m_FogMode: 3\n  m_FogDensity: 0.01\n  m_LinearFogStart: 0\n  m_LinearFogEnd: 300\n  m_AmbientSkyColor: {r: 0.212, g: 0.227, b: 0.259, a: 1}\n  m_AmbientEquatorColor: {r: 0.114, g: 0.125, b: 0.133, a: 1}\n  m_AmbientGroundColor: {r: 0.047, g: 0.043, b: 0.035, a: 1}\n  m_AmbientIntensity: 1\n  m_AmbientMode: 0\n  m_SubtractiveShadowColor: {r: 0.42, g: 0.478, b: 0.627, a: 1}\n  m_SkyboxMaterial: {fileID: 0}\n  m_HaloStrength: 0.5\n  m_FlareStrength: 1\n  m_FlareFadeSpeed: 3\n  m_HaloTexture: {fileID: 0}\n  m_SpotCookie: {fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}\n  m_DefaultReflectionMode: 0\n  m_DefaultReflectionResolution: 128\n  m_ReflectionBounces: 1\n  m_ReflectionIntensity: 1\n  m_CustomReflection: {fileID: 0}\n  m_Sun: {fileID: 0}\n  m_IndirectSpecularColor: {r: 0, g: 0, b: 0, a: 1}\n  m_UseRadianceAmbientProbe: 0\n",
        "--- !u!157 &3\nLightmapSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 12\n  m_GIWorkflowMode: 1\n  m_GISettings:\n    serializedVersion: 2\n    m_BounceScale: 1\n    m_IndirectOutputScale: 1\n    m_AlbedoBoost: 1\n    m_EnvironmentLightingMode: 0\n    m_EnableBakedLightmaps: 1\n    m_EnableRealtimeLightmaps: 0\n  m_LightmapEditorSettings:\n    serializedVersion: 12\n    m_Resolution: 2\n    m_BakeResolution: 40\n    m_AtlasSize: 1024\n    m_AO: 0\n    m_AOMaxDistance: 1\n    m_CompAOExponent: 1\n    m_CompAOExponentDirect: 0\n    m_ExtractAmbientOcclusion: 0\n    m_Padding: 2\n    m_LightmapParameters: {fileID: 0}\n    m_LightmapsBakeMode: 1\n    m_TextureCompression: 1\n    m_FinalGather: 0\n    m_FinalGatherFiltering: 1\n    m_FinalGatherRayCount: 256\n    m_ReflectionCompression: 2\n    m_MixedBakeMode: 2\n    m_BakeBackend: 1\n    m_PVRSampling: 1\n    m_PVRDirectSampleCount: 32\n    m_PVRSampleCount: 500\n    m_PVRBounces: 2\n    m_PVREnvironmentSampleCount: 500\n    m_PVREnvironmentReferencePointCount: 2048\n    m_PVRFilteringMode: 2\n    m_PVRDenoiserTypeDirect: 0\n    m_PVRDenoiserTypeIndirect: 0\n    m_PVRDenoiserTypeAO: 0\n    m_PVRFilterTypeDirect: 0\n    m_PVRFilterTypeIndirect: 0\n    m_PVRFilterTypeAO: 0\n    m_PVREnvironmentMIS: 0\n    m_PVRCulling: 1\n    m_PVRFilteringGaussRadiusDirect: 1\n    m_PVRFilteringGaussRadiusIndirect: 5\n    m_PVRFilteringGaussRadiusAO: 2\n    m_PVRFilteringAtrousPositionSigmaDirect: 0.5\n    m_PVRFilteringAtrousPositionSigmaIndirect: 2\n    m_PVRFilteringAtrousPositionSigmaAO: 1\n    m_ExportTrainingData: 0\n    m_TrainingDataDestination: TrainingData\n    m_LightProbeSampleCountMultiplier: 4\n  m_LightingDataAsset: {fileID: 0}\n  m_LightingSettings: {fileID: 0}\n",
        "--- !u!196 &4\nNavMeshSettings:\n  serializedVersion: 2\n  m_ObjectHideFlags: 0\n  m_BuildSettings:\n    serializedVersion: 3\n    agentTypeID: 0\n    agentRadius: 0.5\n    agentHeight: 2\n    agentSlope: 45\n    agentClimb: 0.4\n    ledgeDropHeight: 0\n    maxJumpAcrossDistance: 0\n    minRegionArea: 2\n    manualCellSize: 0\n    cellSize: 0.16666667\n    manualTileSize: 0\n    tileSize: 256\n    buildHeightMesh: 0\n    maxJobWorkers: 0\n    preserveTilesOutsideBounds: 0\n    debug:\n      m_Flags: 0\n  m_NavMeshData: {fileID: 0}\n",
    ]
    next_id = 1000
    roots = []

    def add_mesh_go(name, mesh_guid, mat_keys, pos=(0, 0, 0)):
        nonlocal next_id
        go, tr, mf, mr = next_id, next_id + 1, next_id + 2, next_id + 3
        next_id += 4
        roots.append(tr)
        mats = "\n".join(f"  - {{fileID: 2100000, guid: {MAT_GUIDS[m]}, type: 2}}" for m in mat_keys)
        parts.append(
            f"""--- !u!1 &{go}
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
  m_LocalPosition: {{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 2}}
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
  m_RayTracingAccelStructBuildFlagsOverride: 0
  m_RayTracingAccelStructBuildFlags: 1
  m_SmallMeshCulling: 1
  m_ForceMeshLod: -1
  m_MeshLodSelectionBias: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
{mats}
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
  m_GlobalIlluminationMeshLod: 0
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_MaskInteraction: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
        )

    for rec in cell_records:
        add_mesh_go(
            f"Lots_{rec['cell'][0]}_{rec['cell'][1]}_Asphalt",
            MESH_GUIDS[rec["asphalt"]],
            ["asphalt"],
        )
        add_mesh_go(
            f"Lots_{rec['cell'][0]}_{rec['cell'][1]}_Paint",
            MESH_GUIDS[rec["paint"]],
            ["paint"],
        )

    def add_prefab_instance(name, prefab_guid, x, y, z, yaw):
        nonlocal next_id
        inst = next_id
        next_id += 1
        qx, qy, qz, qw = yaw_quat(yaw)
        roots.append(inst)
        parts.append(
            f"""--- !u!1001 &{inst}
PrefabInstance:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_Modification:
    serializedVersion: 3
    m_TransformParent: {{fileID: 0}}
    m_Modifications:
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalPosition.x
      value: {x}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalPosition.y
      value: {y}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalPosition.z
      value: {z}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalRotation.x
      value: {qx}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalRotation.y
      value: {qy}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalRotation.z
      value: {qz}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {prefab_guid}, type: 3}}
      propertyPath: m_LocalRotation.w
      value: {qw}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100001, guid: {prefab_guid}, type: 3}}
      propertyPath: m_Name
      value: {name}
      objectReference: {{fileID: 0}}
    m_RemovedComponents: []
    m_RemovedGameObjects: []
    m_AddedGameObjects: []
    m_AddedComponents: []
  m_SourcePrefab: {{fileID: 100100000, guid: {prefab_guid}, type: 3}}
"""
        )

    for lot in layout["lots"]:
        if lot["kind"] == "garage":
            add_prefab_instance(lot["id"], garage_prefabs[lot["id"]], lot["x"], 0, lot["z"], lot["heading_deg"])
    for arr in layout["arrivals"]:
        key = {"porte_cochere": "porte", "taxi": "taxi", "rideshare": "rideshare"}[arr["kind"]]
        add_prefab_instance(arr["id"], kits[key], arr["x"], 0, arr["z"], arr["heading_deg"])
        arr["prefab"] = {
            "porte": "Assets/_Project/City/Vegas/Parking/Prefabs/Kit_PorteCochere.prefab",
            "taxi": "Assets/_Project/City/Vegas/Parking/Prefabs/Kit_TaxiLane.prefab",
            "rideshare": "Assets/_Project/City/Vegas/Parking/Prefabs/Kit_RideshareLane.prefab",
        }[key]

    roots_yaml = "\n".join(f"  - {{fileID: {r}}}" for r in roots)
    parts.append(
        f"""--- !u!1660057539 &9223372036854775807
SceneRoots:
  m_ObjectHideFlags: 0
  m_Roots:
{roots_yaml}
"""
    )
    (ROOT / scene_rel).write_text("".join(parts))
    write_meta(ROOT / scene_rel, scene_guid, "scene")

    manifest = {
        "format": "gabagool.vegas.parking.manifest.v1",
        "scene": scene_rel,
        "georef": layout["georef"],
        "counts": layout["counts"],
        "items": [],
        "cells": cell_records,
        "stage": {
            "id": "vegas.parking",
            "hook": "Assets/_Project/City/Vegas/Parking/Pipeline/generate_all.py",
            "outputs": [
                scene_rel,
                "Assets/_Project/City/Data/vegas/parking/parking_manifest.json",
            ],
        },
    }
    for lot in layout["lots"]:
        manifest["items"].append(
            {
                "id": lot["id"],
                "name": lot["name"] or lot["id"],
                "prefab": lot.get("prefab") or scene_rel,
                "lat": lot["lat"],
                "lon": lot["lon"],
                "heading_deg": lot["heading_deg"],
                "footprint_m": lot["footprint_m"],
                "height_m": lot["height_m"],
                "clear_footprint_xz": lot["clear_footprint_xz"],
                "kind": lot["kind"],
                "region": lot["region"],
            }
        )
    for arr in layout["arrivals"]:
        manifest["items"].append(
            {
                "id": arr["id"],
                "name": arr["id"],
                "prefab": arr.get("prefab"),
                "lat": arr["lat"],
                "lon": arr["lon"],
                "heading_deg": arr["heading_deg"],
                "footprint_m": arr["footprint_m"],
                "height_m": arr["height_m"],
                "clear_footprint_xz": arr["clear_footprint_xz"],
                "kind": arr["kind"],
                "region": arr["region"],
            }
        )
    (DATA / "parking_manifest.json").write_text(json.dumps(manifest, indent=2))
    (DATA / "parking_layout.json").write_text(json.dumps(layout))
    perf = {
        "tris": tris,
        "draw_calls_estimate": {
            "surface_cells": len(cell_records) * 2,
            "garages": layout["counts"]["garages"],
            "arrivals": layout["counts"]["arrivals"],
            "note": "LOD0 near camera; GPU instancing on shared kits; combined lot meshes per 512 m cell.",
        },
        "memory_estimate_mb": round(
            (tris["lod0"] * 32 + tris["lod1"] * 32 + tris["lod2"] * 32) / (1024 * 1024) * 4, 2
        ),
        "materials": len(mat_names),
        "instancing": True,
        "load": "up front, no streaming",
    }
    (DATA / "performance.json").write_text(json.dumps(perf, indent=2))
    print(json.dumps({"cells": len(cell_records), "tris": tris, "prefabs": len(PREFAB_GUIDS)}, indent=2))
    return manifest


if __name__ == "__main__":
    emit()
