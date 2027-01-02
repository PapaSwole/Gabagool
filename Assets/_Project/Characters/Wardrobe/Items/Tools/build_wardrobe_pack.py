#!/usr/bin/env python3
"""Generate wardrobe JSON, URP materials, OBJ overlays, and Unity .meta files."""
from __future__ import annotations

import json
import math
import os
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data"
ITEMS = DATA / "items"
RES = ROOT / "Resources" / "GabagoolWardrobe"
MESHES = ROOT / "Meshes"
MATS = ROOT / "Materials"

SHADER_URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"


def guid() -> str:
    return uuid.uuid4().hex


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def folder_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    write(
        meta,
        "fileFormatVersion: 2\n"
        f"guid: {guid()}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def script_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    write(
        meta,
        "fileFormatVersion: 2\n"
        f"guid: {guid()}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        "  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def text_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    write(
        meta,
        "fileFormatVersion: 2\n"
        f"guid: {guid()}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def default_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    write(
        meta,
        "fileFormatVersion: 2\n"
        f"guid: {guid()}\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def obj_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    write(
        meta,
        "fileFormatVersion: 2\n"
        f"guid: {guid()}\n"
        "ModelImporter:\n"
        "  serializedVersion: 22200\n"
        "  internalIDToNameTable: []\n"
        "  externalObjects: {}\n"
        "  materials:\n"
        "    materialImportMode: 0\n"
        "    materialName: 0\n"
        "    materialSearch: 1\n"
        "    materialLocation: 1\n"
        "  animations:\n"
        "    legacyGenerateAnimations: 4\n"
        "    bakeSimulation: 0\n"
        "    resampleCurves: 1\n"
        "    optimizeGameObjects: 0\n"
        "    removeConstantScaleCurves: 0\n"
        "    motionNodeName: \n"
        "    animationImportErrors: \n"
        "    animationImportWarnings: \n"
        "    animationRetargetingWarnings: \n"
        "    animationDoRetargetingWarnings: 0\n"
        "    importAnimatedCustomProperties: 0\n"
        "    importConstraints: 0\n"
        "    animationCompression: 1\n"
        "    animationRotationError: 0.5\n"
        "    animationPositionError: 0.5\n"
        "    animationScaleError: 0.5\n"
        "    animationWrapMode: 0\n"
        "    extraExposedTransformPaths: []\n"
        "    extraUserProperties: []\n"
        "    clipAnimations: []\n"
        "    isReadable: 1\n"
        "  meshes:\n"
        "    lODScreenPercentages: []\n"
        "    globalScale: 1\n"
        "    meshCompression: 0\n"
        "    addColliders: 0\n"
        "    useSRGBMaterialColor: 1\n"
        "    sortHierarchyByName: 1\n"
        "    importPhysicalCameras: 0\n"
        "    importVisibility: 0\n"
        "    importBlendShapes: 0\n"
        "    importCameras: 0\n"
        "    importLights: 0\n"
        "    nodeNameCollisionStrategy: 1\n"
        "    fileIdsGeneration: 2\n"
        "    swapUVChannels: 0\n"
        "    generateSecondaryUV: 0\n"
        "    useFileUnits: 1\n"
        "    keepQuads: 0\n"
        "    weldVertices: 1\n"
        "    bakeAxisConversion: 0\n"
        "    preserveHierarchy: 0\n"
        "    skinWeightsMode: 0\n"
        "    maxBonesPerVertex: 4\n"
        "    minBoneWeight: 0.001\n"
        "    optimizeBones: 1\n"
        "    meshOptimizationFlags: -1\n"
        "    indexFormat: 0\n"
        "    secondaryUVAngleDistortion: 8\n"
        "    secondaryUVAreaDistortion: 15.000001\n"
        "    secondaryUVHardAngle: 88\n"
        "    secondaryUVMarginMethod: 1\n"
        "    secondaryUVMinLightmapResolution: 40\n"
        "    secondaryUVMinObjectScale: 1\n"
        "    secondaryUVPackMargin: 4\n"
        "    useFileScale: 1\n"
        "    strictVertexDataChecks: 0\n"
        "  tangentSpace:\n"
        "    normalSmoothAngle: 60\n"
        "    normalImportMode: 0\n"
        "    tangentImportMode: 3\n"
        "    normalCalculationMode: 4\n"
        "    legacyComputeAllNormalsFromSmoothingGroupsWhenMeshHasBlendShapes: 0\n"
        "    blendShapeNormalImportMode: 1\n"
        "    normalSmoothingSource: 0\n"
        "  referencedClips: []\n"
        "  importAnimation: 0\n"
        "  humanDescription:\n"
        "    serializedVersion: 3\n"
        "    human: []\n"
        "    skeleton: []\n"
        "    armTwist: 0.5\n"
        "    foreArmTwist: 0.5\n"
        "    upperLegTwist: 0.5\n"
        "    legTwist: 0.5\n"
        "    armStretch: 0.05\n"
        "    legStretch: 0.05\n"
        "    feetSpacing: 0\n"
        "    globalScale: 1\n"
        "    rootMotionBoneName: \n"
        "    hasTranslationDoF: 0\n"
        "    hasExtraRoot: 0\n"
        "    skeletonHasParents: 1\n"
        "  lastHumanDescriptionAvatarSource: {instanceID: 0}\n"
        "  autoGenerateAvatarMappingIfUnspecified: 1\n"
        "  animationType: 0\n"
        "  humanoidOversampling: 1\n"
        "  avatarSetup: 0\n"
        "  addHumanoidExtraRootOnlyWhenUsingAvatar: 1\n"
        "  importBlendShapeDeformPercent: 1\n"
        "  remapMaterialsIfMaterialImportModeIsNone: 0\n"
        "  additionalBone: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def mat_yaml(name: str, color, metallic: float, smoothness: float) -> str:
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
  m_Shader: {{fileID: 4800000, guid: {SHADER_URP_LIT}, type: 3}}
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
    - _MetallicGlossMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _AlphaClip: 0
    - _Blend: 0
    - _BumpScale: 1
    - _Cull: 0
    - _Cutoff: 0.5
    - _DstBlend: 0
    - _EnvironmentReflections: 1
    - _Metallic: {metallic}
    - _OcclusionStrength: 1
    - _QueueOffset: 0
    - _ReceiveShadows: 1
    - _Smoothness: {smoothness}
    - _SpecularHighlights: 1
    - _SrcBlend: 1
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _Color: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
    - _SpecColor: {{r: 0.2, g: 0.2, b: 0.2, a: 1}}
  m_BuildTextureStacks: []
"""


class Mesh:
    def __init__(self) -> None:
        self.v: list[tuple[float, float, float]] = []
        self.f: list[tuple[int, int, int]] = []

    def add_v(self, p) -> int:
        self.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.v)

    def tri(self, a, b, c) -> None:
        self.f.append((a, b, c))

    def box(self, cx, cy, cz, sx, sy, sz) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        corners = [
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ]
        idx = [self.add_v(p) for p in corners]
        faces = [
            (4, 5, 6, 7),
            (1, 0, 3, 2),
            (0, 4, 7, 3),
            (5, 1, 2, 6),
            (3, 7, 6, 2),
            (0, 1, 5, 4),
        ]
        for a, b, c, d in faces:
            self.tri(idx[a], idx[b], idx[c])
            self.tri(idx[a], idx[c], idx[d])

    def cylinder(self, cx, cy, cz, r0, r1, h, seg=8) -> None:
        y0, y1 = cy - h * 0.5, cy + h * 0.5
        bottom, top = [], []
        for i in range(seg):
            a = (i / seg) * math.tau
            c, s = math.cos(a), math.sin(a)
            bottom.append(self.add_v((cx + c * r0, y0, cz + s * r0)))
            top.append(self.add_v((cx + c * r1, y1, cz + s * r1)))
        for i in range(seg):
            j = (i + 1) % seg
            self.tri(bottom[i], top[i], top[j])
            self.tri(bottom[i], top[j], bottom[j])

    def sphere(self, cx, cy, cz, r, lon=8, lat=5) -> None:
        rings = []
        for y in range(lat + 1):
            v = y / lat
            phi = v * math.pi
            sy, sr = math.cos(phi), math.sin(phi)
            ring = []
            for x in range(lon):
                th = (x / lon) * math.tau
                ring.append(self.add_v((cx + math.cos(th) * sr * r, cy + sy * r, cz + math.sin(th) * sr * r)))
            rings.append(ring)
        for y in range(lat):
            for x in range(lon):
                n = (x + 1) % lon
                self.tri(rings[y][x], rings[y + 1][x], rings[y][n])
                self.tri(rings[y][n], rings[y + 1][x], rings[y + 1][n])

    def write_obj(self, path: Path, name: str) -> None:
        lines = [f"# Gabagool wardrobe overlay {name}", f"o {name}"]
        for x, y, z in self.v:
            lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
        for a, b, c in self.f:
            lines.append(f"f {a} {b} {c}")
        write(path, "\n".join(lines) + "\n")


def hair_mesh(kind: str) -> Mesh:
    m = Mesh()
    if kind == "hair_afro":
        m.sphere(0, 0.18, -0.01, 0.15, 10, 7)
    elif kind == "hair_mohawk":
        m.box(0, 0.22, -0.01, 0.035, 0.12, 0.20)
        m.sphere(0, 0.14, -0.01, 0.10, 8, 4)
    elif kind == "hair_pompadour":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.sphere(0, 0.24, 0.05, 0.07, 8, 5)
    elif kind == "hair_bun":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.sphere(0, 0.22, -0.08, 0.055, 8, 5)
    elif kind == "hair_braid":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.cylinder(0, 0.02, -0.11, 0.028, 0.028, 0.22, 6)
    elif kind == "hair_locs":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        for i in range(7):
            a = (i / 7) * math.pi - math.pi * 0.5
            m.cylinder(math.sin(a) * 0.09, 0.02, -0.04 - math.cos(a) * 0.04, 0.016, 0.016, 0.20, 5)
    elif kind == "hair_mullet":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.box(0, 0.06, -0.10, 0.14, 0.16, 0.06)
    elif kind == "hair_bob":
        m.sphere(0, 0.15, -0.01, 0.125, 8, 5)
        m.cylinder(0, 0.08, -0.01, 0.128, 0.128, 0.12, 10)
    elif kind == "hair_updo":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.sphere(0, 0.26, -0.02, 0.06, 8, 5)
    elif kind == "hair_long":
        m.sphere(0, 0.16, -0.01, 0.12, 8, 5)
        m.box(0, 0.02, -0.09, 0.16, 0.22, 0.07)
    else:
        r = 0.12 if kind in ("hair_pixie", "hair_fade") else 0.116
        m.sphere(0, 0.16, -0.01, r, 8, 5)
        if kind == "hair_slick":
            m.box(0, 0.20, -0.04, 0.16, 0.05, 0.14)
    return m


def top_mesh(kind: str) -> Mesh:
    m = Mesh()
    if kind == "top_jumpsuit":
        m.box(0, 0.28, 0.01, 0.22, 0.36, 0.14)
        m.box(0.20, 0.36, 0.01, 0.20, 0.10, 0.10)
        m.box(-0.20, 0.36, 0.01, 0.20, 0.10, 0.10)
        m.box(0.07, -0.18, 0.01, 0.10, 0.55, 0.11)
        m.box(-0.07, -0.18, 0.01, 0.10, 0.55, 0.11)
    elif kind == "top_tank":
        m.box(0, -0.02, 0.01, 0.18, 0.26, 0.12)
    elif kind == "top_showgirl":
        m.cylinder(0, -0.02, 0.01, 0.11, 0.10, 0.24, 8)
    elif kind == "top_vest":
        m.box(0, -0.02, 0.015, 0.19, 0.28, 0.125)
    elif kind in ("top_suit", "top_tuxedo", "top_tracksuit"):
        m.box(0, -0.04, 0.01, 0.21, 0.34, 0.14)
        m.box(0.20, 0.06, 0.01, 0.22, 0.10, 0.10)
        m.box(-0.20, 0.06, 0.01, 0.22, 0.10, 0.10)
    else:
        m.box(0, -0.02, 0.01, 0.20, 0.28, 0.13)
        m.box(0.16, 0.08, 0.01, 0.10, 0.09, 0.09)
        m.box(-0.16, 0.08, 0.01, 0.10, 0.09, 0.09)
    return m


def bottom_mesh(kind: str) -> Mesh:
    m = Mesh()
    if kind == "bottom_skirt":
        m.cylinder(0, -0.16, 0, 0.14, 0.11, 0.32, 8)
    elif kind in ("bottom_shorts", "bottom_cargo"):
        length = 0.32 if kind == "bottom_cargo" else 0.28
        m.box(0, -0.03, 0, 0.22, 0.10, 0.14)
        m.box(0.07, -length * 0.45, 0, 0.10, length, 0.12)
        m.box(-0.07, -length * 0.45, 0, 0.10, length, 0.12)
    else:
        leg = 0.12 if kind == "bottom_wide" else 0.09
        m.box(0, -0.04, 0, 0.22, 0.12, 0.14)
        m.box(0.07, -0.46, 0, leg, 0.92, 0.11)
        m.box(-0.07, -0.46, 0, leg, 0.92, 0.11)
    return m


def shoe_mesh(kind: str) -> Mesh:
    m = Mesh()
    if "boot" in kind:
        shaft = 0.22 if "cowboy" in kind else 0.16
        m.box(0, 0.04, 0.05, 0.08, 0.07, 0.18)
        m.cylinder(0, shaft * 0.5, 0.0, 0.05, 0.05, shaft, 8)
    elif kind == "shoe_heel":
        m.box(0, 0.05, 0.04, 0.06, 0.04, 0.14)
        m.cylinder(0, 0.03, -0.02, 0.012, 0.012, 0.06, 6)
    elif kind == "shoe_sandal":
        m.box(0, 0.01, 0.04, 0.07, 0.015, 0.16)
        m.box(0, 0.03, 0.06, 0.065, 0.015, 0.03)
    else:
        h = 0.09 if kind == "shoe_platform" else 0.055
        m.box(0, h * 0.45, 0.045, 0.075, h, 0.16)
        m.box(0, 0.01, 0.045, 0.08, 0.02, 0.17)
    return m


def hat_mesh(kind: str) -> Mesh:
    m = Mesh()
    if kind == "hat_cowboy":
        m.cylinder(0, 0.24, -0.01, 0.095, 0.095, 0.10, 10)
        m.cylinder(0, 0.185, -0.01, 0.18, 0.18, 0.018, 12)
    elif kind == "hat_visor":
        m.cylinder(0, 0.16, -0.01, 0.115, 0.115, 0.04, 10)
        m.box(0, 0.15, 0.10, 0.20, 0.012, 0.10)
    elif kind == "hat_bucket":
        m.cylinder(0, 0.20, -0.01, 0.11, 0.12, 0.10, 10)
        m.cylinder(0, 0.15, -0.01, 0.16, 0.13, 0.03, 10)
    elif kind == "hat_headdress":
        m.cylinder(0, 0.18, -0.01, 0.11, 0.11, 0.04, 10)
        for i in range(7):
            m.cylinder((i - 3) * 0.03, 0.28, -0.02, 0.018, 0.004, 0.16, 5)
    elif kind == "hat_cap":
        m.sphere(0, 0.16, -0.01, 0.115, 8, 4)
        m.box(0, 0.155, 0.10, 0.16, 0.012, 0.09)
    elif kind == "hat_tophat":
        m.cylinder(0, 0.28, -0.01, 0.09, 0.09, 0.18, 10)
        m.cylinder(0, 0.185, -0.01, 0.15, 0.15, 0.016, 12)
    else:
        brim = 0.18 if kind == "hat_straw" else 0.16
        m.cylinder(0, 0.23, -0.01, 0.10, 0.10, 0.09, 10)
        m.cylinder(0, 0.175, -0.01, brim, brim, 0.015, 12)
    return m


def acc_mesh(kind: str) -> Mesh:
    m = Mesh()
    if "chain" in kind:
        tube = 0.018 if "thick" in kind else 0.010
        # approximate torus with boxes around a circle
        radius = 0.11 if "thick" in kind else 0.10
        for i in range(12):
            a = (i / 12) * math.tau
            m.box(math.cos(a) * radius, -0.04, 0.02 + math.sin(a) * radius, tube * 2, tube * 2, tube * 2)
    elif kind == "acc_aviators":
        m.box(0.045, 0.07, 0.11, 0.07, 0.04, 0.02)
        m.box(-0.045, 0.07, 0.11, 0.07, 0.04, 0.02)
    elif kind == "acc_cigar":
        m.box(0.03, 0.02, 0.14, 0.022, 0.022, 0.10)
    elif kind == "acc_ring":
        m.cylinder(0, 0, 0, 0.014, 0.014, 0.008, 8)
        m.sphere(0, 0.016, 0, 0.008, 6, 4)
    elif kind == "acc_fanny":
        m.box(0, 0.02, 0.10, 0.16, 0.10, 0.06)
    elif kind == "acc_bowtie":
        m.box(0.035, 0.08, 0.08, 0.05, 0.03, 0.02)
        m.box(-0.035, 0.08, 0.08, 0.05, 0.03, 0.02)
    elif kind == "acc_necktie":
        m.box(0, -0.04, 0.085, 0.04, 0.16, 0.015)
    elif kind == "acc_watch":
        m.cylinder(0, 0, 0, 0.028, 0.028, 0.012, 8)
    else:
        m.box(0.07, 0.04, 0.08, 0.06, 0.04, 0.008)
    return m


def mesh_for(mesh_id: str) -> Mesh:
    if mesh_id.startswith("hair_"):
        return hair_mesh(mesh_id)
    if mesh_id.startswith("top_"):
        return top_mesh(mesh_id)
    if mesh_id.startswith("bottom_"):
        return bottom_mesh(mesh_id)
    if mesh_id.startswith("shoe_"):
        return shoe_mesh(mesh_id)
    if mesh_id.startswith("hat_"):
        return hat_mesh(mesh_id)
    return acc_mesh(mesh_id)


def ch(cid, mat, hex_color, sub=0):
    return {"id": cid, "materialName": mat, "defaultHex": hex_color, "submesh": sub}


def item(**kwargs):
    rec = {
        "id": kwargs["id"],
        "displayName": kwargs["name"],
        "slot": kwargs["slot"],
        "price": kwargs["price"],
        "meshId": kwargs["mesh"],
        "meshResource": "",
        "attachBone": kwargs.get("bone", "Chest"),
        "attachBoneAlt": kwargs.get("alt", ""),
        "attachMode": kwargs.get("mode", "SingleBone"),
        "localPosition": kwargs.get("pos", [0, 0, 0]),
        "localEuler": kwargs.get("euler", [0, 0, 0]),
        "localScale": kwargs.get("scale", [1, 1, 1]),
        "genderFit": kwargs.get("gender", "Any"),
        "hidesHair": kwargs.get("hidesHair", False),
        "hidesFacialHair": False,
        "tintChannels": kwargs["tints"],
        "tags": kwargs.get("tags", ["vegas"]),
        "rosterAliases": kwargs.get("aliases", []),
        "description": kwargs.get("desc", kwargs["name"]),
    }
    return rec


CLOTH = "M_Wardrobe_Cloth"
METAL = "M_Wardrobe_Metal"
HAIR = "M_Wardrobe_Hair"
LEATHER = "M_Wardrobe_Leather"
GLASS = "M_Wardrobe_Glass"


def catalog():
    items = []
    hair = [
        ("hair_buzz_cut", "Buzz Cut", "hair_buzz", 0, ["buzz cut", "buzz"]),
        ("hair_short_fade", "Short Fade", "hair_fade", 15, ["short fade", "fade", "short"]),
        ("hair_slicked_back", "Slicked Back", "hair_slick", 20, ["slicked back"]),
        ("hair_strip_pompadour", "Strip Pompadour", "hair_pompadour", 35, ["pompadour", "elvis hair"]),
        ("hair_fremont_mullet", "Fremont Mullet", "hair_mullet", 25, ["mullet"]),
        ("hair_curly_bob", "Curly Bob", "hair_bob", 30, ["curly bob", "bob"]),
        ("hair_sleek_bun", "Sleek Bun", "hair_bun", 28, ["sleek bun", "bun"]),
        ("hair_braided_ponytail", "Braided Ponytail", "hair_braid", 32, ["braided ponytail", "ponytail"]),
        ("hair_long_locs", "Long Locs Tied Back", "hair_locs", 40, ["long locs tied back", "locs"]),
        ("hair_silver_pixie", "Silver Pixie", "hair_pixie", 30, ["silver pixie", "pixie"]),
        ("hair_desert_afro", "Desert Afro", "hair_afro", 35, ["afro"]),
        ("hair_side_part", "High-Roller Side Part", "hair_sidepart", 22, ["side part", "sidepart"]),
        ("hair_neon_mohawk", "Neon Mohawk", "hair_mohawk", 45, ["mohawk"]),
        ("hair_showgirl_updo", "Showgirl Updo", "hair_updo", 50, ["showgirl updo", "updo"]),
        ("hair_long_straight", "Long Straight", "hair_long", 28, ["long"]),
    ]
    for iid, name, mesh, price, aliases in hair:
        hex_color = "#C8C4B8" if "silver" in iid else "#2A1A12"
        items.append(item(
            id=iid, name=name, slot="Hair", price=price, mesh=mesh, bone="Head",
            pos=[0, 0, 0], tints=[ch("Hair", HAIR, hex_color)],
            tags=["vegas", "hair"], aliases=aliases, desc=f"{name} overlay for the modular Head bone.",
        ))

    tops = [
        ("top_hawaiian_sunset", "Sunset Hawaiian Shirt", "top_hawaiian", 38, "#E07A3D", "#F2D16B", ["hawaiian shirt", "aloha", "shirt"]),
        ("top_hawaiian_palm", "Palm Night Hawaiian Shirt", "top_hawaiian", 38, "#1F6B4A", "#F4E8C1", ["hawaiian"]),
        ("top_tracksuit_gold", "Gold Rush Tracksuit Jacket", "top_tracksuit", 55, "#1A1A1A", "#D4AF37", ["tracksuit", "hoodie"]),
        ("top_tracksuit_crimson", "Crimson Tracksuit Jacket", "top_tracksuit", 55, "#6D1A36", "#F4F1E8", ["tracksuit jacket", "jacket"]),
        ("top_suit_black", "Strip Black Suit Jacket", "top_suit", 120, "#1B1B1F", "#F4F1E8", ["suit jacket", "black suit", "suit"]),
        ("top_suit_ivory", "Ivory Dinner Jacket", "top_suit", 140, "#EFE6D2", "#1B1B1F", ["ivory suit"]),
        ("top_tank_white", "Casino Tank Top", "top_tank", 18, "#F4F1E8", "#F4F1E8", ["tank top", "tank", "tee"]),
        ("top_tank_neon", "Neon Tank Top", "top_tank", 22, "#FF3D8A", "#FF3D8A", ["neon tank"]),
        ("top_dealer_vest_black", "Dealer Vest Black", "top_vest", 48, "#1F2933", "#C9A227", ["dealer vest", "short-sleeve vest uniform", "vest"]),
        ("top_dealer_vest_burgundy", "Dealer Vest Burgundy", "top_vest", 48, "#6D1A36", "#D4AF37", ["burgundy vest"]),
        ("top_showgirl_gold", "Showgirl Gold Bodice", "top_showgirl", 160, "#D4AF37", "#FF4FA3", ["showgirl outfit", "showgirl"]),
        ("top_king_jumpsuit", "King of the Strip Jumpsuit", "top_jumpsuit", 220, "#F4F1E8", "#D4AF37", ["elvis jumpsuit", "jumpsuit"]),
        ("top_polo_pit", "Pit Boss Polo", "top_polo", 34, "#1F4E79", "#F4F1E8", ["polo"]),
        ("top_tuxedo", "High-Limit Tuxedo Jacket", "top_tuxedo", 180, "#0E0E10", "#F4F1E8", ["tuxedo"]),
        ("top_bowling_neon", "Neon Bowling Shirt", "top_bowling", 36, "#2B1B6B", "#FF7A18", ["bowling shirt"]),
    ]
    for iid, name, mesh, price, primary, accent, aliases in tops:
        slot = "FullBody" if mesh == "top_jumpsuit" else "Top"
        bone = "Hips" if mesh == "top_jumpsuit" else "Chest"
        pos = [0, 0.05, 0] if mesh == "top_jumpsuit" else [0, -0.02, 0.01]
        items.append(item(
            id=iid, name=name, slot=slot, price=price, mesh=mesh, bone=bone, pos=pos,
            tints=[ch("Primary", CLOTH, primary, 0), ch("Accent", METAL if "vest" in iid or "jumpsuit" in iid or "showgirl" in iid else CLOTH, accent, 1)],
            tags=["vegas", "top"], aliases=aliases, desc=f"{name} overlay sized to the modular torso.",
        ))

    bottoms = [
        ("bottom_trousers_black", "Tailored Black Trousers", "bottom_trousers", 60, "#1B1B1F", ["tailored trousers", "slacks"]),
        ("bottom_track_gold", "Gold Rush Track Pants", "bottom_track", 42, "#1A1A1A", ["tracksuit pants"]),
        ("bottom_jeans", "Fremont Dark Jeans", "bottom_jeans", 40, "#1F2A44", ["jeans"]),
        ("bottom_shorts_tourist", "Tourist Cargo Shorts", "bottom_shorts", 24, "#C2B280", ["shorts"]),
        ("bottom_skirt_pencil", "Pencil Skirt", "bottom_skirt", 48, "#1F2933", ["knee-length pencil skirt", "pencil skirt", "skirt"]),
        ("bottom_wide_leg", "Wide-Leg Dress Pants", "bottom_wide", 70, "#2C2C30", ["wide-leg dress pants"]),
        ("bottom_leather", "Vinyl Night Pants", "bottom_leather", 85, "#1A1010", ["leather pants"]),
        ("bottom_cargo", "Desert Cargo Shorts", "bottom_cargo", 28, "#8A7A4A", ["cargo shorts"]),
        ("bottom_trousers_ivory", "Ivory Dress Trousers", "bottom_trousers", 65, "#EFE6D2", ["dress pants", "chinos"]),
    ]
    for iid, name, mesh, price, primary, aliases in bottoms:
        mat = LEATHER if "leather" in iid else CLOTH
        items.append(item(
            id=iid, name=name, slot="Bottom", price=price, mesh=mesh, bone="Hips",
            pos=[0, 0, 0], tints=[ch("Primary", mat, primary, 0), ch("Accent", CLOTH, "#D4AF37", 1)] if mesh == "bottom_track" else [ch("Primary", mat, primary, 0)],
            tags=["vegas", "bottom"], aliases=aliases,
        ))

    shoes = [
        ("shoes_oxford_black", "Polished Oxfords", "shoe_oxford", 70, "#1A1A1A", "#3A2A1A", ["polished oxfords", "oxfords", "dress"]),
        ("shoes_loafer_brown", "Dress Loafers", "shoe_loafer", 55, "#4A2E1A", "#2A1A10", ["comfortable dress loafers", "loafers"]),
        ("shoes_sneaker_white", "Cushioned Dress Sneakers", "shoe_sneaker", 48, "#F4F1E8", "#D0D0D0", ["black cushioned dress sneakers", "sneakers"]),
        ("shoes_cowboy_tan", "Mojave Cowboy Boots", "shoe_boot_cowboy", 90, "#8A5A2A", "#3A2410", ["cowboy boots"]),
        ("shoes_heel_gold", "Showgirl Block Heels", "shoe_heel", 80, "#D4AF37", "#1A1A1A", ["low block heels", "heels"]),
        ("shoes_sandal_tan", "Strip Sandals", "shoe_sandal", 20, "#C2A070", "#8A6A40", ["sandals"]),
        ("shoes_boot_dress", "Black Dress Boots", "shoe_boot_dress", 75, "#1A1A1A", "#111111", ["dress boots", "boots"]),
        ("shoes_platform_disco", "Disco Platforms", "shoe_platform", 65, "#6D1A36", "#D4AF37", ["platforms"]),
    ]
    for iid, name, mesh, price, primary, accent, aliases in shoes:
        items.append(item(
            id=iid, name=name, slot="Shoes", price=price, mesh=mesh, bone="Foot.L", alt="Foot.R",
            mode="PairFeet", pos=[0, 0, 0],
            tints=[ch("Primary", LEATHER, primary, 0), ch("Accent", LEATHER, accent, 1)],
            tags=["vegas", "shoes"], aliases=aliases,
        ))

    hats = [
        ("hat_fedora_black", "Strip Fedora", "hat_fedora", 45, "#1A1A1A", "#C9A227", True, ["retro fedora", "fedora"]),
        ("hat_cowboy_tan", "Mojave Cowboy Hat", "hat_cowboy", 50, "#8A5A2A", "#3A2410", True, ["cowboy hat", "cowboy"]),
        ("hat_visor_dealer", "Dealer Visor", "hat_visor", 22, "#1F2933", "#C9A227", False, ["dealer visor", "visor"]),
        ("hat_bucket_neon", "Tourist Bucket Hat", "hat_bucket", 18, "#FF7A18", "#FF7A18", True, ["bucket hat", "bucket", "beanie"]),
        ("hat_headdress_showgirl", "Showgirl Feather Headdress", "hat_headdress", 95, "#D4AF37", "#FF4FA3", False, ["feathered headband", "headdress"]),
        ("hat_cap_vegas", "Vegas Ball Cap", "hat_cap", 16, "#1F4E79", "#F4F1E8", True, ["cap", "baseball cap"]),
        ("hat_straw_fedora", "Poolside Straw Fedora", "hat_straw", 28, "#D8C48A", "#8A6A30", True, ["straw hat"]),
        ("hat_tophat_night", "Midnight Top Hat", "hat_tophat", 70, "#0E0E10", "#C9A227", True, ["top hat"]),
    ]
    for iid, name, mesh, price, primary, accent, hide, aliases in hats:
        items.append(item(
            id=iid, name=name, slot="Hat", price=price, mesh=mesh, bone="Head",
            pos=[0, 0, 0], hidesHair=hide,
            tints=[ch("Primary", CLOTH, primary, 0), ch("Accent", METAL, accent, 1)],
            tags=["vegas", "hat"], aliases=aliases,
        ))

    accessories = [
        ("acc_chain_thick", "Thick Gold Chain", "acc_chain_thick", "Accessory", "Chest", 85, METAL, "#D4AF37", ["gold chain", "chain"]),
        ("acc_chain_thin", "Thin Gold Chain", "acc_chain_thin", "Accessory", "Chest", 45, METAL, "#D4AF37", ["thin chain"]),
        ("acc_aviators", "Strip Aviators", "acc_aviators", "Eyewear", "Head", 40, GLASS, "#1A1A1A", ["aviators", "sunglasses", "glasses"]),
        ("acc_cigar", "Lounge Cigar", "acc_cigar", "Accessory", "Head", 12, CLOTH, "#5A3A22", ["cigar"]),
        ("acc_pinky_ring", "Gold Pinky Ring", "acc_ring", "Accessory", "Pinky2.L", 60, METAL, "#D4AF37", ["pinky ring", "ring"]),
        ("acc_fanny_pack", "Tourist Fanny Pack", "acc_fanny", "Accessory", "Hips", 24, CLOTH, "#FF7A18", ["fanny pack", "bag"]),
        ("acc_bow_tie", "Dealer Bow Tie", "acc_bowtie", "Accessory", "Chest", 18, CLOTH, "#1A1A1A", ["bow tie"]),
        ("acc_necktie", "High-Roller Necktie", "acc_necktie", "Accessory", "Chest", 22, CLOTH, "#6D1A36", ["necktie"]),
        ("acc_watch_gold", "Gold Wristwatch", "acc_watch", "Accessory", "LowerArm.L", 95, METAL, "#D4AF37", ["wristwatch", "watch"]),
        ("acc_badge_casino", "Casino Name Badge", "acc_badge", "Accessory", "Chest", 8, CLOTH, "#F4F1E8", ["casino name badge", "badge"]),
    ]
    for iid, name, mesh, slot, bone, price, mat, hex_color, aliases in accessories:
        alt = "Pinky1.L" if bone == "Pinky2.L" else ""
        tints = [ch("Primary", mat, hex_color, 0)]
        if mesh in ("acc_aviators", "acc_cigar", "acc_fanny", "acc_watch", "acc_badge"):
            tints.append(ch("Accent", METAL if mesh != "acc_cigar" else CLOTH, "#C9A227" if mesh != "acc_cigar" else "#C45A2A", 1))
        items.append(item(
            id=iid, name=name, slot=slot, price=price, mesh=mesh, bone=bone, alt=alt,
            pos=[0, 0, 0], tints=tints, tags=["vegas", "accessory"], aliases=aliases,
        ))
    return items


def main() -> None:
    items = catalog()
    wearables = [i for i in items if i["slot"] != "Hair"]
    hair = [i for i in items if i["slot"] == "Hair"]
    assert len(wearables) >= 40, len(wearables)
    assert len(hair) >= 12, len(hair)
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids))

    for folder in [ROOT, DATA, ITEMS, RES, MESHES, MATS, ROOT / "Scripts", ROOT / "Editor", ROOT / "Tools", ROOT / "Resources"]:
        folder.mkdir(parents=True, exist_ok=True)
        folder_meta(folder)

    wardrobe = ROOT.parent
    folder_meta(wardrobe)
    folder_meta(ROOT)

    materials = {
        CLOTH: ((0.78, 0.72, 0.60), 0.0, 0.32),
        METAL: ((0.83, 0.69, 0.22), 0.85, 0.72),
        HAIR: ((0.18, 0.12, 0.08), 0.0, 0.28),
        LEATHER: ((0.18, 0.12, 0.08), 0.05, 0.42),
        GLASS: ((0.08, 0.08, 0.09), 0.2, 0.9),
    }
    for name, (color, metallic, smoothness) in materials.items():
        path = MATS / f"{name}.mat"
        write(path, mat_yaml(name, color, metallic, smoothness))
        default_meta(path)
        res_mat = RES / f"{name}.mat"
        write(res_mat, mat_yaml(name, color, metallic, smoothness))
        default_meta(res_mat)

    mesh_ids = sorted({i["meshId"] for i in items})
    for mesh_id in mesh_ids:
        mesh = mesh_for(mesh_id)
        path = MESHES / f"{mesh_id}.obj"
        mesh.write_obj(path, mesh_id)
        obj_meta(path)

    registry = {
        "schemaVersion": 1,
        "schemaName": "Gabagool.WardrobeItem",
        "rig": "Quaternius Ultimate Modular Men/Women (CharacterArmature)",
        "units": "meters, Unity Y-up, +Z forward, authored against Head/Chest/Hips/Foot.L",
        "reflectionType": "Gabagool.Characters.Wardrobe.WardrobeRegistry",
        "resourcesPath": "GabagoolWardrobe/wardrobe_registry",
        "wearableCount": len(wearables),
        "hairCount": len(hair),
        "items": items,
    }
    # JsonUtility ignores unknown fields, so extra counts are fine.
    registry_text = json.dumps(registry, indent=2) + "\n"
    write(DATA / "wardrobe_registry.json", registry_text)
    write(RES / "wardrobe_registry.json", registry_text)
    text_meta(DATA / "wardrobe_registry.json")
    text_meta(RES / "wardrobe_registry.json")

    for rec in items:
        path = ITEMS / f"{rec['id']}.json"
        write(path, json.dumps(rec, indent=2) + "\n")
        text_meta(path)

    for cs in list((ROOT / "Scripts").glob("*.cs")) + list((ROOT / "Editor").glob("*.cs")):
        script_meta(cs)
    for extra in [ROOT / "README.md", ROOT / "Tools" / "build_wardrobe_pack.py", ROOT / "Tools" / "validate_wardrobe_pack.py"]:
        if extra.exists():
            if extra.suffix == ".md":
                text_meta(extra)
            else:
                default_meta(extra)

    print(f"Wrote {len(items)} items ({len(wearables)} wearables, {len(hair)} hair), {len(mesh_ids)} meshes")


if __name__ == "__main__":
    main()
