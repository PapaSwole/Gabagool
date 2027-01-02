#!/usr/bin/env python3
"""Rewrite the shared Vegas street-prop wrappers used on Ring 1 sidewalks.

Keeps the committed prefab GUIDs and root fileIDs so existing cell instances stay valid.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PREFAB_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"
MAT_DIR = ROOT / "Assets/_Project/City/Materials"

MAT = {
    "metal": "fd9aa3058116b801e88d5114242b8cf3",
    "paintedmetal": "ea5a90eea7c17fd6698b29ba57c67f95",
    "lamp": "4b388d997726f65d06a2b4016189784a",
    "counter": "da649d32dbdc5a64a0c68f5f94dce4ba",
    "concrete": "6c6bd8b6257f0954d93b1bf25aae0252",
    "foliage": hashlib.md5(b"gabagool-city:Assets/_Project/City/Materials/M_City_Foliage.mat").hexdigest(),
}

MESH = {
    "cube": 10202,
    "cylinder": 10206,
    "sphere": 10207,
}

STATIC = 127  # obstacle + batching, matches OBSTACLE_BATCHED


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def write_meta(path: Path, guid: str, kind: str) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    if kind == "material":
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
    else:
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "PrefabImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    meta.write_text(body)


def write_foliage_material() -> str:
    rel = "Assets/_Project/City/Materials/M_City_Foliage.mat"
    path = ROOT / rel
    guid = MAT["foliage"]
    yaml = """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_Name: M_City_Foliage
  m_Shader: {fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}
  m_Parent: {fileID: 0}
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
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _BumpMap:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _EmissionMap:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _MainTex:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _MetallicGlossMap:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _OcclusionMap:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    - _SpecGlossMap:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
    m_Ints: []
    m_Floats:
    - _AlphaClip: 0
    - _Blend: 0
    - _BumpScale: 1
    - _Cull: 2
    - _Cutoff: 0.5
    - _DstBlend: 0
    - _EnvironmentReflections: 1
    - _Metallic: 0.0
    - _OcclusionStrength: 1
    - _QueueOffset: 0
    - _ReceiveShadows: 1
    - _Smoothness: 0.18
    - _SpecularHighlights: 1
    - _SrcBlend: 1
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {r: 0.18, g: 0.42, b: 0.16, a: 1}
    - _Color: {r: 0.18, g: 0.42, b: 0.16, a: 1}
    - _EmissionColor: {r: 0, g: 0, b: 0, a: 1}
    - _SpecColor: {r: 0.2, g: 0.2, b: 0.2, a: 1}
  m_BuildTextureStacks: []
"""
    path.write_text(yaml)
    write_meta(path, guid, "material")
    return guid


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.next_id = 100001
        self.nodes: list[dict] = []
        self.root = self.empty(name, None, static=STATIC)

    def _id(self) -> int:
        value = self.next_id
        self.next_id += 1
        return value

    def empty(self, name: str, parent: dict | None, static: int = 0) -> dict:
        node = {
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
        }
        if parent is not None:
            parent["children"].append(node)
        self.nodes.append(node)
        return node

    def prim(
        self,
        name: str,
        parent: dict,
        pos: tuple[float, float, float],
        scale: tuple[float, float, float],
        mat: str,
        mesh: str = "cube",
        rot: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0),
        collider: bool = True,
    ) -> dict:
        node = self.empty(name, parent, static=STATIC)
        node["pos"] = pos
        node["scale"] = scale
        node["rot"] = rot
        node["mesh"] = {
            "mf": self._id(),
            "mr": self._id(),
            "bc": self._id() if collider else None,
            "mat": MAT[mat],
            "mesh": MESH[mesh],
        }
        return node

    def dump(self) -> str:
        chunks = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]
        for node in self.nodes:
            comps = [node["tr"]]
            mesh = node["mesh"]
            if mesh:
                comps.extend([mesh["mf"], mesh["mr"]])
                if mesh["bc"] is not None:
                    comps.append(mesh["bc"])
            chunks.append(self._game_object(node, comps))
            chunks.append(self._transform(node))
            if mesh:
                chunks.append(self._mesh_filter(node, mesh))
                chunks.append(self._mesh_renderer(node, mesh))
                if mesh["bc"] is not None:
                    chunks.append(self._box_collider(node, mesh))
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
                "  m_IsActive: 1\n",
            ]
        )
        return "".join(lines)

    def _transform(self, node: dict) -> str:
        parent_id = 0 if node["parent"] is None else node["parent"]["tr"]
        children = "".join(f"  - {{fileID: {child['tr']}}}\n" for child in node["children"])
        if not children:
            children = "  m_Children: []\n"
        else:
            children = "  m_Children:\n" + children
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
            f"  m_LocalRotation: {{x: {rx}, y: {ry}, z: {rz}, w: {rw}}}\n"
            f"  m_LocalPosition: {{x: {px}, y: {py}, z: {pz}}}\n"
            f"  m_LocalScale: {{x: {sx}, y: {sy}, z: {sz}}}\n"
            "  m_ConstrainProportionsScale: 0\n"
            f"{children}"
            f"  m_Father: {{fileID: {parent_id}}}\n"
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}\n"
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


def wrap(name: str) -> tuple[Prefab, dict]:
    prefab = Prefab(name)
    visual = prefab.empty("Visual", prefab.root)
    prefab.empty("ArtSwapPoint", prefab.root)
    return prefab, visual


def build_street_light() -> str:
    prefab, visual = wrap("Dress_StreetLight")
    prefab.prim("Base", visual, (0, 0.08, 0), (0.32, 0.16, 0.32), "metal")
    prefab.prim("Pole", visual, (0, 2.4, 0), (0.12, 2.4, 0.12), "metal", mesh="cylinder")
    prefab.prim("Arm", visual, (0.42, 4.62, 0), (0.84, 0.08, 0.08), "metal")
    prefab.prim("Head", visual, (0.82, 4.48, 0), (0.38, 0.16, 0.26), "lamp")
    return prefab.dump()


def build_palm() -> str:
    prefab, visual = wrap("Dress_Palm")
    prefab.prim("Trunk", visual, (0, 2.3, 0), (0.28, 2.3, 0.28), "counter", mesh="cylinder")
    prefab.prim("Crown", visual, (0, 4.55, 0), (1.15, 0.38, 1.15), "foliage", mesh="sphere", collider=False)
    # Four cheap fronds so the silhouette reads as a palm at street level.
    fronds = (
        ("FrondA", (0.85, 4.45, 0.0), (1.7, 0.08, 0.38), (0.0, 0.0, 0.173648, 0.984808)),
        ("FrondB", (-0.85, 4.45, 0.0), (1.7, 0.08, 0.38), (0.0, 0.0, -0.173648, 0.984808)),
        ("FrondC", (0.0, 4.45, 0.85), (0.38, 0.08, 1.7), (0.173648, 0.0, 0.0, 0.984808)),
        ("FrondD", (0.0, 4.45, -0.85), (0.38, 0.08, 1.7), (-0.173648, 0.0, 0.0, 0.984808)),
    )
    for name, pos, scale, rot in fronds:
        prefab.prim(name, visual, pos, scale, "foliage", rot=rot, collider=False)
    return prefab.dump()


def build_bench() -> str:
    prefab, visual = wrap("Dress_Bench")
    prefab.prim("Seat", visual, (0, 0.42, 0), (1.6, 0.08, 0.45), "paintedmetal")
    prefab.prim("Back", visual, (0, 0.72, -0.18), (1.6, 0.42, 0.08), "paintedmetal")
    prefab.prim("LegL", visual, (-0.68, 0.2, 0), (0.08, 0.4, 0.4), "metal")
    prefab.prim("LegR", visual, (0.68, 0.2, 0), (0.08, 0.4, 0.4), "metal")
    return prefab.dump()


def build_trash() -> str:
    prefab, visual = wrap("Dress_TrashCan")
    prefab.prim("Can", visual, (0, 0.42, 0), (0.42, 0.42, 0.42), "paintedmetal", mesh="cylinder")
    prefab.prim("Lid", visual, (0, 0.88, 0), (0.46, 0.06, 0.46), "metal", mesh="cylinder")
    return prefab.dump()


def write_prefab(name: str, yaml: str) -> None:
    path = PREFAB_DIR / f"{name}.prefab"
    path.write_text(yaml)
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        write_meta(path, guid_for(f"Assets/_Project/City/Prefabs/VegasDressing/{name}.prefab"), "prefab")
    text = path.read_text()
    if "--- !u!1 &100001" not in text or "--- !u!4 &100002" not in text:
        raise SystemExit(f"{name} lost root fileIDs 100001/100002")


def main() -> None:
    write_foliage_material()
    write_prefab("Dress_StreetLight", build_street_light())
    write_prefab("Dress_Palm", build_palm())
    write_prefab("Dress_Bench", build_bench())
    write_prefab("Dress_TrashCan", build_trash())
    print("Wrote street prop prefabs and M_City_Foliage")
    print("foliage guid", MAT["foliage"])


if __name__ == "__main__":
    main()
