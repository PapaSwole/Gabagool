#!/usr/bin/env python3
"""Generate Vegas-valley home interior kits under Interiors/LA/Homes."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
LA = ROOT / "Assets/_Project/Interiors/LA"
HOMES = LA / "Homes"
CORE = LA / "Core"

CUBE = "{fileID: 10202, guid: 0000000000000000e000000000000000, type: 0}"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"
STATIC = 127
CEILING = 3.6
DOOR_W = 2.4
DOOR_H = 2.8
WALL_T = 0.16

FBX = {
    "chair": "e074ceecb6ebf426c178be18f6256638",
    "table": "22d970df327a5a8f5ddc3ba876e782a2",
    "cabinet": "1f90c120e36ea8d2545165506eb42068",
    "cabinet2": "09a719fa5a71e59d5bfedf0c4c040093",
    "bookshelf": "8f9840a672fc9c306be9f3338317cd06",
    "light": "86fd7e19988eff0d52f0a20eee0cb93c",
    "window": "10c62d0ea14bb879ae4e5cfc5df082ac",
}
FBX_TR = -8679921383154817045
FBX_GO = 919132149155446097

REUSE = {
    "ceiling": "b2681d24ea6ec8a478493d1f167da73d",
    "stucco_sand": "746f542622c3338df5186db7116a2f87",
    "stucco_cream": "da9b72f71c1187b58190a1bebca5c463",
    "stucco_white": "4f10be5d4c7899fc012f29c8a5361840",
    "concrete": "d6aca95499b87df9fc4f09ea1faa517e",
    "glass": "ec177210c13c2a9c10d3d00f6d26b745",
}

SIZES = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}

STYLES = {
    "StuccoRanch": {
        "wall": "stucco_sand", "floor": "floor_tile", "trim": "trim_cream",
        "accent": "fabric_sand", "counter": "counter_laminate",
        "lease": {"S": 68, "M": 108, "L": 165}, "buy": {"S": 18000, "M": 31000, "L": 52000},
        "loft": False, "pool": False, "stair": False,
    },
    "SummerlinTwoStory": {
        "wall": "stucco_cream", "floor": "floor_oak", "trim": "trim_white",
        "accent": "fabric_sage", "counter": "counter_quartz",
        "lease": {"S": 112, "M": 178, "L": 275}, "buy": {"S": 29000, "M": 54000, "L": 92000},
        "loft": True, "pool": False, "stair": True,
    },
    "StripCondo": {
        "wall": "wall_condo", "floor": "floor_condo", "trim": "trim_chrome",
        "accent": "fabric_slate", "counter": "counter_stone",
        "lease": {"S": 145, "M": 230, "L": 360}, "buy": {"S": 38000, "M": 72000, "L": 128000},
        "loft": False, "pool": False, "stair": False,
    },
    "DesertModern": {
        "wall": "wall_desert", "floor": "concrete", "trim": "trim_black",
        "accent": "fabric_rust", "counter": "counter_stone",
        "lease": {"S": 175, "M": 310, "L": 540}, "buy": {"S": 50000, "M": 102000, "L": 198000},
        "loft": True, "pool": False, "stair": False,
    },
    "SpanishTrailEstate": {
        "wall": "wall_estate", "floor": "floor_terra", "trim": "trim_bronze",
        "accent": "fabric_wine", "counter": "counter_marble",
        "lease": {"S": 240, "M": 470, "L": 980}, "buy": {"S": 74000, "M": 156000, "L": 340000},
        "loft": True, "pool": True, "stair": True,
    },
}

MAT_SPECS = {
    "floor_tile": ((0.78, 0.70, 0.58), 0.36, 0.0),
    "floor_oak": ((0.52, 0.36, 0.22), 0.38, 0.0),
    "floor_condo": ((0.42, 0.40, 0.38), 0.48, 0.02),
    "floor_terra": ((0.70, 0.40, 0.26), 0.34, 0.0),
    "wall_condo": ((0.86, 0.87, 0.88), 0.26, 0.0),
    "wall_desert": ((0.74, 0.66, 0.54), 0.28, 0.0),
    "wall_estate": ((0.90, 0.82, 0.68), 0.30, 0.0),
    "trim_cream": ((0.90, 0.84, 0.72), 0.42, 0.0),
    "trim_white": ((0.94, 0.94, 0.92), 0.45, 0.0),
    "trim_chrome": ((0.72, 0.74, 0.76), 0.78, 0.7),
    "trim_black": ((0.08, 0.08, 0.09), 0.55, 0.12),
    "trim_bronze": ((0.55, 0.38, 0.22), 0.62, 0.55),
    "fabric_sand": ((0.62, 0.52, 0.40), 0.16, 0.0),
    "fabric_sage": ((0.42, 0.48, 0.38), 0.16, 0.0),
    "fabric_slate": ((0.28, 0.32, 0.38), 0.18, 0.0),
    "fabric_rust": ((0.55, 0.30, 0.20), 0.16, 0.0),
    "fabric_wine": ((0.38, 0.16, 0.18), 0.18, 0.0),
    "counter_laminate": ((0.82, 0.78, 0.70), 0.40, 0.0),
    "counter_quartz": ((0.88, 0.86, 0.82), 0.58, 0.02),
    "counter_stone": ((0.50, 0.50, 0.52), 0.56, 0.04),
    "counter_marble": ((0.90, 0.88, 0.84), 0.70, 0.04),
    "linen": ((0.86, 0.84, 0.80), 0.20, 0.0),
    "bath": ((0.92, 0.93, 0.94), 0.55, 0.0),
    "appliance": ((0.74, 0.76, 0.78), 0.62, 0.55),
    "pool": ((0.14, 0.42, 0.55), 0.88, 0.04),
    "deck": ((0.66, 0.56, 0.40), 0.30, 0.0),
}

SCRIPT = {"door": "", "hook": "", "kit": ""}
MATS = {}


def guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-la-homes:{rel}".encode()).hexdigest()


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    text = f"{v:.5f}".rstrip("0").rstrip(".")
    return text if text != "-0" else "0"


def yaw_quat(yaw: float):
    half = math.radians(yaw) * 0.5
    return 0.0, math.sin(half), 0.0, math.cos(half)


def write_meta(path: Path, kind: str) -> str:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    guid = guid_for(rel)
    meta = Path(str(path) + ".meta")
    if meta.exists():
        for line in meta.read_text().splitlines():
            if line.startswith("guid:"):
                return line.split()[1]
    if kind == "folder":
        body = (
            "fileFormatVersion: 2\n" f"guid: {guid}\n" "folderAsset: yes\n"
            "DefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "prefab":
        body = (
            "fileFormatVersion: 2\n" f"guid: {guid}\n"
            "PrefabImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "cs":
        body = (
            "fileFormatVersion: 2\n" f"guid: {guid}\n"
            "MonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n"
            "  executionOrder: 0\n  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind in ("mat", "asset"):
        main = 2100000 if kind == "mat" else 11400000
        body = (
            "fileFormatVersion: 2\n" f"guid: {guid}\n"
            "NativeFormatImporter:\n  externalObjects: {}\n"
            f"  mainObjectFileID: {main}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    else:
        body = (
            "fileFormatVersion: 2\n" f"guid: {guid}\n"
            "TextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    meta.write_text(body)
    return guid


def ensure_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    write_meta(path, "folder")


def material_yaml(name, color, smooth, metal) -> str:
    r, g, b = color
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  m_Shader: {{fileID: 4800000, guid: {URP_LIT}, type: 3}}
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
    m_Ints: []
    m_Floats:
    - _Metallic: {fmt(metal)}
    - _Smoothness: {fmt(smooth)}
    m_Colors:
    - _BaseColor: {{r: {fmt(r)}, g: {fmt(g)}, b: {fmt(b)}, a: 1}}
    - _Color: {{r: {fmt(r)}, g: {fmt(g)}, b: {fmt(b)}, a: 1}}
  m_BuildTextureStacks: []
"""


class Prefab:
    def __init__(self):
        self.n = 100000
        self.nodes = {}
        self.order = []
        self.raw = []

    def nid(self) -> int:
        self.n += 1
        return self.n

    def empty(self, name, parent, pos=(0, 0, 0), yaw=0.0, comps=None):
        go, tr = self.nid(), self.nid()
        self.nodes[name] = {
            "go": go, "tr": tr, "parent": parent, "children": [],
            "pos": pos, "yaw": yaw, "scale": (1, 1, 1),
            "comps": [tr] + (comps or []), "kind": "empty",
        }
        if parent:
            self.nodes[parent]["children"].append(tr)
        self.order.append(name)
        return name

    def box(self, name, parent, pos, scale, mat, collider=True):
        go, tr, mf, mr = self.nid(), self.nid(), self.nid(), self.nid()
        comps = [tr, mf, mr]
        bc = self.nid() if collider else None
        if bc:
            comps.append(bc)
        self.nodes[name] = {
            "go": go, "tr": tr, "parent": parent, "children": [],
            "pos": pos, "yaw": 0.0, "scale": scale, "comps": comps,
            "kind": "box", "mf": mf, "mr": mr, "bc": bc, "mat": mat,
        }
        self.nodes[parent]["children"].append(tr)
        self.order.append(name)
        return name

    def lod_prop(self, name, parent, pos, scale, mat):
        self.empty(name, parent, pos)
        lod = self.nid()
        self.nodes[name]["lod"] = lod
        self.nodes[name]["comps"].append(lod)
        self.box(name + "_LOD0", name, (0, 0, 0), scale, mat, True)
        self.box(name + "_LOD1", name, (0, 0, 0), (scale[0] * 0.9, scale[1] * 0.9, scale[2] * 0.9), mat, False)
        self.nodes[name]["lod_r"] = (self.nodes[name + "_LOD0"]["mr"], self.nodes[name + "_LOD1"]["mr"], max(scale))

    def light(self, name, parent, pos, intensity, range_, shadows=False):
        go, tr, light = self.nid(), self.nid(), self.nid()
        self.nodes[name] = {
            "go": go, "tr": tr, "parent": parent, "children": [],
            "pos": pos, "yaw": 0.0, "scale": (1, 1, 1),
            "comps": [tr, light], "kind": "light", "light": light,
            "intensity": intensity, "range": range_, "shadows": shadows,
        }
        self.nodes[parent]["children"].append(tr)
        self.order.append(name)

    def fbx(self, name, key, parent, pos, yaw=0.0):
        inst, stripped = self.nid(), self.nid()
        self.raw.append((name, key, parent, pos, yaw, inst, stripped))
        self.nodes[parent]["children"].append(stripped)

    def dump(self, hook, sockets) -> str:
        parts = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
        for name in self.order:
            node = self.nodes[name]
            parts.append(self._go(node["go"], node["comps"], name))
            parent_tr = 0 if node["parent"] is None else self.nodes[node["parent"]]["tr"]
            parts.append(self._tr(node, parent_tr))
            if node["kind"] == "box":
                parts.append(self._mf(node))
                parts.append(self._mr(node))
                if node["bc"]:
                    parts.append(self._bc(node))
            if node["kind"] == "light":
                parts.append(self._light(node))
            if node.get("lod"):
                parts.append(self._lod(node))
            if name in sockets:
                parts.append(self._socket(node, sockets[name]))
        for item in self.raw:
            parts.append(self._fbx(item))
        parts.append(self._hook(hook))
        return "".join(parts)

    def _go(self, go, comps, name):
        lines = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
        return (
            f"--- !u!1 &{go}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n"
            f"  m_Component:\n{lines}\n  m_Layer: 0\n  m_Name: {name}\n  m_TagString: Untagged\n"
            f"  m_Icon: {{fileID: 0}}\n  m_NavMeshLayer: 0\n  m_StaticEditorFlags: {STATIC}\n  m_IsActive: 1\n"
        )

    def _tr(self, node, parent):
        qx, qy, qz, qw = yaw_quat(node["yaw"])
        kids = node["children"]
        child = "  m_Children: []\n" if not kids else "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in kids) + "\n"
        sx, sy, sz = node["scale"]
        px, py, pz = node["pos"]
        return (
            f"--- !u!4 &{node['tr']}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  serializedVersion: 2\n"
            f"  m_LocalRotation: {{x: {fmt(qx)}, y: {fmt(qy)}, z: {fmt(qz)}, w: {fmt(qw)}}}\n"
            f"  m_LocalPosition: {{x: {fmt(px)}, y: {fmt(py)}, z: {fmt(pz)}}}\n"
            f"  m_LocalScale: {{x: {fmt(sx)}, y: {fmt(sy)}, z: {fmt(sz)}}}\n"
            "  m_ConstrainProportionsScale: 0\n"
            f"{child}  m_Father: {{fileID: {parent}}}\n"
            f"  m_LocalEulerAnglesHint: {{x: 0, y: {fmt(node['yaw'])}, z: 0}}\n"
        )

    def _mf(self, node):
        return (
            f"--- !u!33 &{node['mf']}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            f"  m_Mesh: {CUBE}\n"
        )

    def _mr(self, node):
        return (
            f"--- !u!23 &{node['mr']}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n"
            "  m_RenderingLayerMask: 1\n  m_Materials:\n"
            f"  - {{fileID: 2100000, guid: {node['mat']}, type: 2}}\n"
            "  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n"
        )

    def _bc(self, node):
        return (
            f"--- !u!65 &{node['bc']}\nBoxCollider:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Material: {fileID: 0}\n  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            "  m_ExcludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n  m_LayerOverridePriority: 0\n"
            "  m_IsTrigger: 0\n  m_ProvidesContacts: 0\n  m_Enabled: 1\n  serializedVersion: 3\n"
            "  m_Size: {x: 1, y: 1, z: 1}\n  m_Center: {x: 0, y: 0, z: 0}\n"
        )

    def _light(self, node):
        shadows = 2 if node["shadows"] else 0
        mapping = 4 if node["shadows"] else 2
        return (
            f"--- !u!108 &{node['light']}\nLight:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n  serializedVersion: 11\n  m_Type: 2\n"
            "  m_Color: {r: 1, g: 0.94, b: 0.84, a: 1}\n"
            f"  m_Intensity: {fmt(node['intensity'])}\n  m_Range: {fmt(node['range'])}\n"
            "  m_SpotAngle: 30\n  m_InnerSpotAngle: 21.8\n  m_CookieSize: 10\n"
            f"  m_Shadows:\n    m_Type: {shadows}\n    m_Resolution: -1\n    m_CustomResolution: -1\n    m_Strength: 0.75\n"
            "    m_Bias: 0.05\n    m_NormalBias: 0.4\n    m_NearPlane: 0.2\n    m_UseCullingMatrixOverride: 0\n"
            "  m_Cookie: {fileID: 0}\n  m_DrawHalo: 0\n  m_Flare: {fileID: 0}\n  m_RenderMode: 0\n"
            "  m_CullingMask:\n    serializedVersion: 2\n    m_Bits: 4294967295\n"
            f"  m_RenderingLayerMask: 1\n  m_Lightmapping: {mapping}\n  m_LightShadowCasterMode: 0\n"
        )

    def _lod(self, node):
        r0, r1, size = node["lod_r"]
        return (
            f"--- !u!205 &{node['lod']}\nLODGroup:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  serializedVersion: 2\n  m_LocalReferencePoint: {x: 0, y: 0, z: 0}\n"
            f"  m_Size: {fmt(size)}\n  m_FadeMode: 0\n  m_AnimateCrossFading: 0\n  m_LastLODIsBillboard: 0\n  m_LODs:\n"
            "  - screenRelativeHeight: 0.18\n    fadeTransitionWidth: 0\n    renderers:\n"
            f"    - renderer: {{fileID: {r0}}}\n"
            "  - screenRelativeHeight: 0.04\n    fadeTransitionWidth: 0\n    renderers:\n"
            f"    - renderer: {{fileID: {r1}}}\n  m_Enabled: 1\n"
        )

    def _socket(self, node, spec):
        return (
            f"--- !u!114 &{spec['id']}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['door']}, type: 3}}\n  m_Name: \n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorDoorSocket\n"
            "  openingSize: {x: 2.4, y: 2.8}\n"
            f"  isMainEntrance: {1 if spec['main'] else 0}\n"
        )

    def _hook(self, hook):
        root = self.nodes["Root"]
        return (
            f"--- !u!114 &{hook['id']}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {root['go']}}}\n"
            "  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['hook']}, type: 3}}\n  m_Name: \n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorOwnershipHook\n"
            f"  businessId: {hook['business']}\n  category: {hook['category']}\n"
            f"  leasePerDay: {hook['lease']}\n  purchasePrice: {hook['price']}\n"
            "  leasable: 1\n  purchasable: 1\n"
        )

    def _fbx(self, item):
        name, key, parent, pos, yaw, inst, stripped = item
        guid = FBX[key]
        qx, qy, qz, qw = yaw_quat(yaw)
        parent_tr = self.nodes[parent]["tr"]
        mods = [
            (FBX_TR, "m_LocalPosition.x", pos[0]),
            (FBX_TR, "m_LocalPosition.y", pos[1]),
            (FBX_TR, "m_LocalPosition.z", pos[2]),
            (FBX_TR, "m_LocalRotation.x", qx),
            (FBX_TR, "m_LocalRotation.y", qy),
            (FBX_TR, "m_LocalRotation.z", qz),
            (FBX_TR, "m_LocalRotation.w", qw),
            (FBX_GO, "m_Name", name),
        ]
        lines = [
            f"--- !u!1001 &{inst}\nPrefabInstance:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Modification:\n"
            f"    serializedVersion: 3\n    m_TransformParent: {{fileID: {parent_tr}}}\n    m_Modifications:\n"
        ]
        for fid, prop, val in mods:
            value = val if isinstance(val, str) else fmt(float(val))
            lines.append(
                f"    - target: {{fileID: {fid}, guid: {guid}, type: 3}}\n"
                f"      propertyPath: {prop}\n      value: {value}\n      objectReference: {{fileID: 0}}\n"
            )
        lines.append(
            "    m_RemovedComponents: []\n    m_RemovedGameObjects: []\n    m_AddedGameObjects: []\n    m_AddedComponents: []\n"
            f"  m_SourcePrefab: {{fileID: 100100000, guid: {guid}, type: 3}}\n"
            f"--- !u!4 &{stripped} stripped\nTransform:\n"
            f"  m_CorrespondingSourceObject: {{fileID: {FBX_TR}, guid: {guid}, type: 3}}\n"
            f"  m_PrefabInstance: {{fileID: {inst}}}\n  m_PrefabAsset: {{fileID: 0}}\n"
        )
        return "".join(lines)


def script_guid(path: Path) -> str:
    for line in path.read_text().splitlines():
        if line.startswith("guid:"):
            return line.split()[1]
    raise SystemExit(f"no guid in {path}")


def home_category() -> int:
    text = (CORE / "LAInteriorCategory.cs").read_text()
    body = text.split("{", 1)[1].split("}", 1)[0]
    names = [raw.strip().split("=")[0].strip() for raw in body.split(",") if raw.strip()]
    if "Home" not in names:
        raise SystemExit("LAInteriorCategory.Home missing")
    return names.index("Home")


def add_socket(p, name, pos, yaw, main):
    sid = p.nid()
    p.empty(name, "Root", pos, yaw, comps=[sid])
    return sid


def shell(p, style, size, back, loft):
    w, d = SIZES[size]
    hw = w * 0.5
    wall, floor, trim = MATS[style["wall"]], MATS[style["floor"]], MATS[style["trim"]]
    ceil = 7.2 if loft and size == "L" else CEILING
    p.box("Floor", "Root", (0, -0.05, d * 0.5), (w, 0.1, d), floor, True)
    p.box("Ceiling", "Root", (0, ceil + 0.05, d * 0.5), (w, 0.1, d), REUSE["ceiling"], False)
    side = (w - DOOR_W) * 0.5
    p.box("Wall_Front_L", "Root", (-(1.2 + side * 0.5), CEILING * 0.5, 0), (side, CEILING, WALL_T), wall)
    p.box("Wall_Front_R", "Root", (1.2 + side * 0.5, CEILING * 0.5, 0), (side, CEILING, WALL_T), wall)
    header_h = CEILING - DOOR_H
    p.box("Wall_Front_Header", "Root", (0, DOOR_H + header_h * 0.5, 0), (DOOR_W, header_h, WALL_T), wall)
    p.box("Wall_Left", "Root", (-hw, ceil * 0.5, d * 0.5), (WALL_T, ceil, d), wall)
    p.box("Wall_Right", "Root", (hw, ceil * 0.5, d * 0.5), (WALL_T, ceil, d), wall)
    if back:
        p.box("Wall_Back_L", "Root", (-(1.2 + side * 0.5), CEILING * 0.5, d), (side, CEILING, WALL_T), wall)
        p.box("Wall_Back_R", "Root", (1.2 + side * 0.5, CEILING * 0.5, d), (side, CEILING, WALL_T), wall)
        p.box("Wall_Back_Header", "Root", (0, DOOR_H + header_h * 0.5, d), (DOOR_W, header_h, WALL_T), wall)
    else:
        p.box("Wall_Back", "Root", (0, CEILING * 0.5, d), (w, CEILING, WALL_T), wall)
    p.box("Trim_Door_L", "Root", (-1.24, 1.4, 0.04), (0.06, 2.8, 0.06), trim, False)
    p.box("Trim_Door_R", "Root", (1.24, 1.4, 0.04), (0.06, 2.8, 0.06), trim, False)
    p.fbx("Window_L", "window", "Root", (-hw + 0.1, 1.15, d * 0.4), 90)
    p.fbx("Window_R", "window", "Root", (hw - 0.1, 1.15, d * 0.55), -90)
    if style["stair"] and size != "S":
        p.box("Stair_Visual", "Root", (hw - 0.7, 1.2, d * 0.42), (0.9, 2.4, 2.2), trim, False)


def gap_wall_x(p, name, x0, x1, z, wall):
    gap = 0.8
    left_w = (-gap) - x0
    right_w = x1 - gap
    if left_w > 0.05:
        p.box(name + "_L", "Root", (x0 + left_w * 0.5, CEILING * 0.5, z), (left_w, CEILING, 0.12), wall)
    if right_w > 0.05:
        p.box(name + "_R", "Root", (gap + right_w * 0.5, CEILING * 0.5, z), (right_w, CEILING, 0.12), wall)
    header_h = CEILING - 2.3
    p.box(name + "_H", "Root", (0, 2.3 + header_h * 0.5, z), (1.6, header_h, 0.12), wall)


def furnish(p, style, size, variant):
    accent, counter = MATS[style["accent"]], MATS[style["counter"]]
    linen, bath, wall = MATS["linen"], MATS["bath"], MATS[style["wall"]]
    if size == "S":
        p.lod_prop("KitchenCounter", "Root", (2.15, 0.45, 3.3), (0.7, 0.9, 2.0), counter)
        p.fbx("Cab", "cabinet", "Root", (2.45, 0, 2.4), -90)
        p.lod_prop("Fridge", "Root", (2.35, 0.9, 4.7), (0.65, 1.8, 0.65), MATS["appliance"])
        bed_z = 3.2 if variant == "A" else 3.5
        p.lod_prop("Bed", "Root", (-2.05, 0.28, bed_z), (1.45, 0.55, 2.0), linen)
        p.lod_prop("Sofa", "Root", (1.85, 0.38, 6.15), (1.5, 0.75, 0.78), accent)
        p.fbx("Table", "table", "Root", (1.85, 0, 5.2), 0)
        p.fbx("Chair", "chair", "Root", (1.85, 0, 4.55), 180)
        p.box("BathWall", "Root", (-1.9, CEILING * 0.5, 5.35), (2.1, CEILING, 0.12), wall)
        p.box("BathSide", "Root", (-0.85, CEILING * 0.5, 6.65), (0.12, CEILING, 2.5), wall)
        p.lod_prop("Tub", "Root", (-2.15, 0.28, 7.2), (1.3, 0.55, 0.65), bath)
        p.lod_prop("Toilet", "Root", (-1.35, 0.22, 7.25), (0.38, 0.44, 0.5), bath)
        p.empty("Room_Living", "Root", (1.7, 0, 6.0))
        p.empty("Room_Kitchen", "Root", (2.1, 0, 3.3))
        p.empty("Room_Bedroom", "Root", (-2.0, 0, bed_z))
        p.empty("Room_Bath", "Root", (-1.9, 0, 6.7))
        p.empty("CounterAnchor", "Root", (0, 0, 2.6))
    elif size == "M":
        gap_wall_x(p, "RearSplit", -5.0, 5.0, 8.4, wall)
        p.lod_prop("Sofa", "Root", (-2.6, 0.38, 4.6 if variant == "A" else 5.0), (2.1, 0.75, 0.85), accent)
        p.fbx("Coffee", "table", "Root", (-2.5, 0, 3.5), 0)
        p.fbx("ChairA", "chair", "Root", (-3.4, 0, 3.5), 90)
        p.lod_prop("KitchenCounter", "Root", (3.7, 0.45, 3.4), (0.75, 0.9, 2.4), counter)
        p.fbx("CabA", "cabinet", "Root", (4.35, 0, 2.5), -90)
        p.fbx("CabB", "cabinet2", "Root", (4.35, 0, 3.6), -90)
        p.lod_prop("Fridge", "Root", (4.2, 0.9, 5.2), (0.7, 1.8, 0.7), MATS["appliance"])
        p.lod_prop("BedA", "Root", (-2.7, 0.28, 11.0), (1.7, 0.55, 2.05), linen)
        p.lod_prop("BedB", "Root", (2.7, 0.28, 11.2), (1.6, 0.55, 2.0), linen)
        p.lod_prop("Tub", "Root", (3.8, 0.28, 9.5), (1.3, 0.55, 0.7), bath)
        p.fbx("Shelf", "bookshelf", "Root", (-4.3, 0, 6.2), 90)
        p.empty("Room_Living", "Root", (-2.5, 0, 4.5))
        p.empty("Room_Kitchen", "Root", (3.6, 0, 3.4))
        p.empty("Room_Bedroom", "Root", (-2.7, 0, 11.0))
        p.empty("Room_Bath", "Root", (3.6, 0, 9.4))
        p.empty("CounterAnchor", "Root", (0, 0, 3.2))
    else:
        gap_wall_x(p, "RearSplit", -8.0, 8.0, 13.6, wall)
        p.lod_prop("Sofa", "Root", (-4.2, 0.4, 6.4 if variant == "A" else 6.9), (2.6, 0.8, 0.95), accent)
        p.fbx("Coffee", "table", "Root", (-4.0, 0, 5.2), 0)
        p.fbx("ChairA", "chair", "Root", (-5.2, 0, 5.2), 90)
        p.lod_prop("KitchenCounter", "Root", (6.3, 0.45, 4.4), (0.8, 0.9, 3.0), counter)
        p.fbx("CabA", "cabinet", "Root", (7.15, 0, 3.2), -90)
        p.fbx("CabB", "cabinet2", "Root", (7.15, 0, 4.4), -90)
        p.lod_prop("Island", "Root", (4.3, 0.45, 4.6), (1.5, 0.9, 0.8), counter)
        p.lod_prop("Fridge", "Root", (7.1, 0.95, 6.6), (0.75, 1.9, 0.75), MATS["appliance"])
        p.lod_prop("BedA", "Root", (-4.6, 0.3, 16.4), (1.8, 0.55, 2.1), linen)
        p.lod_prop("BedB", "Root", (-4.6, 0.3, 20.4), (1.7, 0.55, 2.05), linen)
        p.lod_prop("BedC", "Root", (4.8, 0.3, 16.2), (1.7, 0.55, 2.05), linen)
        p.lod_prop("Tub", "Root", (5.6, 0.3, 20.6), (1.5, 0.55, 0.75), bath)
        p.fbx("Books", "bookshelf", "Root", (-7.2, 0, 8.2), 90)
        p.empty("Room_Living", "Root", (-4.0, 0, 6.2))
        p.empty("Room_Kitchen", "Root", (6.0, 0, 4.4))
        p.empty("Room_Bedroom", "Root", (-4.6, 0, 16.4))
        p.empty("Room_Bath", "Root", (5.4, 0, 20.4))
        p.empty("CounterAnchor", "Root", (0, 0, 4.0))
        if style["pool"]:
            p.box("DeckFloor", "Root", (0, -0.04, 28.2), (16.0, 0.08, 8.2), MATS["deck"])
            p.box("PoolWater", "Root", (0, 0.02, 28.4), (7.6, 0.04, 4.0), MATS["pool"], False)
            p.fbx("DeckChairA", "chair", "Root", (-5.4, 0, 26.2), 15)
            p.fbx("DeckChairB", "chair", "Root", (5.4, 0, 26.2), -15)
            p.empty("Room_Pool", "Root", (0, 0, 26.4))


def build_one(style_key, size, variant, category):
    style = STYLES[style_key]
    w, d = SIZES[size]
    name = f"LA_Home_{style_key}_{size}_{variant}"
    p = Prefab()
    hook_id = p.nid()
    p.empty("Root", None, comps=[hook_id])
    back = size != "S"
    loft = bool(style["loft"] and size == "L")
    shell(p, style, size, back, loft)
    sockets = {"DoorSocket": {"id": add_socket(p, "DoorSocket", (0, 0, 0), 0.0, True), "main": True}}
    if back:
        sockets["DoorSocket_Back"] = {"id": add_socket(p, "DoorSocket_Back", (0, 0, d), 180.0, False), "main": False}
    furnish(p, style, size, variant)
    p.fbx("CeilLightA", "light", "Root", (0, CEILING - 0.08, d * 0.3), 0)
    p.fbx("CeilLightB", "light", "Root", (0, CEILING - 0.08, d * 0.7), 0)
    p.light("Light_Baked_A", "Root", (0, CEILING - 0.3, d * 0.32), 1.5, max(8.0, w), False)
    p.light("Light_Baked_B", "Root", (0, CEILING - 0.3, d * 0.7), 1.3, max(8.0, w), False)
    p.light("Light_Key", "Root", (0, CEILING - 0.35, 2.4), 1.05, 7.0, True)
    path = HOMES / "Prefabs" / f"{name}.prefab"
    path.write_text(p.dump(
        {"id": hook_id, "business": name, "category": category, "lease": style["lease"][size], "price": style["buy"][size]},
        sockets,
    ))
    return {
        "name": name, "style": style_key, "size": size, "variant": variant,
        "prefab": str(path.relative_to(ROOT)).replace("\\", "/"),
        "prefabGuid": write_meta(path, "prefab"),
        "root": p.nodes["Root"]["go"],
        "lease": style["lease"][size], "price": style["buy"][size],
        "footprint": [w, 7.2 if loft else CEILING, d],
        "category": category,
    }


def write_kits(kits):
    ensure_folder(HOMES / "Kits")
    size_enum = {"S": 0, "M": 1, "L": 2}
    for kit in kits:
        asset = HOMES / "Kits" / f"{kit['name']}.asset"
        asset.write_text(
            "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!114 &11400000\nMonoBehaviour:\n"
            "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
            "  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['kit']}, type: 3}}\n"
            f"  m_Name: {kit['name']}\n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit\n"
            f"  category: {kit['category']}\n  size: {size_enum[kit['size']]}\n"
            f"  variantId: {kit['style'].lower()}_{kit['variant']}\n"
            f"  prefab: {{fileID: {kit['root']}, guid: {kit['prefabGuid']}, type: 3}}\n"
            f"  footprint: {{x: {kit['footprint'][0]}, y: {kit['footprint'][1]}, z: {kit['footprint'][2]}}}\n"
            f"  defaultLeasePerDay: {kit['lease']}\n  defaultPurchasePrice: {kit['price']}\n"
            "  mapMarkers:\n  - H\n"
        )
        kit["kitGuid"] = write_meta(asset, "asset")


def append_registry(path: Path, kits):
    text = path.read_text()
    additions = []
    for kit in kits:
        if f"guid: {kit['kitGuid']}" not in text:
            additions.append(f"  - {{fileID: 11400000, guid: {kit['kitGuid']}, type: 2}}\n")
    if not additions:
        return
    lines = text.splitlines(keepends=True)
    out, i, inserted = [], 0, False
    while i < len(lines):
        out.append(lines[i])
        if lines[i].startswith("  kits:"):
            i += 1
            while i < len(lines) and lines[i].startswith("  - "):
                out.append(lines[i])
                i += 1
            out.extend(additions)
            inserted = True
            continue
        i += 1
    if not inserted:
        raise SystemExit(f"no kits list in {path}")
    path.write_text("".join(out))


def main():
    SCRIPT["door"] = script_guid(CORE / "LAInteriorDoorSocket.cs.meta")
    SCRIPT["hook"] = script_guid(CORE / "LAInteriorOwnershipHook.cs.meta")
    SCRIPT["kit"] = script_guid(CORE / "LAInteriorKit.cs.meta")
    category = home_category()
    for folder in (HOMES, HOMES / "Editor", HOMES / "Materials", HOMES / "Prefabs", HOMES / "Catalog"):
        ensure_folder(folder)
    MATS.update(REUSE)
    for key, (color, smooth, metal) in MAT_SPECS.items():
        path = HOMES / "Materials" / f"M_LAHome_{key}.mat"
        path.write_text(material_yaml(f"M_LAHome_{key}", color, smooth, metal))
        MATS[key] = write_meta(path, "mat")
    kits = []
    for style in STYLES:
        for size in ("S", "M", "L"):
            for variant in ("A", "B"):
                kits.append(build_one(style, size, variant, category))
    write_kits(kits)
    append_registry(CORE / "LAInteriorRegistry.asset", kits)
    append_registry(CORE / "Resources" / "LAInteriorRegistry.asset", kits)
    cat = HOMES / "Catalog" / "home_kits.json"
    cat.write_text(json.dumps({"styles": list(STYLES), "count": len(kits), "kits": kits}, indent=2))
    write_meta(cat, "text")
    for cs in (
        HOMES / "LAHomeSetAOwnershipBridge.cs",
        HOMES / "Editor" / "LAHomeInteriorBuilder.cs",
        HOMES / "Editor" / "build_la_homes.py",
        HOMES / "validate_la_homes.py",
        HOMES / "README.md",
    ):
        if cs.exists():
            write_meta(cs, "cs" if cs.suffix == ".cs" else "text")
    print(f"Built {len(kits)} Vegas home kits, category Home={category}")


if __name__ == "__main__":
    main()
