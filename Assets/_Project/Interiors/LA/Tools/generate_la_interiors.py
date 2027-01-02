#!/usr/bin/env python3
"""Generate LA interior Core assets plus Bank and Syndicate kit YAML.

Unity is not licensed on the cloud VM, so this writer emits prefab/asset YAML
and .meta GUIDs the same way earlier Gabagool city PRs did. The Editor menus
under Tools/Gabagool/LA Interiors rebuild the same kits when Unity is available.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
LA = ROOT / "Assets/_Project/Interiors/LA"

CUBE = 10202
CYLINDER = 10206
SPHERE = 10207
STATIC = 127
CLEAR_SAFE = 1.62
FBX_TR = -8679921383154817045
FBX_GO = 919132149155446097

# Existing project materials (reused, not duplicated).
MAT = {
    "ceiling": "b2681d24ea6ec8a478493d1f167da73d",
    "glass": "443cfea28ab5ee7478f17cdf32c188e5",
    "gold": "f51040a47ca924f46b2637ced6c4f72e",
    "chrome": "9560b870c32c975428781104bdcb62e9",
    "steel": "3d22717291cd4a04ba49910e9d95ae69",
    "wood": "35203d54b7e1f92419f6746f805b9a0e",
    "felt": "c1fd775eb207fe3488e6b9101c18fb62",
    "carpet": "7a3ef26721fdb5b4382621de0fcb8ae9",
    "chip": "3312b651dff92234faf7c503ef0c7c6f",
    "velvet": "cdb2c0d80126a0a43ba3320f45568111",
    "diner_wall": "02511007b87a45f4b9cb820610365f7c",
    "diner_floor": "cd0d898d898c9e84bb57bc26f37ab012",
    "diner_trim": "f0041f0c3431a0848a6a22bbff2f5ab0",
    "diner_cream": "a63a36c40735e4b43a9e8b5696c3c0ab",
    "pawn_wall": "dffb7be081494074abb942a5b8f8bcd6",
    "pawn_floor": "9d4d267a7e558b84f8fb26a5e3adc23d",
    "lounge_wall": "ea3d54ed9233a504484e1be8816d0b23",
    "lounge_floor": "821415fe96825b74f815e0f1d99bc2ee",
    "interior_lit": "3590d35e9f4c584c95f74dbe568d940a",
    "stucco_white": "4f10be5d4c7899fc012f29c8a5361840",
    "stucco_cream": "da9b72f71c1187b58190a1bebca5c463",
    "concrete": "d6aca95499b87df9fc4f09ea1faa517e",
    "aluminum": "da605d16e45a63e06e2d91ba52a8c310",
    "city_interior": "05728632984428c33e69365fdf3b1bea",
    "pbr_glass": "ec177210c13c2a9c10d3d00f6d26b745",
}

FBX = {
    "chair": "e074ceecb6ebf426c178be18f6256638",
    "stool": "2d9b5f8ef5f2f6a2d2604c0df54cc9c6",
    "light": "86fd7e19988eff0d52f0a20eee0cb93c",
    "trash": "064882c64b31683d394dd99e8f07db49",
    "cabinet": "1f90c120e36ea8d2545165506eb42068",
    "cabinet2": "09a719fa5a71e59d5bfedf0c4c040093",
    "bookshelf": "8f9840a672fc9c306be9f3338317cd06",
    "shelf": "4e4ec49528f854c044bc0edd8c829f38",
    "register": "59fba4885669b03546a9d8a12809ec53",
    "shelf_boxes": "ad9f853cd2fdaeac62217c0d37b2087a",
    "shelf_bags": "58f0bc3c3e3163bc37be3ddb03e4e709",
    "display": "ffbee00340ecc24300545f3a5f96ac72",
    "cans": "f028f3b858480f7996d027cb536ef150",
}

SCRIPT = {
    "door": None,
    "hook": None,
    "kit": None,
    "registry": None,
    "look": None,
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-int:{path}".encode()).hexdigest()


def fmt(v: float) -> str:
    return f"{v:.6g}"


def quat_yaw(degrees: float) -> tuple[float, float, float, float]:
    half = math.radians(degrees) * 0.5
    return (0.0, math.sin(half), 0.0, math.cos(half))


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


QUAT_FBX = (-0.7071068, 0.0, 0.0, 0.7071068)


def write_meta(path: Path, guid: str, kind: str) -> None:
    meta = Path(str(path) + ".meta")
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
    elif kind == "script":
        body = f"fileFormatVersion: 2\nguid: {guid}\n"
    elif kind == "asmdef":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "AssemblyDefinitionImporter:\n"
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
    else:
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 11400000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    meta.write_text(body)


def ensure_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    rel = path.relative_to(ROOT).as_posix()
    write_meta(path, guid_for(rel), "folder")


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.next_id = 100001
        self.nodes: list[dict] = []
        self.prefab_instances: list[dict] = []
        self.root = self.empty(name, None, static=0)

    def _id(self) -> int:
        value = self.next_id
        self.next_id += 1
        return value

    def empty(self, name: str, parent: dict | None, static: int = 0) -> dict:
        node = {
            "kind": "empty",
            "name": name,
            "go": self._id(),
            "tr": self._id(),
            "parent": parent,
            "children": [],
            "pos": (0.0, 0.0, 0.0),
            "rot": (0.0, 0.0, 0.0, 1.0),
            "scale": (1.0, 1.0, 1.0),
            "static": static,
            "mesh": None,
            "light": None,
            "lod": None,
            "door": None,
            "hook": None,
            "stripped": None,
            "probe": None,
            "lightprobes": None,
            "look": None,
            "active": 1,
        }
        if parent is not None:
            parent["children"].append(node)
        self.nodes.append(node)
        return node

    def prim(
        self,
        name: str,
        parent: dict,
        pos,
        scale,
        mat: str,
        mesh: str = "cube",
        rot=(0.0, 0.0, 0.0, 1.0),
        collider: bool = True,
        static: int = STATIC,
    ) -> dict:
        node = self.empty(name, parent, static=static)
        node["kind"] = "prim"
        node["pos"] = pos
        node["scale"] = scale
        node["rot"] = rot
        node["mesh"] = {
            "mf": self._id(),
            "mr": self._id(),
            "bc": self._id() if collider else None,
            "mat": MAT[mat] if mat in MAT else mat,
            "mesh": {"cube": CUBE, "cylinder": CYLINDER, "sphere": SPHERE}[mesh],
        }
        return node

    def lod_prop(self, name: str, parent: dict, pos, scale, mat: str, collider: bool = True) -> dict:
        holder = self.empty(name, parent, static=STATIC)
        holder["pos"] = pos
        lod0 = self.prim("LOD0", holder, (0.0, 0.0, 0.0), scale, mat, collider=collider)
        lod1 = self.prim(
            "LOD1",
            holder,
            (0.0, 0.0, 0.0),
            (scale[0] * 0.92, scale[1] * 0.92, scale[2] * 0.92),
            mat,
            collider=False,
        )
        holder["lod"] = {
            "id": self._id(),
            "r0": lod0["mesh"]["mr"],
            "r1": lod1["mesh"]["mr"],
            "size": max(scale),
        }
        return holder

    def light(self, name: str, parent: dict, pos, color, intensity: float, range_: float) -> dict:
        node = self.empty(name, parent, static=0)
        node["pos"] = pos
        node["light"] = {
            "id": self._id(),
            "color": color,
            "intensity": intensity,
            "range": range_,
        }
        return node

    def door(self, name: str, parent: dict, pos, yaw: float, main: bool) -> dict:
        node = self.empty(name, parent, static=0)
        node["pos"] = pos
        node["rot"] = quat_yaw(yaw)
        node["door"] = {"id": self._id(), "main": main}
        return node

    def hook(self, category: int, lease: int, price: int, business_id: str) -> None:
        self.root["hook"] = {
            "id": self._id(),
            "category": category,
            "lease": lease,
            "price": price,
            "business_id": business_id,
        }

    def fbx(self, name: str, parent: dict, guid: str, pos, yaw: float, scale: float, kenney: bool) -> None:
        inst_id = self._id()
        stripped_id = self._id()
        if kenney:
            rot = quat_yaw(yaw)
        else:
            rot = quat_mul(quat_yaw(yaw), QUAT_FBX)
        stripped = {
            "kind": "stripped",
            "name": name,
            "go": None,
            "tr": stripped_id,
            "parent": parent,
            "children": [],
            "pos": pos,
            "rot": rot,
            "scale": (scale, scale, scale),
            "static": 0,
            "mesh": None,
            "light": None,
            "lod": None,
            "door": None,
            "hook": None,
            "stripped": {"inst": inst_id, "guid": guid},
        }
        parent["children"].append(stripped)
        self.nodes.append(stripped)
        self.prefab_instances.append(
            {
                "id": inst_id,
                "guid": guid,
                "parent_tr": parent["tr"],
                "name": name,
                "pos": pos,
                "rot": rot,
                "scale": (scale, scale, scale),
            }
        )

    def dump(self) -> str:
        chunks = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
        for node in self.nodes:
            if node["kind"] == "stripped":
                chunks.append(self._stripped(node))
                continue
            comps = [node["tr"]]
            mesh = node["mesh"]
            if mesh:
                comps.extend([mesh["mf"], mesh["mr"]])
                if mesh["bc"] is not None:
                    comps.append(mesh["bc"])
            if node["light"]:
                comps.append(node["light"]["id"])
            if node["lod"]:
                comps.append(node["lod"]["id"])
            if node["door"]:
                comps.append(node["door"]["id"])
            if node["hook"]:
                comps.append(node["hook"]["id"])
            if node.get("probe"):
                comps.append(node["probe"]["id"])
            if node.get("lightprobes"):
                comps.append(node["lightprobes"]["id"])
            if node.get("look"):
                comps.append(node["look"]["id"])
            chunks.append(self._game_object(node, comps))
            chunks.append(self._transform(node))
            if mesh:
                chunks.append(self._mesh_filter(node, mesh))
                chunks.append(self._mesh_renderer(node, mesh))
                if mesh["bc"] is not None:
                    chunks.append(self._box_collider(node, mesh))
            if node["light"]:
                chunks.append(self._light(node))
            if node["lod"]:
                chunks.append(self._lod(node))
            if node["door"]:
                chunks.append(self._door(node))
            if node["hook"]:
                chunks.append(self._hook(node))
            if node.get("probe"):
                chunks.append(self._probe(node))
            if node.get("lightprobes"):
                chunks.append(self._lightprobes(node))
            if node.get("look"):
                chunks.append(self._look(node))
        for inst in self.prefab_instances:
            chunks.append(self._prefab_instance(inst))
        return "".join(chunks)

    def _game_object(self, node: dict, comps: list[int]) -> str:
        lines = [
            f"--- !u!1 &{node['go']}\n",
            "GameObject:\n",
            "  m_ObjectHideFlags: 0\n",
            "  m_CorrespondingSourceObject: {fileID: 0}\n",
            "  m_PrefabInstance: {fileID: 0}\n",
            "  m_PrefabAsset: {fileID: 0}\n",
            "  serializedVersion: 6\n",
            "  m_Component:\n",
        ]
        for cid in comps:
            lines.append(f"  - component: {{fileID: {cid}}}\n")
        lines.extend(
            [
                "  m_Layer: 0\n",
                f"  m_Name: {node['name']}\n",
                "  m_TagString: Untagged\n",
                "  m_Icon: {fileID: 0}\n",
                "  m_NavMeshLayer: 0\n",
                f"  m_StaticEditorFlags: {node['static']}\n",
                f"  m_IsActive: {node.get('active', 1)}\n",
            ]
        )
        return "".join(lines)

    def _transform(self, node: dict) -> str:
        parent_id = 0 if node["parent"] is None else node["parent"]["tr"]
        child_ids = [child["tr"] for child in node["children"]]
        if not child_ids:
            children = "  m_Children: []\n"
        else:
            children = "  m_Children:\n" + "".join(f"  - {{fileID: {cid}}}\n" for cid in child_ids)
        px, py, pz = node["pos"]
        sx, sy, sz = node["scale"]
        rx, ry, rz, rw = node["rot"]
        return (
            f"--- !u!4 &{node['tr']}\n"
            "Transform:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  serializedVersion: 2\n"
            f"  m_LocalRotation: {{x: {fmt(rx)}, y: {fmt(ry)}, z: {fmt(rz)}, w: {fmt(rw)}}}\n"
            f"  m_LocalPosition: {{x: {fmt(px)}, y: {fmt(py)}, z: {fmt(pz)}}}\n"
            f"  m_LocalScale: {{x: {fmt(sx)}, y: {fmt(sy)}, z: {fmt(sz)}}}\n"
            "  m_ConstrainProportionsScale: 0\n"
            f"{children}"
            f"  m_Father: {{fileID: {parent_id}}}\n"
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}\n"
        )

    def _stripped(self, node: dict) -> str:
        info = node["stripped"]
        return (
            f"--- !u!4 &{node['tr']} stripped\n"
            "Transform:\n"
            f"  m_CorrespondingSourceObject: {{fileID: {FBX_TR}, guid: {info['guid']}, type: 3}}\n"
            f"  m_PrefabInstance: {{fileID: {info['inst']}}}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
        )

    def _mesh_filter(self, node: dict, mesh: dict) -> str:
        return (
            f"--- !u!33 &{mesh['mf']}\n"
            "MeshFilter:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            f"  m_Mesh: {{fileID: {mesh['mesh']}, guid: 0000000000000000e000000000000000, type: 0}}\n"
        )

    def _mesh_renderer(self, node: dict, mesh: dict) -> str:
        return (
            f"--- !u!23 &{mesh['mr']}\n"
            "MeshRenderer:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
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
            f"  - {{fileID: 2100000, guid: {mesh['mat']}, type: 2}}\n"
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

    def _box_collider(self, node: dict, mesh: dict) -> str:
        return (
            f"--- !u!65 &{mesh['bc']}\n"
            "BoxCollider:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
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

    def _light(self, node: dict) -> str:
        light = node["light"]
        r, g, b = light["color"]
        return (
            f"--- !u!108 &{light['id']}\n"
            "Light:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  serializedVersion: 13\n"
            "  m_Type: 2\n"
            f"  m_Color: {{r: {fmt(r)}, g: {fmt(g)}, b: {fmt(b)}, a: 1}}\n"
            f"  m_Intensity: {fmt(light['intensity'])}\n"
            f"  m_Range: {fmt(light['range'])}\n"
            "  m_SpotAngle: 30\n"
            "  m_InnerSpotAngle: 21.80208\n"
            "  m_CookieSize2D: {x: 0.5, y: 0.5}\n"
            "  m_Shadows:\n"
            "    m_Type: 0\n"
            "    m_Resolution: -1\n"
            "    m_CustomResolution: -1\n"
            "    m_Strength: 1\n"
            "    m_Bias: 0.05\n"
            "    m_NormalBias: 0.4\n"
            "    m_NearPlane: 0.2\n"
            "    m_CullingMatrixOverride:\n"
            "      e00: 1\n"
            "      e01: 0\n"
            "      e02: 0\n"
            "      e03: 0\n"
            "      e10: 0\n"
            "      e11: 1\n"
            "      e12: 0\n"
            "      e13: 0\n"
            "      e20: 0\n"
            "      e21: 0\n"
            "      e22: 1\n"
            "      e23: 0\n"
            "      e30: 0\n"
            "      e31: 0\n"
            "      e32: 0\n"
            "      e33: 1\n"
            "    m_UseCullingMatrixOverride: 0\n"
            "  m_Cookie: {fileID: 0}\n"
            "  m_DrawHalo: 0\n"
            "  m_Flare: {fileID: 0}\n"
            "  m_RenderMode: 0\n"
            "  m_CullingMask:\n"
            "    serializedVersion: 2\n"
            "    m_Bits: 4294967295\n"
            "  m_RenderingLayerMask: 1\n"
            "  m_Lightmapping: 4\n"
            "  m_LightShadowCasterMode: 0\n"
            "  m_AreaSize: {x: 1, y: 1}\n"
            "  m_BounceIntensity: 1\n"
            "  m_ColorTemperature: 6570\n"
            "  m_UseColorTemperature: 0\n"
            "  m_BoundingSphereOverride: {x: 0, y: 0, z: 0, w: 0}\n"
            "  m_UseBoundingSphereOverride: 0\n"
            "  m_UseViewFrustumForShadowCasterCull: 1\n"
            "  m_ForceVisible: 0\n"
            "  m_ShapeRadius: 0.025\n"
            "  m_ShadowAngle: 0\n"
            "  m_LightUnit: 1\n"
            "  m_LuxAtDistance: 1\n"
            "  m_EnableSpotReflector: 1\n"
        )

    def _lod(self, node: dict) -> str:
        lod = node["lod"]
        return (
            f"--- !u!205 &{lod['id']}\n"
            "LODGroup:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  serializedVersion: 2\n"
            "  m_LocalReferencePoint: {x: 0, y: 0, z: 0}\n"
            f"  m_Size: {fmt(lod['size'])}\n"
            "  m_FadeMode: 0\n"
            "  m_AnimateCrossFading: 0\n"
            "  m_LastLODIsBillboard: 0\n"
            "  m_LODs:\n"
            "  - screenRelativeHeight: 0.18\n"
            "    fadeTransitionWidth: 0\n"
            "    renderers:\n"
            f"    - renderer: {{fileID: {lod['r0']}}}\n"
            "  - screenRelativeHeight: 0.04\n"
            "    fadeTransitionWidth: 0\n"
            "    renderers:\n"
            f"    - renderer: {{fileID: {lod['r1']}}}\n"
            "  m_Enabled: 1\n"
        )

    def _door(self, node: dict) -> str:
        door = node["door"]
        main = 1 if door["main"] else 0
        return (
            f"--- !u!114 &{door['id']}\n"
            "MonoBehaviour:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['door']}, type: 3}}\n"
            "  m_Name: \n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorDoorSocket\n"
            "  openingSize: {x: 2.4, y: 2.8}\n"
            f"  isMainEntrance: {main}\n"
        )

    def _hook(self, node: dict) -> str:
        hook = node["hook"]
        return (
            f"--- !u!114 &{hook['id']}\n"
            "MonoBehaviour:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['hook']}, type: 3}}\n"
            "  m_Name: \n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorOwnershipHook\n"
            f"  businessId: {hook['business_id']}\n"
            f"  category: {hook['category']}\n"
            f"  leasePerDay: {hook['lease']}\n"
            f"  purchasePrice: {hook['price']}\n"
            "  leasable: 1\n"
            "  purchasable: 1\n"
        )

    def _probe(self, node: dict) -> str:
        probe = node["probe"]
        sx, sy, sz = probe["size"]
        return (
            f"--- !u!215 &{probe['id']}\n"
            "ReflectionProbe:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  serializedVersion: 2\n"
            "  m_Type: 0\n"
            "  m_Mode: 0\n"
            "  m_RefreshMode: 0\n"
            "  m_TimeSlicingMode: 0\n"
            "  m_Resolution: 128\n"
            "  m_UpdateFrequency: 0\n"
            f"  m_BoxSize: {{x: {fmt(sx)}, y: {fmt(sy)}, z: {fmt(sz)}}}\n"
            "  m_BoxOffset: {x: 0, y: 0, z: 0}\n"
            "  m_NearClip: 0.3\n"
            "  m_FarClip: 40\n"
            "  m_ShadowDistance: 20\n"
            "  m_ClearFlags: 1\n"
            "  m_BackGroundColor: {r: 0.12, g: 0.11, b: 0.10, a: 1}\n"
            "  m_CullingMask:\n"
            "    serializedVersion: 2\n"
            "    m_Bits: 4294967295\n"
            "  m_IntensityMultiplier: 1\n"
            "  m_BlendDistance: 1\n"
            "  m_HDR: 1\n"
            "  m_BoxProjection: 1\n"
            "  m_RenderDynamicObjects: 0\n"
            "  m_UseOcclusionCulling: 1\n"
            "  m_Importance: 1\n"
            "  m_CustomBakedTexture: {fileID: 0}\n"
        )

    def _lightprobes(self, node: dict) -> str:
        pts = "".join(
            f"  - {{x: {fmt(x)}, y: {fmt(y)}, z: {fmt(z)}}}\n" for x, y, z in node["lightprobes"]["points"]
        )
        return (
            f"--- !u!220 &{node['lightprobes']['id']}\n"
            "LightProbeGroup:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  m_ProbePositions:\n"
            f"{pts}"
        )

    def _look(self, node: dict) -> str:
        look = node["look"]
        looks = "".join(f"  - {{fileID: {gid}}}\n" for gid in look["looks"])
        clutter = "".join(f"  - {{fileID: {gid}}}\n" for gid in look["clutter"])
        return (
            f"--- !u!114 &{look['id']}\n"
            "MonoBehaviour:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_GameObject: {{fileID: {node['go']}}}\n"
            "  m_Enabled: 1\n"
            "  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['look']}, type: 3}}\n"
            "  m_Name: \n"
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorLookRandomizer\n"
            "  lookSets:\n"
            f"{looks}"
            "  clutter:\n"
            f"{clutter}"
            "  tintRenderers: []\n"
            "  appliedSeed: 0\n"
            "  appliedLook: 0\n"
        )

    def _prefab_instance(self, inst: dict) -> str:
        px, py, pz = inst["pos"]
        rx, ry, rz, rw = inst["rot"]
        sx, sy, sz = inst["scale"]
        guid = inst["guid"]
        tr = FBX_TR
        go = FBX_GO

        def mod(fid, path, value) -> str:
            return (
                f"    - target: {{fileID: {fid}, guid: {guid}, type: 3}}\n"
                f"      propertyPath: {path}\n"
                f"      value: {value}\n"
                "      objectReference: {fileID: 0}\n"
            )

        body = (
            f"--- !u!1001 &{inst['id']}\n"
            "PrefabInstance:\n"
            "  m_ObjectHideFlags: 0\n"
            "  serializedVersion: 2\n"
            "  m_Modification:\n"
            "    serializedVersion: 3\n"
            f"    m_TransformParent: {{fileID: {inst['parent_tr']}}}\n"
            "    m_Modifications:\n"
        )
        body += mod(tr, "m_LocalPosition.x", fmt(px))
        body += mod(tr, "m_LocalPosition.y", fmt(py))
        body += mod(tr, "m_LocalPosition.z", fmt(pz))
        body += mod(tr, "m_LocalRotation.w", fmt(rw))
        body += mod(tr, "m_LocalRotation.x", fmt(rx))
        body += mod(tr, "m_LocalRotation.y", fmt(ry))
        body += mod(tr, "m_LocalRotation.z", fmt(rz))
        body += mod(tr, "m_LocalScale.x", fmt(sx))
        body += mod(tr, "m_LocalScale.y", fmt(sy))
        body += mod(tr, "m_LocalScale.z", fmt(sz))
        body += mod(go, "m_Name", inst["name"])
        body += (
            "    m_RemovedComponents: []\n"
            "    m_RemovedGameObjects: []\n"
            "    m_AddedGameObjects: []\n"
            "    m_AddedComponents: []\n"
            f"  m_SourcePrefab: {{fileID: 100100000, guid: {guid}, type: 3}}\n"
        )
        return body


def palette(category: str, variant: str) -> dict:
    if category == "Bank":
        modern = variant == "B"
        return {
            "wall": "bank_cream" if modern else "bank_plaster",
            "floor": "bank_marble",
            "ceiling": "ceiling",
            "trim": "gold" if not modern else "aluminum",
            "counter": "wood",
            "metal": "aluminum",
            "glass": "pbr_glass" if modern else "glass",
            "wood": "wood",
            "seat": "velvet",
            "accent": "gold",
            "felt": "felt",
            "light": (1.0, 0.95, 0.85) if not modern else (0.9, 0.95, 1.0),
        }
    deli = variant == "B"
    return {
        "wall": "syn_plaster",
        "floor": "syn_tile" if deli else "syn_concrete",
        "ceiling": "ceiling",
        "trim": "diner_trim" if deli else "chrome",
        "counter": "diner_cream",
        "metal": "steel",
        "glass": "glass",
        "wood": "wood",
        "seat": "velvet",
        "accent": "chip",
        "felt": "felt",
        "light": (1.0, 0.9, 0.75) if deli else (0.85, 0.92, 1.0),
    }


SIZES = {
    "S": (6.0, 8.0, 3.6, False),
    "M": (10.0, 14.0, 3.6, False),
    "L": (16.0, 24.0, 7.2, True),
}


def prices(category: str, size: str) -> tuple[int, int]:
    if category == "Bank":
        return {"S": (420, 28000), "M": (780, 62000), "L": (1400, 125000)}[size]
    return {"S": (260, 18000), "M": (510, 41000), "L": (940, 88000)}[size]


def build_shell(p: Prefab, w: float, d: float, h: float, pal: dict, back_door: bool) -> dict:
    shell = p.empty("Shell", p.root)
    hw = w * 0.5
    wall_t = 0.18
    p.prim("Floor", shell, (0.0, -0.05, d * 0.5), (w, 0.1, d), pal["floor"], collider=True)
    p.prim("Ceiling", shell, (0.0, h + 0.05, d * 0.5), (w, 0.1, d), pal["ceiling"], collider=False)
    p.prim("Wall_Left", shell, (-hw + wall_t * 0.5, h * 0.5, d * 0.5), (wall_t, h, d), pal["wall"])
    p.prim("Wall_Right", shell, (hw - wall_t * 0.5, h * 0.5, d * 0.5), (wall_t, h, d), pal["wall"])

    if back_door:
        side = (w - 2.4) * 0.5
        p.prim("Wall_BackLeft", shell, (-1.2 - side * 0.5, h * 0.5, d - wall_t * 0.5), (side, h, wall_t), pal["wall"])
        p.prim("Wall_BackRight", shell, (1.2 + side * 0.5, h * 0.5, d - wall_t * 0.5), (side, h, wall_t), pal["wall"])
        header_h = h - 2.8
        p.prim("Wall_BackHeader", shell, (0.0, 2.8 + header_h * 0.5, d - wall_t * 0.5), (2.4, header_h, wall_t), pal["wall"])
        p.prim("AlleyJamb_L", shell, (-1.2, 1.4, d - 0.04), (0.08, 2.8, 0.12), pal["trim"], collider=False)
        p.prim("AlleyJamb_R", shell, (1.2, 1.4, d - 0.04), (0.08, 2.8, 0.12), pal["trim"], collider=False)
    else:
        p.prim("Wall_Back", shell, (0.0, h * 0.5, d - wall_t * 0.5), (w, h, wall_t), pal["wall"])

    side = (w - 2.4) * 0.5
    p.prim("Wall_FrontLeft", shell, (-1.2 - side * 0.5, h * 0.5, wall_t * 0.5), (side, h, wall_t), pal["wall"])
    p.prim("Wall_FrontRight", shell, (1.2 + side * 0.5, h * 0.5, wall_t * 0.5), (side, h, wall_t), pal["wall"])
    header_h = h - 2.8
    p.prim("Wall_FrontHeader", shell, (0.0, 2.8 + header_h * 0.5, wall_t * 0.5), (2.4, header_h, wall_t), pal["wall"])
    p.prim("DoorJamb_L", shell, (-1.2, 1.4, 0.04), (0.08, 2.8, 0.12), pal["trim"], collider=False)
    p.prim("DoorJamb_R", shell, (1.2, 1.4, 0.04), (0.08, 2.8, 0.12), pal["trim"], collider=False)
    p.prim("DoorHeaderTrim", shell, (0.0, 2.8, 0.04), (2.56, 0.1, 0.12), pal["trim"], collider=False)
    p.prim("Wainscot_L", shell, (-hw + 0.12, 0.55, d * 0.5), (0.04, 1.1, d - 0.3), pal["trim"], collider=False)
    p.prim("Wainscot_R", shell, (hw - 0.12, 0.55, d * 0.5), (0.04, 1.1, d - 0.3), pal["trim"], collider=False)
    p.prim("Baseboard_Back", shell, (0.0, 0.08, d - 0.14), (w - 0.3, 0.16, 0.04), pal["trim"], collider=False)
    return shell


def add_lights(p: Prefab, size: str, d: float, h: float, pal: dict) -> None:
    count = {"S": 2, "M": 3, "L": 4}[size]
    lights = p.empty("Lights", p.root)
    for i in range(count):
        z = d * (i + 1) / (count + 1)
        p.light(f"FillLight_{i}", lights, (0.0, min(h, 3.6) - 0.45, z), pal["light"], 4.5, 12.0 if size == "L" else 8.0)
        p.fbx(f"CeilingFixture_{i}", lights, FBX["light"], (0.0, min(h, 3.6) - 0.05, z), 0.0, 1.0, False)


def dress_bank(p: Prefab, size: str, variant: str, w: float, d: float, h: float, pal: dict) -> None:
    hw = w * 0.5
    lobby = p.empty("Lobby", p.root)
    teller = p.empty("TellerLine", p.root)
    office = p.empty("ManagerOffice", p.root)
    vault = p.empty("VaultRoom", p.root)
    atm = p.empty("ATMVestibule", p.root)

    atm_x = hw - 0.72
    p.lod_prop("ATM_L", atm, (-atm_x, 0.75, 0.9), (0.62, 1.5, 0.42), pal["metal"], True)
    p.lod_prop("ATM_R", atm, (atm_x, 0.75, 0.9), (0.62, 1.5, 0.42), pal["metal"], True)
    p.prim("ATM_Screen_L", atm, (-atm_x, 1.15, 0.68), (0.38, 0.28, 0.03), pal["glass"], collider=False)
    p.prim("ATM_Screen_R", atm, (atm_x, 1.15, 0.68), (0.38, 0.28, 0.03), pal["glass"], collider=False)

    chairs = {"S": 2, "M": 4, "L": 6}[size]
    for i in range(chairs):
        z = 2.4 + (i // 2) * 1.35
        x = (-hw + 0.85) if i % 2 == 0 else (hw - 0.62)
        p.lod_prop(f"LobbyChair_{i}", lobby, (x, 0.28, z), (0.52, 0.56, 0.52), pal["seat"], True)
        p.fbx(f"LobbyChairMesh_{i}", lobby, FBX["chair"], (x, 0.0, z), 90.0 if x < 0 else -90.0, 1.0, False)

    if size != "S":
        p.lod_prop("LobbyPlanter_L", lobby, (-hw + 0.7, 0.35, d * 0.36), (0.48, 0.7, 0.48), pal["accent"], True)
        p.lod_prop("LobbyPlanter_R", lobby, (hw - 0.7, 0.35, d * 0.36), (0.48, 0.7, 0.48), pal["accent"], True)

    counter_z = {"S": 4.7, "M": 7.4, "L": 11.6}[size]
    # Teller line stays on the left half so a straight aisle reaches the vault.
    counter_w = max(2.2, hw - 0.5)
    counter_x = -hw + 0.35 + counter_w * 0.5
    p.prim("TellerCounter", teller, (counter_x, 0.55, counter_z), (counter_w, 1.1, 0.7), pal["counter"], collider=True)
    p.prim("TellerTop", teller, (counter_x, 1.14, counter_z), (counter_w + 0.1, 0.08, 0.82), pal["trim"], collider=False)
    windows = {"S": 2, "M": 3, "L": 5}[size]
    for i in range(windows):
        x = counter_x - counter_w * 0.5 + (i + 0.5) * (counter_w / windows)
        p.prim(f"TellerGlass_{i}", teller, (x, 1.7, counter_z - 0.28), (0.85, 1.05, 0.04), pal["glass"], collider=False)
        p.prim(f"TellerSlot_{i}", teller, (x, 1.18, counter_z - 0.32), (0.32, 0.04, 0.12), pal["metal"], collider=False)
    p.fbx("TellerRegister", teller, FBX["register"], (counter_x + counter_w * 0.2, 1.18, counter_z), 180.0, 0.32, True)

    anchor = p.empty("CounterAnchor", p.root)
    anchor["pos"] = (counter_x, 0.0, counter_z - 1.0)

    # Vault sits on the back-right. Door faces +Z into the vault; opening is 2.4 m.
    vault_door_z = {"S": 5.85, "M": 10.4, "L": 19.6}[size]
    vault_x = hw - 1.55
    p.door("DoorSocket_Vault", p.root, (vault_x, 0.0, vault_door_z), 0.0, False)
    p.prim("VaultDoor", vault, (vault_x + 0.7, 1.3, vault_door_z + 0.08), (0.9, 2.6, 0.12), pal["metal"], collider=False)
    p.prim("VaultWheel", vault, (vault_x + 0.7, 1.3, vault_door_z - 0.04), (0.42, 0.08, 0.42), pal["trim"], mesh="cylinder", collider=False)
    vault_depth = max(1.7, d - vault_door_z - 0.28)
    wall_z = vault_door_z + vault_depth * 0.5
    p.prim("VaultWall_L", vault, (vault_x - 1.32, 1.5, wall_z), (0.12, 3.0, vault_depth), pal["metal"])
    p.prim("VaultWall_R", vault, (min(hw - 0.26, vault_x + 1.32), 1.5, wall_z), (0.12, 3.0, vault_depth), pal["metal"])
    safe_z = min(d - 0.42, vault_door_z + CLEAR_SAFE)
    p.lod_prop("SafeDeposit", vault, (vault_x, 1.1, safe_z), (1.3, 2.2, 0.24), pal["metal"], True)
    p.lod_prop("CashCart", vault, (vault_x - 0.35, 0.4, min(d - 0.7, safe_z - 0.05)), (0.4, 0.8, 0.28), pal["accent"], False)
    clear = p.empty("ClearZone_Vault", p.root)
    clear["pos"] = (vault_x, 0.0, vault_door_z + 0.75)

    office_x = -hw + 1.45
    office_z = d - 1.55
    p.lod_prop("OfficeDesk", office, (office_x, 0.4, office_z), (1.4, 0.8, 0.7), pal["wood"], True)
    p.lod_prop("OfficeChair", office, (office_x, 0.28, max(counter_z + 1.15, office_z - 0.85)), (0.46, 0.56, 0.46), pal["seat"], True)
    p.fbx("OfficeChairMesh", office, FBX["chair"], (office_x, 0.0, max(counter_z + 1.15, office_z - 0.85)), 0.0, 1.0, False)
    p.fbx("OfficeCabinet", office, FBX["cabinet"], (office_x, 0.0, d - 0.5), 180.0, 1.0, False)
    p.fbx("OfficeBooks", office, FBX["bookshelf"], (-hw + 0.5, 0.0, min(d - 2.4, counter_z + 1.6)), 90.0, 1.0, False)

    if size == "L":
        p.prim("Mezzanine", lobby, (0.0, 3.7, d * 0.72), (w - 1.4, 0.16, 6.0), pal["trim"], collider=False)
        p.prim("Column_L", lobby, (-5.4, 3.6, 6.2), (0.42, 7.2, 0.42), pal["trim"], collider=True)
        p.prim("Column_R", lobby, (5.4, 3.6, 6.2), (0.42, 7.2, 0.42), pal["trim"], collider=True)
        p.prim("LobbyRug", lobby, (0.0, 0.02, 5.5), (4.5, 0.02, 5.0), "carpet", collider=False)

    p.fbx("TrashVestibule", atm, FBX["trash"], (-hw + 0.45, 0.0, 1.7), 0.0, 1.0, False)


def dress_syndicate(p: Prefab, size: str, variant: str, w: float, d: float, h: float, pal: dict) -> None:
    hw = w * 0.5
    deli = variant == "B"
    front = p.empty("FrontDeli" if deli else "FrontLaundromat", p.root)
    back = p.empty("Backroom", p.root)
    lounge = p.empty("CigarLounge", p.root)
    counting = p.empty("CountingRoom", p.root)

    split_z = {"S": 3.7, "M": 6.3, "L": 9.6}[size]
    hidden_x = 0.0  # keep a straight 1.2 m path from the storefront door

    if deli:
        # Counter sits left of the center aisle so the hidden door and alley stay reachable.
        p.prim("DeliCounter", front, (-hw + 1.15, 0.55, 2.35), (1.45, 1.1, 0.68), pal["counter"], collider=True)
        p.prim("DeliGlass", front, (-hw + 1.15, 1.32, 2.05), (1.3, 0.46, 0.06), pal["glass"], collider=False)
        p.lod_prop("DeliCase", front, (hw - 0.7, 0.7, 2.5), (0.62, 1.4, 1.4), pal["metal"], True)
        p.fbx("DeliRegister", front, FBX["register"], (-hw + 1.15, 1.12, 2.35), 180.0, 0.32, True)
        p.fbx("DeliShelf", front, FBX["shelf_bags"], (-hw + 0.48, 0.0, 2.9), 90.0, 1.0, True)
    else:
        machines = {"S": 2, "M": 4, "L": 6}[size]
        for i in range(machines):
            x = (-hw + 0.72) if i % 2 == 0 else (hw - 0.72)
            z = 2.05 + (i // 2) * 0.95
            p.prim(f"Washer_{i}", front, (x, 0.55, z), (0.68, 0.55, 0.68), pal["metal"], mesh="cylinder", collider=True)
            p.prim(f"WasherDoor_{i}", front, (x + (0.3 if x < 0 else -0.3), 0.55, z), (0.05, 0.38, 0.38), pal["glass"], collider=False)
        p.lod_prop("FoldingTable", front, (-hw + 1.55, 0.45, 2.55), (1.1, 0.9, 0.6), pal["wood"], True)
        p.fbx("SoapShelf", front, FBX["shelf_boxes"], (hw - 0.5, 0.0, 2.7), -90.0, 1.0, True)

    anchor = p.empty("CounterAnchor", p.root)
    anchor["pos"] = (0.0, 0.0, 1.7)

    # Partition with a 2.4 m hidden opening on the centerline.
    side = (w - 2.4) * 0.5
    p.prim("Partition_L", front, (-1.2 - side * 0.5, 1.8, split_z), (side, 3.6, 0.16), pal["wall"])
    p.prim("Partition_R", front, (1.2 + side * 0.5, 1.8, split_z), (side, 3.6, 0.16), pal["wall"])
    p.prim("HiddenDoorLeaf", front, (0.55, 1.4, split_z + 0.05), (1.05, 2.8, 0.06), pal["wood"], collider=False)
    p.door("DoorSocket_Hidden", p.root, (hidden_x, 0.0, split_z), 0.0, False)
    clear_h = p.empty("ClearZone_Hidden", p.root)
    clear_h["pos"] = (0.0, 0.0, split_z + 0.75)

    tables = {"S": 1, "M": 2, "L": 3}[size]
    furniture_z0 = split_z + 1.7
    furniture_z1 = d - 1.7
    for i in range(tables):
        z = furniture_z0 + (i + 0.5) * ((furniture_z1 - furniture_z0) / max(tables, 1))
        p.prim(f"CardTable_{i}", back, (-hw + 1.55, 0.38, z), (1.1, 0.08, 1.1), pal["felt"], mesh="cylinder", collider=True)
        p.prim(f"CardPedestal_{i}", back, (-hw + 1.55, 0.18, z), (0.16, 0.18, 0.16), pal["wood"], mesh="cylinder", collider=True)
        p.lod_prop(f"CardChairA_{i}", back, (-hw + 1.55, 0.28, z - 0.72), (0.4, 0.56, 0.4), pal["seat"], True)
        p.lod_prop(f"CardChairB_{i}", back, (-hw + 1.55, 0.28, z + 0.72), (0.4, 0.56, 0.4), pal["seat"], True)
        p.fbx(f"CardChairMesh_{i}", back, FBX["chair"], (-hw + 1.55, 0.0, z - 0.72), 0.0, 1.0, False)

    count_x = hw - 1.5
    count_z = (furniture_z0 + furniture_z1) * 0.5
    p.lod_prop("CountTable", counting, (count_x, 0.4, count_z), (1.3, 0.8, 0.7), pal["wood"], True)
    p.prim("CashStack_A", counting, (count_x - 0.22, 0.86, count_z), (0.24, 0.08, 0.14), pal["accent"], collider=False)
    p.prim("CashStack_B", counting, (count_x + 0.2, 0.87, count_z + 0.05), (0.24, 0.1, 0.14), pal["accent"], collider=False)
    p.lod_prop("Safe", counting, (count_x, 0.7, min(d - 1.85, count_z + 1.15)), (0.8, 1.4, 0.6), pal["metal"], True)
    p.prim("SafeDial", counting, (count_x, 0.85, min(d - 2.15, count_z + 0.85)), (0.16, 0.04, 0.16), pal["trim"], mesh="cylinder", collider=False)
    p.fbx("CountCabinet", counting, FBX["cabinet2"], (count_x, 0.0, max(furniture_z0 + 0.2, count_z - 1.1)), 180.0, 1.0, False)

    # Lounge furniture stays off the center alley aisle and out of both door clear zones.
    lounge_z = min(furniture_z1 - 0.15, max(furniture_z0 + 0.2, (furniture_z0 + furniture_z1) * 0.5))
    p.lod_prop("LoungeSofa", lounge, (-hw + 1.55, 0.32, min(furniture_z1 - 0.1, lounge_z + 0.9)), (1.4, 0.64, 0.6), pal["seat"], True)
    p.prim("LoungeTable", lounge, (hw - 1.5, 0.28, lounge_z), (0.55, 0.08, 0.55), pal["wood"], mesh="cylinder", collider=True)
    p.lod_prop("CigarHumidor", lounge, (hw - 0.5, 0.7, lounge_z), (0.36, 1.4, 0.6), pal["wood"], True)
    p.prim("AshtrayStand", lounge, (hw - 1.5, 0.45, min(furniture_z1 - 0.1, lounge_z + 0.7)), (0.16, 0.9, 0.16), pal["trim"], collider=True)

    p.door("DoorSocket_Alley", p.root, (0.0, 0.0, d), 180.0, False)
    p.prim("AlleyDoorLeaf", back, (0.55, 1.4, d - 0.08), (1.05, 2.8, 0.06), pal["metal"], collider=False)
    clear_a = p.empty("ClearZone_Alley", p.root)
    clear_a["pos"] = (0.0, 0.0, d - 0.75)

    if size == "L":
        p.prim("LoftRail", lounge, (0.0, 3.7, d * 0.7), (w - 1.6, 0.1, 0.1), pal["trim"], collider=False)
        p.prim("BackCarpet", back, (0.0, 0.02, (split_z + d) * 0.5), (w - 1.2, 0.02, d - split_z - 0.8), "carpet", collider=False)


def build_kit(category: str, size: str, variant: str) -> tuple[str, Prefab, dict]:
    w, d, h, lofted = SIZES[size]
    pal = palette(category, variant)
    kid = f"LA_Bank_{size}_{variant}" if category == "Bank" else f"LA_Syndicate_{size}_{variant}"
    p = Prefab(kid)
    lease, price = prices(category, size)
    cat_enum = 0 if category == "Bank" else 1
    p.hook(cat_enum, lease, price, kid)
    p.door("DoorSocket", p.root, (0.0, 0.0, 0.0), 0.0, True)
    clear = p.empty("ClearZone_Main", p.root)
    clear["pos"] = (0.0, 0.0, 0.75)
    build_shell(p, w, d, h, pal, back_door=(category != "Bank"))
    if category == "Bank":
        dress_bank(p, size, variant, w, d, h, pal)
    else:
        dress_syndicate(p, size, variant, w, d, h, pal)
    add_lights(p, size, d, h, pal)
    from quality_dress import apply_quality
    apply_quality(
        p,
        category,
        size,
        variant,
        w,
        d,
        h,
        {
            "gold": MAT["gold"],
            "gold_emit": MAT.get("bank_gold", MAT["gold"]),
            "wood": MAT["wood"],
            "felt": MAT["felt"],
            "metal": MAT.get("bank_metal", MAT["steel"]),
            "glass": MAT["glass"],
            "neon": MAT.get("syn_neon", MAT["gold"]),
            "warm": MAT.get("syn_warm", MAT["gold"]),
            "screen": MAT.get("bank_screen", MAT["gold"]),
            "window": MAT.get("window", MAT["glass"]),
        },
    )
    meta = {
        "id": kid,
        "category": category,
        "size": size,
        "variant": variant,
        "footprint": (w, 7.2 if lofted else 3.6, d),
        "lease": lease,
        "price": price,
        "marker": "$" if category == "Bank" else "!",
        "cat_enum": cat_enum,
        "size_enum": {"S": 0, "M": 1, "L": 2}[size],
    }
    return kid, p, meta


def write_kit_asset(path: Path, meta: dict, prefab_guid: str) -> str:
    guid = guid_for(path.relative_to(ROOT).as_posix())
    yaml = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['kit']}, type: 3}}
  m_Name: {meta['id']}
  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit
  category: {meta['cat_enum']}
  size: {meta['size_enum']}
  variantId: {meta['variant']}
  prefab: {{fileID: 100001, guid: {prefab_guid}, type: 3}}
  footprint: {{x: {fmt(meta['footprint'][0])}, y: {fmt(meta['footprint'][1])}, z: {fmt(meta['footprint'][2])}}}
  defaultLeasePerDay: {meta['lease']}
  defaultPurchasePrice: {meta['price']}
  mapMarkers:
  - {meta['marker']}
"""
    path.write_text(yaml)
    write_meta(path, guid, "asset")
    return guid


def write_registry(kit_guids: list[str]) -> None:
    path = LA / "Core" / "LAInteriorRegistry.asset"
    guid = guid_for(path.relative_to(ROOT).as_posix())
    lines = [
        "%YAML 1.1\n",
        "%TAG !u! tag:unity3d.com,2011:\n",
        "--- !u!114 &11400000\n",
        "MonoBehaviour:\n",
        "  m_ObjectHideFlags: 0\n",
        "  m_CorrespondingSourceObject: {fileID: 0}\n",
        "  m_PrefabInstance: {fileID: 0}\n",
        "  m_PrefabAsset: {fileID: 0}\n",
        "  m_GameObject: {fileID: 0}\n",
        "  m_Enabled: 1\n",
        "  m_EditorHideFlags: 0\n",
        f"  m_Script: {{fileID: 11500000, guid: {SCRIPT['registry']}, type: 3}}\n",
        "  m_Name: LAInteriorRegistry\n",
        "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorRegistry\n",
        "  kits:\n",
    ]
    for kit_guid in kit_guids:
        lines.append(f"  - {{fileID: 11400000, guid: {kit_guid}, type: 2}}\n")
    path.write_text("".join(lines))
    write_meta(path, guid, "asset")

    # Runtime Resources copy so LAStorefrontInteriorSlot can load with no extra wiring.
    res_dir = LA / "Core" / "Resources"
    ensure_folder(res_dir)
    res_path = res_dir / "LAInteriorRegistry.asset"
    res_guid = guid_for(res_path.relative_to(ROOT).as_posix())
    res_path.write_text("".join(lines))
    write_meta(res_path, res_guid, "asset")


def write_script_metas() -> None:
    mapping = {
        "Assets/_Project/Interiors/LA/Core/LAInteriorDoorSocket.cs": "door",
        "Assets/_Project/Interiors/LA/Core/LAInteriorOwnershipHook.cs": "hook",
        "Assets/_Project/Interiors/LA/Core/LAInteriorKit.cs": "kit",
        "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.cs": "registry",
        "Assets/_Project/Interiors/LA/Core/LAInteriorLookRandomizer.cs": "look",
    }
    scripts = [
        "Assets/_Project/Interiors/LA/Core/LAInteriorCategory.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorSize.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorMetrics.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorDoorSocket.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorKit.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorSnapper.cs",
        "Assets/_Project/Interiors/LA/Core/LAStorefrontInteriorSlot.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorOwnershipHook.cs",
        "Assets/_Project/Interiors/LA/Core/LAInteriorLookRandomizer.cs",
        "Assets/_Project/Interiors/LA/Editor/LAInteriorValidator.cs",
        "Assets/_Project/Interiors/LA/Editor/LAInteriorKitBuilder.cs",
        "Assets/_Project/Interiors/LA/Editor/LAInteriorKitFactory.cs",
        "Assets/_Project/Interiors/LA/Editor/LAInteriorRegistryEditorBind.cs",
    ]
    for rel in scripts:
        guid = guid_for(rel)
        write_meta(ROOT / rel, guid, "script")
        if rel in mapping:
            SCRIPT[mapping[rel]] = guid
    write_meta(LA / "Core" / "Gabagool.Interiors.LA.asmdef", guid_for("Assets/_Project/Interiors/LA/Core/Gabagool.Interiors.LA.asmdef"), "asmdef")
    write_meta(LA / "Editor" / "Gabagool.Interiors.LA.Editor.asmdef", guid_for("Assets/_Project/Interiors/LA/Editor/Gabagool.Interiors.LA.Editor.asmdef"), "asmdef")


def main() -> None:
    for folder in [
        LA,
        LA / "Core",
        LA / "Core" / "Kits",
        LA / "Bank",
        LA / "Bank" / "Prefabs",
        LA / "Bank" / "Kits",
        LA / "Syndicate",
        LA / "Syndicate" / "Prefabs",
        LA / "Syndicate" / "Kits",
        LA / "Editor",
        LA / "Docs",
        LA / "Tools",
    ]:
        ensure_folder(folder)

    write_script_metas()
    guid_file = LA / "Tools" / "pbr_guids.txt"
    if guid_file.exists():
        for line in guid_file.read_text().splitlines():
            if "=" not in line:
                continue
            name, guid = line.split("=", 1)
            key = {
                "M_LA_Bank_Marble": "bank_marble",
                "M_LA_Bank_Plaster": "bank_plaster",
                "M_LA_Bank_Cream": "bank_cream",
                "M_LA_Bank_Metal": "bank_metal",
                "M_LA_Bank_GoldEmit": "bank_gold",
                "M_LA_Bank_Screen": "bank_screen",
                "M_LA_Syn_Plaster": "syn_plaster",
                "M_LA_Syn_Tile": "syn_tile",
                "M_LA_Syn_Concrete": "syn_concrete",
                "M_LA_Syn_Metal": "syn_metal",
                "M_LA_Syn_Neon": "syn_neon",
                "M_LA_Syn_WarmLamp": "syn_warm",
                "M_LA_WindowCard": "window",
            }.get(name)
            if key:
                MAT[key] = guid

    kit_guids = []
    for category, folder in (("Bank", "Bank"), ("SyndicateBackroom", "Syndicate")):
        for size in ("S", "M", "L"):
            for variant in ("A", "B"):
                kid, prefab, meta = build_kit(category, size, variant)
                prefab_path = LA / folder / "Prefabs" / f"{kid}.prefab"
                prefab_guid = guid_for(prefab_path.relative_to(ROOT).as_posix())
                prefab_path.write_text(prefab.dump())
                write_meta(prefab_path, prefab_guid, "prefab")
                kit_path = LA / folder / "Kits" / f"{kid}.asset"
                kit_guids.append(write_kit_asset(kit_path, meta, prefab_guid))
                print(f"wrote {kid}")

    # Do not rewrite LAInteriorRegistry.asset: other squads have appended kits.
    print(f"bank+syndicate kits={len(kit_guids)} (registry left intact)")


if __name__ == "__main__":
    main()
