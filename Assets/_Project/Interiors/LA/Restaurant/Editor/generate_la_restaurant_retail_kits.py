#!/usr/bin/env python3
"""Generate LA restaurant + retail interior prefab YAML without a Unity license.

Kits snap to a storefront door: main DoorSocket at floor-center of the 2.4 x 2.8 m
opening, local +Z into the interior. Footprints: S 6x8, M 10x14, L 16x24 meters.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

ROOT = Path("/agent/repos/Gabagool")
LA = ROOT / "Assets/_Project/Interiors/LA"
GUID_FILE = Path(__file__).with_name("core_script_guids.json")

# Existing project materials (reused).
MAT = {
    "diner_floor": "cd0d898d898c9e84bb57bc26f37ab012",
    "diner_wall": "02511007b87a45f4b9cb820610365f7c",
    "diner_booth": "4a1c2d88849681c4f863769e8944744d",
    "diner_cream": "a63a36c40735e4b43a9e8b5696c3c0ab",
    "diner_trim": "f0041f0c3431a0848a6a22bbff2f5ab0",
    "diner_black": "89bb173659d0de143a5f2f0451ab20cb",
    "ceiling": "b2681d24ea6ec8a478493d1f167da73d",
    "chrome": "9560b870c32c975428781104bdcb62e9",
    "steel": "3d22717291cd4a04ba49910e9d95ae69",
    "menu": "c3220e8d7d1c94c499dd65fd07cf4363",
    "neon_red": "180e109bb673d2243a4dba138300a1ca",
    "neon_cyan": "5e7a56d5346ad2c469bf6dafca82c983",
    "neon_gold": "cba540d8334646541a971236b474d3e6",
    "neon_green": "e975cf4259c3be24b8272a5a96113711",
    "pawn_floor": "9d4d267a7e558b84f8fb26a5e3adc23d",
    "pawn_wall": "dffb7be081494074abb942a5b8f8bcd6",
    "pawn_glass": "443cfea28ab5ee7478f17cdf32c188e5",
    "pawn_frame": "565aa6431001b6249b3a583caa79468e",
    "pawn_trim": "656400519e9610b43a9c7a9fdf1d8588",
    "pawn_item": "4650e9e2777b5ad4ebb8161d2216b205",
    "pawn_rack": "a1b2c3d4e5f6478899aabbccddeeff01",
    "pawn_silver": "a1b2c3d4e5f6478899aabbccddeeff02",
    "pawn_dark": "a1b2c3d4e5f6478899aabbccddeeff03",
    "pawn_box": "a1b2c3d4e5f6478899aabbccddeeff04",
    "bottle": "96aed9228bb6f074e94a09620389f14d",
    "lounge_velvet": "cdb2c0d80126a0a43ba3320f45568111",
    "lounge_glass": "a654fc618bf3cb548a28d0b0b2deaac5",
    "casino_wood": "35203d54b7e1f92419f6746f805b9a0e",
    "interior_lit": "3590d35e9f4c584c95f74dbe568d940a",
    "pbr_terracotta": "920969bbb0f6e3158572ff2fba30710f",
    "pbr_stucco_cream": "da9b72f71c1187b58190a1bebca5c463",
    "pbr_stucco_sand": "746f542622c3338df5186db7116a2f87",
    "pbr_aluminum": "da605d16e45a63e06e2d91ba52a8c310",
    "weathering": "575d35e996c24416aa7ba5351cfee442",
    "kenney_atlas": "4f7c9ea2848a8fc09edfa974d45e9720",
}

FBX = {
    "chair": "e074ceecb6ebf426c178be18f6256638",
    "stool": "2d9b5f8ef5f2f6a2d2604c0df54cc9c6",
    "table": "22d970df327a5a8f5ddc3ba876e782a2",
    "cabinet1": "1f90c120e36ea8d2545165506eb42068",
    "cabinet2": "09a719fa5a71e59d5bfedf0c4c040093",
    "light": "86fd7e19988eff0d52f0a20eee0cb93c",
    "shelf": "2ffd70bb6021c6e2b646be0b37ce594d",
    "shelf_large": "4e4ec49528f854c044bc0edd8c829f38",
    "bookshelf": "8f9840a672fc9c306be9f3338317cd06",
    "trash": "064882c64b31683d394dd99e8f07db49",
    "window": "10c62d0ea14bb879ae4e5cfc5df082ac",
    "door": "9e1ddc0978abf2fd90545ef1a40048e5",
    "door_double": "1e604028b238c8e55c2e36bf1011d67f",
    "register": "59fba4885669b03546a9d8a12809ec53",
    "register_self": "99b26e44930fd4ea1bc7a294988e61c7",
    "shelf_boxes": "ad9f853cd2fdaeac62217c0d37b2087a",
    "shelf_bags": "58f0bc3c3e3163bc37be3ddb03e4e709",
    "shelf_end": "1d8583344b83848618ac8cab5220608c",
    "display_cans": "f028f3b858480f7996d027cb536ef150",
    "display_small": "ffbee00340ecc24300545f3a5f96ac72",
}

FBX_XFORM = -8679921383154817045
FBX_GO = 919132149155446097

SIZES = {
    "S": (6.0, 8.0),
    "M": (10.0, 14.0),
    "L": (16.0, 24.0),
}

DOOR_W, DOOR_H = 2.4, 2.8
CLEAR_D, CLEAR_W = 1.5, 2.4
CEILING = 3.6
WALL_T = 0.16
STATIC_SHELL = 1 + 2 + 4 + 16 + 64  # GI, occluder, batching, occludee, reflection
STATIC_PROP = 1 + 4 + 16 + 64

CAT_RESTAURANT = 4
CAT_RETAIL = 5
SIZE_ENUM = {"S": 0, "M": 1, "L": 2}


def guid_for(rel: str) -> str:
    return hashlib.md5(("fabio-la-int-3:" + rel).encode()).hexdigest()


def load_mat_guids():
    for folder in (LA / "Restaurant/Materials", LA / "Retail/Materials"):
        if not folder.exists():
            continue
        for meta in folder.glob("*.mat.meta"):
            guid = None
            for line in meta.read_text().splitlines():
                if line.startswith("guid: "):
                    guid = line.split(": ", 1)[1].strip()
                    break
            if guid:
                MAT[meta.name.replace(".mat.meta", "")] = guid


def load_core_guids():
    if GUID_FILE.exists():
        return json.loads(GUID_FILE.read_text())
    return {}


def yaw_quat(yaw_deg: float):
    r = math.radians(yaw_deg) * 0.5
    return (0.0, math.sin(r), 0.0, math.cos(r))


def euler_quat(x, y, z):
    # Unity ZXY? Use yaw-only plus optional pitch for FBX z-up.
    cx, sx = math.cos(math.radians(x) * 0.5), math.sin(math.radians(x) * 0.5)
    cy, sy = math.cos(math.radians(y) * 0.5), math.sin(math.radians(y) * 0.5)
    cz, sz = math.cos(math.radians(z) * 0.5), math.sin(math.radians(z) * 0.5)
    # YXZ intrinsic matching common Unity yaw/pitch usage
    qw = cy * cx * cz + sy * sx * sz
    qx = cy * sx * cz + sy * cx * sz
    qy = sy * cx * cz - cy * sx * sz
    qz = cy * cx * sz - sy * sx * cz
    return (qx, qy, qz, qw)


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.next_id = 100000
        self.objects = []  # yaml chunks
        self.nodes = {}  # id -> dict
        self.root_go = None
        self.root_tr = None

    def nid(self) -> int:
        self.next_id += 1
        return self.next_id

    def add_go(self, name, parent_tr, pos, rot=(0, 0, 0, 1), scale=(1, 1, 1), static=0, active=1):
        go = self.nid()
        tr = self.nid()
        node = {
            "go": go,
            "tr": tr,
            "name": name,
            "parent": parent_tr,
            "pos": pos,
            "rot": rot,
            "scale": scale,
            "static": static,
            "active": active,
            "comps": [tr],
            "children": [],
            "kind": "empty",
        }
        self.nodes[tr] = node
        if parent_tr is not None:
            self.nodes[parent_tr]["children"].append(tr)
        else:
            self.root_go = go
            self.root_tr = tr
        return node

    def box(self, name, parent, pos, size, mat, collider=False, static=STATIC_PROP):
        node = self.add_go(name, parent, pos, scale=size, static=static)
        mf = self.nid()
        mr = self.nid()
        node["comps"].extend([mf, mr])
        node["kind"] = "mesh"
        node["mesh"] = ("10202", "0000000000000000e000000000000000", 0)
        node["mf"] = mf
        node["mr"] = mr
        node["mat"] = mat
        if collider:
            bc = self.nid()
            node["comps"].append(bc)
            node["bc"] = bc
            node["bc_size"] = (1, 1, 1)
            node["bc_center"] = (0, 0, 0)
        return node

    def cyl(self, name, parent, pos, size, mat, collider=False, static=STATIC_PROP):
        node = self.box(name, parent, pos, size, mat, collider, static)
        node["mesh"] = ("10206", "0000000000000000e000000000000000", 0)
        return node

    def light(self, name, parent, pos, color, intensity, range_, baked=True):
        node = self.add_go(name, parent, pos, static=0)
        lid = self.nid()
        node["comps"].append(lid)
        node["kind"] = "light"
        node["light"] = lid
        node["light_color"] = color
        node["light_intensity"] = intensity
        node["light_range"] = range_
        node["light_baked"] = baked
        return node

    def socket(self, name, parent, pos, yaw, main, core):
        node = self.add_go(name, parent, pos, rot=yaw_quat(yaw), static=0)
        node["kind"] = "socket"
        if core.get("door"):
            mb = self.nid()
            node["comps"].append(mb)
            node["mb"] = mb
            node["script"] = core["door"]
            node["script_fields"] = {
                "openingSize": "{x: 2.4, y: 2.8}",
                "isMainEntrance": "1" if main else "0",
            }
            node["script_id"] = "Gabagool.Interiors.LA.LAInteriorDoorSocket"
        return node

    def hook(self, node, core, business_id, category, lease, price):
        if not core.get("hook"):
            node["ownership"] = {
                "businessId": business_id,
                "category": category,
                "leasePerDay": lease,
                "purchasePrice": price,
            }
            return
        mb = self.nid()
        node["comps"].append(mb)
        node["hook"] = mb
        node["hook_script"] = core["hook"]
        node["hook_fields"] = {
            "businessId": business_id,
            "category": str(category),
            "leasePerDay": str(lease),
            "purchasePrice": str(price),
            "leasable": "1",
            "purchasable": "1",
        }

    def fbx(self, name, parent, pos, yaw, guid, z_up=True, scale=1.0, collider=False, collider_size=(0.6, 0.9, 0.6)):
        pivot = self.add_go(name, parent, pos, rot=yaw_quat(yaw), static=STATIC_PROP)
        inst = self.nid()
        stripped = self.nid()
        pivot["kind"] = "fbx_pivot"
        pivot["fbx"] = {
            "inst": inst,
            "stripped": stripped,
            "guid": guid,
            "z_up": z_up,
            "scale": scale,
            "name": name,
        }
        pivot["children"].append(("stripped", stripped))
        if collider:
            bc = self.nid()
            pivot["comps"].append(bc)
            pivot["bc"] = bc
            pivot["bc_size"] = collider_size
            pivot["bc_center"] = (0, collider_size[1] * 0.5, 0)
        return pivot

    def lod(self, node, renderer_ids, size=2.0):
        lod = self.nid()
        node["comps"].append(lod)
        node["lod"] = lod
        node["lod_renderers"] = renderer_ids
        node["lod_size"] = size

    def emit(self) -> str:
        chunks = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
        # emit nodes in insertion order via walking tree
        order = []

        def walk(tr):
            order.append(tr)
            for ch in self.nodes[tr]["children"]:
                if isinstance(ch, tuple):
                    continue
                walk(ch)

        walk(self.root_tr)
        for tr in order:
            chunks.append(self._emit_node(self.nodes[tr]))
        # FBX instances after hierarchy so stripped transforms exist conceptually
        for tr in order:
            node = self.nodes[tr]
            if node.get("fbx"):
                chunks.append(self._emit_fbx(node))
        return "\n".join(chunks) + "\n"

    def _children_yaml(self, node):
        ids = []
        for ch in node["children"]:
            if isinstance(ch, tuple):
                ids.append(ch[1])
            else:
                ids.append(ch)
        if not ids:
            return "  m_Children: []"
        lines = ["  m_Children:"]
        for i in ids:
            lines.append(f"  - {{fileID: {i}}}")
        return "\n".join(lines)

    def _emit_node(self, n):
        comps = "\n".join(f"  - component: {{fileID: {c}}}" for c in n["comps"])
        parent = 0 if n["parent"] is None else n["parent"]
        qx, qy, qz, qw = n["rot"]
        px, py, pz = n["pos"]
        sx, sy, sz = n["scale"]
        out = []
        out.append(f"--- !u!1 &{n['go']}")
        out.append("GameObject:")
        out.append("  m_ObjectHideFlags: 0")
        out.append("  m_CorrespondingSourceObject: {fileID: 0}")
        out.append("  m_PrefabInstance: {fileID: 0}")
        out.append("  m_PrefabAsset: {fileID: 0}")
        out.append("  serializedVersion: 6")
        out.append("  m_Component:")
        out.append(comps)
        out.append("  m_Layer: 0")
        out.append(f"  m_Name: {n['name']}")
        out.append("  m_TagString: Untagged")
        out.append("  m_Icon: {fileID: 0}")
        out.append("  m_NavMeshLayer: 0")
        out.append(f"  m_StaticEditorFlags: {n['static']}")
        out.append(f"  m_IsActive: {n['active']}")
        out.append(f"--- !u!4 &{n['tr']}")
        out.append("Transform:")
        out.append("  m_ObjectHideFlags: 0")
        out.append("  m_CorrespondingSourceObject: {fileID: 0}")
        out.append("  m_PrefabInstance: {fileID: 0}")
        out.append("  m_PrefabAsset: {fileID: 0}")
        out.append(f"  m_GameObject: {{fileID: {n['go']}}}")
        out.append("  serializedVersion: 2")
        out.append(f"  m_LocalRotation: {{x: {qx:.7f}, y: {qy:.7f}, z: {qz:.7f}, w: {qw:.7f}}}")
        out.append(f"  m_LocalPosition: {{x: {px:.5f}, y: {py:.5f}, z: {pz:.5f}}}")
        out.append(f"  m_LocalScale: {{x: {sx:.5f}, y: {sy:.5f}, z: {sz:.5f}}}")
        out.append("  m_ConstrainProportionsScale: 0")
        out.append(self._children_yaml(n))
        out.append(f"  m_Father: {{fileID: {parent}}}")
        out.append("  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}")
        if n["kind"] == "mesh":
            fid, guid, typ = n["mesh"]
            out.append(f"--- !u!33 &{n['mf']}")
            out.append("MeshFilter:")
            out.append("  m_ObjectHideFlags: 0")
            out.append("  m_CorrespondingSourceObject: {fileID: 0}")
            out.append("  m_PrefabInstance: {fileID: 0}")
            out.append("  m_PrefabAsset: {fileID: 0}")
            out.append(f"  m_GameObject: {{fileID: {n['go']}}}")
            out.append(f"  m_Mesh: {{fileID: {fid}, guid: {guid}, type: {typ}}}")
            out.append(self._mesh_renderer(n["mr"], n["go"], n["mat"]))
        if n.get("bc"):
            cx, cy, cz = n["bc_center"]
            bx, by, bz = n["bc_size"]
            out.append(f"--- !u!65 &{n['bc']}")
            out.append("BoxCollider:")
            out.append("  m_ObjectHideFlags: 0")
            out.append("  m_CorrespondingSourceObject: {fileID: 0}")
            out.append("  m_PrefabInstance: {fileID: 0}")
            out.append("  m_PrefabAsset: {fileID: 0}")
            out.append(f"  m_GameObject: {{fileID: {n['go']}}}")
            out.append("  m_Material: {fileID: 0}")
            out.append("  m_IncludeLayers:")
            out.append("    serializedVersion: 2")
            out.append("    m_Bits: 0")
            out.append("  m_ExcludeLayers:")
            out.append("    serializedVersion: 2")
            out.append("    m_Bits: 0")
            out.append("  m_LayerOverridePriority: 0")
            out.append("  m_IsTrigger: 0")
            out.append("  m_ProvidesContacts: 0")
            out.append("  m_Enabled: 1")
            out.append("  serializedVersion: 3")
            out.append(f"  m_Size: {{x: {bx}, y: {by}, z: {bz}}}")
            out.append(f"  m_Center: {{x: {cx}, y: {cy}, z: {cz}}}")
        if n["kind"] == "light":
            out.append(self._light(n))
        if n.get("mb"):
            out.append(self._mono(n["mb"], n["go"], n["script"], n["script_id"], n["script_fields"]))
        if n.get("hook"):
            out.append(self._mono(n["hook"], n["go"], n["hook_script"], "Gabagool.Interiors.LA.LAInteriorOwnershipHook", n["hook_fields"]))
        if n.get("lod"):
            out.append(self._lod(n))
        return "\n".join(out)

    def _mesh_renderer(self, mr, go, mat):
        return "\n".join([
            f"--- !u!23 &{mr}",
            "MeshRenderer:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {go}}}",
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
        ])

    def _light(self, n):
        r, g, b = n["light_color"]
        bake = 2 if n["light_baked"] else 4
        return "\n".join([
            f"--- !u!108 &{n['light']}",
            "Light:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {n['go']}}}",
            "  m_Enabled: 1",
            "  serializedVersion: 13",
            "  m_Type: 2",
            f"  m_Color: {{r: {r}, g: {g}, b: {b}, a: 1}}",
            f"  m_Intensity: {n['light_intensity']}",
            f"  m_Range: {n['light_range']}",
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
            "    m_CullingMatrixOverride:",
            "      e00: 1",
            "      e01: 0",
            "      e02: 0",
            "      e03: 0",
            "      e10: 0",
            "      e11: 1",
            "      e12: 0",
            "      e13: 0",
            "      e20: 0",
            "      e21: 0",
            "      e22: 1",
            "      e23: 0",
            "      e30: 0",
            "      e31: 0",
            "      e32: 0",
            "      e33: 1",
            "    m_UseCullingMatrixOverride: 0",
            "  m_Cookie: {fileID: 0}",
            "  m_DrawHalo: 0",
            "  m_Flare: {fileID: 0}",
            "  m_RenderMode: 0",
            "  m_CullingMask:",
            "    serializedVersion: 2",
            "    m_Bits: 4294967295",
            "  m_RenderingLayerMask: 1",
            f"  m_Lightmapping: {bake}",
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
        ])

    def _mono(self, mb, go, script_guid, class_id, fields):
        lines = [
            f"--- !u!114 &{mb}",
            "MonoBehaviour:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {go}}}",
            "  m_Enabled: 1",
            "  m_EditorHideFlags: 0",
            f"  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}",
            "  m_Name: ",
            f"  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.{class_id.split('.')[-1]}",
        ]
        for k, v in fields.items():
            lines.append(f"  {k}: {v}")
        return "\n".join(lines)

    def _lod(self, n):
        rends = "\n".join(f"    - renderer: {{fileID: {r}}}" for r in n["lod_renderers"])
        return "\n".join([
            f"--- !u!205 &{n['lod']}",
            "LODGroup:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {n['go']}}}",
            "  serializedVersion: 2",
            "  m_LocalReferencePoint: {x: 0, y: 0, z: 0}",
            f"  m_Size: {n['lod_size']}",
            "  m_FadeMode: 0",
            "  m_AnimateCrossFading: 0",
            "  m_LastLODIsBillboard: 0",
            "  m_LODs:",
            "  - screenRelativeHeight: 0.18",
            "    fadeTransitionWidth: 0.15",
            "    renderers:",
            rends if rends else "    - renderer: {fileID: 0}",
            "  - screenRelativeHeight: 0.04",
            "    fadeTransitionWidth: 0.1",
            "    renderers: []",
            "  m_Enabled: 1",
        ])

    def _emit_fbx(self, n):
        f = n["fbx"]
        guid = f["guid"]
        sc = f["scale"]
        if f["z_up"]:
            rx, ry, rz, rw = euler_quat(-90, 0, 0)
        else:
            rx, ry, rz, rw = (0, 0, 0, 1)
        mods = []

        def mod(fid, path, value):
            mods.append(f"    - target: {{fileID: {fid}, guid: {guid}, type: 3}}")
            mods.append(f"      propertyPath: {path}")
            mods.append(f"      value: {value}")
            mods.append("      objectReference: {fileID: 0}")

        mod(FBX_XFORM, "m_LocalPosition.x", "0")
        mod(FBX_XFORM, "m_LocalPosition.y", "0")
        mod(FBX_XFORM, "m_LocalPosition.z", "0")
        mod(FBX_XFORM, "m_LocalRotation.x", f"{rx:.7f}")
        mod(FBX_XFORM, "m_LocalRotation.y", f"{ry:.7f}")
        mod(FBX_XFORM, "m_LocalRotation.z", f"{rz:.7f}")
        mod(FBX_XFORM, "m_LocalRotation.w", f"{rw:.7f}")
        mod(FBX_XFORM, "m_LocalScale.x", f"{sc}")
        mod(FBX_XFORM, "m_LocalScale.y", f"{sc}")
        mod(FBX_XFORM, "m_LocalScale.z", f"{sc}")
        mod(FBX_GO, "m_Name", f["name"] + "_Mesh")
        body = "\n".join(mods)
        return "\n".join([
            f"--- !u!1001 &{f['inst']}",
            "PrefabInstance:",
            "  m_ObjectHideFlags: 0",
            "  serializedVersion: 2",
            "  m_Modification:",
            "    serializedVersion: 3",
            f"    m_TransformParent: {{fileID: {n['tr']}}}",
            "    m_Modifications:",
            body,
            "    m_RemovedComponents: []",
            "    m_RemovedGameObjects: []",
            "    m_AddedGameObjects: []",
            "    m_AddedComponents: []",
            f"  m_SourcePrefab: {{fileID: 100100000, guid: {guid}, type: 3}}",
            f"--- !u!4 &{f['stripped']} stripped",
            "Transform:",
            f"  m_CorrespondingSourceObject: {{fileID: {FBX_XFORM}, guid: {guid}, type: 3}}",
            f"  m_PrefabInstance: {{fileID: {f['inst']}}}",
            "  m_PrefabAsset: {fileID: 0}",
        ])


def write_meta_prefab(path: Path):
    rel = str(path.relative_to(ROOT))
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "PrefabImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_native(path: Path, main_id: int):
    rel = str(path.relative_to(ROOT))
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        f"  mainObjectFileID: {main_id}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def prices(category, size):
    table = {
        ("Restaurant", "S"): (160, 72000),
        ("Restaurant", "M"): (310, 155000),
        ("Restaurant", "L"): (540, 310000),
        ("Retail", "S"): (140, 64000),
        ("Retail", "M"): (280, 138000),
        ("Retail", "L"): (490, 275000),
    }
    return table[(category, size)]


def palette(kind, variant):
    if kind == "Diner":
        if variant == "A":
            return dict(floor=MAT["diner_floor"], wall=MAT["diner_wall"], trim=MAT["diner_trim"],
                        seat=MAT["diner_booth"], top=MAT["diner_cream"], accent=MAT["neon_red"],
                        light=(1.0, 0.93, 0.80))
        return dict(floor=MAT["M_LA_Kitchen_Tile"], wall=MAT["pbr_stucco_cream"], trim=MAT["neon_cyan"],
                    seat=MAT["lounge_velvet"], top=MAT["diner_cream"], accent=MAT["neon_cyan"],
                    light=(0.85, 0.95, 1.0))
    if kind == "TacoBurger":
        if variant == "A":
            return dict(floor=MAT["M_LA_Taco_Floor"], wall=MAT["M_LA_Taco_Wall"], trim=MAT["M_LA_Taco_Trim"],
                        seat=MAT["diner_booth"], top=MAT["casino_wood"], accent=MAT["neon_gold"],
                        light=(1.0, 0.88, 0.70))
        return dict(floor=MAT["pbr_terracotta"], wall=MAT["pbr_stucco_sand"], trim=MAT["neon_green"],
                    seat=MAT["M_LA_Taco_Trim"], top=MAT["diner_cream"], accent=MAT["neon_green"],
                    light=(1.0, 0.92, 0.78))
    if kind == "Steakhouse":
        if variant == "A":
            return dict(floor=MAT["M_LA_Sitdown_Floor"], wall=MAT["M_LA_Sitdown_Wall"], trim=MAT["casino_wood"],
                        seat=MAT["lounge_velvet"], top=MAT["M_LA_Sitdown_Cloth"], accent=MAT["neon_gold"],
                        light=(1.0, 0.86, 0.72))
        return dict(floor=MAT["casino_wood"], wall=MAT["pbr_stucco_cream"], trim=MAT["M_LA_Sitdown_Wall"],
                    seat=MAT["diner_booth"], top=MAT["diner_cream"], accent=MAT["neon_red"],
                    light=(1.0, 0.90, 0.80))
    if kind == "Boutique":
        if variant == "A":
            return dict(floor=MAT["M_LA_Boutique_Floor"], wall=MAT["M_LA_Boutique_Wall"], trim=MAT["M_LA_Boutique_Accent"],
                        seat=MAT["lounge_velvet"], top=MAT["chrome"], accent=MAT["neon_gold"],
                        light=(1.0, 0.95, 0.90))
        return dict(floor=MAT["interior_lit"], wall=MAT["pbr_stucco_cream"], trim=MAT["pawn_trim"],
                    seat=MAT["diner_booth"], top=MAT["casino_wood"], accent=MAT["neon_cyan"],
                    light=(0.95, 0.95, 1.0))
    if kind == "Convenience":
        if variant == "A":
            return dict(floor=MAT["M_LA_Convenience_Floor"], wall=MAT["M_LA_Convenience_Wall"], trim=MAT["neon_green"],
                        seat=MAT["steel"], top=MAT["chrome"], accent=MAT["neon_green"],
                        light=(0.95, 1.0, 0.92))
        return dict(floor=MAT["pawn_floor"], wall=MAT["M_LA_Convenience_Wall"], trim=MAT["neon_red"],
                    seat=MAT["casino_wood"], top=MAT["steel"], accent=MAT["neon_red"],
                    light=(1.0, 0.94, 0.86))
    if kind == "Souvenir":
        if variant == "A":
            return dict(floor=MAT["M_LA_Boutique_Floor"], wall=MAT["pbr_stucco_sand"], trim=MAT["neon_gold"],
                        seat=MAT["casino_wood"], top=MAT["diner_cream"], accent=MAT["neon_gold"],
                        light=(1.0, 0.94, 0.82))
        return dict(floor=MAT["diner_floor"], wall=MAT["M_LA_Convenience_Wall"], trim=MAT["neon_cyan"],
                    seat=MAT["M_LA_Boutique_Accent"], top=MAT["chrome"], accent=MAT["neon_cyan"],
                    light=(0.95, 0.97, 1.0))
    return dict(floor=MAT["M_LA_Convenience_Floor"], wall=MAT["M_LA_Convenience_Wall"], trim=MAT["neon_green"],
                seat=MAT["steel"], top=MAT["chrome"], accent=MAT["neon_green"],
                light=(0.95, 1.0, 0.92))


def build_shell(p: Prefab, root, width, depth, ceiling, pal, back_name):
    hw = width * 0.5
    mid = depth * 0.5
    # Floor / ceiling
    p.box("Floor", root, (0, -0.04, mid), (width, 0.08, depth), pal["floor"], collider=True, static=STATIC_SHELL)
    p.box("Ceiling", root, (0, ceiling + 0.05, mid), (width, 0.10, depth), MAT["ceiling"], collider=False, static=STATIC_SHELL)
    # Side / back walls
    p.box("Wall_Left", root, (-hw + WALL_T * 0.5, ceiling * 0.5, mid), (WALL_T, ceiling, depth), pal["wall"], True, STATIC_SHELL)
    p.box("Wall_Right", root, (hw - WALL_T * 0.5, ceiling * 0.5, mid), (WALL_T, ceiling, depth), pal["wall"], True, STATIC_SHELL)
    # Front wall with 2.4 x 2.8 opening
    side = (width - DOOR_W) * 0.5
    p.box("Wall_Front_L", root, (-DOOR_W * 0.5 - side * 0.5, ceiling * 0.5, WALL_T * 0.5), (side, ceiling, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("Wall_Front_R", root, (DOOR_W * 0.5 + side * 0.5, ceiling * 0.5, WALL_T * 0.5), (side, ceiling, WALL_T), pal["wall"], True, STATIC_SHELL)
    header_h = ceiling - DOOR_H
    p.box("Wall_Front_Header", root, (0, DOOR_H + header_h * 0.5, WALL_T * 0.5), (DOOR_W, header_h, WALL_T), pal["wall"], False, STATIC_SHELL)
    # Back wall with matching opening
    p.box("Wall_Back_L", root, (-DOOR_W * 0.5 - side * 0.5, ceiling * 0.5, depth - WALL_T * 0.5), (side, ceiling, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("Wall_Back_R", root, (DOOR_W * 0.5 + side * 0.5, ceiling * 0.5, depth - WALL_T * 0.5), (side, ceiling, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("Wall_Back_Header", root, (0, DOOR_H + header_h * 0.5, depth - WALL_T * 0.5), (DOOR_W, header_h, WALL_T), pal["wall"], False, STATIC_SHELL)
    # Door frames (visual, no collider in the opening)
    p.box("DoorFrame_Main_L", root, (-DOOR_W * 0.5 - 0.05, DOOR_H * 0.5, 0.08), (0.10, DOOR_H, 0.12), pal["trim"], False, STATIC_SHELL)
    p.box("DoorFrame_Main_R", root, (DOOR_W * 0.5 + 0.05, DOOR_H * 0.5, 0.08), (0.10, DOOR_H, 0.12), pal["trim"], False, STATIC_SHELL)
    p.box("DoorFrame_Main_T", root, (0, DOOR_H + 0.05, 0.08), (DOOR_W + 0.2, 0.10, 0.12), pal["trim"], False, STATIC_SHELL)
    p.box(f"DoorFrame_{back_name}_L", root, (-DOOR_W * 0.5 - 0.05, DOOR_H * 0.5, depth - 0.08), (0.10, DOOR_H, 0.12), pal["trim"], False, STATIC_SHELL)
    p.box(f"DoorFrame_{back_name}_R", root, (DOOR_W * 0.5 + 0.05, DOOR_H * 0.5, depth - 0.08), (0.10, DOOR_H, 0.12), pal["trim"], False, STATIC_SHELL)
    p.box(f"DoorFrame_{back_name}_T", root, (0, DOOR_H + 0.05, depth - 0.08), (DOOR_W + 0.2, 0.10, 0.12), pal["trim"], False, STATIC_SHELL)
    # Trim band
    p.box("Trim_Left", root, (-hw + 0.10, 3.15, mid), (0.04, 0.10, depth - 0.3), pal["trim"], False, STATIC_SHELL)
    p.box("Trim_Right", root, (hw - 0.10, 3.15, mid), (0.04, 0.10, depth - 0.3), pal["trim"], False, STATIC_SHELL)
    # Side windows
    win_z = [depth * 0.28, depth * 0.55]
    for i, z in enumerate(win_z):
        p.fbx(f"Window_L_{i}", root, (-hw + 0.10, 1.1, z), 90, FBX["window"], True, 0.85, False)
        p.fbx(f"Window_R_{i}", root, (hw - 0.10, 1.1, z), -90, FBX["window"], True, 0.85, False)
    # Baseboards
    p.box("Base_Left", root, (-hw + 0.10, 0.08, mid), (0.04, 0.16, depth - 0.2), pal["trim"], False, STATIC_SHELL)
    p.box("Base_Right", root, (hw - 0.10, 0.08, mid), (0.04, 0.16, depth - 0.2), pal["trim"], False, STATIC_SHELL)


def add_lights(p, root, width, depth, ceiling, pal, size):
    count = {"S": 3, "M": 5, "L": 8}[size]
    zs = [depth * (i + 1) / (count + 1) for i in range(count)]
    xs = [0.0] * count
    if width >= 10:
        xs = [(-width * 0.22 if i % 2 == 0 else width * 0.22) for i in range(count)]
    for i, (x, z) in enumerate(zip(xs, zs)):
        p.fbx(f"CeilingFixture_{i}", root, (x, ceiling, z), 0, FBX["light"], True, 1.0, False)
        p.light(f"BakedLight_{i}", root, (x, ceiling - 0.45, z), pal["light"], 4.5 if size != "L" else 5.2, 8.0 if size == "S" else 11.0, baked=True)
    # One capped realtime accent
    p.light("RealtimeAccent", root, (0, 2.6, 1.8), pal["light"], 1.6, 6.0, baked=False)


def kitchen_block(p, root, width, depth, pal, size, taco=False):
    hw = width * 0.5
    kitchen_d = max(3.1, depth * 0.32)
    pass_z = depth - kitchen_d
    # Centered 1.9 m staff opening so the 1.2 m aisle runs straight to the kitchen door.
    open_half = 0.95
    left_w = hw - WALL_T - open_half
    right_w = hw - WALL_T - open_half
    p.box("KitchenWall_L", root, (-open_half - left_w * 0.5, CEILING * 0.5, pass_z), (left_w, CEILING, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("KitchenWall_R", root, (open_half + right_w * 0.5, CEILING * 0.5, pass_z), (right_w, CEILING, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("PassShelf", root, (-hw + 1.6, 1.15, pass_z - 0.12), (min(2.2, left_w - 0.4), 0.08, 0.36), MAT["steel"], False)
    p.box("PassHeader", root, (-hw + 1.6, 2.35, pass_z - 0.02), (min(2.2, left_w - 0.4), 0.12, 0.10), pal["trim"], False)
    p.box("KitchenFloor", root, (0, 0.01, (pass_z + depth) * 0.5), (width - 0.3, 0.02, kitchen_d - 0.2), MAT["M_LA_Kitchen_Tile"], False, STATIC_SHELL)
    furn_z = pass_z + 0.65
    p.fbx("Cabinet_L", root, (-hw + 0.7, 0, furn_z), 90, FBX["cabinet1"], True, 1.0, True, (1.05, 1.55, 1.05))
    range_z = min(furn_z + 1.15, depth - CLEAR_D - 0.45)
    p.box("Range", root, (-hw + 0.7, 0.5, range_z), (0.85, 1.0, 0.65), MAT["steel"], True)
    if size != "S":
        p.box("Hood", root, (-hw + 0.7, 2.4, range_z), (1.0, 0.4, 0.7), MAT["pbr_aluminum"], False)
        p.fbx("Cabinet_L2", root, (-hw + 0.7, 0, min(furn_z + 2.1, depth - CLEAR_D - 0.6)), 90, FBX["cabinet2"], True, 1.0, True, (1.05, 1.55, 1.05))
    if taco:
        p.box("Plancha", root, (-hw + 1.7, 0.95, pass_z + 0.55), (1.2, 0.12, 0.55), MAT["steel"], False)
    return pass_z


def stockroom_block(p, root, width, depth, pal, size):
    hw = width * 0.5
    stock_d = max(3.1, depth * 0.30)
    wall_z = depth - stock_d
    open_half = 0.95
    left_w = hw - WALL_T - open_half
    right_w = hw - WALL_T - open_half
    p.box("StockWall_L", root, (-open_half - left_w * 0.5, CEILING * 0.5, wall_z), (left_w, CEILING, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("StockWall_R", root, (open_half + right_w * 0.5, CEILING * 0.5, wall_z), (right_w, CEILING, WALL_T), pal["wall"], True, STATIC_SHELL)
    p.box("StockFloor", root, (0, 0.01, (wall_z + depth) * 0.5), (width - 0.3, 0.02, stock_d - 0.2), pal["floor"], False, STATIC_SHELL)
    furn_z = min(wall_z + 0.75, depth - CLEAR_D - 0.75)
    p.fbx("StockShelf_L", root, (-hw + 0.55, 0, furn_z), 90, FBX["shelf_boxes"], False, 1.8, True, (0.8, 1.6, 1.4))
    if size != "S":
        p.box("StockCrate_A", root, (-hw + 0.7, 0.35, furn_z + 1.2), (0.65, 0.7, 0.65), MAT["pawn_box"], True)
    return wall_z


def counter(p, root, x, z, width, pal, register=True):
    p.box("CounterBody", root, (x, 0.52, z), (width, 1.04, 0.70), pal["seat"], True)
    p.box("CounterTop", root, (x, 1.07, z), (width + 0.08, 0.06, 0.78), pal["top"], False)
    if register:
        p.fbx("Register", root, (x + width * 0.28, 1.10, z), 180, FBX["register"], False, 0.85, False)


def booth(p, root, name, x, z, pal):
    node = p.add_go(name, root, (x, 0, z), static=STATIC_PROP)
    tr = node["tr"]
    p.box(name + "_SeatA", tr, (0, 0.25, -0.55), (1.55, 0.50, 0.48), pal["seat"], True)
    p.box(name + "_BackA", tr, (0, 0.70, -0.78), (1.55, 0.50, 0.10), pal["seat"], False)
    p.box(name + "_SeatB", tr, (0, 0.25, 0.55), (1.55, 0.50, 0.48), pal["seat"], True)
    p.box(name + "_BackB", tr, (0, 0.70, 0.78), (1.55, 0.50, 0.10), pal["seat"], False)
    p.box(name + "_Table", tr, (0, 0.74, 0), (1.35, 0.06, 0.62), pal["top"], False)
    p.box(name + "_Leg", tr, (0, 0.36, 0), (0.10, 0.72, 0.10), MAT["chrome"], False)
    if node.get("mr"):
        pass
    p.lod(node, [], size=2.2)
    return node


def dress_diner(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    pass_z = kitchen_block(p, root, width, depth, pal, size, taco=False)
    # Counter in front of pass, left of center aisle on variant B
    cw = min(1.7, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), pass_z - 0.85, cw, pal)
    # Stools along counter, clear of 1.2 m aisle at x=0? keep stools off the aisle
    stool_z = pass_z - 1.55
    stool_xs = (-2.05, -1.5, 1.5, 2.05) if size != "S" else (-2.05, 2.05)
    for i, x in enumerate(stool_xs):
        p.fbx(f"Stool_{i}", root, (x, 0, stool_z), 0, FBX["stool"], True, 0.85, True, (0.5, 0.9, 0.5))
    # Booths along walls, skip door clear zones
    zs = []
    z = 2.3
    while z < pass_z - 1.6:
        zs.append(z)
        z += 2.3 if size != "S" else 2.1
    for i, z in enumerate(zs):
        booth(p, root, f"Booth_L_{i}", -hw + 1.15, z, pal)
        if width >= 10:
            booth(p, root, f"Booth_R_{i}", hw - 1.15, z, pal)
        elif variant == "B":
            booth(p, root, f"Booth_R_{i}", hw - 1.15, z, pal)
    p.box("MenuBoard", root, (-hw + 1.3, 2.7, pass_z - 0.12), (1.8, 0.9, 0.05), MAT["menu"], False)
    p.box("CoffeeUrn", root, (-hw + 0.55, 1.25, pass_z - 1.7), (0.45, 0.7, 0.45), MAT["chrome"], True)
    p.box("PastryCase", root, (-hw + 0.55, 0.7, 1.9), (0.65, 1.3, 0.65), MAT["lounge_glass"], True)
    p.box("NeonSign", root, (0, 3.05, 0.22), (2.2, 0.28, 0.06), pal["accent"], False)
    p.fbx("Trash", root, (-hw + 0.45, 0, 1.85), 0, FBX["trash"], True, 1.0, False)


def dress_taco(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    pass_z = kitchen_block(p, root, width, depth, pal, size, taco=True)
    # Service counter closer to the front for counter-service, still past the 1.5 m clear zone
    cz = 3.3 if size == "S" else 4.0
    # Counter sits left of a 1.4 m right-hand path to the kitchen.
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), cz, cw, pal)
    p.box("SalsaBar", root, (-hw + 0.7, 0.55, cz + 1.3), (0.7, 1.1, 1.4), pal["trim"], True)
    # Queue posts stay outside the 1.2 m center path
    p.cyl("QueuePost_L", root, (-1.15, 0.5, 2.2), (0.08, 0.5, 0.08), MAT["chrome"], True)
    p.cyl("QueuePost_R", root, (1.15, 0.5, 2.2), (0.08, 0.5, 0.08), MAT["chrome"], True)
    # Limited seating on the sides past the counter
    z = cz + 2.0
    i = 0
    while z < pass_z - 1.4:
        p.fbx(f"Table_{i}", root, (-hw + 1.3, 0, z), 0, FBX["table"], True, 0.55, True, (1.1, 0.75, 1.1))
        p.fbx(f"Chair_{i}a", root, (-hw + 1.3, 0, z - 0.7), 0, FBX["chair"], True, 0.7, False)
        if width >= 10:
            p.fbx(f"TableR_{i}", root, (hw - 1.3, 0, z), 0, FBX["table"], True, 0.55, True, (1.1, 0.75, 1.1))
            p.fbx(f"ChairR_{i}", root, (hw - 1.3, 0, z + 0.7), 180, FBX["chair"], True, 0.7, False)
        z += 2.2
        i += 1
    if variant == "B":
        p.fbx("SelfRegister", root, (-hw + 0.7, 0, 2.4), 90, FBX["register_self"], False, 1.0, True, (0.7, 1.1, 0.6))
    p.box("MenuBoard", root, (0, 2.55, cz + 0.5), (2.6, 0.8, 0.05), MAT["menu"], False)
    p.box("NeonTaco", root, (0, 3.05, 0.22), (1.6, 0.26, 0.06), pal["accent"], False)


def dress_sitdown(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    pass_z = kitchen_block(p, root, width, depth, pal, size, taco=False)
    # Host stand just past the clear zone, offset so the 1.2 m path stays open
    hx = -hw + 0.85 if variant == "A" else hw - 0.85
    p.box("HostStand", root, (hx, 0.55, 2.0), (0.7, 1.1, 0.5), pal["trim"], True)
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), pass_z - 0.9, cw, pal)
    # Dining tables on a grid, keep center aisle >= 1.2 m
    aisle = 1.4
    col_x = []
    if width < 8:
        col_x = [-hw + 1.5, hw - 1.5]
    elif width < 12:
        col_x = [-hw + 1.7, hw - 1.7]
    else:
        col_x = [-hw + 2.0, -2.4, 2.4, hw - 2.0]
    z = 3.4
    idx = 0
    while z < pass_z - 1.8:
        for x in col_x:
            if abs(x) < aisle * 0.5 + 0.4:
                continue
            p.fbx(f"DineTable_{idx}", root, (x, 0, z), 0, FBX["table"], True, 0.62 if size != "L" else 0.7, True, (1.2, 0.75, 1.2))
            p.fbx(f"DineChair_{idx}a", root, (x, 0, z - 0.75), 0, FBX["chair"], True, 0.72, False)
            p.fbx(f"DineChair_{idx}b", root, (x, 0, z + 0.75), 180, FBX["chair"], True, 0.72, False)
            idx += 1
        z += 2.4
    if size == "L":
        # Double-height dining volume: loft rail visual only, ceiling stays walkable below 3.6 at the doors
        p.box("LoftSlab", root, (0, 4.6, depth * 0.45), (width - 1.2, 0.12, depth * 0.35), pal["trim"], False, STATIC_SHELL)
        p.box("LoftRail", root, (0, 5.05, depth * 0.28), (width - 1.4, 0.08, 0.08), MAT["chrome"], False)
    p.box("WineShelf", root, (hw - 0.45, 1.2, pass_z - 2.2), (0.35, 2.2, 1.4), MAT["casino_wood"], True)
    p.box("NeonSit", root, (0, 3.05, 0.22), (2.0, 0.26, 0.06), pal["accent"], False)


def dress_boutique(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    wall_z = stockroom_block(p, root, width, depth, pal, size)
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), wall_z - 1.0, cw, pal)
    # Clothing racks along walls
    z = 2.4
    i = 0
    while z < wall_z - 1.6:
        p.fbx(f"Rack_L_{i}", root, (-hw + 0.55, 0, z), 90, FBX["shelf"], True, 0.7, True, (0.55, 2.2, 0.7))
        p.box(f"HangBar_L_{i}", root, (-hw + 0.7, 1.5, z), (0.08, 0.08, 1.2), MAT["chrome"], False)
        if width >= 10 or variant == "B":
            p.fbx(f"Rack_R_{i}", root, (hw - 0.55, 0, z), -90, FBX["shelf_large"], True, 0.5, True, (0.7, 2.2, 1.6))
        z += 2.0
        i += 1
    # Fitting stalls at back of sales floor, off the aisle
    p.box("Fitting_L", root, (-hw + 0.9, 1.2, wall_z - 1.5), (1.2, 2.4, 0.08), pal["trim"], True)
    if size != "S":
        p.box("Mannequin", root, (hw - 1.0, 0.9, 2.6), (0.4, 1.8, 0.3), pal["seat"], True)
        p.fbx("DisplayTable", root, (0.0 if variant == "B" else -1.6, 0, 3.2), 0, FBX["table"], True, 0.5, True, (1.0, 0.7, 1.0))
    p.box("BoutiqueSign", root, (0, 3.05, 0.22), (1.8, 0.26, 0.06), pal["accent"], False)


def dress_convenience(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    wall_z = stockroom_block(p, root, width, depth, pal, size)
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), wall_z - 1.05, cw, pal)
    # Gondolas on the left, cooler on the right, 1.4 m center aisle
    rows = 1 if size == "S" else (2 if size == "M" else 3)
    for r in range(rows):
        x = -hw + 1.15 + r * 1.05
        if x > -1.45:
            break
        z = 2.7
        i = 0
        while z < wall_z - 1.8:
            guid = FBX["shelf_boxes"] if (i + r) % 2 == 0 else FBX["shelf_bags"]
            p.fbx(f"Gondola_{r}_{i}", root, (x, 0, z), 0, guid, False, 1.9, True, (0.85, 1.7, 1.4))
            z += 1.7
            i += 1
    # Cooler wall on the right
    p.box("Cooler", root, (hw - 0.45, 1.2, (2.2 + wall_z) * 0.5), (0.55, 2.3, max(2.0, wall_z - 3.2)), MAT["M_LA_Cooler"], True)
    p.fbx("CanDisplay", root, (-hw + 0.7, 0, 2.3), 90, FBX["display_cans"], False, 1.2, True, (0.7, 1.0, 0.7))
    if variant == "B":
        p.box("LiquorShelf", root, (-hw + 0.4, 1.3, wall_z - 2.4), (0.35, 2.2, 1.6), MAT["casino_wood"], True)
        for k in range(5):
            p.cyl(f"Bottle_{k}", root, (-hw + 0.4, 1.7, wall_z - 3.0 + k * 0.28), (0.08, 0.16, 0.08), MAT["bottle"], False)
    p.box("OpenSign", root, (0, 3.05, 0.22), (1.5, 0.24, 0.06), pal["accent"], False)


def dress_souvenir(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    wall_z = stockroom_block(p, root, width, depth, pal, size)
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), wall_z - 1.05, cw, pal)
    z = 2.5
    i = 0
    while z < wall_z - 1.8:
        p.fbx(f"GiftShelf_L_{i}", root, (-hw + 0.55, 0, z), 90, FBX["shelf_boxes"], False, 1.7, True, (0.75, 1.55, 1.3))
        p.fbx(f"PostcardRack_R_{i}", root, (hw - 0.5, 0, z), -90, FBX["display_small"], False, 1.4, True, (0.45, 1.2, 0.7))
        if width >= 10:
            p.box(f"ShirtStack_{i}", root, (hw - 1.3, 0.55, z), (0.7, 1.1, 0.7), pal["seat"], True)
        z += 1.9
        i += 1
    if variant == "B":
        p.fbx("SnowGlobeCase", root, (-hw + 1.3, 0, 2.4), 0, FBX["display_cans"], False, 1.1, True, (0.7, 1.0, 0.7))
    p.box("SouvenirNeon", root, (0, 3.05, 0.22), (2.0, 0.26, 0.06), pal["accent"], False)


def dress_electronics(p, root, width, depth, pal, size, variant):
    hw = width * 0.5
    wall_z = stockroom_block(p, root, width, depth, pal, size)
    cw = min(1.8, width * 0.5 - 1.15)
    counter(p, root, -(width * 0.5 - 0.25 - cw * 0.5), wall_z - 1.05, cw, pal)
    # Glass cases in front of counter, left/right of aisle
    def case(name, x, z):
        p.box(name + "_Body", root, (x, 0.5, z), (1.4, 1.0, 0.7), MAT["pawn_frame"], True)
        p.box(name + "_Glass", root, (x, 1.05, z), (1.35, 0.08, 0.66), MAT["pawn_glass"], False)
        p.box(name + "_Item", root, (x, 1.14, z), (0.25, 0.08, 0.18), MAT["pawn_item"], False)

    case("Case_L", -min(2.1, hw - 1.3), wall_z - 2.3)
    if width >= 10:
        case("Case_R", min(2.1, hw - 1.3), wall_z - 2.3)
    # Wall racks
    z = 2.4
    i = 0
    while z < wall_z - 1.8:
        p.box(f"Rack_L_{i}", root, (-hw + 0.32, 1.2, z), (0.40, 2.2, 1.3), MAT["pawn_rack"], True)
        p.box(f"Goods_L_{i}", root, (-hw + 0.32, 1.5, z), (0.28, 0.2, 0.9), MAT["pawn_silver"] if i % 2 == 0 else MAT["pawn_dark"], False)
        if width >= 10 or variant == "B":
            p.box(f"Rack_R_{i}", root, (hw - 0.32, 1.2, z), (0.40, 2.2, 1.3), MAT["pawn_rack"], True)
            p.fbx(f"ShelfR_{i}", root, (hw - 0.7, 0, z), -90, FBX["display_small"], False, 1.3, False)
        z += 1.8
        i += 1
    if variant == "A":
        p.box("BuySellSign", root, (0, 2.7, wall_z - 0.2), (2.2, 0.5, 0.05), MAT["menu"], False)
    else:
        p.fbx("Bookshelf", root, (-hw + 0.6, 0, wall_z - 2.6), 90, FBX["bookshelf"], True, 0.5, True, (0.6, 2.2, 1.2))
    p.box("PawnNeon", root, (0, 3.05, 0.22), (1.8, 0.26, 0.06), pal["accent"], False)


DRESS = {
    "Diner": dress_diner,
    "TacoBurger": dress_taco,
    "Steakhouse": dress_sitdown,
    "Boutique": dress_boutique,
    "Convenience": dress_convenience,
    "Souvenir": dress_souvenir,
}


def build_kit(category, kind, size, variant, core):
    width, depth = SIZES[size]
    ceiling = CEILING
    pal = palette(kind, variant)
    lease, price = prices(category, size)
    prefab_name = f"LA_{category}_{kind}_{size}_{variant}"
    p = Prefab(prefab_name)
    root = p.add_go(prefab_name, None, (0, 0, 0), static=STATIC_SHELL)
    cat_enum = CAT_RESTAURANT if category == "Restaurant" else CAT_RETAIL
    biz = prefab_name
    p.hook(root, core, biz, cat_enum, lease, price)
    back_name = "KitchenDoor" if category == "Restaurant" else "StockroomDoor"
    build_shell(p, root["tr"], width, depth, ceiling, pal, back_name)
    add_lights(p, root["tr"], width, depth, ceiling, pal, size)
    p.socket("DoorSocket", root["tr"], (0, 0, 0), 0, True, core)
    p.socket("DoorSocket_Back", root["tr"], (0, 0, depth), 180, False, core)
    # Named markers the validator can find even before Core scripts exist
    p.add_go("ClearZone_Main", root["tr"], (0, 0, CLEAR_D * 0.5), static=0)
    p.add_go("ClearZone_Back", root["tr"], (0, 0, depth - CLEAR_D * 0.5), static=0)
    p.add_go("CounterAnchor", root["tr"], (0, 0, 2.05), static=0)
    DRESS[kind](p, root["tr"], width, depth, pal, size, variant)
    folder = LA / category / "Prefabs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{prefab_name}.prefab"
    path.write_text(p.emit())
    write_meta_prefab(path)
    return {
        "name": prefab_name,
        "category": category,
        "kind": kind,
        "size": size,
        "variant": variant,
        "prefab": str(path.relative_to(ROOT)),
        "prefab_guid": guid_for(str(path.relative_to(ROOT))),
        "footprint": [width, 7.2 if (kind == "Steakhouse" and size == "L") else ceiling, depth],
        "lease": lease,
        "price": price,
        "businessId": biz,
        "category_enum": cat_enum,
        "size_enum": SIZE_ENUM[size],
        "variantId": variant,
    }


def write_kit_asset(info, core):
    if not core.get("kit"):
        return None
    folder = LA / info["category"] / "Kits"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{info['name']}.asset"
    w, h, d = info["footprint"]
    path.write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
        "--- !u!114 &11400000\n"
        "MonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        "  m_GameObject: {fileID: 0}\n"
        "  m_Enabled: 1\n"
        "  m_EditorHideFlags: 0\n"
        f"  m_Script: {{fileID: 11500000, guid: {core['kit']}, type: 3}}\n"
        f"  m_Name: {info['name']}\n"
        "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit\n"
        f"  category: {info['category_enum']}\n"
        f"  size: {info['size_enum']}\n"
        f"  variantId: {info['variantId']}\n"
        f"  prefab: {{fileID: 100001, guid: {info['prefab_guid']}, type: 3}}\n"
        f"  footprint: {{x: {w}, y: {h}, z: {d}}}\n"
        f"  defaultLeasePerDay: {info['lease']}\n"
        f"  defaultPurchasePrice: {info['price']}\n"
        "  mapMarkers:\n"
        "  - B\n"
    )
    write_meta_native(path, 11400000)
    info["kit_asset"] = str(path.relative_to(ROOT))
    info["kit_guid"] = guid_for(str(path.relative_to(ROOT)))
    return path


def main():
    load_mat_guids()
    core = load_core_guids()
    catalog = []
    restaurant_kinds = ["Diner", "Steakhouse", "TacoBurger"]
    retail_kinds = ["Souvenir", "Convenience", "Boutique"]
    for kind in restaurant_kinds:
        for size in ("S", "M", "L"):
            for variant in ("A", "B"):
                info = build_kit("Restaurant", kind, size, variant, core)
                write_kit_asset(info, core)
                catalog.append(info)
                print("built", info["name"])
    for kind in retail_kinds:
        for size in ("S", "M", "L"):
            for variant in ("A", "B"):
                info = build_kit("Retail", kind, size, variant, core)
                write_kit_asset(info, core)
                catalog.append(info)
                print("built", info["name"])
    cat_path = LA / "Restaurant/Editor/kit_catalog.json"
    cat_path.write_text(json.dumps(catalog, indent=2))
    print(f"wrote {len(catalog)} kits; core_guids={bool(core)}")


if __name__ == "__main__":
    main()
