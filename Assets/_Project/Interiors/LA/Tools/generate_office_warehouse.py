#!/usr/bin/env python3
"""Generate LA office / warehouse / supply-hub interior prefab YAML.

Unity 6000.7 cannot run on this VM (no license). This script writes the same
prefab graph the Editor menu Tools > Gabagool > LA Interiors > Build Office /
Build Warehouse would emit: static-batched shells, LOD props, GPU-instanced
materials, baked lights, door sockets, and clear zones.

Run from the repo root:
  python3 Assets/_Project/Interiors/LA/Tools/generate_office_warehouse.py
"""
from __future__ import annotations

import math
import os
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
LA = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA")
NS = uuid.UUID("c0ffee00-1a04-4b04-9e04-0ff1ce4a1a04")

DOOR_W, DOOR_H = 2.4, 2.8
CLEAR_D, CLEAR_W = 1.5, 2.4
WALK = 1.2
FORK = 3.0
WALL_T = 0.14
OFFICE_H = 3.6
WH_H = 4.8
WH_L_H = 6.2
DOCK_W, DOCK_H = 4.0, 4.5

# Existing project materials (reuse first).
MAT = {
    "interior_lit": "3590d35e9f4c584c95f74dbe568d940a",
    "concrete": "030e5156a927c02fcd28e5f0ee869556",
    "metal": "7f80301572cb909c702e95d8c9f033c9",
    "trim": "7e9460afc21d79fe1afd627283a116c2",
    "steel": "3d22717291cd4a04ba49910e9d95ae69",
    "ceiling": "b2681d24ea6ec8a478493d1f167da73d",
    "wood": "35203d54b7e1f92419f6746f805b9a0e",
    "carpet": "7a3ef26721fdb5b4382621de0fcb8ae9",
    "chrome": "9560b870c32c975428781104bdcb62e9",
    "office_wall": "5a35f0c2d21112d4999aa7916d29759b",
    "rack": "a1b2c3d4e5f6478899aabbccddeeff01",
    "pawn_floor": "9d4d267a7e558b84f8fb26a5e3adc23d",
    "pawn_wall": "dffb7be081494074abb942a5b8f8bcd6",
    "bartop": "fcd62b6e6f682234baf064f659c0ed12",
    "glass": "a654fc618bf3cb548a28d0b0b2deaac5",
    "booth": "4a1c2d88849681c4f863769e8944744d",
    "lane": "7cd96c23193a7ff4e9f93fdd30fa28cd",
    "casino_carpet": "7a3ef26721fdb5b4382621de0fcb8ae9",
    "casino_gold": "f51040a47ca924f46b2637ced6c4f72e",
    "casino_felt": "c1fd775eb207fe3488e6b9101c18fb62",
    "casino_wall": "e0471f15096ca7844a510b64402ea2ab",
    "slot": "a1ae80b3c9570394194f3d673b42866d",
    "chip": "3312b651dff92234faf7c503ef0c7c6f",
    "velvet": "cdb2c0d80126a0a43ba3320f45568111",
    "linen": "a63a36c40735e4b43a9e8b5696c3c0ab",
    "pbr_concrete": "d6aca95499b87df9fc4f09ea1faa517e",
    "pbr_alu": "da605d16e45a63e06e2d91ba52a8c310",
    "pbr_glass": "ec177210c13c2a9c10d3d00f6d26b745",
    "pbr_stucco": "4f10be5d4c7899fc012f29c8a5361840",
    "weathering": "575d35e996c24416aa7ba5351cfee442",
    "counter": "793575b02739566418f26717f2b04766",
}

# Filled after materials are written.
OWN: Dict[str, str] = {}

STATIC_ARCH = 87  # Lightmap | Occluder | Batching | Occludee | ReflectionProbe
STATIC_PROP = 21  # Lightmap | Batching | Occludee
CUBE = "{fileID: 10202, guid: 0000000000000000e000000000000000, type: 0}"


def guid_for(path: str) -> str:
    return uuid.uuid5(NS, path.replace("\\", "/")).hex


def fid(seed: str) -> int:
    n = uuid.uuid5(NS, seed).int % (10**15)
    return n if n > 100000 else n + 100000


def yaw_quat(yaw_deg: float) -> Tuple[float, float, float, float]:
    r = math.radians(yaw_deg) * 0.5
    return (0.0, math.sin(r), 0.0, math.cos(r))


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s


def folder_meta(path: str) -> None:
    meta = path + ".meta"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)
    if os.path.isfile(meta):
        return
    with open(meta, "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(os.path.relpath(path, ROOT))}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def default_meta(path: str, importer: str) -> None:
    rel = os.path.relpath(path, ROOT)
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(f"fileFormatVersion: 2\nguid: {guid_for(rel)}\n{importer}")


NATIVE_MAT = (
    "NativeFormatImporter:\n"
    "  externalObjects: {}\n"
    "  mainObjectFileID: 2100000\n"
    "  userData: \n"
    "  assetBundleName: \n"
    "  assetBundleVariant: \n"
)
PREFAB_IMP = (
    "PrefabImporter:\n"
    "  externalObjects: {}\n"
    "  userData: \n"
    "  assetBundleName: \n"
    "  assetBundleVariant: \n"
)
MONO_IMP = (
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
TEXT_IMP = (
    "TextScriptImporter:\n"
    "  externalObjects: {}\n"
    "  userData: \n"
    "  assetBundleName: \n"
    "  assetBundleVariant: \n"
)


def write_material(path: str, name: str, color, metallic: float, smoothness: float,
                   albedo: Optional[str] = None, normal: Optional[str] = None,
                   mask: Optional[str] = None, emission=None, tiling: float = 2.0) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rel = os.path.relpath(path, ROOT)
    g = guid_for(rel)
    r, gc, b = color
    er, eg, eb = emission if emission else (0, 0, 0)
    keywords = "[]"
    lightflags = 4
    if emission and (er + eg + eb) > 0:
        keywords = "[_EMISSION]"
        lightflags = 2
    tex_albedo = f"{{fileID: 2800000, guid: {albedo}, type: 3}}" if albedo else "{fileID: 0}"
    tex_n = f"{{fileID: 2800000, guid: {normal}, type: 3}}" if normal else "{fileID: 0}"
    tex_m = f"{{fileID: 2800000, guid: {mask}, type: 3}}" if mask else "{fileID: 0}"
    body = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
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
  m_LightmapFlags: {lightflags}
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
        m_Texture: {tex_albedo}
        m_Scale: {{x: {fmt(tiling)}, y: {fmt(tiling)}}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {tex_n}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {tex_albedo}
        m_Scale: {{x: {fmt(tiling)}, y: {fmt(tiling)}}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {tex_m}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _BumpScale: 1
    - _Cull: 2
    - _Metallic: {fmt(metallic)}
    - _Smoothness: {fmt(smoothness)}
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {fmt(r)}, g: {fmt(gc)}, b: {fmt(b)}, a: 1}}
    - _Color: {{r: {fmt(r)}, g: {fmt(gc)}, b: {fmt(b)}, a: 1}}
    - _EmissionColor: {{r: {fmt(er)}, g: {fmt(eg)}, b: {fmt(eb)}, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    default_meta(path, NATIVE_MAT)
    return g


@dataclass
class Node:
    name: str
    seed: str
    pos: Tuple[float, float, float] = (0, 0, 0)
    yaw: float = 0.0
    scale: Tuple[float, float, float] = (1, 1, 1)
    static: int = 0
    mesh: bool = False
    mat: Optional[str] = None
    collider: bool = False
    trigger: bool = False
    light: Optional[dict] = None
    lod: Optional[dict] = None
    children: List["Node"] = field(default_factory=list)
    active: bool = True


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.root = Node(name, name + "/root", static=STATIC_ARCH)
        self._n = 0

    def add(self, parent: Node, node: Node) -> Node:
        parent.children.append(node)
        return node

    def empty(self, parent: Node, name: str, pos=(0, 0, 0), yaw=0.0, static=0) -> Node:
        self._n += 1
        return self.add(parent, Node(name, f"{self.name}/{name}/{self._n}", pos=pos, yaw=yaw, static=static))

    def box(self, parent: Node, name: str, pos, scale, mat: str, collider=True,
            static=STATIC_PROP, yaw=0.0, trigger=False) -> Node:
        self._n += 1
        n = Node(name, f"{self.name}/{name}/{self._n}", pos=pos, yaw=yaw, scale=scale,
                 static=static, mesh=True, mat=mat, collider=collider, trigger=trigger)
        return self.add(parent, n)

    def point_light(self, parent: Node, name: str, pos, color, intensity, range_, baked=True) -> Node:
        self._n += 1
        n = Node(name, f"{self.name}/{name}/{self._n}", pos=pos, light={
            "type": 2, "color": color, "intensity": intensity, "range": range_,
            "baked": baked, "spot": 30,
        })
        return self.add(parent, n)

    def spot_light(self, parent: Node, name: str, pos, color, intensity, range_, baked=True) -> Node:
        self._n += 1
        n = Node(name, f"{self.name}/{name}/{self._n}", pos=pos, yaw=0.0, light={
            "type": 0, "color": color, "intensity": intensity, "range": range_,
            "baked": baked, "spot": 80,
        })
        # Point down: pitch 90. Store as yaw unused; emit special rot.
        n.yaw = 0.0
        n.light["pitch"] = 90.0
        return self.add(parent, n)


def emit_prefab(prefab: Prefab, path: str) -> None:
    chunks: List[str] = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
    id_map: Dict[int, dict] = {}

    def walk(node: Node, father: int) -> int:
        go = fid(node.seed + "/go")
        tr = fid(node.seed + "/tr")
        comps = [tr]
        extra = []
        mf = mr = bc = lt = lod = None
        if node.mesh:
            mf = fid(node.seed + "/mf")
            mr = fid(node.seed + "/mr")
            comps += [mf, mr]
        if node.collider:
            bc = fid(node.seed + "/bc")
            comps.append(bc)
        if node.light:
            lt = fid(node.seed + "/lt")
            comps.append(lt)
        child_ids = []
        for ch in node.children:
            child_ids.append(walk(ch, tr))
        qx, qy, qz, qw = yaw_quat(node.yaw)
        if node.light and node.light.get("pitch"):
            # X pitch 90: quat (sin(45), 0, 0, cos(45))
            qx, qy, qz, qw = (0.7071068, 0.0, 0.0, 0.7071068)
        chunks.append(f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
""")
        for c in comps:
            chunks.append(f"  - component: {{fileID: {c}}}\n")
        chunks.append(f"""  m_Layer: 0
  m_Name: {node.name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {node.static}
  m_IsActive: {1 if node.active else 0}
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: {fmt(qx)}, y: {fmt(qy)}, z: {fmt(qz)}, w: {fmt(qw)}}}
  m_LocalPosition: {{x: {fmt(node.pos[0])}, y: {fmt(node.pos[1])}, z: {fmt(node.pos[2])}}}
  m_LocalScale: {{x: {fmt(node.scale[0])}, y: {fmt(node.scale[1])}, z: {fmt(node.scale[2])}}}
  m_ConstrainProportionsScale: 0
""")
        if child_ids:
            chunks.append("  m_Children:\n")
            for cid in child_ids:
                chunks.append(f"  - {{fileID: {cid}}}\n")
        else:
            chunks.append("  m_Children: []\n")
        chunks.append(f"""  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: {fmt(node.yaw)}, z: 0}}
""")
        if node.mesh:
            chunks.append(f"""--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {CUBE}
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
  - {{fileID: 2100000, guid: {node.mat}, type: 2}}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 1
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
""")
            id_map[mr] = {"node": node}
        if node.collider:
            sx, sy, sz = 1, 1, 1
            chunks.append(f"""--- !u!65 &{bc}
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: {1 if node.trigger else 0}
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: {sx}, y: {sy}, z: {sz}}}
  m_Center: {{x: 0, y: 0, z: 0}}
""")
        if node.light:
            L = node.light
            cr, cg, cb = L["color"]
            bake = 2 if L["baked"] else 4
            chunks.append(f"""--- !u!108 &{lt}
Light:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  serializedVersion: 13
  m_Type: {L['type']}
  m_Color: {{r: {fmt(cr)}, g: {fmt(cg)}, b: {fmt(cb)}, a: 1}}
  m_Intensity: {fmt(L['intensity'])}
  m_Range: {fmt(L['range'])}
  m_SpotAngle: {fmt(L['spot'])}
  m_InnerSpotAngle: 21.80208
  m_CookieSize2D: {{x: 0.5, y: 0.5}}
  m_Shadows:
    m_Type: 0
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
  m_Lightmapping: {bake}
  m_LightShadowCasterMode: 0
  m_AreaSize: {{x: 1, y: 1}}
  m_BounceIntensity: 1
  m_ColorTemperature: 6570
  m_UseColorTemperature: 0
  m_BoundingSphereOverride: {{x: 0, y: 0, z: 0, w: 0}}
  m_UseBoundingSphereOverride: 0
  m_UseViewFrustumForShadowCasterCull: 1
  m_ForceVisible: 0
  m_ShapeRadius: 0.025
  m_ShadowAngle: 0
  m_LightUnit: 1
  m_LuxAtDistance: 1
  m_EnableSpotReflector: 1
""")
        return tr

    walk(prefab.root, 0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(chunks))
    default_meta(path, PREFAB_IMP)


def add_lod_prop(p: Prefab, parent: Node, name: str, pos, yaw, build_hi, build_lo, size=2.0) -> Node:
    """Prop root. LOD is authored as two visual groups; Unity LODGroup is added by the Editor builder.
    YAML keeps both groups; LOD1 starts inactive so the committed prefab stays cheap until the Editor
    wires LODGroup. The Editor generator enables LODGroup on import/build."""
    root = p.empty(parent, name, pos=pos, yaw=yaw, static=STATIC_PROP)
    hi = p.empty(root, "LOD0", static=STATIC_PROP)
    lo = p.empty(root, "LOD1", static=STATIC_PROP)
    lo2 = p.empty(root, "LOD2", static=STATIC_PROP)
    lo.active = False
    lo2.active = False
    build_hi(hi)
    build_lo(lo)
    p.box(lo2, "Impostor", (0, 0.45, 0), (max(0.4, size * 0.35), 0.9, max(0.4, size * 0.28)), MAT.get("wood", MAT["steel"]), collider=False)
    def strip_lo2(node: Node) -> None:
        node.collider = False
        for child in node.children:
            strip_lo2(child)
    strip_lo2(lo2)
    def strip_colliders(node: Node) -> None:
        node.collider = False
        for child in node.children:
            strip_colliders(child)
    strip_colliders(lo)
    return root


# ---------- furniture ----------

def desk(p, parent, x, z, yaw, mats, w=1.6, d=0.75):
    def hi(h):
        p.box(h, "Top", (0, 0.74, 0), (w, 0.05, d), mats["wood"])
        for sx, sz in ((-w * 0.45, -d * 0.4), (w * 0.45, -d * 0.4), (-w * 0.45, d * 0.4), (w * 0.45, d * 0.4)):
            p.box(h, "Leg", (sx, 0.36, sz), (0.06, 0.72, 0.06), mats["metal"], collider=False)
        p.box(h, "Monitor", (0, 1.05, -d * 0.22), (0.52, 0.34, 0.04), mats["dark"], collider=False)
        p.box(h, "Screen", (0, 1.05, -d * 0.20), (0.48, 0.30, 0.01), mats["screen"], collider=False)
        p.box(h, "Keyboard", (0, 0.78, 0.08), (0.36, 0.02, 0.14), mats["dark"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.4, 0), (w, 0.8, d), mats["wood"])
    add_lod_prop(p, parent, "Desk", (x, 0, z), yaw, hi, lo, size=2.2)


def office_chair(p, parent, x, z, yaw, mats):
    def hi(h):
        p.box(h, "Seat", (0, 0.46, 0), (0.46, 0.08, 0.46), mats["fabric"])
        p.box(h, "Back", (0, 0.78, -0.20), (0.44, 0.52, 0.07), mats["fabric"], collider=False)
        p.box(h, "Post", (0, 0.24, 0), (0.07, 0.40, 0.07), mats["metal"], collider=False)
        p.box(h, "Base", (0, 0.05, 0), (0.42, 0.05, 0.42), mats["metal"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.4, 0), (0.46, 0.8, 0.46), mats["fabric"])
    add_lod_prop(p, parent, "Chair", (x, 0, z), yaw, hi, lo, 1.2)


def reception(p, parent, x, z, yaw, mats, w=2.4):
    def hi(h):
        p.box(h, "Body", (0, 0.52, 0), (w, 1.04, 0.72), mats["wood"])
        marble = OWN.get("marble", mats["counter"])
        p.box(h, "Top", (0, 1.08, 0), (w + 0.12, 0.09, 0.86), marble, collider=False)
        p.box(h, "Edge", (0, 1.02, 0.42), (w + 0.12, 0.06, 0.04), marble, collider=False)
        p.box(h, "Kick", (0, 0.08, 0.32), (w - 0.1, 0.12, 0.08), mats["metal"], collider=False)
        p.box(h, "Logo", (0, 0.62, 0.38), (0.7, 0.18, 0.02), mats["accent"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.55, 0), (w, 1.1, 0.75), mats["wood"])
    add_lod_prop(p, parent, "Reception", (x, 0, z), yaw, hi, lo, 3.0)


def conf_table(p, parent, x, z, mats, w=2.8, d=1.2):
    def hi(h):
        p.box(h, "Top", (0, 0.74, 0), (w, 0.06, d), mats["wood"])
        p.box(h, "PedL", (-w * 0.28, 0.36, 0), (0.18, 0.72, 0.5), mats["metal"])
        p.box(h, "PedR", (w * 0.28, 0.36, 0), (0.18, 0.72, 0.5), mats["metal"])
    def lo(h):
        p.box(h, "Block", (0, 0.4, 0), (w, 0.8, d), mats["wood"])
    add_lod_prop(p, parent, "ConfTable", (x, 0, z), 0, hi, lo, 3.2)


def sofa(p, parent, x, z, yaw, mats, w=1.8):
    def hi(h):
        p.box(h, "Seat", (0, 0.28, 0), (w, 0.28, 0.72), mats["fabric"])
        p.box(h, "Back", (0, 0.58, -0.30), (w, 0.48, 0.14), mats["fabric"], collider=False)
        p.box(h, "ArmL", (-w * 0.48, 0.40, 0), (0.12, 0.36, 0.72), mats["fabric"], collider=False)
        p.box(h, "ArmR", (w * 0.48, 0.40, 0), (0.12, 0.36, 0.72), mats["fabric"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.35, 0), (w, 0.7, 0.75), mats["fabric"])
    add_lod_prop(p, parent, "Sofa", (x, 0, z), yaw, hi, lo, 2.2)


def plant(p, parent, x, z, mats):
    def hi(h):
        p.box(h, "Pot", (0, 0.18, 0), (0.32, 0.36, 0.32), mats["trim"])
        p.box(h, "Foliage", (0, 0.62, 0), (0.55, 0.55, 0.55), mats["plant"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.4, 0), (0.4, 0.8, 0.4), mats["plant"])
    add_lod_prop(p, parent, "Plant", (x, 0, z), 0, hi, lo, 1.0)


def cabinet(p, parent, x, z, yaw, mats, w=0.9):
    def hi(h):
        p.box(h, "Body", (0, 0.7, 0), (w, 1.4, 0.45), mats["metal"])
        p.box(h, "Handle", (0.2, 0.7, 0.24), (0.08, 0.12, 0.03), mats["chrome"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.7, 0), (w, 1.4, 0.45), mats["metal"])
    add_lod_prop(p, parent, "Cabinet", (x, 0, z), yaw, hi, lo, 1.6)


def ceiling_panel(p, parent, x, y, z, mats, w=1.2, d=0.3):
    p.box(parent, "LightPanel", (x, y, z), (w, 0.04, d), mats["emit"], collider=False, static=STATIC_ARCH)


def rack(p, parent, x, z, yaw, mats, bays=2, levels=3, h=4.2):
    def hi(hnode):
        width = bays * 1.3
        depth = 1.05
        p.box(hnode, "UprightL", (-width * 0.5, h * 0.5, 0), (0.08, h, depth), mats["rack"])
        p.box(hnode, "UprightR", (width * 0.5, h * 0.5, 0), (0.08, h, depth), mats["rack"])
        for i in range(levels):
            y = 0.25 + i * ((h - 0.4) / max(1, levels - 1) if levels > 1 else 0)
            p.box(hnode, f"Beam{i}", (0, y, 0), (width, 0.08, depth), mats["rack"], collider=False)
            if i < levels - 1:
                p.box(hnode, f"Pallet{i}", (0, y + 0.18, 0), (width * 0.86, 0.22, depth * 0.82), mats["wood"], collider=False)
                p.box(hnode, f"Goods{i}", (0, y + 0.48, 0), (width * 0.7, 0.4, depth * 0.7), mats["cardboard"], collider=False)
    def lo(hnode):
        p.box(hnode, "Block", (0, h * 0.5, 0), (bays * 1.3, h, 1.05), mats["rack"])
    add_lod_prop(p, parent, "PalletRack", (x, 0, z), yaw, hi, lo, 4.0)


def pallet_stack(p, parent, x, z, mats):
    def hi(h):
        p.box(h, "Pallet", (0, 0.08, 0), (1.2, 0.14, 1.0), mats["wood"])
        p.box(h, "BoxA", (0, 0.40, 0), (1.05, 0.5, 0.85), mats["cardboard"])
        p.box(h, "BoxB", (0, 0.82, 0), (0.9, 0.34, 0.7), mats["cardboard"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.5, 0), (1.2, 1.0, 1.0), mats["cardboard"])
    add_lod_prop(p, parent, "Pallet", (x, 0, z), 0, hi, lo, 1.6)


def forklift(p, parent, x, z, yaw, mats):
    def hi(h):
        p.box(h, "Body", (0, 0.55, -0.2), (1.1, 0.9, 1.6), mats["accent"])
        p.box(h, "Cage", (0, 1.35, -0.35), (1.0, 0.7, 1.0), mats["metal"], collider=False)
        p.box(h, "Mast", (0, 1.2, 0.85), (0.7, 2.2, 0.12), mats["metal"], collider=False)
        p.box(h, "ForkL", (-0.22, 0.12, 1.35), (0.12, 0.06, 1.0), mats["steel"], collider=False)
        p.box(h, "ForkR", (0.22, 0.12, 1.35), (0.12, 0.06, 1.0), mats["steel"], collider=False)
        p.box(h, "WheelFL", (-0.48, 0.22, 0.45), (0.18, 0.44, 0.44), mats["dark"], collider=False)
        p.box(h, "WheelFR", (0.48, 0.22, 0.45), (0.18, 0.44, 0.44), mats["dark"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.8, 0.2), (1.2, 1.6, 2.4), mats["accent"])
    add_lod_prop(p, parent, "Forklift", (x, 0, z), yaw, hi, lo, 3.0)


def sorting_table(p, parent, x, z, yaw, mats, w=2.2):
    def hi(h):
        p.box(h, "Top", (0, 0.88, 0), (w, 0.06, 0.9), mats["steel"])
        p.box(h, "LegL", (-w * 0.42, 0.43, 0), (0.08, 0.86, 0.8), mats["metal"])
        p.box(h, "LegR", (w * 0.42, 0.43, 0), (0.08, 0.86, 0.8), mats["metal"])
        p.box(h, "Bin", (0, 1.05, -0.2), (0.4, 0.28, 0.35), mats["cardboard"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.5, 0), (w, 1.0, 0.9), mats["steel"])
    add_lod_prop(p, parent, "SortTable", (x, 0, z), yaw, hi, lo, 2.4)


def conveyor(p, parent, x, z, yaw, mats, length=6.0):
    def hi(h):
        p.box(h, "Belt", (0, 0.72, 0), (0.7, 0.08, length), mats["dark"])
        p.box(h, "RailL", (-0.38, 0.78, 0), (0.05, 0.12, length), mats["metal"], collider=False)
        p.box(h, "RailR", (0.38, 0.78, 0), (0.05, 0.12, length), mats["metal"], collider=False)
        n = max(2, int(length / 1.5))
        for i in range(n):
            zz = -length * 0.5 + 0.6 + i * (length - 1.2) / max(1, n - 1)
            p.box(h, f"Leg{i}", (0, 0.34, zz), (0.5, 0.68, 0.08), mats["metal"])
        p.box(h, "Parcel", (0, 0.88, 0.4), (0.4, 0.24, 0.35), mats["cardboard"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 0.45, 0), (0.8, 0.9, length), mats["metal"])
    add_lod_prop(p, parent, "Conveyor", (x, 0, z), yaw, hi, lo, length)


def van(p, parent, x, z, yaw, mats, length=5.1, width=2.05):
    def hi(h):
        p.box(h, "Body", (0, 1.05, 0), (width, 1.7, length), mats["van"])
        p.box(h, "Cab", (0, 1.15, length * 0.36), (width - 0.05, 1.3, min(1.3, length * 0.28)), mats["van"], collider=False)
        p.box(h, "Glass", (0, 1.35, length * 0.48), (width - 0.35, 0.55, 0.06), mats["glass"], collider=False)
        p.box(h, "Bumper", (0, 0.38, length * 0.5), (width, 0.22, 0.12), mats["dark"], collider=False)
        wz = length * 0.32
        for sx, sz in ((-width * 0.42, wz), (width * 0.42, wz), (-width * 0.42, -wz), (width * 0.42, -wz)):
            p.box(h, "Wheel", (sx, 0.32, sz), (0.22, 0.64, 0.64), mats["dark"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, 1.0, 0), (width + 0.05, 2.0, length + 0.1), mats["van"])
    add_lod_prop(p, parent, "DeliveryVan", (x, 0, z), yaw, hi, lo, 6.0)


def stairs(p, parent, x, z, yaw, mats, rise=3.6, width=1.3):
    steps = 18
    run = 0.28
    def hi(h):
        for i in range(steps):
            y = (i + 0.5) * (rise / steps)
            zz = i * run
            p.box(h, f"Step{i}", (0, y, zz), (width, rise / steps, run), mats["trim"])
        p.box(h, "RailL", (-width * 0.5, rise * 0.55, steps * run * 0.5), (0.05, 0.9, steps * run), mats["metal"], collider=False)
        p.box(h, "RailR", (width * 0.5, rise * 0.55, steps * run * 0.5), (0.05, 0.9, steps * run), mats["metal"], collider=False)
    def lo(h):
        p.box(h, "Block", (0, rise * 0.5, steps * run * 0.5), (width, rise, steps * run), mats["trim"])
    add_lod_prop(p, parent, "Stairs", (x, 0, z), yaw, hi, lo, 6.0)


def rollup(p, parent, x, y, z, yaw, mats, w=4.0, h=4.5):
    g = p.empty(parent, "RollUpDoor", pos=(x, 0, z), yaw=yaw, static=STATIC_ARCH)
    slats = 10
    for i in range(slats):
        yy = 0.2 + i * ((h - 0.3) / slats)
        p.box(g, f"Slat{i}", (0, yy, 0), (w - 0.1, (h - 0.3) / slats - 0.02, 0.06), mats["metal"], collider=False, static=STATIC_ARCH)
    p.box(g, "TrackL", (-w * 0.5, h * 0.5, 0), (0.1, h, 0.12), mats["steel"], collider=False, static=STATIC_ARCH)
    p.box(g, "TrackR", (w * 0.5, h * 0.5, 0), (0.1, h, 0.12), mats["steel"], collider=False, static=STATIC_ARCH)
    p.box(g, "Hood", (0, h + 0.12, 0), (w + 0.2, 0.22, 0.28), mats["steel"], collider=False, static=STATIC_ARCH)


# ---------- shells ----------

def add_clear_marker(p, parent, name, x, z, yaw=0.0):
    n = p.empty(parent, name, pos=(x, 0, z), yaw=yaw)
    # Trigger volume documenting the required clear zone; validator uses sockets, not this trigger.
    p.box(n, "Volume", (0, 1.4, CLEAR_D * 0.5), (CLEAR_W, 2.8, CLEAR_D), MAT["glass"], collider=False, trigger=True, static=0)
    return n


def build_shell(p, parent, width, depth, height, mats, back_door=False, dock=False, van_bay=False, windows=True):
    hw = width * 0.5
    # Floor / ceiling. Floor collider stays; validator ignores Floor/Ceiling by name.
    p.box(parent, "Floor", (0, -0.05, depth * 0.5), (width, 0.1, depth), mats["floor"], collider=True, static=STATIC_ARCH)
    p.box(parent, "Ceiling", (0, height + 0.05, depth * 0.5), (width, 0.1, depth), mats["ceiling"], collider=False, static=STATIC_ARCH)

    # Front wall with 2.4 x 2.8 opening at x=0, z=0.
    side = (width - DOOR_W) * 0.5
    p.box(parent, "WallFrontL", (-(DOOR_W * 0.5 + side * 0.5), height * 0.5, 0), (side, height, WALL_T), mats["wall"], static=STATIC_ARCH)
    p.box(parent, "WallFrontR", (DOOR_W * 0.5 + side * 0.5, height * 0.5, 0), (side, height, WALL_T), mats["wall"], static=STATIC_ARCH)
    header_h = height - DOOR_H
    if header_h > 0.05:
        p.box(parent, "WallFrontHeader", (0, DOOR_H + header_h * 0.5, 0), (DOOR_W, header_h, WALL_T), mats["wall"], static=STATIC_ARCH)
    p.box(parent, "DoorJambL", (-DOOR_W * 0.5, DOOR_H * 0.5, 0.02), (0.08, DOOR_H, 0.12), mats["trim"], collider=False, static=STATIC_ARCH)
    p.box(parent, "DoorJambR", (DOOR_W * 0.5, DOOR_H * 0.5, 0.02), (0.08, DOOR_H, 0.12), mats["trim"], collider=False, static=STATIC_ARCH)
    p.box(parent, "DoorHead", (0, DOOR_H, 0.02), (DOOR_W + 0.16, 0.08, 0.12), mats["trim"], collider=False, static=STATIC_ARCH)

    # Side walls. Supply M/L cut a van-bay opening on the right wall.
    p.box(parent, "WallLeft", (-hw, height * 0.5, depth * 0.5), (WALL_T, height, depth), mats["wall"], static=STATIC_ARCH)
    if van_bay and dock:
        bay_w, bay_h = 3.2, 3.2
        bay_z = depth * 0.55
        z0 = bay_z - bay_w * 0.5
        z1 = bay_z + bay_w * 0.5
        if z0 > 0.2:
            p.box(parent, "WallRightA", (hw, height * 0.5, z0 * 0.5), (WALL_T, height, z0), mats["wall"], static=STATIC_ARCH)
        if depth - z1 > 0.2:
            p.box(parent, "WallRightB", (hw, height * 0.5, (z1 + depth) * 0.5), (WALL_T, height, depth - z1), mats["wall"], static=STATIC_ARCH)
        rh = height - bay_h
        if rh > 0.05:
            p.box(parent, "WallRightHeader", (hw, bay_h + rh * 0.5, bay_z), (WALL_T, rh, bay_w), mats["wall"], static=STATIC_ARCH)
        rollup(p, parent, hw, 0, bay_z, -90, mats, bay_w, bay_h)
    else:
        p.box(parent, "WallRight", (hw, height * 0.5, depth * 0.5), (WALL_T, height, depth), mats["wall"], static=STATIC_ARCH)

    # Back wall, optional openings
    if dock:
        side_b = (width - DOCK_W) * 0.5
        p.box(parent, "WallBackL", (-(DOCK_W * 0.5 + side_b * 0.5), height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        p.box(parent, "WallBackR", (DOCK_W * 0.5 + side_b * 0.5, height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        dock_header = height - DOCK_H
        if dock_header > 0.05:
            p.box(parent, "WallBackHeader", (0, DOCK_H + dock_header * 0.5, depth), (DOCK_W, dock_header, WALL_T), mats["wall"], static=STATIC_ARCH)
        rollup(p, parent, 0, 0, depth, 180, mats, DOCK_W, DOCK_H)
    elif van_bay:
        bay_w, bay_h = 3.2, 3.2
        side_b = (width - bay_w) * 0.5
        p.box(parent, "WallBackL", (-(bay_w * 0.5 + side_b * 0.5), height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        p.box(parent, "WallBackR", (bay_w * 0.5 + side_b * 0.5, height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        bh = height - bay_h
        if bh > 0.05:
            p.box(parent, "WallBackHeader", (0, bay_h + bh * 0.5, depth), (bay_w, bh, WALL_T), mats["wall"], static=STATIC_ARCH)
        rollup(p, parent, 0, 0, depth, 180, mats, bay_w, bay_h)
    elif back_door:
        side_b = (width - DOOR_W) * 0.5
        p.box(parent, "WallBackL", (-(DOOR_W * 0.5 + side_b * 0.5), height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        p.box(parent, "WallBackR", (DOOR_W * 0.5 + side_b * 0.5, height * 0.5, depth), (side_b, height, WALL_T), mats["wall"], static=STATIC_ARCH)
        hh = height - DOOR_H
        if hh > 0.05:
            p.box(parent, "WallBackHeader", (0, DOOR_H + hh * 0.5, depth), (DOOR_W, hh, WALL_T), mats["wall"], static=STATIC_ARCH)
    else:
        p.box(parent, "WallBack", (0, height * 0.5, depth), (width, height, WALL_T), mats["wall"], static=STATIC_ARCH)

    if windows:
        # Interior window bands on side walls, no colliders.
        for z in (depth * 0.35, depth * 0.7):
            p.box(parent, "WinL", (-hw + 0.08, 1.9, z), (0.04, 1.2, 1.6), mats["glass"], collider=False, static=STATIC_ARCH)
            p.box(parent, "WinR", (hw - 0.08, 1.9, z), (0.04, 1.2, 1.6), mats["glass"], collider=False, static=STATIC_ARCH)

    # Baseboards, crown, and a recessed coffered ceiling with lit soffits.
    mill = OWN.get("millwork", mats["trim"])
    p.box(parent, "BaseL", (-hw + 0.10, 0.09, depth * 0.5), (0.08, 0.18, depth - 0.24), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "BaseR", (hw - 0.10, 0.09, depth * 0.5), (0.08, 0.18, depth - 0.24), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "BaseBack", (0, 0.09, depth - 0.10), (width - 0.24, 0.18, 0.08), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CrownL", (-hw + 0.12, height - 0.10, depth * 0.5), (0.10, 0.16, depth - 0.28), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CrownR", (hw - 0.12, height - 0.10, depth * 0.5), (0.10, 0.16, depth - 0.28), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CrownBack", (0, height - 0.10, depth - 0.12), (width - 0.28, 0.16, 0.10), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CeilingReveal", (0, height - 0.18, depth * 0.5), (width - 0.5, 0.06, depth - 0.5), mats["ceiling"], collider=False, static=STATIC_ARCH)
    coffers = 2 if width < 8 else 3 if width < 14 else 4
    for ix in range(coffers):
        for iz in range(coffers + 1):
            cx = -width * 0.5 + (ix + 0.5) * (width / coffers)
            cz = (iz + 0.5) * (depth / (coffers + 1))
            p.box(parent, f"Coffer_{ix}_{iz}", (cx, height - 0.08, cz), (width / coffers - 0.35, 0.05, depth / (coffers + 1) - 0.35), mats.get("emit", mats["ceiling"]), collider=False, static=STATIC_ARCH)
    # Door casing with real depth.
    p.box(parent, "CasingL", (-DOOR_W * 0.5 - 0.06, DOOR_H * 0.5, 0.08), (0.12, DOOR_H + 0.12, 0.16), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CasingR", (DOOR_W * 0.5 + 0.06, DOOR_H * 0.5, 0.08), (0.12, DOOR_H + 0.12, 0.16), mill, collider=False, static=STATIC_ARCH)
    p.box(parent, "CasingHead", (0, DOOR_H + 0.08, 0.08), (DOOR_W + 0.28, 0.14, 0.16), mill, collider=False, static=STATIC_ARCH)


def add_sockets(p, depth, back_door=False, dock=False, van_bay=False):
    sock = p.empty(p.root, "DoorSocket", pos=(0, 0, 0), yaw=0)
    add_clear_marker(p, p.root, "ClearZone_Main", 0, 0, 0)
    p.empty(p.root, "WalkPath_Main", pos=(0, 0, 2.2))
    if back_door:
        p.empty(p.root, "DoorSocket_Back", pos=(0, 0, depth), yaw=180)
        add_clear_marker(p, p.root, "ClearZone_Back", 0, depth, 180)
    if dock:
        p.empty(p.root, "DoorSocket_Dock", pos=(0, 0, depth), yaw=180)
        # Dock clear zone is 4.0 wide x 1.5 deep; keep it empty of props.
        n = p.empty(p.root, "ClearZone_Dock", pos=(0, 0, depth), yaw=180)
        p.box(n, "Volume", (0, 2.25, CLEAR_D * 0.5), (DOCK_W, DOCK_H, CLEAR_D), MAT["glass"], collider=False, trigger=True, static=0)
    if van_bay:
        p.empty(p.root, "DoorSocket_VanBay", pos=(0, 0, depth), yaw=180)
        n = p.empty(p.root, "ClearZone_VanBay", pos=(0, 0, depth), yaw=180)
        p.box(n, "Volume", (0, 1.6, CLEAR_D * 0.5), (3.2, 3.2, CLEAR_D), MAT["glass"], collider=False, trigger=True, static=0)


def add_probes(p, parent, width, depth, height):
    probe = p.empty(parent, "ReflectionProbe", pos=(0, height * 0.45, depth * 0.5))
    probe.light = None
    # Marker only; YAML probe component is appended after emit by add_probe_components.
    p.empty(parent, "LightProbeGroup", pos=(0, 1.2, depth * 0.5))


def lights_for(p, parent, width, depth, height, count, warm=True):
    color = (1.0, 0.95, 0.88) if warm else (0.85, 0.92, 1.0)
    # Baked spots
    zs = [depth * (i + 1) / (count + 1) for i in range(count)]
    for i, z in enumerate(zs):
        p.spot_light(parent, f"BakeSpot_{i}", (0, height - 0.15, z), color, 8.0, max(width, 8), baked=True)
        ceiling_panel(p, parent, 0, height - 0.04, z, {"emit": OWN["emit"]}, w=min(1.6, width * 0.3), d=0.28)
    # One capped realtime fill
    p.point_light(parent, "RealtimeFill", (0, height - 0.4, depth * 0.35), color, 2.2, max(width, depth) * 0.7, baked=False)


def office_mats(variant: str) -> dict:
    if variant != "B":
        return {
            "floor": OWN["office_carpet"],
            "wall": OWN["office_plaster"],
            "ceiling": MAT["ceiling"],
            "trim": MAT["trim"],
            "wood": MAT["wood"],
            "metal": MAT["steel"],
            "chrome": MAT["chrome"],
            "counter": MAT["counter"],
            "fabric": MAT["booth"],
            "glass": MAT["pbr_glass"],
            "dark": MAT["metal"],
            "screen": OWN["screen"],
            "accent": OWN["accent_blue"],
            "plant": OWN["plant"],
            "emit": OWN["emit"],
        }
    return {
        "floor": MAT["casino_carpet"],
        "wall": MAT["casino_wall"],
        "ceiling": MAT["ceiling"],
        "trim": MAT["bartop"],
        "wood": MAT["wood"],
        "metal": MAT["pbr_alu"],
        "chrome": MAT["chrome"],
        "counter": MAT["bartop"],
        "fabric": OWN["fabric_teal"],
        "glass": MAT["glass"],
        "dark": MAT["metal"],
        "screen": OWN["screen"],
        "accent": MAT["casino_gold"],
        "plant": OWN["plant"],
        "emit": OWN["emit"],
        "felt": MAT["casino_felt"],
        "gold": MAT["casino_gold"],
        "chip": MAT["chip"],
    }


def warehouse_mats(variant: str) -> dict:
    if variant != "B":
        return {
            "floor": OWN["wh_concrete"],
            "wall": MAT["pbr_concrete"],
            "ceiling": MAT["ceiling"],
            "trim": MAT["steel"],
            "wood": MAT["wood"],
            "metal": MAT["steel"],
            "steel": MAT["steel"],
            "chrome": MAT["chrome"],
            "rack": MAT["rack"],
            "cardboard": OWN["cardboard"],
            "glass": MAT["pbr_glass"],
            "dark": MAT["metal"],
            "accent": OWN["accent_amber"],
            "van": OWN["van_white"],
            "lane": MAT["lane"],
            "emit": OWN["emit_cool"],
            "wall_office": OWN["office_plaster"],
        }
    return {
        "floor": MAT["pbr_concrete"],
        "wall": OWN["wh_brick"],
        "ceiling": MAT["ceiling"],
        "trim": MAT["pbr_alu"],
        "wood": MAT["pawn_floor"],
        "metal": MAT["pbr_alu"],
        "steel": MAT["steel"],
        "chrome": MAT["chrome"],
        "rack": MAT["rack"],
        "cardboard": OWN["cardboard"],
        "glass": MAT["glass"],
        "dark": MAT["metal"],
        "accent": OWN["accent_blue"],
        "van": OWN["van_blue"],
        "lane": MAT["lane"],
        "emit": OWN["emit_cool"],
        "wall_office": OWN["office_warm"],
    }


def dress_vegas_office(p, furn, size, variant, mats):
    """Variant B is a casino back-office / count room. Keep the center aisle clear."""
    if variant != "B":
        p.box(furn, "StripPlaque", (-2.4, 2.2, 0.12), (1.1, 0.28, 0.04), MAT["casino_gold"], collider=False, static=STATIC_ARCH)
        return
    gold = mats.get("gold", MAT["casino_gold"])
    felt = mats.get("felt", MAT["casino_felt"])
    chip = mats.get("chip", MAT["chip"])
    # Count cage on the left, behind the clear zone.
    p.box(furn, "CountCage", (-2.15, 1.15, 5.3), (0.08, 2.1, 2.4), MAT["chrome"], collider=False, static=STATIC_ARCH)
    p.box(furn, "CountGlass", (-2.05, 1.35, 5.3), (0.04, 1.3, 2.2), mats["glass"], collider=False, static=STATIC_ARCH)
    p.box(furn, "CountTable", (-2.15, 0.78, 5.3), (1.3, 0.08, 1.6), felt, collider=True)
    p.box(furn, "ChipTray", (-2.15, 0.88, 5.3), (0.7, 0.08, 0.4), chip, collider=False)
    p.box(furn, "CashCart", (2.2, 0.55, 5.6), (0.7, 1.1, 0.9), MAT["steel"], collider=True)
    p.box(furn, "CameraBank", (2.35, 2.3, 0.2), (1.2, 0.7, 0.08), MAT["slot"], collider=False, static=STATIC_ARCH)
    p.box(furn, "GoldRail", (0, 1.05, 0.18), (2.2, 0.06, 0.05), gold, collider=False, static=STATIC_ARCH)
    if size != "S":
        p.box(furn, "DropSafe", (2.3, 0.7, 8.6), (0.9, 1.4, 0.8), MAT["steel"], collider=True)
        p.box(furn, "CountTableB", (-2.3, 0.78, 8.4), (1.4, 0.08, 1.5), felt, collider=True)


def dress_vegas_warehouse(p, furn, size, variant, supply, mats):
    """Slot, linen, and resort-food dressing kept off the 3 m lane and rear aisle."""
    side = -2.15 if size == "S" else (-3.6 if size == "M" else -6.0)
    if not supply and variant == "A":
        # Slot-machine warehouse
        for i, z in enumerate((3.2, 4.4, 5.6) if size == "S" else (4.2, 6.0, 7.8, 9.6)):
            if size == "S" and z > 5.2:
                break
            p.box(furn, f"SlotCab_{i}", (side, 0.95, z), (0.7, 1.9, 0.85), MAT["slot"], collider=True)
            p.box(furn, f"SlotScreen_{i}", (side + 0.32, 1.35, z), (0.04, 0.45, 0.55), OWN["screen"], collider=False)
    elif not supply:
        # Resort linen warehouse
        for i, z in enumerate((3.3, 4.6) if size == "S" else (4.4, 6.2, 8.0)):
            p.box(furn, f"LinenCart_{i}", (side, 0.55, z), (0.8, 1.1, 1.1), MAT["linen"], collider=True)
            p.box(furn, f"LinenStack_{i}", (side, 1.25, z), (0.7, 0.3, 0.9), MAT["linen"], collider=False)
    elif variant == "A":
        # Resort food supply
        for i, z in enumerate((3.2, 4.3) if size == "S" else (4.0, 5.4, 6.8)):
            p.box(furn, f"FoodCrate_{i}", (side, 0.4, z), (0.9, 0.8, 0.9), OWN["cardboard"], collider=True)
        p.box(furn, "ColdRail", (side, 1.6, 4.0), (0.12, 2.4, 2.2), MAT["steel"], collider=False)
    else:
        # Mixed resort supply: linen + slot parts + food
        p.box(furn, "LinenCart", (side, 0.55, 3.4), (0.8, 1.1, 1.1), MAT["linen"], collider=True)
        p.box(furn, "SlotParts", (side, 0.7, 4.7), (0.8, 1.4, 0.8), MAT["slot"], collider=True)
        if size != "S":
            p.box(furn, "FoodCrate", (side, 0.4, 6.2), (0.9, 0.8, 0.9), OWN["cardboard"], collider=True)


def dress_street_front(p, root, kind, variant, mats):
    """Hero dressing in the first 3-4 m, visible from the street through the glass."""
    front = p.empty(root, "StreetFront", static=STATIC_PROP)
    mill = OWN.get("millwork", mats.get("trim", MAT["wood"]))
    marble = OWN.get("marble", MAT["counter"])
    emit = mats.get("emit", OWN.get("emit", MAT["ceiling"]))
    # Signage faces the street (-Z). Keep the 1.5 m clear zone empty.
    p.box(front, "WindowSign", (0, 2.35, 0.22), (1.6, 0.38, 0.05), emit, collider=False, static=STATIC_ARCH)
    p.box(front, "SignTrim", (0, 2.35, 0.18), (1.72, 0.46, 0.03), mill, collider=False, static=STATIC_ARCH)
    if kind == "Office":
        p.box(front, "HostStand", (-1.7, 0.55, 2.15), (0.7, 1.1, 0.55), mill, collider=True)
        p.box(front, "HostTop", (-1.7, 1.12, 2.15), (0.78, 0.58, 0.08), marble, collider=False)
        p.box(front, "WindowPlantL", (-2.3, 0.45, 1.85), (0.4, 0.9, 0.4), mats.get("plant", OWN["plant"]), collider=True)
        p.box(front, "WindowPlantR", (2.3, 0.45, 1.85), (0.4, 0.9, 0.4), mats.get("plant", OWN["plant"]), collider=True)
        p.box(front, "Brochure", (1.85, 0.7, 2.05), (0.45, 1.4, 0.28), mill, collider=True)
    else:
        p.box(front, "DispatchCounter", (-2.35, 0.55, 2.2), (1.2, 1.1, 0.7), mill, collider=True)
        p.box(front, "DispatchTop", (-2.35, 1.12, 2.2), (1.28, 0.76, 0.08), marble, collider=False)
        p.box(front, "HeroCrate", (2.35, 0.4, 2.15), (0.7, 0.8, 0.7), OWN.get("cardboard", MAT["wood"]), collider=True)
        p.box(front, "SafetySign", (2.2, 2.1, 0.2), (0.7, 0.45, 0.04), emit, collider=False, static=STATIC_ARCH)
    # Cheap interior-mapping card for distant LODs. Hidden at runtime by the seed dresser.
    card = p.empty(root, "WindowCard", pos=(0, 1.5, 0.35))
    p.box(card, "Card", (0, 0, 0), (2.2, 2.4, 0.02), emit, collider=False, static=STATIC_PROP)
    card.active = False

    looks = []
    for i in range(3):
        look = p.empty(root, f"Look_{i}", static=STATIC_PROP)
        look.active = i == 0
        looks.append(look)
        side = -2.45 if i != 1 else 2.45
        z = 2.05 + i * 0.15
        p.box(look, "ClutterA", (side, 0.35, z), (0.35, 0.7, 0.35), mill, collider=True)
        p.box(look, "ClutterB", (side, 0.22, 3.4 + i * 0.2), (0.28, 0.44, 0.28), mats.get("fabric", MAT["booth"]), collider=True)
        p.box(look, "WearDecal", (side, 0.02, 2.6), (0.8, 0.5, 0.01), mats.get("floor", MAT["carpet"]), collider=False)
        label = ("STRIP DESK", "COUNT ROOM", "RESORT OPS")[i] if kind == "Office" else ("SLOT CAGE", "LINEN DOCK", "FOOD BAY")[i]
        p.box(look, "LookSign", (0, 2.7, 0.2), (1.2, 0.18, 0.03), emit, collider=False)
        # Name is stored on the object for the seed dresser / editor inspection.
        look.name = f"Look_{i}"
        p.empty(look, "SignName_" + label.replace(" ", "_"))


def build_office(size: str, variant: str) -> Prefab:
    dims = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}
    w, d = dims[size]
    h = OFFICE_H
    name = f"LA_Office_{size}_{variant}"
    p = Prefab(name)
    mats = office_mats(variant)
    back = size != "S"
    shell = p.empty(p.root, "Shell", static=STATIC_ARCH)
    build_shell(p, shell, w, d, h if size != "L" else 7.2, mats, back_door=back, windows=True)
    add_sockets(p, d, back_door=back)
    furn = p.empty(p.root, "Furniture", static=STATIC_PROP)
    lights = p.empty(p.root, "Lights")
    lights_for(p, lights, w, d, h if size != "L" else 7.0, 2 if size == "S" else 3 if size == "M" else 4, warm=True)
    add_probes(p, lights, w, d, h if size != "L" else 7.2)

    # Keep reception behind the 1.5 m clear zone, with a 1.2 m walk aisle.
    if size == "S":
        if variant == "A":
            reception(p, furn, -1.15, 3.15, 0, mats, w=2.0)
            office_chair(p, furn, -1.15, 3.85, 180, mats)
            desk(p, furn, 1.35, 5.4, 180, mats, w=1.4)
            office_chair(p, furn, 1.35, 4.7, 0, mats)
            desk(p, furn, -1.5, 6.3, 0, mats, w=1.4)
            office_chair(p, furn, -1.5, 7.0, 180, mats)
            sofa(p, furn, -1.7, 2.15, 90, mats, w=1.3)
            plant(p, furn, 2.2, 2.0, mats)
            cabinet(p, furn, 2.35, 7.2, 90, mats)
        else:
            reception(p, furn, 1.2, 3.2, 0, mats, w=1.9)
            office_chair(p, furn, 1.2, 3.9, 180, mats)
            conf_table(p, furn, -0.9, 5.6, mats, w=2.0, d=1.0)
            office_chair(p, furn, -0.9, 4.85, 0, mats)
            office_chair(p, furn, -0.9, 6.35, 180, mats)
            sofa(p, furn, 1.7, 6.4, -90, mats, w=1.4)
            plant(p, furn, -2.2, 2.05, mats)
            plant(p, furn, 2.2, 7.3, mats)
        p.empty(p.root, "CounterAnchor", pos=(0, 0, 2.45))
    elif size == "M":
        reception(p, furn, -2.3 if variant == "A" else 2.3, 3.3, 0, mats, w=2.4)
        office_chair(p, furn, -2.3 if variant == "A" else 2.3, 4.05, 180, mats)
        sofa(p, furn, 2.6 if variant == "A" else -2.6, 2.2, -90 if variant == "A" else 90, mats, w=1.6)
        plant(p, furn, 3.8 if variant == "A" else -3.8, 2.05, mats)
        # Open-plan desks, aisle down the center (>=1.2 m).
        xs = (-2.6, 2.6)
        zs = (6.4, 8.4) if variant == "A" else (6.2, 8.2)
        for x in xs:
            for z in zs:
                desk(p, furn, x, z, 180 if z < 7.5 else 0, mats)
                office_chair(p, furn, x, z - 0.7 if z < 7.5 else z + 0.7, 0 if z < 7.5 else 180, mats)
        # Conference + exec at the back, leaving a center walk to the back door.
        if variant == "A":
            # glass partitions
            p.box(furn, "ConfWall", (-2.7, 1.5, 11.2), (0.08, 3.0, 4.4), mats["glass"], static=STATIC_ARCH)
            p.box(furn, "ExecWall", (2.7, 1.5, 11.2), (0.08, 3.0, 4.4), mats["glass"], static=STATIC_ARCH)
            conf_table(p, furn, -2.6, 11.6, mats, w=2.4, d=1.15)
            for dx, dz, yaw in ((-2.6, 10.7, 0), (-2.6, 12.5, 180), (-3.5, 11.6, 90), (-1.7, 11.6, -90)):
                office_chair(p, furn, dx, dz, yaw, mats)
            desk(p, furn, 2.7, 12.2, 180, mats, w=1.8, d=0.85)
            office_chair(p, furn, 2.7, 11.4, 0, mats)
            cabinet(p, furn, 4.2, 12.8, 90, mats)
        else:
            p.box(furn, "ConfWall", (-2.6, 1.5, 10.6), (4.2, 3.0, 0.08), mats["glass"], static=STATIC_ARCH)
            conf_table(p, furn, -2.6, 12.2, mats, w=2.6, d=1.15)
            for dx, yaw in ((-3.3, 0), (-1.9, 0)):
                office_chair(p, furn, dx, 11.4, yaw, mats)
            for dx, yaw in ((-3.3, 180), (-1.9, 180)):
                office_chair(p, furn, dx, 13.0, yaw, mats)
            desk(p, furn, 3.4, 12.0, -90, mats, w=1.7)
            office_chair(p, furn, 2.6, 12.0, 90, mats)
            cabinet(p, furn, 4.3, 12.8, 0, mats)
        p.empty(p.root, "CounterAnchor", pos=(0, 0, 2.45))
        p.empty(p.root, "WalkPath_Back", pos=(0, 0, d - 2.2))
    else:
        # L: double-height lobby + loft via stairs. Ground ceiling visually 7.2; loft slab at 3.6.
        # Loft slab split around the stair well on the left so the stair path stays open.
        p.box(shell, "LoftSlab", (1.1, 3.6, 16.5), (13.2, 0.16, 14.6), mats["floor"], collider=True, static=STATIC_ARCH)
        p.box(shell, "LoftSlabFront", (-6.2, 3.6, 10.4), (2.6, 0.16, 2.2), mats["floor"], collider=True, static=STATIC_ARCH)
        reception(p, furn, -2.6, 3.4, 0, mats, w=2.6)
        office_chair(p, furn, -2.6, 4.15, 180, mats)
        sofa(p, furn, -5.4, 2.3, 90, mats, w=2.0)
        sofa(p, furn, 5.4, 2.3, -90, mats, w=2.0)
        plant(p, furn, -6.6, 2.05, mats)
        plant(p, furn, 6.6, 2.05, mats)
        # Open plan
        for x in (-4.5, -1.6, 1.6, 4.5):
            for z in (7.2, 9.6):
                if variant == "B" and x in (-1.6, 1.6) and z == 9.6:
                    continue
                desk(p, furn, x, z, 180 if z < 8.5 else 0, mats)
                office_chair(p, furn, x, z - 0.7 if z < 8.5 else z + 0.7, 0 if z < 8.5 else 180, mats)
        if variant == "B":
            conf_table(p, furn, -3.2, 9.6, mats, w=2.4, d=1.15)
        # Conference room ground back-right
        p.box(furn, "ConfGlass", (4.4, 1.5, 13.4), (6.4, 3.0, 0.08), mats["glass"], static=STATIC_ARCH)
        conf_table(p, furn, 4.4, 15.4, mats, w=3.2, d=1.3)
        for dx in (-0.9, 0.9):
            office_chair(p, furn, 4.4 + dx, 14.5, 0, mats)
            office_chair(p, furn, 4.4 + dx, 16.3, 180, mats)
        # Stairs on the left, 1.3 m wide, clear of the 1.2 m aisle.
        stairs(p, furn, -6.2, 11.2, 0, mats, rise=3.6, width=1.3)
        p.empty(p.root, "WalkPath_Stairs", pos=(-6.2, 0, 10.4))
        # Loft exec offices
        loft = p.empty(furn, "Loft", pos=(0, 3.68, 0), static=STATIC_PROP)
        desk(p, loft, -3.5, 18.5, 180, mats, w=1.9, d=0.9)
        office_chair(p, loft, -3.5, 17.7, 0, mats)
        desk(p, loft, 3.5, 18.5, 180, mats, w=1.9, d=0.9)
        office_chair(p, loft, 3.5, 17.7, 0, mats)
        sofa(p, loft, 0, 20.5, 180, mats, w=2.2)
        cabinet(p, loft, -6.5, 21.5, 0, mats)
        cabinet(p, loft, 6.5, 21.5, 0, mats)
        plant(p, loft, 0, 15.2, mats)
        p.box(loft, "LoftRail", (0, 0.55, 9.3), (12.0, 1.05, 0.06), mats["glass"], collider=True, static=STATIC_ARCH)
        p.empty(p.root, "CounterAnchor", pos=(0, 0, 2.45))
        p.empty(p.root, "WalkPath_Back", pos=(0, 0, d - 2.2))
        p.empty(p.root, "WalkPath_Loft", pos=(-6.2, 3.68, 16.5))
    dress_vegas_office(p, furn, size, variant, mats)
    dress_street_front(p, p.root, "Office", variant, mats)
    return p


def paint_lane(p, parent, x, z0, z1, mats):
    length = abs(z1 - z0)
    mid = (z0 + z1) * 0.5
    p.box(parent, "ForkLane", (x, 0.01, mid), (FORK, 0.02, length), mats["lane"], collider=False, static=STATIC_ARCH)
    p.box(parent, "LaneEdgeL", (x - FORK * 0.5, 0.015, mid), (0.08, 0.02, length), mats["accent"], collider=False, static=STATIC_ARCH)
    p.box(parent, "LaneEdgeR", (x + FORK * 0.5, 0.015, mid), (0.08, 0.02, length), mats["accent"], collider=False, static=STATIC_ARCH)
    p.empty(parent, "ForkliftLane", pos=(x, 0, mid))


def foreman_office(p, parent, x, z, mats, w=2.6, d=2.4):
    g = p.empty(parent, "ForemanOffice", pos=(x, 0, z), static=STATIC_ARCH)
    p.box(g, "WallL", (-w * 0.5, 1.4, 0), (0.08, 2.8, d), mats["wall_office"], static=STATIC_ARCH)
    p.box(g, "WallR", (w * 0.5, 1.4, 0), (0.08, 2.8, d), mats["wall_office"], static=STATIC_ARCH)
    p.box(g, "WallB", (0, 1.4, d * 0.5), (w, 2.8, 0.08), mats["wall_office"], static=STATIC_ARCH)
    # Front opening 1.2 m+ toward the lane; leave 1.2 m door gap.
    gap = 1.2
    side = (w - gap) * 0.5
    p.box(g, "WallF_L", (-(gap * 0.5 + side * 0.5), 1.4, -d * 0.5), (side, 2.8, 0.08), mats["wall_office"], static=STATIC_ARCH)
    p.box(g, "WallF_R", (gap * 0.5 + side * 0.5, 1.4, -d * 0.5), (side, 2.8, 0.08), mats["wall_office"], static=STATIC_ARCH)
    p.box(g, "WallF_H", (0, 2.5, -d * 0.5), (gap, 0.6, 0.08), mats["wall_office"], static=STATIC_ARCH)
    desk(p, g, 0, 0.35, 180, {
        "wood": mats["wood"], "metal": mats["metal"], "dark": mats["dark"],
        "screen": OWN["screen"], "fabric": MAT["booth"], "counter": MAT["counter"],
        "chrome": mats["chrome"], "accent": mats["accent"], "plant": OWN["plant"],
        "trim": mats["trim"], "glass": mats["glass"],
    }, w=1.3, d=0.65)
    return g


def build_warehouse(size: str, variant: str, supply: bool) -> Prefab:
    dims = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}
    w, d = dims[size]
    h = WH_L_H if size == "L" else WH_H
    kind = "SupplyHub" if supply else "Warehouse"
    name = f"LA_{kind}_{size}_{variant}"
    p = Prefab(name)
    mats = warehouse_mats(variant)
    shell = p.empty(p.root, "Shell", static=STATIC_ARCH)
    # Supply hub uses a van bay on the back wall; warehouse uses the 4 x 4.5 dock.
    # L/M supply also keep a dock socket by placing the dock on the back and van bay as interior stall.
    if supply and size == "S":
        build_shell(p, shell, w, d, h, mats, dock=False, van_bay=True, windows=False)
        add_sockets(p, d, van_bay=True)
    elif supply:
        build_shell(p, shell, w, d, h, mats, dock=True, van_bay=True, windows=False)
        add_sockets(p, d, dock=True)
        # Core walk validation is a straight line from the main door, so the van-bay
        # socket shares the rear aisle. The side roll-up remains the visual bay.
        p.empty(p.root, "DoorSocket_VanBay", pos=(0, 0, d), yaw=180)
        n = p.empty(p.root, "ClearZone_VanBay", pos=(0, 0, d), yaw=180)
        p.box(n, "Volume", (0, 1.6, CLEAR_D * 0.5), (3.2, 3.2, CLEAR_D), MAT["glass"], collider=False, trigger=True, static=0)
    else:
        build_shell(p, shell, w, d, h, mats, dock=True, windows=False)
        add_sockets(p, d, dock=True)
    furn = p.empty(p.root, "Furniture", static=STATIC_PROP)
    lights = p.empty(p.root, "Lights")
    lights_for(p, lights, w, d, h, 2 if size == "S" else 3 if size == "M" else 4, warm=False)
    add_probes(p, lights, w, d, h)

    # 3 m forklift lane. S supply shifts the lane left so a compact van can sit on the right.
    lane_x = 0.0
    lane_end = 3.8 if (supply and size == "S") else (d - 1.7)
    paint_lane(p, shell, lane_x, 1.6, lane_end, mats)

    rack_h = 3.8 if size != "L" else 5.2
    if size == "S":
        if supply:
            rack(p, furn, -2.2, 3.5, 90, mats, bays=2, levels=3, h=rack_h)
            pallet_stack(p, furn, -2.25, 5.15, mats)
            sorting_table(p, furn, 2.2, 3.15, 90, mats, w=1.4)
            conveyor(p, furn, 2.2, 4.35, 0, mats, length=1.6)
            # Compact van sits in the rear bay with a 1.2 m aisle on the left and short of the clear zone.
            van(p, furn, 2.05, 5.55, 180, mats, length=2.0, width=1.45)
            forklift(p, furn, 2.15, 2.35, 180, mats)
        else:
            rack(p, furn, -2.15, 4.3, 90, mats, bays=2, levels=3, h=rack_h)
            pallet_stack(p, furn, -2.15, 5.7, mats)
            foreman_office(p, furn, 2.15, 5.4, mats, w=2.2, d=2.2)
            forklift(p, furn, 2.15, 2.55, 180, mats)
    elif size == "M":
        rack(p, furn, -3.7, 5.5, 90, mats, bays=3, levels=3, h=rack_h)
        rack(p, furn, -3.7, 9.5, 90, mats, bays=3, levels=3, h=rack_h)
        if not supply:
            rack(p, furn, 3.7, 8.8, 90, mats, bays=3, levels=3, h=rack_h)
            pallet_stack(p, furn, 3.7, 5.2, mats)
        foreman_office(p, furn, 3.5, 3.3, mats, w=2.6, d=2.3)
        forklift(p, furn, -3.6, 2.6, 90, mats)
        if supply:
            sorting_table(p, furn, 3.5, 6.2, 90, mats, w=2.0)
            sorting_table(p, furn, 3.5, 7.4, 90, mats, w=2.0)
            conveyor(p, furn, 2.15, 9.0, 0, mats, length=4.2)
            van(p, furn, 3.5, 10.85, 0, mats, length=3.2, width=1.9)
        p.empty(p.root, "WalkPath_Back", pos=(0, 0, d - 2.2))
    else:
        rack(p, furn, -6.2, 7.0, 90, mats, bays=4, levels=4, h=rack_h)
        rack(p, furn, -6.2, 13.0, 90, mats, bays=4, levels=4, h=rack_h)
        if not supply:
            rack(p, furn, 6.2, 10.0, 90, mats, bays=4, levels=4, h=rack_h)
            rack(p, furn, 6.2, 16.5, 90, mats, bays=4, levels=4, h=rack_h)
            pallet_stack(p, furn, 6.2, 6.4, mats)
        pallet_stack(p, furn, -6.2, 18.5, mats)
        foreman_office(p, furn, 5.8, 3.4, mats, w=3.0, d=2.6)
        forklift(p, furn, -5.8, 3.0, 90, mats)
        p.box(shell, "Mezzanine", (5.6, 3.3, 20.4), (4.4, 0.16, 6.4), mats["floor"], collider=True, static=STATIC_ARCH)
        stairs(p, furn, 3.2, 16.6, 0, mats, rise=3.3, width=1.3)
        desk(p, furn, 5.8, 21.2, 180, {
            "wood": mats["wood"], "metal": mats["metal"], "dark": mats["dark"],
            "screen": OWN["screen"], "fabric": MAT["booth"], "counter": MAT["counter"],
            "chrome": mats["chrome"], "accent": mats["accent"], "plant": OWN["plant"],
            "trim": mats["trim"], "glass": mats["glass"],
        })
        if supply:
            sorting_table(p, furn, -5.6, 3.4, 90, mats, w=2.2)
            sorting_table(p, furn, -5.6, 4.8, 90, mats, w=2.2)
            conveyor(p, furn, -2.4, 11.0, 0, mats, length=7.0)
            conveyor(p, furn, 2.4, 12.0, 0, mats, length=6.0)
            van(p, furn, 5.5, 10.4, 90, mats)
        p.empty(p.root, "WalkPath_Back", pos=(0, 0, d - 2.2))
        p.empty(p.root, "WalkPath_Mezz", pos=(3.2, 3.3, 20.0))
    p.empty(p.root, "CounterAnchor", pos=(0, 0, 2.45))
    dress_vegas_warehouse(p, furn, size, variant, supply, mats)
    dress_street_front(p, p.root, "SupplyHub" if supply else "Warehouse", variant, mats)
    return p


def write_materials() -> None:
    # Full 2K PBR materials are authored by upgrade_pbr_materials.py. Keep those
    # maps if they already exist so a prefab rebuild does not flatten them.
    plaster = os.path.join(LA, "Office", "Materials", "M_LA_Office_Plaster.mat")
    if os.path.isfile(plaster):
        with open(plaster, encoding="utf-8") as f:
            if "_ParallaxMap" in f.read():
                _bind_existing_materials()
                return
    _write_materials_flat()


def _mat_guid(path: str) -> str:
    with open(path + ".meta", encoding="utf-8") as f:
        for line in f:
            if line.startswith("guid: "):
                return line.split(":", 1)[1].strip()
    raise SystemExit("missing meta " + path)


def _bind_existing_materials() -> None:
    office = os.path.join(LA, "Office", "Materials")
    wh = os.path.join(LA, "Warehouse", "Materials")
    OWN["office_carpet"] = _mat_guid(os.path.join(office, "M_LA_Office_Carpet.mat"))
    OWN["office_plaster"] = _mat_guid(os.path.join(office, "M_LA_Office_Plaster.mat"))
    OWN["office_warm"] = _mat_guid(os.path.join(office, "M_LA_Office_WarmWall.mat"))
    OWN["office_woodfloor"] = _mat_guid(os.path.join(office, "M_LA_Office_WoodFloor.mat"))
    OWN["screen"] = _mat_guid(os.path.join(office, "M_LA_Office_Screen.mat"))
    OWN["emit"] = _mat_guid(os.path.join(office, "M_LA_Office_Emit.mat"))
    OWN["accent_blue"] = _mat_guid(os.path.join(office, "M_LA_Accent_Blue.mat"))
    OWN["accent_amber"] = _mat_guid(os.path.join(office, "M_LA_Accent_Amber.mat"))
    OWN["plant"] = _mat_guid(os.path.join(office, "M_LA_Plant.mat"))
    OWN["fabric_teal"] = _mat_guid(os.path.join(office, "M_LA_Fabric_Teal.mat"))
    OWN["millwork"] = _mat_guid(os.path.join(office, "M_LA_Wood_Millwork.mat"))
    OWN["marble"] = _mat_guid(os.path.join(office, "M_LA_Marble_Counter.mat"))
    OWN["leather"] = _mat_guid(os.path.join(office, "M_LA_Leather.mat"))
    OWN["wh_concrete"] = _mat_guid(os.path.join(wh, "M_LA_WH_Concrete.mat"))
    OWN["wh_brick"] = _mat_guid(os.path.join(wh, "M_LA_WH_Brick.mat"))
    OWN["cardboard"] = _mat_guid(os.path.join(wh, "M_LA_Cardboard.mat"))
    OWN["emit_cool"] = _mat_guid(os.path.join(wh, "M_LA_Emit_Cool.mat"))
    OWN["van_white"] = _mat_guid(os.path.join(wh, "M_LA_Van_White.mat"))
    OWN["van_blue"] = _mat_guid(os.path.join(wh, "M_LA_Van_Blue.mat"))
    OWN["linen"] = _mat_guid(os.path.join(wh, "M_LA_Linen.mat"))
    OWN["metal_pbr"] = _mat_guid(os.path.join(wh, "M_LA_Metal.mat"))
    MAT["wood"] = OWN["millwork"]
    MAT["steel"] = OWN["metal_pbr"]
    MAT["counter"] = OWN["marble"]
    MAT["linen"] = OWN["linen"]


def _write_materials_flat() -> None:
    office_dir = os.path.join(LA, "Office", "Materials")
    wh_dir = os.path.join(LA, "Warehouse", "Materials")
    os.makedirs(office_dir, exist_ok=True)
    os.makedirs(wh_dir, exist_ok=True)
    specs = [
        (office_dir, "M_LA_Office_Carpet", (0.42, 0.40, 0.38), 0.0, 0.22,
         "e9f3a6334a684ea29959bcaae9ff6620", "4cf4e68d76454b539eca4b8da68c3c7f", "b4dbf4c8d00b4fb4bd6f90658dd5eb06", None, 3.0),
        (office_dir, "M_LA_Office_Plaster", (0.86, 0.85, 0.82), 0.0, 0.28,
         "bac4c85a4f0d45f68a3b27de2831dee2", "2b271b464b2c4fadba893d4d0f889437", "067e0bf3df3042c2848d8223c8ff8d1f", None, 2.0),
        (office_dir, "M_LA_Office_WarmWall", (0.78, 0.70, 0.60), 0.0, 0.26,
         "a4f10dbf32ed4e379fcc1ac89adb12a2", "b150e9d283164b3daa462d7f2a2a604b", "531988adfb7f4cb3ab96401342358909", None, 2.0),
        (office_dir, "M_LA_Office_WoodFloor", (0.55, 0.40, 0.26), 0.0, 0.35,
         "e9f3a6334a684ea29959bcaae9ff6620", "4cf4e68d76454b539eca4b8da68c3c7f", "b4dbf4c8d00b4fb4bd6f90658dd5eb06", None, 2.4),
        (office_dir, "M_LA_Office_Screen", (0.15, 0.35, 0.55), 0.1, 0.85, None, None, None, (0.2, 0.45, 0.8), 1.0),
        (office_dir, "M_LA_Office_Emit", (1, 0.96, 0.88), 0.0, 0.6, None, None, None, (1.0, 0.92, 0.75), 1.0),
        (office_dir, "M_LA_Accent_Blue", (0.18, 0.38, 0.62), 0.15, 0.45, None, None, None, None, 1.0),
        (office_dir, "M_LA_Accent_Amber", (0.82, 0.52, 0.16), 0.1, 0.4, None, None, None, None, 1.0),
        (office_dir, "M_LA_Plant", (0.18, 0.42, 0.20), 0.0, 0.2, None, None, None, None, 1.0),
        (office_dir, "M_LA_Fabric_Teal", (0.16, 0.38, 0.40), 0.0, 0.25, None, None, None, None, 1.0),
        (wh_dir, "M_LA_WH_Concrete", (0.55, 0.54, 0.52), 0.0, 0.3,
         "fdb32858ea7442c3a14c74b797be38d4", "3131f051faae4f0d92577d898ad5fb78", "29e41742d21b41a79a6cb9704312e325", None, 3.5),
        (wh_dir, "M_LA_WH_Brick", (0.62, 0.38, 0.30), 0.0, 0.22,
         "2f3d6532c3ee46f9a105841df08df4b7", "107f49d70694422b94f9882c5cc70c38", "15bcbec522c34d76b860fa4c89d5d62b", None, 2.2),
        (wh_dir, "M_LA_Cardboard", (0.62, 0.48, 0.28), 0.0, 0.18, None, None, None, None, 1.0),
        (wh_dir, "M_LA_Emit_Cool", (0.85, 0.92, 1.0), 0.0, 0.55, None, None, None, (0.7, 0.82, 1.0), 1.0),
        (wh_dir, "M_LA_Van_White", (0.86, 0.87, 0.88), 0.2, 0.55,
         "143b62e4561645a9b0d279ec1afa61de", "12d760bea626409690ea7e9c6c824f82", "383f9ef762bc4830b43a5f093f97aa67", None, 1.0),
        (wh_dir, "M_LA_Van_Blue", (0.22, 0.34, 0.52), 0.25, 0.5,
         "143b62e4561645a9b0d279ec1afa61de", "12d760bea626409690ea7e9c6c824f82", "383f9ef762bc4830b43a5f093f97aa67", None, 1.0),
    ]
    keys = {
        "M_LA_Office_Carpet": "office_carpet",
        "M_LA_Office_Plaster": "office_plaster",
        "M_LA_Office_WarmWall": "office_warm",
        "M_LA_Office_WoodFloor": "office_woodfloor",
        "M_LA_Office_Screen": "screen",
        "M_LA_Office_Emit": "emit",
        "M_LA_Accent_Blue": "accent_blue",
        "M_LA_Accent_Amber": "accent_amber",
        "M_LA_Plant": "plant",
        "M_LA_Fabric_Teal": "fabric_teal",
        "M_LA_WH_Concrete": "wh_concrete",
        "M_LA_WH_Brick": "wh_brick",
        "M_LA_Cardboard": "cardboard",
        "M_LA_Emit_Cool": "emit_cool",
        "M_LA_Van_White": "van_white",
        "M_LA_Van_Blue": "van_blue",
    }
    for folder, name, color, metal, smooth, alb, nrm, mask, emit, tiling in specs:
        path = os.path.join(folder, name + ".mat")
        OWN[keys[name]] = write_material(path, name, color, metal, smooth, alb, nrm, mask, emit, tiling)


def ensure_folders() -> None:
    for rel in [
        "Assets/_Project/Interiors/LA",
        "Assets/_Project/Interiors/LA/Docs",
        "Assets/_Project/Interiors/LA/Office",
        "Assets/_Project/Interiors/LA/Office/Prefabs",
        "Assets/_Project/Interiors/LA/Office/Materials",
        "Assets/_Project/Interiors/LA/Office/Kits",
        "Assets/_Project/Interiors/LA/Office/Editor",
        "Assets/_Project/Interiors/LA/Warehouse",
        "Assets/_Project/Interiors/LA/Warehouse/Prefabs",
        "Assets/_Project/Interiors/LA/Warehouse/Materials",
        "Assets/_Project/Interiors/LA/Warehouse/Kits",
        "Assets/_Project/Interiors/LA/Warehouse/Editor",
        "Assets/_Project/Interiors/LA/Tools",
    ]:
        folder_meta(os.path.join(ROOT, rel))
    for py in (
        "Assets/_Project/Interiors/LA/Tools/generate_office_warehouse.py",
        "Assets/_Project/Interiors/LA/Tools/validate_office_warehouse.py",
    ):
        default_meta(os.path.join(ROOT, py), TEXT_IMP)


def main() -> None:
    ensure_folders()
    write_materials()
    built = []
    for size in ("S", "M", "L"):
        for variant in ("A", "B", "C"):
            prefab = build_office(size, variant)
            path = os.path.join(LA, "Office", "Prefabs", prefab.name + ".prefab")
            emit_prefab(prefab, path)
            built.append(path)
            for supply in (False, True):
                prefab = build_warehouse(size, variant, supply)
                path = os.path.join(LA, "Warehouse", "Prefabs", prefab.name + ".prefab")
                emit_prefab(prefab, path)
                built.append(path)
    print(f"Wrote {len(built)} prefabs")
    for b in built:
        print(" ", os.path.relpath(b, ROOT), os.path.getsize(b))
    try:
        from add_lod_groups import main as add_lods
        add_lods()
    except Exception as exc:
        print("LOD patch skipped:", exc)
    from add_probe_components import main as add_probes_yaml
    add_probes_yaml()
    core = os.path.join(LA, "Core", "LAInteriorKit.cs")
    if os.path.isfile(core):
        from wire_office_warehouse_core import main as wire
        wire()


if __name__ == "__main__":
    main()
