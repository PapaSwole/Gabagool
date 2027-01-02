#!/usr/bin/env python3
"""Generate Vegas signature interior prefabs and LAInteriorKit assets as Unity YAML."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
LA = ROOT / "Assets/_Project/Interiors/LA"
VEGAS = LA / "Vegas"

GUID_SOCKET = "521e7eb549e90dec1a7dd5ac7998be53"
GUID_HOOK = "eddd5bb06251c2e808e4df2beba47899"
GUID_KIT = "bc3811dab09ef7a0d7066387f3c705a2"

BUILTIN = "0000000000000000e000000000000000"
MESH_CUBE = 10202
MESH_CYL = 10206

MAT = {
    "carpet": "9e5ba149d40b51adb28dfa698b0835b2",
    "felt": "c1fd775eb207fe3488e6b9101c18fb62",
    "gold": "90fb9ac10c52a9d5ace4f21494ee82c1",
    "casino_wall": "ea694be93fba44241ef0e58b94912796",
    "casino_wood": "d7ab18ea25f37ce29e3f10d0f5d18cc3",
    "marble": "a0b94641bf744782b968624495047884",
    "wood_floor": "5754bb76d7cc1618b4b657504fbd06ff",
    "fabric": "83b6c7a861e854f3b3ec4cbefdfb98d3",
    "leather": "4c4bf21c5914fcf6480b89d5e8f31984",
    "tile": "c0c2100ca65f3bab67d9a100f02a0b11",
    "metal": "90fb9ac10c52a9d5ace4f21494ee82c1",
    "plaster": "ea694be93fba44241ef0e58b94912796",
    "millwork": "d7ab18ea25f37ce29e3f10d0f5d18cc3",
    "slot_body": "a1ae80b3c9570394194f3d673b42866d",
    "slot_screen": "ab5e31588be76484b914e1198adc5801",
    "slot_cabinet": "a53286d67159674478bf00c75467cc79",
    "slot_trim": "53f518ef5d981dd438ea672527c20923",
    "neon_gold": "cba540d8334646541a971236b474d3e6",
    "neon_cyan": "5e7a56d5346ad2c469bf6dafca82c983",
    "neon_red": "180e109bb673d2243a4dba138300a1ca",
    "neon_blue": "91a282127f3de3d4e8a63dda081476ea",
    "lounge_neon": "d93b3379345fdd54791b19eca03d4669",
    "lounge_bar": "4ba55fa5b07978d4aa237b0114217fe8",
    "lounge_bartop": "8d8d7b876b157d54eb43245a6d2d997a",
    "lounge_stage": "60132f79224eff14da7a175d1a2060be",
    "lounge_velvet": "83b6c7a861e854f3b3ec4cbefdfb98d3",
    "lounge_floor": "821415fe96825b74f815e0f1d99bc2ee",
    "diner_floor": "c0c2100ca65f3bab67d9a100f02a0b11",
    "diner_booth": "4c4bf21c5914fcf6480b89d5e8f31984",
    "diner_wall": "ea694be93fba44241ef0e58b94912796",
    "diner_cream": "a63a36c40735e4b43a9e8b5696c3c0ab",
    "pawn_floor": "5754bb76d7cc1618b4b657504fbd06ff",
    "pawn_wall": "ea694be93fba44241ef0e58b94912796",
    "pawn_rack": "90fb9ac10c52a9d5ace4f21494ee82c1",
    "pawn_glass": "443cfea28ab5ee7478f17cdf32c188e5",
    "pawn_trim": "656400519e9610b43a9c7a9fdf1d8588",
    "pawn_office": "5a35f0c2d21112d4999aa7916d29759b",
    "ceiling": "ea694be93fba44241ef0e58b94912796",
    "chrome": "90fb9ac10c52a9d5ace4f21494ee82c1",
    "steel": "90fb9ac10c52a9d5ace4f21494ee82c1",
    "interior_lit": "a0b94641bf744782b968624495047884",
    "stucco": "ea694be93fba44241ef0e58b94912796",
    "bottle": "96aed9228bb6f074e94a09620389f14d",
}

SLOT_GUID = "ba5f445fab7caa44c839afe68e3daef9"
SLOT_TF = 3702616976726354314
SLOT_GO = 4899224857337566298

FBX = {
    "chair": ("e074ceecb6ebf426c178be18f6256638", True),
    "stool": ("2d9b5f8ef5f2f6a2d2604c0df54cc9c6", True),
    "table": ("22d970df327a5a8f5ddc3ba876e782a2", True),
    "shelf": ("2ffd70bb6021c6e2b646be0b37ce594d", True),
    "shelf_large": ("4e4ec49528f854c044bc0edd8c829f38", True),
    "cabinet": ("1f90c120e36ea8d2545165506eb42068", True),
    "ceiling_light": ("86fd7e19988eff0d52f0a20eee0cb93c", True),
    "trash": ("064882c64b31683d394dd99e8f07db49", True),
    "register": ("59fba4885669b03546a9d8a12809ec53", False),
    "shelf_boxes": ("ad9f853cd2fdaeac62217c0d37b2087a", False),
}
FBX_TF = -8679921383154817045
FBX_GO = 919132149155446097

# category ints after append
CAT = {
    "Bar": 3,
    "Casino": 9,
    "Showroom": 10,
    "Buffet": 11,
    "WeddingChapel": 12,
    "PawnShop": 13,
}


def guid_for(path: str) -> str:
    return hashlib.md5(("fabio-la-int-6-vegas:" + path).encode("utf-8")).hexdigest()


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s or "0"


def quat_y(deg: float):
    r = math.radians(deg) * 0.5
    return (0.0, math.sin(r), 0.0, math.cos(r))


def quat_xy(xdeg: float, ydeg: float):
    hx = math.radians(xdeg) * 0.5
    hy = math.radians(ydeg) * 0.5
    qx = (math.sin(hx), 0.0, 0.0, math.cos(hx))
    qy = (0.0, math.sin(hy), 0.0, math.cos(hy))
    x1, y1, z1, w1 = qy
    x2, y2, z2, w2 = qx
    return (
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    )


def write_folder_meta(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
    )


def write_native_meta(path: Path, main_id: int) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    if path.suffix == ".prefab":
        extra = "PrefabImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    else:
        extra = (
            "NativeFormatImporter:\n  externalObjects: {}\n"
            f"  mainObjectFileID: {main_id}\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    Path(str(path) + ".meta").write_text(f"fileFormatVersion: 2\nguid: {guid_for(rel)}\n{extra}", encoding="utf-8")


def write_text_meta(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
        encoding="utf-8",
    )


def write_script_meta(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "MonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n"
        "  executionOrder: 0\n  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
        encoding="utf-8",
    )


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.next_id = 100010
        self.chunks: list[str] = []
        self.root_go = 100001
        self.root_tr = 100002
        self.root_children: list[int] = []
        self.root_extra: list[int] = []
        self.nodes: dict[int, dict] = {}

    def nid(self) -> int:
        i = self.next_id
        self.next_id += 1
        return i

    def add_empty(self, name, parent_tr, pos, rot=(0, 0, 0, 1), static=0):
        go, tr = self.nid(), self.nid()
        self._go(go, name, [tr], static)
        self._tr(tr, go, parent_tr, pos, rot, (1, 1, 1))
        self._attach(parent_tr, tr)
        return go, tr

    def add_mesh(self, name, parent_tr, pos, scale, mat, mesh=MESH_CUBE, collider=True, static=85):
        go, tr, mf, mr = self.nid(), self.nid(), self.nid(), self.nid()
        comps = [tr, mf, mr]
        col = None
        if collider:
            col = self.nid()
            comps.append(col)
        self._go(go, name, comps, static)
        self._tr(tr, go, parent_tr, pos, (0, 0, 0, 1), scale)
        self._attach(parent_tr, tr)
        self.chunks.append(
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Mesh: {{fileID: {mesh}, guid: {BUILTIN}, type: 0}}\n"
        )
        self.chunks.append(self._renderer(mr, go, mat))
        if collider:
            self.chunks.append(self._box(col, go))
        return go, tr, mr

    def add_lod(self, name, parent_tr, pos, scale, mat, mesh=MESH_CUBE):
        go, tr = self.add_empty(name, parent_tr, pos, static=85)
        _, _, lod0 = self.add_mesh(name + "_LOD0", tr, (0, 0, 0), scale, mat, mesh=mesh, collider=True)
        _, _, lod1 = self.add_mesh(
            name + "_LOD1", tr, (0, 0, 0), (scale[0] * 0.98, scale[1] * 0.98, scale[2] * 0.98), mat, collider=False
        )
        _, _, lod2 = self.add_mesh(
            name + "_LOD2", tr, (0, 0, 0), (scale[0] * 0.9, max(0.08, scale[1] * 0.55), scale[2] * 0.9), mat, collider=False
        )
        lod = self.nid()
        self._append(go, lod)
        self.chunks.append(
            f"--- !u!205 &{lod}\nLODGroup:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  serializedVersion: 2\n  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}\n  m_Size: {fmt(max(scale))}\n"
            f"  m_FadeMode: 0\n  m_AnimateCrossFading: 0\n  m_LastLODIsBillboard: 0\n  m_LODs:\n"
            f"  - screenRelativeHeight: 0.22\n    fadeTransitionWidth: 0\n    renderers:\n    - renderer: {{fileID: {lod0}}}\n"
            f"  - screenRelativeHeight: 0.08\n    fadeTransitionWidth: 0\n    renderers:\n    - renderer: {{fileID: {lod1}}}\n"
            f"  - screenRelativeHeight: 0.02\n    fadeTransitionWidth: 0\n    renderers:\n    - renderer: {{fileID: {lod2}}}\n"
            f"  m_Enabled: 1\n"
        )

    def add_reflection_probe(self, parent_tr, pos, box):
        go, tr, pr = self.nid(), self.nid(), self.nid()
        self._go(go, "ReflectionProbe", [tr, pr], 0)
        self._tr(tr, go, parent_tr, pos, (0, 0, 0, 1), (1, 1, 1))
        self._attach(parent_tr, tr)
        bx, by, bz = box
        self.chunks.append(
            f"--- !u!215 &{pr}\nReflectionProbe:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  serializedVersion: 2\n  m_Type: 0\n  m_Mode: 0\n  m_RefreshMode: 2\n  m_TimeSlicingMode: 0\n"
            f"  m_Resolution: 128\n  m_UpdateFrequency: 0\n  m_BoxSize: {{x: {fmt(bx)}, y: {fmt(by)}, z: {fmt(bz)}}}\n"
            f"  m_BoxOffset: {{x: 0, y: 0, z: 0}}\n  m_NearClip: 0.3\n  m_FarClip: 80\n  m_ShadowDistance: 20\n"
            f"  m_ClearFlags: 1\n  m_BackGroundColor: {{r: 0.12, g: 0.08, b: 0.05, a: 0}}\n"
            f"  m_CullingMask:\n    serializedVersion: 2\n    m_Bits: 4294967295\n  m_IntensityMultiplier: 1\n"
            f"  m_BlendDistance: 1\n  m_HDR: 1\n  m_BoxProjection: 1\n  m_RenderDynamicObjects: 0\n"
            f"  m_UseOcclusionCulling: 1\n  m_Importance: 1\n  m_CustomBakedTexture: {{fileID: 0}}\n"
        )

    def add_light_probes(self, parent_tr, positions):
        go, tr, lp = self.nid(), self.nid(), self.nid()
        self._go(go, "LightProbeGroup", [tr, lp], 0)
        self._tr(tr, go, parent_tr, (0, 0, 0), (0, 0, 0, 1), (1, 1, 1))
        self._attach(parent_tr, tr)
        lines = "\n".join(f"  - {{x: {fmt(x)}, y: {fmt(y)}, z: {fmt(z)}}}" for x, y, z in positions)
        self.chunks.append(
            f"--- !u!220 &{lp}\nLightProbeGroup:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  m_ProbePositions:\n{lines}\n"
        )

    def add_light(self, name, parent_tr, pos, color, intensity, range_, baked=True):
        go, tr, li = self.nid(), self.nid(), self.nid()
        self._go(go, name, [tr, li], 0)
        self._tr(tr, go, parent_tr, pos, (0, 0, 0, 1), (1, 1, 1))
        self._attach(parent_tr, tr)
        r, g, b = color
        mapping = 2 if baked else 4
        self.chunks.append(
            f"--- !u!108 &{li}\nLight:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  serializedVersion: 13\n  m_Type: 2\n"
            f"  m_Color: {{r: {fmt(r)}, g: {fmt(g)}, b: {fmt(b)}, a: 1}}\n"
            f"  m_Intensity: {fmt(intensity)}\n  m_Range: {fmt(range_)}\n  m_SpotAngle: 30\n  m_InnerSpotAngle: 21.80208\n"
            f"  m_CookieSize2D: {{x: 0.5, y: 0.5}}\n  m_Shadows:\n    m_Type: 0\n    m_Resolution: -1\n"
            f"    m_CustomResolution: -1\n    m_Strength: 1\n    m_Bias: 0.05\n    m_NormalBias: 0.4\n    m_NearPlane: 0.2\n"
            f"    m_CullingMatrixOverride:\n      e00: 1\n      e01: 0\n      e02: 0\n      e03: 0\n      e10: 0\n"
            f"      e11: 1\n      e12: 0\n      e13: 0\n      e20: 0\n      e21: 0\n      e22: 1\n      e23: 0\n"
            f"      e30: 0\n      e31: 0\n      e32: 0\n      e33: 1\n    m_UseCullingMatrixOverride: 0\n"
            f"  m_Cookie: {{fileID: 0}}\n  m_DrawHalo: 0\n  m_Flare: {{fileID: 0}}\n  m_RenderMode: 0\n"
            f"  m_CullingMask:\n    serializedVersion: 2\n    m_Bits: 4294967295\n  m_RenderingLayerMask: 1\n"
            f"  m_Lightmapping: {mapping}\n  m_LightShadowCasterMode: 0\n  m_AreaSize: {{x: 1, y: 1}}\n"
            f"  m_BounceIntensity: 1\n  m_ColorTemperature: 6570\n  m_UseColorTemperature: 0\n"
            f"  m_BoundingSphereOverride: {{x: 0, y: 0, z: 0, w: 0}}\n  m_UseBoundingSphereOverride: 0\n"
            f"  m_UseViewFrustumForShadowCasterCull: 1\n  m_ForceVisible: 0\n  m_ShapeRadius: 0.025\n"
            f"  m_ShadowAngle: 0\n  m_LightUnit: 1\n  m_LuxAtDistance: 1\n  m_EnableSpotReflector: 1\n"
        )

    def add_nested(self, name, parent_tr, pos, yaw, guid, tf, go_id, z_up=False, scale=1.0):
        inst, stripped = self.nid(), self.nid()
        rot = quat_xy(-90.0, yaw) if z_up else quat_y(yaw)
        x, y, z, w = rot
        px, py, pz = pos
        self.chunks.append(
            f"--- !u!1001 &{inst}\nPrefabInstance:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Modification:\n"
            f"    serializedVersion: 3\n    m_TransformParent: {{fileID: {parent_tr}}}\n    m_Modifications:\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalPosition.x\n      value: {fmt(px)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalPosition.y\n      value: {fmt(py)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalPosition.z\n      value: {fmt(pz)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalRotation.w\n      value: {fmt(w)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalRotation.x\n      value: {fmt(x)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalRotation.y\n      value: {fmt(y)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalRotation.z\n      value: {fmt(z)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalScale.x\n      value: {fmt(scale)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalScale.y\n      value: {fmt(scale)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {tf}, guid: {guid}, type: 3}}\n      propertyPath: m_LocalScale.z\n      value: {fmt(scale)}\n      objectReference: {{fileID: 0}}\n"
            f"    - target: {{fileID: {go_id}, guid: {guid}, type: 3}}\n      propertyPath: m_Name\n      value: {name}\n      objectReference: {{fileID: 0}}\n"
            f"    m_RemovedComponents: []\n    m_RemovedGameObjects: []\n    m_AddedGameObjects: []\n    m_AddedComponents: []\n"
            f"  m_SourcePrefab: {{fileID: 100100000, guid: {guid}, type: 3}}\n"
            f"--- !u!4 &{stripped} stripped\nTransform:\n  m_CorrespondingSourceObject: {{fileID: {tf}, guid: {guid}, type: 3}}\n"
            f"  m_PrefabInstance: {{fileID: {inst}}}\n  m_PrefabAsset: {{fileID: 0}}\n"
        )
        self._attach(parent_tr, stripped)

    def add_fbx(self, name, parent_tr, pos, yaw, key, scale=1.0):
        guid, z_up = FBX[key]
        self.add_nested(name, parent_tr, pos, yaw, guid, FBX_TF, FBX_GO, z_up, scale)

    def add_slot_machine(self, name, parent_tr, pos, yaw):
        self.add_nested(name, parent_tr, pos, yaw, SLOT_GUID, SLOT_TF, SLOT_GO, False, 1.0)

    def add_socket(self, parent_tr, pos, yaw, main, name):
        go, tr = self.add_empty(name, parent_tr, pos, quat_y(yaw))
        mb = self.nid()
        self._append(go, mb)
        self.chunks.append(self._mb(mb, go, GUID_SOCKET, "LAInteriorDoorSocket", f"  openingSize: {{x: 2.4, y: 2.8}}\n  isMainEntrance: {1 if main else 0}\n"))

    def add_hook_on(self, go, business_id, category, lease, price):
        mb = self.nid()
        if go == self.root_go:
            self.root_extra.append(mb)
        else:
            self._append(go, mb)
        self.chunks.append(
            self._mb(
                mb,
                go,
                GUID_HOOK,
                "LAInteriorOwnershipHook",
                f"  businessId: {business_id}\n  category: {category}\n  leasePerDay: {lease}\n  purchasePrice: {price}\n  leasable: 1\n  purchasable: 1\n",
            )
        )

    def add_business_slot(self, name, parent_tr, pos, business_id, category, lease, price):
        go, tr = self.add_empty(name, parent_tr, pos)
        self.add_hook_on(go, business_id, category, lease, price)
        return go, tr

    def _attach(self, parent_tr, child_tr):
        if parent_tr == self.root_tr:
            self.root_children.append(child_tr)
        else:
            self.nodes.setdefault(parent_tr, {}).setdefault("children", []).append(child_tr)

    def _append(self, go, comp):
        for i, chunk in enumerate(self.chunks):
            if chunk.startswith(f"--- !u!1 &{go}\n"):
                lines = chunk.splitlines()
                for j, line in enumerate(lines):
                    if line.startswith("  m_Layer:"):
                        lines.insert(j, f"  - component: {{fileID: {comp}}}")
                        break
                self.chunks[i] = "\n".join(lines) + "\n"
                return

    def _go(self, go, name, comps, static):
        comp_lines = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
        self.chunks.append(
            f"--- !u!1 &{go}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n  m_Component:\n"
            f"{comp_lines}\n  m_Layer: 0\n  m_Name: {name}\n  m_TagString: Untagged\n  m_Icon: {{fileID: 0}}\n"
            f"  m_NavMeshLayer: 0\n  m_StaticEditorFlags: {static}\n  m_IsActive: 1\n"
        )

    def _tr(self, tr, go, parent, pos, rot, scale):
        px, py, pz = pos
        rx, ry, rz, rw = rot
        sx, sy, sz = scale
        self.chunks.append(
            f"--- !u!4 &{tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  serializedVersion: 2\n  m_LocalRotation: {{x: {fmt(rx)}, y: {fmt(ry)}, z: {fmt(rz)}, w: {fmt(rw)}}}\n"
            f"  m_LocalPosition: {{x: {fmt(px)}, y: {fmt(py)}, z: {fmt(pz)}}}\n"
            f"  m_LocalScale: {{x: {fmt(sx)}, y: {fmt(sy)}, z: {fmt(sz)}}}\n  m_ConstrainProportionsScale: 0\n"
            f"  m_Children: []\n  m_Father: {{fileID: {parent}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
        )
        self.nodes[tr] = {"children": []}

    def _renderer(self, mr, go, mat):
        return (
            f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n  m_StaticShadowCaster: 0\n"
            f"  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n  m_RayTracingMode: 2\n"
            f"  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n  m_RayTracingAccelStructBuildFlags: 1\n"
            f"  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n"
            f"  m_RendererPriority: 0\n  m_Materials:\n  - {{fileID: 2100000, guid: {mat}, type: 2}}\n"
            f"  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n  m_StaticBatchRoot: {{fileID: 0}}\n"
            f"  m_ProbeAnchor: {{fileID: 0}}\n  m_LightProbeVolumeOverride: {{fileID: 0}}\n  m_ScaleInLightmap: 1\n"
            f"  m_ReceiveGI: 1\n  m_PreserveUVs: 1\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n"
            f"  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
            f"  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {{fileID: 0}}\n"
            f"  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
            f"  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {{fileID: 0}}\n"
        )

    def _box(self, col, go):
        return (
            f"--- !u!65 &{col}\nBoxCollider:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Material: {{fileID: 0}}\n  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            f"  m_ExcludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n  m_LayerOverridePriority: 0\n"
            f"  m_IsTrigger: 0\n  m_ProvidesContacts: 0\n  m_Enabled: 1\n  serializedVersion: 3\n"
            f"  m_Size: {{x: 1, y: 1, z: 1}}\n  m_Center: {{x: 0, y: 0, z: 0}}\n"
        )

    def _mb(self, mb, go, guid, cls, fields):
        return (
            f"--- !u!114 &{mb}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {guid}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.{cls}\n{fields}"
        )

    def finish(self) -> str:
        children_map = {self.root_tr: list(self.root_children)}
        for tr, node in self.nodes.items():
            if node.get("children"):
                children_map[tr] = list(node["children"])
        new_chunks = []
        for chunk in self.chunks:
            if chunk.startswith("--- !u!4 &") and "stripped" not in chunk.splitlines()[0]:
                tr = int(chunk.split("&", 1)[1].splitlines()[0])
                kids = children_map.get(tr, [])
                child_block = (
                    "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in kids) if kids else "  m_Children: []"
                )
                lines, skip = [], False
                for line in chunk.splitlines():
                    if line.startswith("  m_Children:"):
                        lines.append(child_block)
                        skip = line.strip() == "m_Children:"
                        continue
                    if skip:
                        if line.startswith("  - {fileID:"):
                            continue
                        skip = False
                    lines.append(line)
                chunk = "\n".join(lines) + "\n"
            new_chunks.append(chunk)
        comps = [self.root_tr] + self.root_extra
        kids = children_map.get(self.root_tr, [])
        child_block = "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in kids) if kids else "  m_Children: []"
        header = (
            f"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!1 &{self.root_go}\nGameObject:\n"
            f"  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n  m_PrefabInstance: {{fileID: 0}}\n"
            f"  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n  m_Component:\n"
            + "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
            + f"\n  m_Layer: 0\n  m_Name: {self.name}\n  m_TagString: Untagged\n  m_Icon: {{fileID: 0}}\n"
            f"  m_NavMeshLayer: 0\n  m_StaticEditorFlags: 0\n  m_IsActive: 1\n"
            f"--- !u!4 &{self.root_tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {self.root_go}}}\n"
            f"  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n  m_LocalPosition: {{x: 0, y: 0, z: 0}}\n"
            f"  m_LocalScale: {{x: 1, y: 1, z: 1}}\n  m_ConstrainProportionsScale: 0\n{child_block}\n"
            f"  m_Father: {{fileID: 0}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
        )
        return header + "".join(new_chunks)


def build_shell(p: Prefab, w, d, h, floor, wall, trim, back_door: bool, loft: bool):
    hw = w * 0.5
    p.add_mesh("Floor", p.root_tr, (0, -0.05, d * 0.5), (w, 0.1, d), floor, static=127)
    ceil_y = h + (3.4 if loft else 0.0)
    p.add_mesh("Ceiling", p.root_tr, (0, ceil_y + 0.05, d * 0.5), (w, 0.1, d), MAT["ceiling"], collider=False, static=127)
    p.add_mesh("Wall_L", p.root_tr, (-hw - 0.08, h * 0.5, d * 0.5), (0.16, h, d), wall, static=127)
    p.add_mesh("Wall_R", p.root_tr, (hw + 0.08, h * 0.5, d * 0.5), (0.16, h, d), wall, static=127)
    side = (w - 2.4) * 0.5
    if side > 0.05:
        p.add_mesh("Wall_Front_L", p.root_tr, (-1.2 - side * 0.5, h * 0.5, -0.08), (side, h, 0.16), wall, static=127)
        p.add_mesh("Wall_Front_R", p.root_tr, (1.2 + side * 0.5, h * 0.5, -0.08), (side, h, 0.16), wall, static=127)
    header = h - 2.8
    if header > 0.05:
        p.add_mesh("Wall_Front_Header", p.root_tr, (0, 2.8 + header * 0.5, -0.08), (2.4, header, 0.16), wall, static=127)
    if not back_door:
        p.add_mesh("Wall_Back", p.root_tr, (0, h * 0.5, d + 0.08), (w + 0.32, h, 0.16), wall, static=127)
    else:
        if side > 0.05:
            p.add_mesh("Wall_Back_L", p.root_tr, (-1.2 - side * 0.5, h * 0.5, d + 0.08), (side, h, 0.16), wall, static=127)
            p.add_mesh("Wall_Back_R", p.root_tr, (1.2 + side * 0.5, h * 0.5, d + 0.08), (side, h, 0.16), wall, static=127)
        if header > 0.05:
            p.add_mesh("Wall_Back_Header", p.root_tr, (0, 2.8 + header * 0.5, d + 0.08), (2.4, header, 0.16), wall, static=127)
        p.add_socket(p.root_tr, (0, 0, d), 180, False, "DoorSocket_Back")
    # Millwork: base, chair rail, crown, coffered soffit. Keep the door clear zone empty.
    mill = MAT["millwork"]
    p.add_mesh("Baseboard_L", p.root_tr, (-hw + 0.06, 0.09, d * 0.5), (0.08, 0.18, d - 0.2), mill, collider=False)
    p.add_mesh("Baseboard_R", p.root_tr, (hw - 0.06, 0.09, d * 0.5), (0.08, 0.18, d - 0.2), mill, collider=False)
    p.add_mesh("ChairRail_L", p.root_tr, (-hw + 0.05, 0.95, d * 0.5), (0.05, 0.08, d - 0.3), mill, collider=False)
    p.add_mesh("ChairRail_R", p.root_tr, (hw - 0.05, 0.95, d * 0.5), (0.05, 0.08, d - 0.3), mill, collider=False)
    p.add_mesh("Crown_L", p.root_tr, (-hw + 0.08, h - 0.08, d * 0.5), (0.12, 0.14, d - 0.2), mill, collider=False)
    p.add_mesh("Crown_R", p.root_tr, (hw - 0.08, h - 0.08, d * 0.5), (0.12, 0.14, d - 0.2), mill, collider=False)
    p.add_mesh("Soffit", p.root_tr, (0, h - 0.18, d * 0.5), (w - 0.5, 0.08, d - 0.6), MAT["plaster"], collider=False)
    coffers = max(2, int(d / 3.2))
    for i in range(coffers):
        z = 1.6 + i * ((d - 3.2) / max(1, coffers - 1))
        p.add_mesh(f"Coffer_{i}", p.root_tr, (0, h - 0.28, z), (min(2.4, w - 1.6), 0.06, 1.4), mill, collider=False)
        p.add_mesh(f"CofferGlow_{i}", p.root_tr, (0, h - 0.32, z), (min(2.0, w - 2.0), 0.02, 1.1), MAT["neon_gold"], collider=False)
    p.add_mesh("DoorJamb_L", p.root_tr, (-1.28, 1.4, 0.08), (0.14, 2.86, 0.22), mill, collider=False)
    p.add_mesh("DoorJamb_R", p.root_tr, (1.28, 1.4, 0.08), (0.14, 2.86, 0.22), mill, collider=False)
    p.add_mesh("DoorHead", p.root_tr, (0, 2.9, 0.08), (2.7, 0.16, 0.22), mill, collider=False)
    p.add_mesh("DoorFrame_L", p.root_tr, (-1.22, 1.4, 0.02), (0.08, 2.8, 0.12), trim, collider=False)
    p.add_mesh("DoorFrame_R", p.root_tr, (1.22, 1.4, 0.02), (0.08, 2.8, 0.12), trim, collider=False)
    p.add_mesh("DoorFrame_Top", p.root_tr, (0, 2.82, 0.02), (2.52, 0.08, 0.12), trim, collider=False)
    p.add_mesh("WearDecal_Entry", p.root_tr, (0, 0.012, 1.1), (1.6, 0.01, 1.2), MAT["carpet"], collider=False)
    p.add_reflection_probe(p.root_tr, (0, 1.8, d * 0.5), (w, h, d))
    probes = []
    for zi in range(3):
        for xi in (-0.28, 0.0, 0.28):
            probes.append((w * xi, 1.4, 1.2 + zi * (d - 2.4) / 2))
    p.add_light_probes(p.root_tr, probes)
    p.add_empty("ClearZone_Main", p.root_tr, (0, 0, 0.75))
    p.add_empty("CounterAnchor", p.root_tr, (0, 0, 2.5))
    p.add_socket(p.root_tr, (0, 0, 0), 0, True, "DoorSocket")
    if loft:
        p.add_mesh("Mezzanine", p.root_tr, (0, 3.7, d * 0.74), (w - 1.4, 0.12, d * 0.38), wall, static=85)
        p.add_mesh("Stair", p.root_tr, (hw - 1.4, 1.85, d * 0.55), (1.1, 3.7, 2.2), trim, static=85)


def lights(p, w, d, h, color, size_key):
    n = {"S": 2, "M": 3, "L": 4, "XL": 6}[size_key]
    for i in range(n):
        z = 1.8 + i * ((d - 3.4) / max(1, n - 1))
        p.add_fbx(f"CeilingLamp_{i}", p.root_tr, (0, h - 0.15, z), 0, "ceiling_light")
        p.add_light(f"BakedFill_{i}", p.root_tr, (0, h - 0.35, z), color, 1.8, 7.5, True)
    rt = {"S": 2, "M": 3, "L": 4, "XL": 4}[size_key]
    for i in range(rt):
        x = -w * 0.28 if i % 2 == 0 else w * 0.28
        p.add_light(f"RealtimeAccent_{i}", p.root_tr, (x, h - 0.4, min(2.4 + i * 1.8, d - 1.4)), color, 1.7, 6.0, False)


def dress_casino(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.4, hw - 1.4
    p.add_lod("CheckInDesk", p.root_tr, (left, 0.55, 3.2), (1.8, 1.1, 0.8), MAT["casino_wood"])
    p.add_mesh("CheckInTop", p.root_tr, (left, 1.14, 3.2), (1.9, 0.08, 0.9), MAT["gold"], collider=False)
    slots = {"M": 4, "L": 6, "XL": 10}[size_key]
    for i in range(slots):
        z = 5.0 + i * 1.5
        if z > d - 4.0:
            break
        p.add_slot_machine(f"Slot_L_{i}", p.root_tr, (left, 0, z), 90)
        p.add_slot_machine(f"Slot_R_{i}", p.root_tr, (right, 0, z), -90)
        p.add_lod(f"SlotBank_L_{i}", p.root_tr, (left - 0.15, 0.7, z), (0.7, 1.4, 0.8), MAT["slot_cabinet"])
        p.add_lod(f"SlotBank_R_{i}", p.root_tr, (right + 0.15, 0.7, z), (0.7, 1.4, 0.8), MAT["slot_cabinet"])
    tables = {"M": 1, "L": 2, "XL": 3}[size_key]
    for i in range(tables):
        z = 8.0 + i * 3.2
        if z > d - 6.0:
            break
        p.add_lod(f"TableGame_L_{i}", p.root_tr, (left + 1.6, 0.4, z), (1.8, 0.8, 1.2), MAT["felt"])
        p.add_lod(f"TableGame_R_{i}", p.root_tr, (right - 1.6, 0.4, z), (1.8, 0.8, 1.2), MAT["felt"])
    p.add_lod("Cage", p.root_tr, (right, 1.1, d * 0.42), (1.4, 2.2, 1.6), MAT["gold"])
    split = d * 0.72
    gap = 2.6
    wing = (w - gap) * 0.5
    p.add_mesh("HighLimit_L", p.root_tr, (-(gap * 0.5 + wing * 0.5), 1.8, split), (wing, 3.6, 0.12), MAT["casino_wall"])
    p.add_mesh("HighLimit_R", p.root_tr, (gap * 0.5 + wing * 0.5, 1.8, split), (wing, 3.6, 0.12), MAT["casino_wall"])
    p.add_socket(p.root_tr, (0, 0, split), 0, False, "DoorSocket_HighLimit")
    p.add_lod("HighLimitTable", p.root_tr, (left, 0.4, min(d - 2.4, split + 2.4)), (1.8, 0.8, 1.2), MAT["felt"])
    p.add_mesh("NeonCasino", p.root_tr, (0, 3.05, d - 0.2), (3.2, 0.28, 0.08), MAT["neon_gold"], collider=False)
    # Ownable business slots inside the resort floor.
    p.add_business_slot("Slot_Bar", p.root_tr, (left, 0, d * 0.28), f"casino-{size_key.lower()}-{variant}-bar", CAT["Bar"], 260, 90000)
    p.add_lod("ResortBar", p.root_tr, (left, 0.55, d * 0.28), (1.2, 1.1, 2.4), MAT["lounge_bar"])
    p.add_business_slot("Slot_Shop", p.root_tr, (right, 0, d * 0.28), f"casino-{size_key.lower()}-{variant}-shop", 5, 220, 80000)
    p.add_lod("ResortShop", p.root_tr, (right, 0.7, d * 0.28), (1.2, 1.4, 1.6), MAT["gold"])
    if size_key != "M":
        p.add_business_slot("Slot_Restaurant", p.root_tr, (right, 0, d * 0.55), f"casino-{size_key.lower()}-{variant}-restaurant", 4, 340, 140000)
        p.add_lod("ResortRestaurant", p.root_tr, (right - 1.5, 0.4, d * 0.55), (1.6, 0.8, 1.6), MAT["diner_booth"])
    if variant == "b":
        p.add_mesh("NeonCyan", p.root_tr, (0, 3.2, 4.0), (2.4, 0.16, 0.08), MAT["neon_cyan"], collider=False)


def dress_showroom(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.2, hw - 1.2
    p.add_lod("BoxOffice", p.root_tr, (left, 0.55, 3.0), (1.5, 1.1, 0.8), MAT["casino_wood"])
    p.add_fbx("BoxOfficeRegister", p.root_tr, (left, 1.1, 3.0), 180, "register", 0.8)
    stage_z = d - 3.2
    wing = min(2.2, hw - 1.5)
    p.add_lod("Stage_L", p.root_tr, (-(0.85 + wing * 0.5), 0.35, stage_z), (wing, 0.7, 2.0), MAT["lounge_stage"])
    p.add_lod("Stage_R", p.root_tr, (0.85 + wing * 0.5, 0.35, stage_z), (wing, 0.7, 2.0), MAT["lounge_stage"])
    rows = {"S": 2, "M": 3, "L": 5}[size_key]
    for i in range(rows):
        z = 4.4 + i * 1.5
        if z > stage_z - 1.6:
            break
        rise = 0.15 * i
        p.add_lod(f"Tier_L_{i}", p.root_tr, (left, 0.25 + rise, z), (1.4, 0.5 + rise, 1.1), MAT["lounge_velvet"])
        p.add_lod(f"Tier_R_{i}", p.root_tr, (right, 0.25 + rise, z), (1.4, 0.5 + rise, 1.1), MAT["lounge_velvet"])
    p.add_mesh("ShowNeon", p.root_tr, (0, 3.05, d - 0.2), (2.6, 0.22, 0.08), MAT["lounge_neon"], collider=False)
    if variant == "b":
        p.add_lod("VIPBox_L", p.root_tr, (left, 0.7, d * 0.4), (1.2, 1.4, 1.4), MAT["gold"])


def dress_buffet(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.2, hw - 1.2
    p.add_lod("HostStand", p.root_tr, (left, 0.55, 3.0), (1.2, 1.1, 0.7), MAT["casino_wood"])
    stations = {"S": 2, "M": 3, "L": 5}[size_key]
    for i in range(stations):
        z = 4.6 + i * 2.0
        if z > d - 2.4:
            break
        p.add_lod(f"Carving_L_{i}", p.root_tr, (left, 0.5, z), (1.3, 1.0, 1.4), MAT["chrome"])
        p.add_lod(f"Carving_R_{i}", p.root_tr, (right, 0.5, z), (1.3, 1.0, 1.4), MAT["chrome"])
        p.add_fbx(f"BoothTable_L_{i}", p.root_tr, (left + 1.5, 0, z), 0, "table")
    p.add_mesh("BuffetNeon", p.root_tr, (0, 2.9, d - 0.2), (2.2, 0.24, 0.08), MAT["neon_gold"], collider=False)
    if variant == "b":
        p.add_lod("DessertIsland", p.root_tr, (right, 0.5, 3.2), (1.2, 1.0, 1.2), MAT["diner_cream"])


def dress_chapel(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.15, hw - 1.15
    rows = {"S": 2, "M": 4, "L": 6}[size_key]
    for i in range(rows):
        z = 3.4 + i * 1.3
        if z > d - 3.2:
            break
        p.add_lod(f"Pew_L_{i}", p.root_tr, (left, 0.35, z), (1.5, 0.7, 0.55), MAT["casino_wood"])
        p.add_lod(f"Pew_R_{i}", p.root_tr, (right, 0.35, z), (1.5, 0.7, 0.55), MAT["casino_wood"])
    p.add_lod("Altar", p.root_tr, (left, 0.5, d - 2.4), (1.6, 1.0, 0.8), MAT["stucco"])
    p.add_mesh("AltarCloth", p.root_tr, (left, 1.04, d - 2.4), (1.7, 0.06, 0.9), MAT["diner_cream"], collider=False)
    p.add_mesh("ChapelNeon", p.root_tr, (0, 2.9, d - 0.2), (1.8, 0.2, 0.08), MAT["neon_gold"], collider=False)
    if variant == "b":
        p.add_lod("Kneeler", p.root_tr, (right, 0.25, d - 2.6), (1.2, 0.5, 0.5), MAT["lounge_velvet"])
    p.add_fbx("ChapelChair", p.root_tr, (right, 0, 3.0), -90, "chair")


def dress_pawn(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.2, hw - 1.2
    p.add_lod("PawnCounter", p.root_tr, (left, 0.55, min(d * 0.45, d - 3.4)), (1.5, 1.1, 0.8), MAT["pawn_trim"])
    p.add_fbx("PawnRegister", p.root_tr, (left, 1.12, min(d * 0.45, d - 3.4)), 180, "register", 0.85)
    racks = {"S": 2, "M": 3, "L": 4}[size_key]
    for i in range(racks):
        z = 3.2 + i * 1.4
        if z > d * 0.55:
            break
        p.add_lod(f"WallRack_L_{i}", p.root_tr, (left, 1.2, z), (0.35, 2.4, 1.1), MAT["pawn_rack"])
        p.add_lod(f"WallRack_R_{i}", p.root_tr, (right, 1.2, z), (0.35, 2.4, 1.1), MAT["pawn_rack"])
        p.add_mesh(f"GlassCase_R_{i}", p.root_tr, (right - 0.7, 0.7, z), (0.7, 1.4, 0.9), MAT["pawn_glass"], collider=False)
    split = d * 0.62
    gap = 2.6
    wing = (w - gap) * 0.5
    p.add_mesh("HiddenWall_L", p.root_tr, (-(gap * 0.5 + wing * 0.5), 1.8, split), (wing, 3.6, 0.12), MAT["pawn_wall"])
    p.add_mesh("HiddenWall_R", p.root_tr, (gap * 0.5 + wing * 0.5, 1.8, split), (wing, 3.6, 0.12), MAT["pawn_wall"])
    p.add_socket(p.root_tr, (0, 0, split), 0, False, "DoorSocket_Hidden")
    p.add_empty("ClearZone_Hidden", p.root_tr, (0, 0, split + 0.75))
    p.add_lod("BackroomTable", p.root_tr, (left, 0.4, d - 1.0), (1.4, 0.8, 0.7), MAT["pawn_office"])
    p.add_fbx("BackCabinet", p.root_tr, (right, 0, d - 2.3), -90, "cabinet")
    if variant == "b":
        p.add_lod("LedgerDesk", p.root_tr, (right, 0.4, d - 1.2), (1.1, 0.8, 0.6), MAT["casino_wood"])
    p.add_mesh("PawnNeon", p.root_tr, (0, 2.85, 0.2), (2.2, 0.2, 0.08), MAT["neon_gold"], collider=False)


def dress_fremont_bar(p, w, d, variant, size_key):
    hw = w * 0.5
    left, right = -hw + 1.15, hw - 1.15
    p.add_lod("BarBody", p.root_tr, (left, 0.55, d * 0.45), (0.9, 1.1, min(4.8, d * 0.5)), MAT["lounge_bar"])
    p.add_mesh("BarTop", p.root_tr, (left, 1.14, d * 0.45), (1.0, 0.08, min(4.9, d * 0.5)), MAT["lounge_bartop"], collider=False)
    for i, zoff in enumerate((-1.1, 0.0, 1.1)):
        p.add_fbx(f"BarStool_{i}", p.root_tr, (left + 0.95, 0, d * 0.45 + zoff), 90, "stool")
    # Interior echo of the Fremont Street Experience LED canopy.
    p.add_mesh("CanopyVault", p.root_tr, (0, 3.35, d * 0.5), (w - 0.6, 0.08, d - 0.8), MAT["neon_cyan"], collider=False)
    p.add_mesh("CanopyRib_L", p.root_tr, (-hw + 0.3, 3.15, d * 0.5), (0.08, 0.4, d - 1.0), MAT["neon_gold"], collider=False)
    p.add_mesh("CanopyRib_R", p.root_tr, (hw - 0.3, 3.15, d * 0.5), (0.08, 0.4, d - 1.0), MAT["neon_gold"], collider=False)
    p.add_mesh("FremontNeon", p.root_tr, (0, 2.7, d - 0.2), (2.4, 0.28, 0.08), MAT["neon_red"], collider=False)
    if variant == "a":
        p.add_lod("PoolTable", p.root_tr, (right, 0.45, d * 0.42), (1.3, 0.9, 2.1), MAT["felt"])
    else:
        p.add_lod("Booth", p.root_tr, (right, 0.45, d * 0.4), (1.3, 0.9, 1.8), MAT["lounge_velvet"])
        p.add_fbx("BoothTable", p.root_tr, (right, 0, d * 0.4), 0, "table")
    p.add_fbx("BackShelf", p.root_tr, (left, 1.2, d * 0.45), 90, "shelf")
    p.add_mesh("Bottle", p.root_tr, (left, 1.7, d * 0.42), (0.08, 0.28, 0.08), MAT["bottle"], mesh=MESH_CYL, collider=False)


SPECS = []


def add_spec(kind, category, marker, sizes, loft_l=False):
    for size_key, (w, d, size_i, lease, price) in sizes.items():
        for variant in ("a", "b"):
            SPECS.append(
                {
                    "kind": kind,
                    "category": category,
                    "marker": marker,
                    "size_key": size_key,
                    "size_i": size_i,
                    "w": w,
                    "d": d,
                    "variant": variant,
                    "lease": lease,
                    "price": price,
                    "loft": loft_l and size_key == "L",
                }
            )


add_spec(
    "casino",
    "Casino",
    "B",
    {
        "M": (16.0, 24.0, 1, 1800, 920000),
        "L": (24.0, 36.0, 2, 3200, 1800000),
        "XL": (36.0, 48.0, 2, 5400, 3200000),
    },
)
add_spec(
    "showroom",
    "Showroom",
    "N",
    {
        "S": (6.0, 8.0, 0, 420, 160000),
        "M": (10.0, 14.0, 1, 860, 340000),
        "L": (16.0, 24.0, 2, 1600, 720000),
    },
    loft_l=True,
)
add_spec(
    "buffet",
    "Buffet",
    "B",
    {
        "S": (6.0, 8.0, 0, 240, 88000),
        "M": (10.0, 14.0, 1, 460, 180000),
        "L": (16.0, 24.0, 2, 880, 360000),
    },
)
add_spec(
    "chapel",
    "WeddingChapel",
    "B",
    {
        "S": (6.0, 8.0, 0, 200, 76000),
        "M": (10.0, 14.0, 1, 380, 150000),
        "L": (16.0, 24.0, 2, 720, 310000),
    },
)
add_spec(
    "pawn",
    "PawnShop",
    "!",
    {
        "S": (6.0, 8.0, 0, 180, 64000),
        "M": (10.0, 14.0, 1, 340, 128000),
        "L": (16.0, 24.0, 2, 640, 260000),
    },
)
add_spec(
    "fremont_bar",
    "Bar",
    "N",
    {
        "S": (6.0, 8.0, 0, 190, 70000),
        "M": (10.0, 14.0, 1, 360, 148000),
        "L": (16.0, 24.0, 2, 680, 305000),
    },
)

DRESS = {
    "casino": dress_casino,
    "showroom": dress_showroom,
    "buffet": dress_buffet,
    "chapel": dress_chapel,
    "pawn": dress_pawn,
    "fremont_bar": dress_fremont_bar,
}

PALETTE = {
    "casino": (MAT["marble"], MAT["plaster"], MAT["millwork"], (1.0, 0.82, 0.55)),
    "showroom": (MAT["carpet"], MAT["plaster"], MAT["millwork"], (1.0, 0.72, 0.48)),
    "buffet": (MAT["tile"], MAT["plaster"], MAT["millwork"], (1.0, 0.86, 0.62)),
    "chapel": (MAT["marble"], MAT["plaster"], MAT["millwork"], (1.0, 0.9, 0.72)),
    "pawn": (MAT["wood_floor"], MAT["plaster"], MAT["millwork"], (1.0, 0.78, 0.5)),
    "fremont_bar": (MAT["wood_floor"], MAT["plaster"], MAT["millwork"], (1.0, 0.7, 0.42)),
}


def kit_yaml(name, category, size_i, variant_id, prefab_guid, footprint, lease, price, marker):
    fx, fy, fz = footprint
    return (
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
        f"  m_Script: {{fileID: 11500000, guid: {GUID_KIT}, type: 3}}\n  m_Name: {name}\n"
        "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit\n"
        f"  category: {category}\n  size: {size_i}\n  variantId: {variant_id}\n"
        f"  prefab: {{fileID: 100001, guid: {prefab_guid}, type: 3}}\n"
        f"  footprint: {{x: {fmt(fx)}, y: {fmt(fy)}, z: {fmt(fz)}}}\n"
        f"  defaultLeasePerDay: {lease}\n  defaultPurchasePrice: {price}\n  mapMarkers:\n  - {marker}\n"
    )


def main():
    for folder in [VEGAS, VEGAS / "Prefabs", VEGAS / "Kits", VEGAS / "Tools", VEGAS / "Editor"]:
        folder.mkdir(parents=True, exist_ok=True)
        write_folder_meta(folder)

    catalog = []
    for spec in SPECS:
        kind = spec["kind"]
        size_key = spec["size_key"]
        variant = spec["variant"]
        w, d = spec["w"], spec["d"]
        h = 3.6
        loft = spec["loft"]
        back_door = size_key in ("M", "L", "XL")
        floor, wall, trim, light = PALETTE[kind]
        prefab_name = f"LV_Sig_{kind}_{size_key}_{variant.upper()}"
        p = Prefab(prefab_name)
        build_shell(p, w, d, h, floor, wall, trim, back_door, loft)
        lights(p, w, d, h, light, size_key)
        DRESS[kind](p, w, d, variant, size_key)
        variant_id = f"{kind}-{size_key.lower()}-{variant}"
        p.add_hook_on(p.root_go, variant_id, CAT[spec["category"]], spec["lease"], spec["price"])
        prefab_path = VEGAS / "Prefabs" / f"{prefab_name}.prefab"
        prefab_path.write_text(p.finish(), encoding="utf-8")
        write_native_meta(prefab_path, 100001)
        prefab_guid = guid_for(str(prefab_path.relative_to(ROOT)).replace("\\", "/"))
        kit_name = prefab_name + "_Kit"
        kit_path = VEGAS / "Kits" / f"{kit_name}.asset"
        kit_path.write_text(
            kit_yaml(
                kit_name,
                CAT[spec["category"]],
                spec["size_i"],
                variant_id,
                prefab_guid,
                (w, 7.2 if loft else 3.6, d),
                spec["lease"],
                spec["price"],
                spec["marker"],
            ),
            encoding="utf-8",
        )
        write_native_meta(kit_path, 11400000)
        catalog.append(
            {
                "prefab": str(prefab_path.relative_to(ROOT)).replace("\\", "/"),
                "kit": str(kit_path.relative_to(ROOT)).replace("\\", "/"),
                "variantId": variant_id,
                "kind": kind,
                "size": size_key,
            }
        )
        print("wrote", prefab_name)

    catalog_path = VEGAS / "Tools" / "catalog.json"
    catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    write_text_meta(catalog_path)
    print(f"generated {len(catalog)} Vegas signature kits")


if __name__ == "__main__":
    main()
