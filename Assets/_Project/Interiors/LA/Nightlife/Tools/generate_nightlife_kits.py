#!/usr/bin/env python3
"""Emit LA nightlife interior prefabs, kit assets, materials, and .meta files.

Unity is not licensed on the cloud VM, so this generator writes the same YAML
the Editor builder (Tools > Gabagool > LA Interiors > Build Nightlife Kits)
would save. Re-run after Core lands so DoorSocket / OwnershipHook GUIDs bind.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", ".."))
NIGHTLIFE = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Nightlife")
CORE = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Core")
LA = os.path.join(ROOT, "Assets/_Project/Interiors/LA")

# Existing project materials (guid from .meta)
MAT = {
    "lounge_floor": "821415fe96825b74f815e0f1d99bc2ee",
    "lounge_wall": "ea3d54ed9233a504484e1be8816d0b23",
    "lounge_bar_body": "4ba55fa5b07978d4aa237b0114217fe8",
    "lounge_bar_top": "8d8d7b876b157d54eb43245a6d2d997a",
    "lounge_velvet": "cdb2c0d80126a0a43ba3320f45568111",
    "lounge_neon": "d93b3379345fdd54791b19eca03d4669",
    "lounge_curtain": "7a90fab3b4feff94fb6155e900278095",
    "lounge_stage": "60132f79224eff14da7a175d1a2060be",
    "lounge_glass": "a654fc618bf3cb548a28d0b0b2deaac5",
    "casino_gold": "f51040a47ca924f46b2637ced6c4f72e",
    "casino_carpet": "7a3ef26721fdb5b4382621de0fcb8ae9",
    "casino_wood": "35203d54b7e1f92419f6746f805b9a0e",
    "casino_bartop": "fcd62b6e6f682234baf064f659c0ed12",
    "casino_felt": "c1fd775eb207fe3488e6b9101c18fb62",
    "casino_wall": "e0471f15096ca7844a510b64402ea2ab",
    "neon_cyan": "5e7a56d5346ad2c469bf6dafca82c983",
    "neon_gold": "cba540d8334646541a971236b474d3e6",
    "neon_green": "e975cf4259c3be24b8272a5a96113711",
    "neon_red": "180e109bb673d2243a4dba138300a1ca",
    "neon_blue": "91a282127f3de3d4e8a63dda081476ea",
    "chrome": "9560b870c32c975428781104bdcb62e9",
    "steel": "3d22717291cd4a04ba49910e9d95ae69",
    "bottle": "96aed9228bb6f074e94a09620389f14d",
    "ceiling": "b2681d24ea6ec8a478493d1f167da73d",
    "diner_booth": "4a1c2d88849681c4f863769e8944744d",
    "diner_cream": "a63a36c40735e4b43a9e8b5696c3c0ab",
    "pawn_office": "5a35f0c2d21112d4999aa7916d29759b",
    "downtown_lit": "3590d35e9f4c584c95f74dbe568d940a",
    "pbr_aluminum": "da605d16e45a63e06e2d91ba52a8c310",
    "pbr_glass": "ec177210c13c2a9c10d3d00f6d26b745",
    "pbr_stucco": "4f10be5d4c7899fc012f29c8a5361840",
    "pbr_concrete": "d6aca95499b87df9fc4f09ea1faa517e",
    "city_neon": "81c6de712852a410f616ccd2f406e2ad",
    "city_metal": "fd9aa3058116b801e88d5114242b8cf3",
    "city_interior": "05728632984428c33e69365fdf3b1bea",
    "pbr_plaster": "b71c0e11b2d34f56a7890abcde200001",
    "pbr_clay": "b71c0e11b2d34f56a7890abcde200002",
    "pbr_brick": "b71c0e11b2d34f56a7890abcde200003",
    "pbr_tile": "b71c0e11b2d34f56a7890abcde200004",
    "pbr_concrete_nl": "b71c0e11b2d34f56a7890abcde200005",
    "pbr_metal_nl": "b71c0e11b2d34f56a7890abcde200006",
    "pbr_ceiling": "b71c0e11b2d34f56a7890abcde200007",
    "pbr_millwork": "b71c0e11b2d34f56a7890abcde200008",
}

FBX = {
    "stool": "2d9b5f8ef5f2f6a2d2604c0df54cc9c6",
    "chair": "e074ceecb6ebf426c178be18f6256638",
    "table": "22d970df327a5a8f5ddc3ba876e782a2",
    "light": "86fd7e19988eff0d52f0a20eee0cb93c",
    "door": "9e1ddc0978abf2fd90545ef1a40048e5",
    "door_double": "1e604028b238c8e55c2e36bf1011d67f",
    "shelf": "2ffd70bb6021c6e2b646be0b37ce594d",
    "shelf_large": "4e4ec49528f854c044bc0edd8c829f38",
    "trash": "064882c64b31683d394dd99e8f07db49",
    "cabinet": "1f90c120e36ea8d2545165506eb42068",
}

FBX_TRANSFORM = -8679921383154817045
FBX_GO = 919132149155446097
BUILTIN = "0000000000000000e000000000000000"
MESH_CUBE = 10202
MESH_CYL = 10206
MESH_SPHERE = 10207

STATIC_FLAGS = 23  # ContributeGI | Occluder | Batching | Occludee
CEILING = 3.6
DOOR_W = 2.4
DOOR_H = 2.8
WALL_T = 0.16

# Nightlife-only materials written by this generator (stable GUIDs).
NIGHT_MATS = {
    "M_Nightlife_Dance_Sunset": {
        "guid": "a71c0e11b2d34f56a7890abcde100001",
        "color": (0.12, 0.04, 0.18),
        "emit": (1.4, 0.15, 1.1),
        "smooth": 0.82,
    },
    "M_Nightlife_Dance_Hollywood": {
        "guid": "a71c0e11b2d34f56a7890abcde100002",
        "color": (0.08, 0.08, 0.10),
        "emit": (0.9, 0.55, 0.12),
        "smooth": 0.78,
    },
    "M_Nightlife_Rope": {
        "guid": "a71c0e11b2d34f56a7890abcde100003",
        "color": (0.42, 0.04, 0.10),
        "emit": (0.0, 0.0, 0.0),
        "smooth": 0.28,
    },
    "M_Nightlife_PoolFelt": {
        "guid": "a71c0e11b2d34f56a7890abcde100004",
        "color": (0.08, 0.32, 0.16),
        "emit": (0.0, 0.0, 0.0),
        "smooth": 0.22,
    },
    "M_Nightlife_PoolWater": {
        "guid": "a71c0e11b2d34f56a7890abcde100005",
        "color": (0.08, 0.42, 0.62),
        "emit": (0.05, 0.35, 0.55),
        "smooth": 0.92,
    },
    "M_Nightlife_CanopyLed": {
        "guid": "a71c0e11b2d34f56a7890abcde100006",
        "color": (0.05, 0.06, 0.08),
        "emit": (0.35, 0.55, 1.4),
        "smooth": 0.7,
    },
}


def guid_for(path: str) -> str:
    return hashlib.md5(("gabagool-la-nightlife:" + path).encode()).hexdigest()


def fid(kit: str, path: str, kind: str) -> int:
    h = hashlib.md5(f"{kit}|{path}|{kind}".encode()).hexdigest()
    return int(h[:15], 16) or 1


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def quat_yaw(yaw_deg: float) -> Tuple[float, float, float, float]:
    r = math.radians(yaw_deg) * 0.5
    return (0.0, math.sin(r), 0.0, math.cos(r))


def read_meta_guid(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("guid:"):
                return line.split(":", 1)[1].strip()
    return None


def write_folder_meta(folder: str) -> None:
    meta = folder + ".meta"
    if os.path.isfile(meta):
        return
    rel = os.path.relpath(folder, ROOT).replace("\\", "/")
    os.makedirs(os.path.dirname(meta) or ".", exist_ok=True)
    with open(meta, "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def write_script_meta(cs_path: str) -> None:
    meta = cs_path + ".meta"
    if os.path.isfile(meta):
        return
    rel = os.path.relpath(cs_path, ROOT).replace("\\", "/")
    with open(meta, "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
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


def write_text_meta(path: str) -> None:
    meta = path + ".meta"
    if os.path.isfile(meta):
        return
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    with open(meta, "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
            "TextScriptImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def write_prefab_meta(path: str) -> None:
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
            "PrefabImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def write_native_meta(path: str, guid: Optional[str] = None) -> str:
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    g = guid or guid_for(rel)
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {g}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 2100000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    return g


def write_so_meta(path: str) -> str:
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    g = guid_for(rel)
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {g}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 11400000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    return g


MAT_TEMPLATE = """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &-1200092625743098470
MonoBehaviour:
  m_ObjectHideFlags: 11
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: d0353a89b1f911e48b9e16bdc9f2e058, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Unity.RenderPipelines.Universal.Editor::UnityEditor.Rendering.Universal.AssetVersion
  version: 11
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  m_Shader: {{fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: {keywords}
  m_InvalidKeywords: []
  m_LightmapFlags: {lm}
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap:
    RenderType: Opaque
  disabledShaderPasses:
  - MOTIONVECTORS
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _BaseMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Metallic: 0.05
    - _Smoothness: {smooth}
    - _Surface: 0
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {cr}, g: {cg}, b: {cb}, a: 1}}
    - _Color: {{r: {cr}, g: {cg}, b: {cb}, a: 1}}
    - _EmissionColor: {{r: {er}, g: {eg}, b: {eb}, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""


def emit_materials() -> Dict[str, str]:
    folder = os.path.join(NIGHTLIFE, "Materials")
    os.makedirs(folder, exist_ok=True)
    write_folder_meta(folder)
    guids = {}
    for name, spec in NIGHT_MATS.items():
        path = os.path.join(folder, name + ".mat")
        emit = spec["emit"]
        keywords = "[_EMISSION]" if any(c > 0.01 for c in emit) else "[]"
        lm = 1 if any(c > 0.01 for c in emit) else 4
        with open(path, "w", encoding="utf-8") as f:
            f.write(
                MAT_TEMPLATE.format(
                    name=name,
                    keywords=keywords,
                    lm=lm,
                    smooth=spec["smooth"],
                    cr=spec["color"][0],
                    cg=spec["color"][1],
                    cb=spec["color"][2],
                    er=emit[0],
                    eg=emit[1],
                    eb=emit[2],
                )
            )
        write_native_meta(path, spec["guid"])
        guids[name] = spec["guid"]
    MAT["dance_sunset"] = guids["M_Nightlife_Dance_Sunset"]
    MAT["dance_hollywood"] = guids["M_Nightlife_Dance_Hollywood"]
    MAT["rope"] = guids["M_Nightlife_Rope"]
    MAT["pool_felt"] = guids["M_Nightlife_PoolFelt"]
    MAT["pool_water"] = guids["M_Nightlife_PoolWater"]
    MAT["canopy_led"] = guids["M_Nightlife_CanopyLed"]
    return guids


@dataclass
class Node:
    name: str
    pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    yaw: float = 0.0
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    mesh: Optional[int] = None
    mat: Optional[str] = None
    collider: bool = False
    floor: bool = False
    light: Optional[dict] = None
    fbx: Optional[str] = None
    socket: Optional[dict] = None
    hook: Optional[dict] = None
    lod: bool = False
    active: bool = True
    text: Optional[str] = None
    children: List["Node"] = field(default_factory=list)
    path: str = ""


class Kit:
    def __init__(self, name: str):
        self.name = name
        self.root = Node(name)
        self.realtime = 0
        self.max_realtime = 4
        self.randomizer_guid = None

    def add(self, parent: Node, node: Node) -> Node:
        parent.children.append(node)
        return node

    def box(
        self,
        parent: Node,
        name: str,
        pos,
        scale,
        mat: str,
        collider: bool = False,
        yaw: float = 0.0,
        floor: bool = False,
        lod: bool = False,
    ) -> Node:
        n = Node(name, pos=pos, yaw=yaw, scale=scale, mesh=MESH_CUBE, mat=mat, collider=collider, floor=floor, lod=lod)
        return self.add(parent, n)

    def cyl(self, parent, name, pos, scale, mat, collider=False, yaw=0.0) -> Node:
        n = Node(name, pos=pos, yaw=yaw, scale=scale, mesh=MESH_CYL, mat=mat, collider=collider)
        return self.add(parent, n)

    def sphere(self, parent, name, pos, scale, mat) -> Node:
        n = Node(name, pos=pos, scale=scale, mesh=MESH_SPHERE, mat=mat)
        return self.add(parent, n)

    def empty(self, parent, name, pos=(0, 0, 0), yaw=0.0) -> Node:
        return self.add(parent, Node(name, pos=pos, yaw=yaw))

    def model(self, parent, name, key, pos, yaw=0.0, scale=1.0) -> Node:
        n = Node(name, pos=pos, yaw=yaw, scale=(scale, scale, scale), fbx=FBX[key])
        return self.add(parent, n)

    def baked_light(self, parent, name, pos, color, intensity, range_m) -> Node:
        n = Node(
            name,
            pos=pos,
            light={"color": color, "intensity": intensity, "range": range_m, "mapping": 2, "type": 2},
        )
        return self.add(parent, n)

    def realtime_light(self, parent, name, pos, color, intensity, range_m) -> Node:
        mapping = 4 if self.realtime < self.max_realtime else 2
        if mapping == 4:
            self.realtime += 1
        n = Node(
            name,
            pos=pos,
            light={"color": color, "intensity": intensity, "range": range_m, "mapping": mapping, "type": 2},
        )
        return self.add(parent, n)


def assign_paths(node: Node, prefix: str) -> None:
    node.path = prefix
    counts: Dict[str, int] = {}
    for ch in node.children:
        counts[ch.name] = counts.get(ch.name, 0) + 1
        suffix = ch.name if counts[ch.name] == 1 else f"{ch.name}#{counts[ch.name]}"
        assign_paths(ch, prefix + "/" + suffix)


def emit_go_header(fid_go: int, name: str, comps: List[int], static: int, active: bool = True) -> str:
    lines = [
        f"--- !u!1 &{fid_go}",
        "GameObject:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        "  serializedVersion: 6",
        "  m_Component:",
    ]
    for c in comps:
        lines.append(f"  - component: {{fileID: {c}}}")
    lines += [
        "  m_Layer: 0",
        f"  m_Name: {name}",
        "  m_TagString: Untagged",
        "  m_Icon: {fileID: 0}",
        "  m_NavMeshLayer: 0",
        f"  m_StaticEditorFlags: {static}",
        f"  m_IsActive: {1 if active else 0}",
    ]
    return "\n".join(lines)


def emit_transform(fid_t, fid_go, node: Node, children_fids: List[int], father: int) -> str:
    qx, qy, qz, qw = quat_yaw(node.yaw)
    child_lines = "  m_Children: []" if not children_fids else "  m_Children:\n" + "\n".join(
        f"  - {{fileID: {c}}}" for c in children_fids
    )
    return "\n".join(
        [
            f"--- !u!4 &{fid_t}",
            "Transform:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  serializedVersion: 2",
            f"  m_LocalRotation: {{x: {fmt(qx)}, y: {fmt(qy)}, z: {fmt(qz)}, w: {fmt(qw)}}}",
            f"  m_LocalPosition: {{x: {fmt(node.pos[0])}, y: {fmt(node.pos[1])}, z: {fmt(node.pos[2])}}}",
            f"  m_LocalScale: {{x: {fmt(node.scale[0])}, y: {fmt(node.scale[1])}, z: {fmt(node.scale[2])}}}",
            "  m_ConstrainProportionsScale: 0",
            child_lines,
            f"  m_Father: {{fileID: {father}}}",
            f"  m_LocalEulerAnglesHint: {{x: 0, y: {fmt(node.yaw)}, z: 0}}",
        ]
    )


def emit_mesh_filter(fid_mf, fid_go, mesh: int) -> str:
    return "\n".join(
        [
            f"--- !u!33 &{fid_mf}",
            "MeshFilter:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            f"  m_Mesh: {{fileID: {mesh}, guid: {BUILTIN}, type: 0}}",
        ]
    )


def emit_renderer(fid_mr, fid_go, mat: str) -> str:
    return "\n".join(
        [
            f"--- !u!23 &{fid_mr}",
            "MeshRenderer:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  m_Enabled: 1",
            "  m_CastShadows: 1",
            "  m_ReceiveShadows: 1",
            "  m_DynamicOccludee: 1",
            "  m_StaticShadowCaster: 0",
            "  m_MotionVectors: 1",
            "  m_LightProbeUsage: 1",
            "  m_ReflectionProbeUsage: 1",
            "  m_RayTracingMode: 2",
            "  m_RayTraceProcedural: 0",
            "  m_RayTracingAccelStructBuildFlagsOverride: 0",
            "  m_RayTracingAccelStructBuildFlags: 1",
            "  m_SmallMeshCulling: 1",
            "  m_ForceMeshLod: -1",
            "  m_MeshLodSelectionBias: 0",
            "  m_RenderingLayerMask: 1",
            "  m_RendererPriority: 0",
            "  m_Materials:",
            f"  - {{fileID: 2100000, guid: {mat}, type: 2}}",
            "  m_StaticBatchInfo:",
            "    firstSubMesh: 0",
            "    subMeshCount: 0",
            "  m_StaticBatchRoot: {fileID: 0}",
            "  m_ProbeAnchor: {fileID: 0}",
            "  m_LightProbeVolumeOverride: {fileID: 0}",
            "  m_ScaleInLightmap: 1",
            "  m_ReceiveGI: 1",
            "  m_PreserveUVs: 1",
            "  m_IgnoreNormalsForChartDetection: 0",
            "  m_ImportantGI: 0",
            "  m_StitchLightmapSeams: 1",
            "  m_SelectedEditorRenderState: 3",
            "  m_MinimumChartSize: 4",
            "  m_AutoUVMaxDistance: 0.5",
            "  m_AutoUVMaxAngle: 89",
            "  m_LightmapParameters: {fileID: 0}",
            "  m_GlobalIlluminationMeshLod: 0",
            "  m_SortingLayerID: 0",
            "  m_SortingLayer: 0",
            "  m_SortingOrder: 0",
            "  m_MaskInteraction: 0",
            "  m_AdditionalVertexStreams: {fileID: 0}",
        ]
    )


def emit_collider(fid_c, fid_go) -> str:
    return "\n".join(
        [
            f"--- !u!65 &{fid_c}",
            "BoxCollider:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  m_Material: {fileID: 0}",
            "  m_IncludeLayers:",
            "    serializedVersion: 2",
            "    m_Bits: 0",
            "  m_ExcludeLayers:",
            "    serializedVersion: 2",
            "    m_Bits: 0",
            "  m_LayerOverridePriority: 0",
            "  m_IsTrigger: 0",
            "  m_ProvidesContacts: 0",
            "  m_Enabled: 1",
            "  serializedVersion: 3",
            "  m_Size: {x: 1, y: 1, z: 1}",
            "  m_Center: {x: 0, y: 0, z: 0}",
        ]
    )


def emit_light(fid_l, fid_go, spec: dict) -> str:
    c = spec["color"]
    return "\n".join(
        [
            f"--- !u!108 &{fid_l}",
            "Light:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  m_Enabled: 1",
            "  serializedVersion: 13",
            f"  m_Type: {spec['type']}",
            f"  m_Color: {{r: {c[0]}, g: {c[1]}, b: {c[2]}, a: 1}}",
            f"  m_Intensity: {spec['intensity']}",
            f"  m_Range: {spec['range']}",
            "  m_SpotAngle: 30",
            "  m_InnerSpotAngle: 21.80208",
            "  m_CookieSize2D: {x: 0.5, y: 0.5}",
            "  m_Shadows:",
            "    m_Type: 0",
            "    m_Resolution: -1",
            "    m_CustomResolution: -1",
            "    m_Strength: 1",
            "    m_Bias: 0.05",
            "    m_NormalBias: 0.4",
            "    m_NearPlane: 0.2",
            "    m_UseCullingMatrixOverride: 0",
            "  m_Cookie: {fileID: 0}",
            "  m_DrawHalo: 0",
            "  m_Flare: {fileID: 0}",
            "  m_RenderMode: 0",
            "  m_CullingMask:",
            "    serializedVersion: 2",
            "    m_Bits: 4294967295",
            "  m_RenderingLayerMask: 1",
            f"  m_Lightmapping: {spec['mapping']}",
            "  m_LightShadowCasterMode: 0",
            "  m_AreaSize: {x: 1, y: 1}",
            "  m_BounceIntensity: 1",
            "  m_ColorTemperature: 6570",
            "  m_UseColorTemperature: 0",
            "  m_BoundingSphereOverride: {x: 0, y: 0, z: 0, w: 0}",
            "  m_UseBoundingSphereOverride: 0",
            "  m_UseViewFrustumForShadowCasterCull: 1",
            "  m_ForceVisible: 0",
            "  m_ShapeRadius: 0.025",
            "  m_ShadowAngle: 0",
            "  m_LightUnit: 1",
            "  m_LuxAtDistance: 1",
            "  m_EnableSpotReflector: 1",
        ]
    )


def emit_lod(fid_lod, fid_go, lod0: int, lod1: int, size: float) -> str:
    return "\n".join(
        [
            f"--- !u!205 &{fid_lod}",
            "LODGroup:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  serializedVersion: 2",
            "  m_LocalReferencePoint: {x: 0, y: 0, z: 0}",
            f"  m_Size: {fmt(size)}",
            "  m_FadeMode: 0",
            "  m_AnimateCrossFading: 0",
            "  m_LastLODIsBillboard: 0",
            "  m_LODs:",
            "  - screenRelativeHeight: 0.18",
            "    fadeTransitionWidth: 0",
            "    renderers:",
            f"    - renderer: {{fileID: {lod0}}}",
            "  - screenRelativeHeight: 0.04",
            "    fadeTransitionWidth: 0",
            "    renderers:",
            f"    - renderer: {{fileID: {lod1}}}",
            "  m_Enabled: 1",
        ]
    )


def emit_reflection_probe(fid_p, fid_go, sx, sy, sz) -> str:
    return "\n".join(
        [
            f"--- !u!215 &{fid_p}",
            "ReflectionProbe:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  m_Enabled: 1",
            "  serializedVersion: 2",
            "  m_Type: 0",
            "  m_Mode: 0",
            "  m_RefreshMode: 0",
            "  m_TimeSlicingMode: 0",
            "  m_Resolution: 128",
            "  m_UpdateFrequency: 0",
            f"  m_BoxSize: {{x: {fmt(sx)}, y: {fmt(sy)}, z: {fmt(sz)}}}",
            "  m_BoxOffset: {x: 0, y: 0, z: 0}",
            "  m_NearClip: 0.3",
            "  m_FarClip: 40",
            "  m_ShadowDistance: 20",
            "  m_ClearFlags: 1",
            "  m_BackGroundColor: {r: 0.08, g: 0.06, b: 0.07, a: 1}",
            "  m_CullingMask:",
            "    serializedVersion: 2",
            "    m_Bits: 4294967295",
            "  m_Intensity: 1",
            "  m_BlendDistance: 1",
            "  m_HDR: 1",
            "  m_BoxProjection: 1",
            "  m_RenderDynamicObjects: 0",
            "  m_UseOcclusionCulling: 1",
            "  m_Importance: 1",
            "  m_CustomBakedTexture: {fileID: 0}",
        ]
    )


def emit_light_probes(fid_p, fid_go, points) -> str:
    lines = [
        f"--- !u!220 &{fid_p}",
        "LightProbeGroup:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        f"  m_GameObject: {{fileID: {fid_go}}}",
        "  m_Enabled: 1",
        "  m_ProbePositions:",
    ]
    for x, y, z in points:
        lines.append(f"  - {{x: {fmt(x)}, y: {fmt(y)}, z: {fmt(z)}}}")
    return "\n".join(lines)


def emit_textmesh(fid_tm, fid_go, text: str) -> str:
    safe = text.replace('"', "")
    return "\n".join(
        [
            f"--- !u!102 &{fid_tm}",
            "TextMesh:",
            "  serializedVersion: 3",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            f'  m_Text: "{safe}"',
            "  m_OffsetZ: 0",
            "  m_CharacterSize: 0.08",
            "  m_LineSpacing: 1",
            "  m_Anchor: 4",
            "  m_Alignment: 1",
            "  m_TabSize: 4",
            "  m_FontSize: 48",
            "  m_FontStyle: 1",
            "  m_RichText: 1",
            "  m_Font: {fileID: 10102, guid: 0000000000000000e000000000000000, type: 0}",
            "  m_Color: {r: 1, g: 0.86, b: 0.55, a: 1}",
        ]
    )


def emit_text_renderer(fid_mr, fid_go) -> str:
    return "\n".join(
        [
            f"--- !u!23 &{fid_mr}",
            "MeshRenderer:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {fid_go}}}",
            "  m_Enabled: 1",
            "  m_CastShadows: 0",
            "  m_ReceiveShadows: 0",
            "  m_DynamicOccludee: 1",
            "  m_StaticShadowCaster: 0",
            "  m_MotionVectors: 1",
            "  m_LightProbeUsage: 1",
            "  m_ReflectionProbeUsage: 1",
            "  m_RayTracingMode: 2",
            "  m_Materials:",
            "  - {fileID: 10100, guid: 0000000000000000e000000000000000, type: 0}",
            "  m_StaticBatchInfo:",
            "    firstSubMesh: 0",
            "    subMeshCount: 0",
            "  m_StaticBatchRoot: {fileID: 0}",
            "  m_ProbeAnchor: {fileID: 0}",
            "  m_LightProbeVolumeOverride: {fileID: 0}",
            "  m_ScaleInLightmap: 1",
            "  m_ReceiveGI: 1",
            "  m_PreserveUVs: 0",
            "  m_IgnoreNormalsForChartDetection: 0",
            "  m_ImportantGI: 0",
            "  m_StitchLightmapSeams: 1",
            "  m_SelectedEditorRenderState: 3",
            "  m_MinimumChartSize: 4",
            "  m_AutoUVMaxDistance: 0.5",
            "  m_AutoUVMaxAngle: 89",
            "  m_LightmapParameters: {fileID: 0}",
            "  m_SortingLayerID: 0",
            "  m_SortingLayer: 0",
            "  m_SortingOrder: 0",
            "  m_AdditionalVertexStreams: {fileID: 0}",
        ]
    )


def emit_monobehaviour(fid_mb, fid_go, script_guid: str, class_id: str, fields: List[str]) -> str:
    body = [
        f"--- !u!114 &{fid_mb}",
        "MonoBehaviour:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        f"  m_GameObject: {{fileID: {fid_go}}}",
        "  m_Enabled: 1",
        "  m_EditorHideFlags: 0",
        f"  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}",
        "  m_Name: ",
        f"  m_EditorClassIdentifier: {class_id}",
    ]
    body.extend(fields)
    return "\n".join(body)


def emit_prefab_instance(kit: str, node: Node, father: int) -> Tuple[str, int]:
    inst = fid(kit, node.path, "prefabinst")
    stripped = fid(kit, node.path, "stripped_t")
    qx, qy, qz, qw = quat_yaw(node.yaw)
    g = node.fbx
    yaml = "\n".join(
        [
            f"--- !u!1001 &{inst}",
            "PrefabInstance:",
            "  m_ObjectHideFlags: 0",
            "  serializedVersion: 2",
            "  m_Modification:",
            "    serializedVersion: 3",
            f"    m_TransformParent: {{fileID: {father}}}",
            "    m_Modifications:",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalPosition.x",
            f"      value: {fmt(node.pos[0])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalPosition.y",
            f"      value: {fmt(node.pos[1])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalPosition.z",
            f"      value: {fmt(node.pos[2])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalRotation.w",
            f"      value: {fmt(qw)}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalRotation.x",
            f"      value: {fmt(qx)}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalRotation.y",
            f"      value: {fmt(qy)}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalRotation.z",
            f"      value: {fmt(qz)}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalScale.x",
            f"      value: {fmt(node.scale[0])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalScale.y",
            f"      value: {fmt(node.scale[1])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            "      propertyPath: m_LocalScale.z",
            f"      value: {fmt(node.scale[2])}",
            "      objectReference: {fileID: 0}",
            f"    - target: {{fileID: {FBX_GO}, guid: {g}, type: 3}}",
            "      propertyPath: m_Name",
            f"      value: {node.name}",
            "      objectReference: {fileID: 0}",
            "    m_RemovedComponents: []",
            "    m_RemovedGameObjects: []",
            "    m_AddedGameObjects: []",
            "    m_AddedComponents: []",
            f"  m_SourcePrefab: {{fileID: 100100000, guid: {g}, type: 3}}",
            f"--- !u!4 &{stripped} stripped",
            "Transform:",
            f"  m_CorrespondingSourceObject: {{fileID: {FBX_TRANSFORM}, guid: {g}, type: 3}}",
            f"  m_PrefabInstance: {{fileID: {inst}}}",
            "  m_PrefabAsset: {fileID: 0}",
        ]
    )
    return yaml, stripped


class Emitter:
    def __init__(self, kit: Kit, socket_guid: Optional[str], hook_guid: Optional[str]):
        self.kit = kit
        self.socket_guid = socket_guid
        self.hook_guid = hook_guid
        self.chunks: List[str] = []
        self.child_transform: Dict[str, int] = {}
        self.root_go = 0

    def transform_id(self, node: Node) -> int:
        if node.fbx:
            return fid(self.kit.name, node.path, "stripped_t")
        return fid(self.kit.name, node.path, "t")

    def emit_node(self, node: Node, father: int) -> int:
        if node.fbx:
            yaml, stripped = emit_prefab_instance(self.kit.name, node, father)
            self.chunks.append(yaml)
            return stripped

        go = fid(self.kit.name, node.path, "go")
        tr = fid(self.kit.name, node.path, "t")
        if father == 0:
            self.root_go = go
        comps = [tr]
        extra = []
        lod0_r = lod1_r = None

        if node.lod and node.mesh:
            # Parent holds LODGroup; visual children emitted below.
            pass
        elif node.mesh:
            mf = fid(self.kit.name, node.path, "mf")
            mr = fid(self.kit.name, node.path, "mr")
            comps += [mf, mr]
            extra.append(emit_mesh_filter(mf, go, node.mesh))
            extra.append(emit_renderer(mr, go, node.mat or MAT["lounge_wall"]))
            if node.collider:
                col = fid(self.kit.name, node.path, "col")
                comps.append(col)
                extra.append(emit_collider(col, go))
        if node.light:
            li = fid(self.kit.name, node.path, "light")
            comps.append(li)
            extra.append(emit_light(li, go, node.light))
        if node.text:
            tm = fid(self.kit.name, node.path, "tm")
            mr = fid(self.kit.name, node.path, "tmr")
            comps += [tm, mr]
            extra.append(emit_textmesh(tm, go, node.text))
            extra.append(emit_text_renderer(mr, go))
        if node.socket and self.socket_guid:
            mb = fid(self.kit.name, node.path, "socket")
            comps.append(mb)
            extra.append(
                emit_monobehaviour(
                    mb,
                    go,
                    self.socket_guid,
                    "Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorDoorSocket",
                    [
                        "  openingSize: {x: 2.4, y: 2.8}",
                        f"  isMainEntrance: {1 if node.socket.get('main') else 0}",
                    ],
                )
            )
        if node.hook and node.hook.get("probe") == "reflection":
            pid = fid(self.kit.name, node.path, "refl")
            comps.append(pid)
            sx, sy, sz = node.hook["size"]
            extra.append(emit_reflection_probe(pid, go, sx, sy, sz))
        elif node.hook and node.hook.get("probe") == "light":
            pid = fid(self.kit.name, node.path, "lpg")
            comps.append(pid)
            extra.append(emit_light_probes(pid, go, node.hook["points"]))
        elif node.hook and self.hook_guid:
            mb = fid(self.kit.name, node.path, "hook")
            comps.append(mb)
            h = node.hook
            extra.append(
                emit_monobehaviour(
                    mb,
                    go,
                    self.hook_guid,
                    "Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorOwnershipHook",
                    [
                        f"  businessId: {h['businessId']}",
                        f"  category: {h['category']}",
                        f"  leasePerDay: {h['lease']}",
                        f"  purchasePrice: {h['price']}",
                        "  leasable: 1",
                        "  purchasable: 1",
                    ],
                )
            )
        if father == 0 and self.kit.randomizer_guid:
            mb = fid(self.kit.name, node.path, "look")
            comps.append(mb)
            extra.append(
                emit_monobehaviour(
                    mb,
                    go,
                    self.kit.randomizer_guid,
                    "Assembly-CSharp::Gabagool.Interiors.LA.Nightlife.LANightlifeLookRandomizer",
                    [
                        "  lookCount: 3",
                        "  windowCardDistance: 28",
                        "  appliedSeed: 0",
                        "  appliedLook: 0",
                    ],
                )
            )

        lod_children_extra: List[Node] = []
        if node.lod and node.mesh:
            lod0 = Node(
                node.name + "_LOD0",
                scale=node.scale,
                mesh=node.mesh,
                mat=node.mat,
                collider=node.collider,
            )
            lod1 = Node(
                node.name + "_LOD1",
                scale=(node.scale[0] * 0.92, node.scale[1] * 0.92, node.scale[2] * 0.92),
                mesh=MESH_CUBE,
                mat=node.mat,
            )
            lod_children_extra = [lod0, lod1]
            node.mesh = None
            node.collider = False
            node.scale = (1.0, 1.0, 1.0)

        child_ids = []
        for ch in node.children + lod_children_extra:
            if lod_children_extra and ch in lod_children_extra:
                assign_paths(ch, node.path + "/" + ch.name)
            child_ids.append(self.emit_node(ch, tr))

        if lod_children_extra:
            lod_id = fid(self.kit.name, node.path, "lod")
            comps.append(lod_id)
            lod0_r = fid(self.kit.name, lod_children_extra[0].path, "mr")
            lod1_r = fid(self.kit.name, lod_children_extra[1].path, "mr")
            size = max(node.scale) if node.scale else 1.0
            extra.append(emit_lod(lod_id, go, lod0_r, lod1_r, size))

        static = 0 if (node.light or node.socket or node.hook or node.fbx) else STATIC_FLAGS
        self.chunks.append(emit_go_header(go, node.name, comps, static, node.active))
        self.chunks.append(emit_transform(tr, go, node, child_ids, father))
        self.chunks.extend(extra)
        return tr

    def emit(self) -> str:
        assign_paths(self.kit.root, self.kit.name)
        self.emit_node(self.kit.root, 0)
        return "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n" + "\n".join(self.chunks) + "\n"


# ---------- dressing helpers ----------

def palette(variant: str, category: str) -> dict:
    if category == "Nightclub":
        mega = variant == "Mega"
        return {
            "floor": MAT["pbr_tile"] if mega else MAT["pbr_concrete_nl"],
            "wall": MAT["pbr_brick"] if mega else MAT["pbr_plaster"],
            "trim": MAT["casino_gold"] if mega else MAT["city_neon"],
            "neon_a": MAT["neon_gold"] if mega else MAT["lounge_neon"],
            "neon_b": MAT["neon_red"] if mega else MAT["neon_cyan"],
            "bar_body": MAT["pbr_millwork"],
            "bar_top": MAT["pbr_metal_nl"] if mega else MAT["casino_bartop"],
            "velvet": MAT["diner_booth"] if mega else MAT["lounge_velvet"],
            "dance": MAT["dance_hollywood"] if mega else MAT["dance_sunset"],
            "stage": MAT["lounge_stage"],
            "curtain": MAT["lounge_curtain"],
            "gold": MAT["casino_gold"],
            "glass": MAT["pbr_glass"],
            "chrome": MAT["chrome"],
            "bottle": MAT["bottle"],
            "ceiling": MAT["pbr_ceiling"],
            "light": (1.0, 0.72, 0.48) if mega else (1.0, 0.62, 0.42),
        }
    if variant == "Fremont":
        return {
            "floor": MAT["pbr_tile"],
            "wall": MAT["pbr_brick"],
            "trim": MAT["city_neon"],
            "neon_a": MAT["neon_red"],
            "neon_b": MAT["neon_cyan"],
            "bar_body": MAT["pbr_millwork"],
            "bar_top": MAT["casino_bartop"],
            "velvet": MAT["diner_booth"],
            "dance": MAT["pool_felt"],
            "stage": MAT["lounge_stage"],
            "curtain": MAT["lounge_curtain"],
            "gold": MAT["casino_gold"],
            "glass": MAT["lounge_glass"],
            "chrome": MAT["pbr_metal_nl"],
            "bottle": MAT["bottle"],
            "ceiling": MAT["canopy_led"],
            "light": (1.0, 0.35, 0.45),
        }
    if variant == "Sports":
        return {
            "floor": MAT["pbr_concrete_nl"],
            "wall": MAT["pbr_plaster"],
            "trim": MAT["neon_gold"],
            "neon_a": MAT["neon_gold"],
            "neon_b": MAT["neon_green"],
            "bar_body": MAT["pbr_millwork"],
            "bar_top": MAT["casino_bartop"],
            "velvet": MAT["diner_booth"],
            "dance": MAT["pool_felt"],
            "stage": MAT["lounge_stage"],
            "curtain": MAT["lounge_curtain"],
            "gold": MAT["casino_gold"],
            "glass": MAT["pbr_glass"],
            "chrome": MAT["pbr_metal_nl"],
            "bottle": MAT["bottle"],
            "ceiling": MAT["pbr_ceiling"],
            "light": (1.0, 0.88, 0.62),
        }
    return {
        "floor": MAT["pbr_tile"],
        "wall": MAT["pbr_clay"],
        "trim": MAT["casino_gold"],
        "neon_a": MAT["lounge_neon"],
        "neon_b": MAT["neon_gold"],
        "bar_body": MAT["pbr_millwork"],
        "bar_top": MAT["lounge_bar_top"],
        "velvet": MAT["lounge_velvet"],
        "dance": MAT["pool_felt"],
        "stage": MAT["lounge_stage"],
        "curtain": MAT["lounge_curtain"],
        "gold": MAT["casino_gold"],
        "glass": MAT["lounge_glass"],
        "chrome": MAT["chrome"],
        "bottle": MAT["bottle"],
        "ceiling": MAT["pbr_ceiling"],
        "light": (1.0, 0.74, 0.52),
    }


def build_shell(kit: Kit, w: float, d: float, pal: dict, height: float, back_door_x: float) -> None:
    r = kit.root
    kit.box(r, "Floor", (0, -0.05, d * 0.5), (w, 0.1, d), pal["floor"], collider=True, floor=True)
    kit.box(r, "Ceiling", (0, height + 0.05, d * 0.5), (w, 0.1, d), pal["ceiling"])
    # Side / back walls. Back wall split around BOH door.
    kit.box(r, "Wall_L", (-w * 0.5 + WALL_T * 0.5, height * 0.5, d * 0.5), (WALL_T, height, d), pal["wall"], collider=True)
    kit.box(r, "Wall_R", (w * 0.5 - WALL_T * 0.5, height * 0.5, d * 0.5), (WALL_T, height, d), pal["wall"], collider=True)
    # Front wall with 2.4 x 2.8 opening
    side = (w - DOOR_W) * 0.5
    kit.box(r, "Wall_Front_L", (-DOOR_W * 0.5 - side * 0.5, height * 0.5, WALL_T * 0.5), (side, height, WALL_T), pal["wall"], collider=True)
    kit.box(r, "Wall_Front_R", (DOOR_W * 0.5 + side * 0.5, height * 0.5, WALL_T * 0.5), (side, height, WALL_T), pal["wall"], collider=True)
    kit.box(r, "Wall_Front_Header", (0, DOOR_H + (height - DOOR_H) * 0.5, WALL_T * 0.5), (DOOR_W, height - DOOR_H, WALL_T), pal["wall"])
    # Back wall with BOH opening
    left_w = (back_door_x - DOOR_W * 0.5) - (-w * 0.5)
    right_w = (w * 0.5) - (back_door_x + DOOR_W * 0.5)
    if left_w > 0.05:
        kit.box(
            r,
            "Wall_Back_L",
            (-w * 0.5 + left_w * 0.5, height * 0.5, d - WALL_T * 0.5),
            (left_w, height, WALL_T),
            pal["wall"],
            collider=True,
        )
    if right_w > 0.05:
        kit.box(
            r,
            "Wall_Back_R",
            (w * 0.5 - right_w * 0.5, height * 0.5, d - WALL_T * 0.5),
            (right_w, height, WALL_T),
            pal["wall"],
            collider=True,
        )
    kit.box(
        r,
        "Wall_Back_Header",
        (back_door_x, DOOR_H + (height - DOOR_H) * 0.5, d - WALL_T * 0.5),
        (DOOR_W, height - DOOR_H, WALL_T),
        pal["wall"],
    )
    kit.box(r, "NeonBand_L", (-w * 0.5 + 0.1, 3.15, d * 0.5), (0.04, 0.08, d - 0.3), pal["trim"])
    kit.box(r, "NeonBand_R", (w * 0.5 - 0.1, 3.15, d * 0.5), (0.04, 0.08, d - 0.3), pal["trim"])
    kit.model(r, "DoorFrame_Main", "door_double", (0, 0, 0.02), 0.0, 1.0)
    kit.model(r, "DoorFrame_Back", "door", (back_door_x, 0, d - 0.02), 180.0, 1.0)
    # Architectural depth: baseboards, crown, coffered soffit, door jambs. Visual only.
    mill = MAT["pbr_millwork"]
    kit.box(r, "Baseboard_L", (-w * 0.5 + 0.12, 0.08, d * 0.5), (0.06, 0.16, d - 0.2), mill)
    kit.box(r, "Baseboard_R", (w * 0.5 - 0.12, 0.08, d * 0.5), (0.06, 0.16, d - 0.2), mill)
    kit.box(r, "Crown_L", (-w * 0.5 + 0.14, height - 0.12, d * 0.5), (0.10, 0.14, d - 0.25), mill)
    kit.box(r, "Crown_R", (w * 0.5 - 0.14, height - 0.12, d * 0.5), (0.10, 0.14, d - 0.25), mill)
    kit.box(r, "DoorJamb_L", (-1.28, 1.4, 0.10), (0.12, 2.8, 0.18), mill)
    kit.box(r, "DoorJamb_R", (1.28, 1.4, 0.10), (0.12, 2.8, 0.18), mill)
    kit.box(r, "DoorHeaderTrim", (0, 2.92, 0.10), (2.7, 0.16, 0.18), mill)
    coffer_n = 3 if w < 8 else 5
    for i in range(coffer_n):
        z = 1.6 + i * ((d - 3.2) / max(1, coffer_n - 1))
        kit.box(r, f"CofferBeam_{i}", (0, height - 0.18, z), (w - 0.5, 0.12, 0.16), mill)
        kit.box(r, f"SoffitLight_{i}", (0, height - 0.28, z), (w - 1.2, 0.04, 0.08), pal["neon_b"])


def add_probes(kit: Kit, w: float, d: float, height: float) -> None:
    probe = Node("ReflectionProbe", pos=(0.0, height * 0.45, d * 0.5))
    probe.light = None
    kit.add(kit.root, probe)
    probe.socket = None
    # Mark via name; emitter writes ReflectionProbe + LightProbeGroup from these nodes.
    kit.root.children[-1].hook = {"probe": "reflection", "size": (w - 0.4, height - 0.2, d - 0.4)}
    group = Node("LightProbeGroup", pos=(0.0, 0.0, 0.0))
    kit.add(kit.root, group)
    kit.root.children[-1].hook = {
        "probe": "light",
        "points": [
            (0.0, 1.2, 1.2),
            (0.0, 1.2, d * 0.5),
            (0.0, 1.2, d - 1.4),
            (-w * 0.25, 1.6, d * 0.5),
            (w * 0.25, 1.6, d * 0.5),
        ],
    }


def add_sockets(kit: Kit, d: float, back_door_x: float, hook: dict) -> None:
    main = Node("DoorSocket", pos=(0, 0, 0), socket={"main": True})
    kit.add(kit.root, main)
    back = Node("DoorSocket_Back", pos=(back_door_x, 0, d), yaw=180.0, socket={"main": False})
    kit.add(kit.root, back)
    kit.root.hook = hook


def bouncer_rope(kit: Kit, pal: dict) -> None:
    # Queue line on the left, fully outside the interior clear zone (z < 0).
    kit.cyl(kit.root, "Stanchion_A", (-1.7, 0.5, -0.55), (0.08, 0.5, 0.08), pal["gold"], collider=True)
    kit.cyl(kit.root, "Stanchion_B", (-1.7, 0.5, -1.45), (0.08, 0.5, 0.08), pal["gold"], collider=True)
    kit.box(kit.root, "VelvetRope", (-1.7, 0.85, -1.0), (0.06, 0.06, 0.9), MAT["rope"])
    kit.box(kit.root, "BouncerPodium", (-2.15, 0.55, -0.7), (0.45, 1.1, 0.4), pal["bar_body"], collider=True)


def bottles(kit: Kit, pal: dict, x: float, z: float, n: int, yaw_wall: str) -> None:
    for i in range(n):
        ox = x + (i - n * 0.5) * 0.22
        kit.cyl(kit.root, f"Bottle_{yaw_wall}_{i}", (ox, 1.85, z), (0.08, 0.16, 0.08), pal["bottle"])


def vip_booth(kit: Kit, pal: dict, name: str, x: float, z: float, yaw: float) -> None:
    g = kit.empty(kit.root, name, (x, 0, z), yaw)
    kit.box(g, "Seat", (0, 0.28, 0), (1.8, 0.5, 0.7), pal["velvet"], collider=True, lod=True)
    kit.box(g, "Back", (0, 0.72, 0.32), (1.8, 0.55, 0.12), pal["velvet"])
    kit.box(g, "Table", (0, 0.42, -0.7), (0.7, 0.06, 0.7), pal["glass"])


def bar_booth(kit: Kit, pal: dict, name: str, x: float, z: float) -> None:
    g = kit.empty(kit.root, name, (x, 0, z))
    kit.box(g, "SeatA", (0, 0.25, -0.55), (1.5, 0.5, 0.45), pal["velvet"], collider=True, lod=True)
    kit.box(g, "SeatB", (0, 0.25, 0.55), (1.5, 0.5, 0.45), pal["velvet"], collider=True)
    kit.box(g, "Table", (0, 0.72, 0), (1.3, 0.06, 0.6), pal["bar_top"])


def pool_table(kit: Kit, pal: dict, name: str, x: float, z: float, sx: float, sz: float) -> None:
    g = kit.empty(kit.root, name, (x, 0, z))
    kit.box(g, "Body", (0, 0.4, 0), (sx, 0.8, sz), pal["bar_body"], collider=True, lod=True)
    kit.box(g, "Felt", (0, 0.82, 0), (sx - 0.16, 0.04, sz - 0.16), MAT["pool_felt"])
    kit.cyl(g, "PocketFL", (-sx * 0.42, 0.84, -sz * 0.42), (0.1, 0.02, 0.1), pal["chrome"])
    kit.cyl(g, "PocketFR", (sx * 0.42, 0.84, -sz * 0.42), (0.1, 0.02, 0.1), pal["chrome"])
    kit.cyl(g, "PocketBL", (-sx * 0.42, 0.84, sz * 0.42), (0.1, 0.02, 0.1), pal["chrome"])
    kit.cyl(g, "PocketBR", (sx * 0.42, 0.84, sz * 0.42), (0.1, 0.02, 0.1), pal["chrome"])


def jukebox(kit: Kit, pal: dict, x: float, z: float, yaw: float) -> None:
    g = kit.empty(kit.root, "Jukebox", (x, 0, z), yaw)
    kit.box(g, "Body", (0, 0.85, 0), (0.7, 1.7, 0.45), pal["bar_body"], collider=True, lod=True)
    kit.box(g, "Neon", (0, 1.45, 0.24), (0.55, 0.12, 0.04), pal["neon_a"])
    kit.box(g, "Screen", (0, 1.05, 0.24), (0.4, 0.35, 0.03), pal["neon_b"])


def dress_nightclub(kit: Kit, size: str, variant: str) -> dict:
    pal = palette(variant, "Nightclub")
    dims = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}[size]
    w, d = dims
    height = 7.2 if size == "L" else CEILING
    # Center the back door so Core's straight 1.2 m walk path stays on the aisle.
    back_x = 0.0
    build_shell(kit, w, d, pal, height, back_x)
    bouncer_rope(kit, pal)
    kit.empty(kit.root, "CounterAnchor", (1.15, 0.0, 3.4))

    # Coat check just past the 1.5 m clear zone, left wall.
    coat_z = 2.35
    kit.box(kit.root, "CoatCheck_Counter", (-w * 0.5 + 0.7, 0.55, coat_z), (1.0, 1.1, 1.3), pal["bar_body"], collider=True, lod=True)
    kit.box(kit.root, "CoatCheck_Rail", (-w * 0.5 + 0.28, 1.5, coat_z + 0.9), (0.08, 0.08, 1.4), pal["chrome"])
    kit.box(kit.root, "CoatCheck_Neon", (-w * 0.5 + 0.12, 2.3, coat_z), (0.04, 0.18, 1.1), pal["neon_a"])

    # Bar along the right wall, clear of the aisle.
    bar_len = {"S": 2.2, "M": 5.2, "L": 8.0}[size]
    bar_z = 2.2 + bar_len * 0.5
    kit.box(kit.root, "Bar_Body", (w * 0.5 - 0.7, 0.55, bar_z), (0.85, 1.1, bar_len), pal["bar_body"], collider=True, lod=True)
    kit.box(kit.root, "Bar_Top", (w * 0.5 - 0.65, 1.13, bar_z), (1.05, 0.08, bar_len + 0.15), pal["bar_top"])
    kit.box(kit.root, "Bar_EdgeProfile", (w * 0.5 - 1.18, 1.08, bar_z), (0.06, 0.10, bar_len + 0.15), MAT["pbr_millwork"])
    kit.box(kit.root, "Bar_Neon", (w * 0.5 - 1.15, 0.95, bar_z), (0.03, 0.05, bar_len), pal["neon_b"])
    stool_n = {"S": 3, "M": 5, "L": 8}[size]
    for i in range(stool_n):
        z = bar_z - bar_len * 0.4 + i * (bar_len * 0.8 / max(1, stool_n - 1))
        kit.model(kit.root, f"BarStool_{i}", "stool", (w * 0.5 - 1.55, 0, z), 90.0)
    bottles(kit, pal, w * 0.5 - 0.35, d - 0.45, 6 if size == "S" else 10, "bar")
    kit.box(kit.root, "BackBarShelf", (w * 0.5 - 0.4, 1.7, d - 0.4), (0.35, 0.05, 2.2 if size != "S" else 1.4), pal["bar_top"])

    # Dance floor (visual, walkable) and DJ booth at the back-center.
    dance_w = {"S": 2.2, "M": 4.2, "L": 7.0}[size]
    dance_d = {"S": 2.0, "M": 4.0, "L": 7.5}[size]
    dance_z = {"S": 4.55, "M": 7.6, "L": 12.4}[size]
    kit.box(kit.root, "DanceFloor", (0, 0.02, dance_z), (dance_w, 0.04, dance_d), pal["dance"])
    kit.box(kit.root, "DanceNeon", (0, 0.05, dance_z), (dance_w + 0.12, 0.02, dance_d + 0.12), pal["neon_a"])
    dj_z = {"S": 5.85, "M": 11.15, "L": 19.6}[size]
    dj_x = -w * 0.5 + (1.35 if size == "S" else 2.1)
    kit.box(kit.root, "DJ_Booth", (dj_x, 0.55, dj_z), (1.6 if size == "S" else 2.2, 1.1, 0.7), pal["stage"], collider=True, lod=True)
    kit.box(kit.root, "DJ_Deck", (dj_x, 1.14, dj_z), (1.3 if size == "S" else 1.8, 0.08, 0.5), pal["chrome"])
    kit.box(kit.root, "DJ_Neon", (dj_x, 2.4, d - 0.2), (1.8 if size == "S" else 2.8, 0.12, 0.04), pal["neon_b"])
    kit.box(kit.root, "Speaker_L", (dj_x - 0.85, 0.7, dj_z), (0.32, 1.4, 0.32), pal["stage"], collider=True)
    kit.box(kit.root, "Speaker_R", (dj_x + 0.7, 0.7, dj_z), (0.32, 1.4, 0.32), pal["stage"], collider=True)

    # Restrooms back-left, kept out of the centered back-door clear zone.
    rr_w = 1.35 if size == "S" else 2.2
    kit.box(kit.root, "Restroom_Wall", (-w * 0.5 + rr_w, 1.5, d - 2.55), (0.1, 3.0, 1.8), pal["wall"], collider=True)
    kit.box(kit.root, "Restroom_Front", (-w * 0.5 + rr_w * 0.28, 1.5, d - 3.45), (rr_w * 0.42, 3.0, 0.1), pal["wall"], collider=True)
    kit.box(kit.root, "Restroom_Sign", (-w * 0.5 + 0.8, 2.4, d - 3.37), (0.7, 0.18, 0.04), pal["neon_b"])
    kit.model(kit.root, "RestroomTrash", "trash", (-w * 0.5 + 0.4, 0, d - 2.7))

    # VIP booths
    vip_n = {"S": 1, "M": 2, "L": 3}[size]
    for i in range(vip_n):
        vip_booth(kit, pal, f"VIPBooth_{i}", -w * 0.5 + 1.15, 3.7 + i * 2.1, 90.0)

    if size == "L":
        # Strip mega-club: mezzanine VIP plus a dayclub pool terrace.
        kit.box(kit.root, "Mezzanine_Floor_L", (-5.4, 3.55, d * 0.5), (4.8, 0.18, d - 1.2), pal["floor"], collider=True)
        kit.box(kit.root, "Mezzanine_Floor_R", (5.4, 3.55, d * 0.5), (4.8, 0.18, d - 1.2), pal["floor"], collider=True)
        kit.box(kit.root, "Mezzanine_Floor_Back", (0, 3.55, d - 2.2), (6.4, 0.18, 3.2), pal["floor"], collider=True)
        kit.box(kit.root, "Rail_L", (-3.05, 4.15, d * 0.5), (0.08, 1.0, d - 1.4), pal["glass"])
        kit.box(kit.root, "Rail_R", (3.05, 4.15, d * 0.5), (0.08, 1.0, d - 1.4), pal["glass"])
        kit.box(kit.root, "Stair", (-6.6, 1.7, 3.2), (1.4, 3.4, 2.4), pal["stage"], collider=True)
        for i in range(3):
            vip_booth(kit, pal, f"MezzVIP_{i}", -5.6, 8.0 + i * 3.2, 90.0)
            kit.root.children[-1].pos = (-5.6, 3.64, 8.0 + i * 3.2)
        kit.box(kit.root, "DayclubPool", (5.5, 3.72, 10.5), (3.4, 0.16, 5.2), MAT["pool_water"])
        kit.box(kit.root, "DayclubDeck", (5.5, 3.64, 10.5), (4.2, 0.06, 6.0), pal["floor"])
        kit.box(kit.root, "Cabana_A", (6.6, 4.15, 7.4), (1.4, 0.9, 1.4), pal["velvet"], collider=True)
        kit.box(kit.root, "Cabana_B", (6.6, 4.15, 13.6), (1.4, 0.9, 1.4), pal["velvet"], collider=True)
        kit.box(kit.root, "TerraceRail", (7.7, 4.2, 10.5), (0.08, 1.0, 6.2), pal["glass"])
        kit.box(kit.root, "SkyNeon", (0, 6.6, d * 0.5), (8.0, 0.08, 0.08), pal["neon_a"])
        kit.baked_light(kit.root, "MezzLight", (0, 6.4, d * 0.5), pal["light"], 3.5, 12)

    # Ceiling fixtures + lights. Cap realtime at 4.
    spots = {
        "S": [(-1.6, 3.3, 2.4), (1.6, 3.3, 2.4), (0, 3.3, 5.2), (0, 3.3, 7.0)],
        "M": [(-3, 3.3, 3), (3, 3.3, 3), (-3, 3.3, 8), (3, 3.3, 8), (0, 3.3, 11.5)],
        "L": [(-5, 6.8, 5), (5, 6.8, 5), (-5, 6.8, 14), (5, 6.8, 14), (0, 6.8, 20)],
    }[size]
    for i, p in enumerate(spots):
        kit.model(kit.root, f"CeilingLight_{i}", "light", (p[0], height, p[2]))
        if i < 3:
            kit.realtime_light(kit.root, f"ClubLight_{i}", (p[0], p[1], p[2]), pal["light"], 4.5, 8)
        else:
            kit.baked_light(kit.root, f"ClubLight_{i}", (p[0], p[1], p[2]), pal["light"], 3.5, 8)
    kit.realtime_light(kit.root, "DanceGlow", (0, 2.8, dance_z), pal["light"], 5.0, 7)

    kit.box(kit.root, "HeroNeon", (0, 2.7, d - 0.18), (2.4 if size == "S" else 3.6, 0.28, 0.05), pal["neon_a"])
    kit.box(kit.root, "HeroNeonGold", (0, 2.35, d - 0.18), (1.8 if size == "S" else 2.6, 0.08, 0.04), pal["gold"])

    lease = {"S": 220, "M": 410, "L": 860}[size]
    price = {"S": 32000, "M": 68000, "L": 145000}[size]
    hook = {
        "businessId": kit.name,
        "category": 2,  # Nightclub
        "lease": lease,
        "price": price,
    }
    add_probes(kit, w, d, height)
    add_sockets(kit, d, back_x, hook)
    import quality_pass
    quality_pass.apply(kit, "Nightclub", size, variant, pal, w, d, height)
    return {
        "name": kit.name,
        "category": "Nightclub",
        "size": size,
        "variant": variant,
        "footprint": (w, height, d),
        "lease": lease,
        "price": price,
        "markers": ["N"],
    }


def dress_bar(kit: Kit, size: str, variant: str) -> dict:
    pal = palette(variant, "Bar")
    dims = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}[size]
    w, d = dims
    height = 7.2 if size == "L" else CEILING
    back_x = 0.0
    build_shell(kit, w, d, pal, height, back_x)
    kit.empty(kit.root, "CounterAnchor", (-1.15, 0.0, 3.4))

    # Long bar on the left, past the clear zone.
    bar_len = {"S": 2.7, "M": 7.4, "L": 12.0}[size]
    bar_z = 2.0 + bar_len * 0.5
    kit.box(kit.root, "LongBar_Body", (-w * 0.5 + 0.7, 0.55, bar_z), (0.9, 1.1, bar_len), pal["bar_body"], collider=True, lod=True)
    kit.box(kit.root, "LongBar_Top", (-w * 0.5 + 0.65, 1.13, bar_z), (1.1, 0.08, bar_len + 0.2), pal["bar_top"])
    kit.box(kit.root, "LongBar_EdgeProfile", (-w * 0.5 + 1.22, 1.08, bar_z), (0.06, 0.10, bar_len + 0.2), MAT["pbr_millwork"])
    kit.box(kit.root, "LongBar_Neon", (-w * 0.5 + 1.18, 0.95, bar_z), (0.03, 0.05, bar_len), pal["neon_a"])
    stool_n = {"S": 4, "M": 7, "L": 11}[size]
    for i in range(stool_n):
        z = bar_z - bar_len * 0.4 + i * (bar_len * 0.8 / max(1, stool_n - 1))
        kit.model(kit.root, f"BarStool_{i}", "stool", (-w * 0.5 + 1.6, 0, z), -90.0)
    kit.box(kit.root, "BackBarShelf", (-w * 0.5 + 0.35, 1.7, bar_z), (0.3, 0.05, bar_len * 0.8), pal["bar_top"])
    bottles(kit, pal, -w * 0.5 + 0.35, bar_z, 8 if size == "S" else 12, "long")

    # Booths on the right, clear of a 1.2 m aisle.
    booth_n = {"S": 2, "M": 3, "L": 5}[size]
    for i in range(booth_n):
        booth_z = (2.40 + i * 1.05) if size == "S" else (2.45 + i * 2.05)
        bar_booth(kit, pal, f"Booth_{i}", w * 0.5 - 1.25, booth_z)

    # Pool table toward the back-center, with walking room around it.
    pt = {"S": (1.28, 0.84), "M": (2.3, 1.25), "L": (2.6, 1.4)}[size]
    pool_z = {"S": 5.55, "M": 9.2, "L": 15.2}[size]
    pool_table(kit, pal, "PoolTable", -1.35 if size == "S" else -0.4, pool_z, pt[0], pt[1])
    if size == "L":
        pool_table(kit, pal, "PoolTable_B", 3.8, pool_z, pt[0], pt[1])

    jukebox(kit, pal, w * 0.5 - 0.55, 1.85, -90.0)

    if variant == "Fremont":
        # Interior LED barrel vault echoing the Fremont Street canopy.
        kit.box(kit.root, "CanopyVault", (0, 3.35, d * 0.5), (w - 0.6, 0.08, d - 0.8), MAT["canopy_led"])
        kit.box(kit.root, "CanopyRib_A", (0, 3.28, d * 0.35), (w - 0.8, 0.05, 0.08), MAT["city_metal"])
        kit.box(kit.root, "CanopyRib_B", (0, 3.28, d * 0.65), (w - 0.8, 0.05, 0.08), MAT["city_metal"])
        kit.box(kit.root, "FremontNeon", (0, 2.55, d - 0.2), (2.0 if size == "S" else 3.2, 0.22, 0.05), MAT["city_neon"])
    elif variant == "Sports":
        kit.box(kit.root, "TV_Wall_A", (w * 0.5 - 0.12, 2.3, 4.2), (0.06, 0.9, 1.5), pal["neon_b"])
        kit.box(kit.root, "TV_Wall_B", (w * 0.5 - 0.12, 2.3, 6.2 if size != "S" else 5.4), (0.06, 0.9, 1.5), pal["neon_a"])
        kit.box(kit.root, "OddsBoard", (0, 2.6, d - 0.2), (2.2 if size == "S" else 3.4, 0.7, 0.05), pal["stage"])
    else:
        kit.box(kit.root, "LoungeNeon", (0, 2.55, d - 0.2), (2.0 if size == "S" else 3.0, 0.2, 0.05), pal["neon_a"])

    # Back office on the back-left, clear of the centered back door.
    office_w = 1.10 if size == "S" else 2.6
    kit.box(kit.root, "Office_Wall", (-w * 0.5 + office_w, 1.5, d - 2.55), (0.1, 3.0, 1.8), pal["wall"], collider=True)
    kit.box(kit.root, "Office_Front", (-w * 0.5 + office_w * 0.30, 1.5, d - 3.45), (office_w * 0.48, 3.0, 0.1), pal["wall"], collider=True)
    kit.box(kit.root, "Office_Desk", (-w * 0.5 + 0.7, 0.4, d - 2.7), (0.9, 0.8, 0.5), pal["bar_body"], collider=True, lod=True)
    kit.model(kit.root, "OfficeChair", "chair", (-w * 0.5 + 0.7, 0, d - 3.15), 0.0)
    kit.model(kit.root, "OfficeShelf", "shelf", (-w * 0.5 + 0.32, 0, d - 2.55), 90.0)

    if size == "L":
        kit.box(kit.root, "Mezzanine_Floor", (0, 3.55, d - 4.0), (w - 1.2, 0.18, 6.4), pal["floor"], collider=True)
        kit.box(kit.root, "MezzRail", (0, 4.15, d - 7.15), (w - 1.6, 1.0, 0.08), pal["glass"])
        kit.box(kit.root, "RoofBar", (-3.4, 4.2, d - 3.2), (4.2, 1.1, 0.8), pal["bar_body"], collider=True)
        kit.box(kit.root, "SkyNeon", (0, 6.6, d * 0.5), (7.0, 0.08, 0.08), pal["neon_b"])
        kit.box(kit.root, "Planter_L", (-6.8, 0.3, 4.0), (0.7, 0.6, 1.6), MAT["pbr_concrete"], collider=True)
        kit.box(kit.root, "Planter_R", (6.8, 0.3, 4.0), (0.7, 0.6, 1.6), MAT["pbr_concrete"], collider=True)
        kit.baked_light(kit.root, "RoofLight", (0, 6.4, d * 0.55), pal["light"], 3.2, 12)

    spots = {
        "S": [(-1.5, 3.3, 2.5), (1.5, 3.3, 2.5), (0, 3.3, 5.5), (0, 3.3, 7.1)],
        "M": [(-3, 3.3, 3.5), (3, 3.3, 3.5), (-3, 3.3, 8.5), (3, 3.3, 8.5), (0, 3.3, 12)],
        "L": [(-5, 6.8, 5), (5, 6.8, 5), (-5, 6.8, 14), (5, 6.8, 14), (0, 6.8, 20)],
    }[size]
    for i, p in enumerate(spots):
        kit.model(kit.root, f"CeilingLight_{i}", "light", (p[0], height, p[2]))
        if i < 3:
            kit.realtime_light(kit.root, f"BarLight_{i}", (p[0], p[1], p[2]), pal["light"], 4.0, 8)
        else:
            kit.baked_light(kit.root, f"BarLight_{i}", (p[0], p[1], p[2]), pal["light"], 3.2, 8)

    kit.box(kit.root, "HeroNeon", (0, 2.65, d - 0.18), (2.2 if size == "S" else 3.4, 0.26, 0.05), pal["neon_a"])

    lease = {"S": 140, "M": 260, "L": 490}[size]
    price = {"S": 20000, "M": 42000, "L": 90000}[size]
    hook = {
        "businessId": kit.name,
        "category": 3,  # Bar
        "lease": lease,
        "price": price,
    }
    add_probes(kit, w, d, height)
    add_sockets(kit, d, back_x, hook)
    import quality_pass
    quality_pass.apply(kit, "Bar", size, variant, pal, w, d, height)
    return {
        "name": kit.name,
        "category": "Bar",
        "size": size,
        "variant": variant,
        "footprint": (w, height, d),
        "lease": lease,
        "price": price,
        "markers": ["N"],
    }


KITS = []
for size in ("S", "M", "L"):
    for variant in ("Strip", "Mega"):
        KITS.append((f"LA_Nightclub_{size}_{variant}", "Nightclub", size, variant, dress_nightclub))
    for variant in ("Fremont", "Lounge", "Sports"):
        KITS.append((f"LA_Bar_{size}_{variant}", "Bar", size, variant, dress_bar))


def write_kit_asset(info: dict, prefab_guid: str, kit_script_guid: Optional[str], prefab_file_id: int) -> str:
    folder = os.path.join(NIGHTLIFE, "Kits")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, info["name"] + ".asset")
    cat = 2 if info["category"] == "Nightclub" else 3
    size = {"S": 0, "M": 1, "L": 2}[info["size"]]
    fp = info["footprint"]
    script = kit_script_guid or "00000000000000000000000000000000"
    yaml = "\n".join(
        [
            "%YAML 1.1",
            "%TAG !u! tag:unity3d.com,2011:",
            "--- !u!114 &11400000",
            "MonoBehaviour:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            "  m_GameObject: {fileID: 0}",
            "  m_Enabled: 1",
            "  m_EditorHideFlags: 0",
            f"  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}",
            f"  m_Name: {info['name']}",
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit",
            f"  category: {cat}",
            f"  size: {size}",
            f"  variantId: {info['variant']}",
            f"  prefab: {{fileID: {prefab_file_id}, guid: {prefab_guid}, type: 3}}",
            f"  footprint: {{x: {fp[0]}, y: {fp[1]}, z: {fp[2]}}}",
            f"  defaultLeasePerDay: {info['lease']}",
            f"  defaultPurchasePrice: {info['price']}",
            "  mapMarkers:",
            "  - N",
            "",
        ]
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(yaml)
    return write_so_meta(path)


def ensure_tree() -> None:
    for folder in [
        LA,
        os.path.join(LA, "Docs"),
        NIGHTLIFE,
        os.path.join(NIGHTLIFE, "Editor"),
        os.path.join(NIGHTLIFE, "Prefabs"),
        os.path.join(NIGHTLIFE, "Kits"),
        os.path.join(NIGHTLIFE, "Materials"),
        os.path.join(NIGHTLIFE, "Tools"),
        os.path.join(NIGHTLIFE, "Docs"),
        os.path.join(NIGHTLIFE, "Runtime"),
        os.path.join(NIGHTLIFE, "Textures"),
    ]:
        os.makedirs(folder, exist_ok=True)
        # Do not clobber Core-owned LA.meta if it already exists.
        if folder == LA and os.path.isfile(folder + ".meta"):
            continue
        write_folder_meta(folder)


def main() -> None:
    ensure_tree()
    import emit_nightlife_pbr
    emit_nightlife_pbr.main()
    emit_materials()
    socket_guid = read_meta_guid(os.path.join(CORE, "LAInteriorDoorSocket.cs.meta"))
    hook_guid = read_meta_guid(os.path.join(CORE, "LAInteriorOwnershipHook.cs.meta"))
    kit_guid = read_meta_guid(os.path.join(CORE, "LAInteriorKit.cs.meta"))
    runtime_cs = os.path.join(NIGHTLIFE, "Runtime", "LANightlifeLookRandomizer.cs")
    write_script_meta(runtime_cs)
    randomizer_guid = read_meta_guid(runtime_cs + ".meta")
    import sys
    import quality_pass
    quality_pass.bind(sys.modules[__name__])
    quality_pass.emit_window_assets()
    print(f"[nightlife] Core socket={socket_guid} hook={hook_guid} kit={kit_guid}")

    prefab_dir = os.path.join(NIGHTLIFE, "Prefabs")
    written = []
    for name, cat, size, variant, dresser in KITS:
        kit = Kit(name)
        kit.randomizer_guid = randomizer_guid
        info = dresser(kit, size, variant)
        emitter = Emitter(kit, socket_guid, hook_guid)
        yaml = emitter.emit()
        prefab_path = os.path.join(prefab_dir, name + ".prefab")
        with open(prefab_path, "w", encoding="utf-8") as f:
            f.write(yaml)
        write_prefab_meta(prefab_path)
        prefab_guid = guid_for(os.path.relpath(prefab_path, ROOT).replace("\\", "/"))
        kit_asset_guid = write_kit_asset(info, prefab_guid, kit_guid, emitter.root_go)
        written.append((name, prefab_guid, kit_asset_guid, info))
        print(f"[nightlife] wrote {name} objects~{yaml.count('--- !u!')}")

    manifest = os.path.join(NIGHTLIFE, "Docs", "KIT_MANIFEST.txt")
    with open(manifest, "w", encoding="utf-8") as f:
        for name, pg, kg, info in written:
            f.write(f"{name} prefab={pg} kit={kg} {info['category']} {info['size']} {info['variant']}\n")
    write_text_meta(manifest)
    append_registry([kg for _, _, kg, _ in written])
    print(f"[nightlife] {len(written)} kits")


def append_registry(kit_guids: List[str]) -> None:
    paths = [
        os.path.join(CORE, "LAInteriorRegistry.asset"),
        os.path.join(CORE, "Resources", "LAInteriorRegistry.asset"),
    ]
    for path in paths:
        if not os.path.isfile(path):
            print("[nightlife] registry missing, skip", path)
            continue
        text = open(path, encoding="utf-8").read()
        added = 0
        for g in kit_guids:
            line = f"  - {{fileID: 11400000, guid: {g}, type: 2}}"
            if g not in text:
                if not text.endswith("\n"):
                    text += "\n"
                text += line + "\n"
                added += 1
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"[nightlife] registry {path} appended {added}")


if __name__ == "__main__":
    main()
