#!/usr/bin/env python3
"""Generate Set A house meshes, materials, prefabs, and definitions without the Unity Editor.

The in-editor rebuild path remains Houses/Editor/LaHomeLibraryBuilder.cs.
This script exists so the library can be committed when the cloud VM has no Unity license.
"""
from __future__ import annotations

import json
import math
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LA = ROOT.parent
MESH = ROOT / "Meshes"
MAT = ROOT / "Materials"
PREFAB = ROOT / "Prefabs"
DEF = ROOT / "Definitions"
CATALOG = LA / "la_homes_catalog.json"

SLOTS = [
    "Wall",
    "Trim",
    "Roof",
    "Glass",
    "Floor",
    "InteriorWall",
    "Accent",
    "Water",
    "Yard",
    "Furniture",
]
MAT_NAMES = [
    "M_LAHouse_Wall",
    "M_LAHouse_Trim",
    "M_LAHouse_Roof",
    "M_LAHouse_Glass",
    "M_LAHouse_Floor",
    "M_LAHouse_InteriorWall",
    "M_LAHouse_Accent",
    "M_LAHouse_Water",
    "M_LAHouse_Yard",
    "M_LAHouse_Furniture",
]
MAT_COLORS = [
    (0.93, 0.90, 0.82, 1),
    (0.45, 0.32, 0.22, 1),
    (0.55, 0.26, 0.18, 1),
    (0.45, 0.62, 0.72, 0.55),
    (0.55, 0.42, 0.30, 1),
    (0.93, 0.91, 0.86, 1),
    (0.38, 0.28, 0.20, 1),
    (0.18, 0.42, 0.55, 0.7),
    (0.42, 0.50, 0.32, 1),
    (0.50, 0.38, 0.30, 1),
]
MAT_METAL = [0.05, 0.02, 0.04, 0.05, 0.02, 0.0, 0.08, 0.1, 0.0, 0.02]
MAT_SMOOTH = [0.28, 0.35, 0.22, 0.85, 0.4, 0.25, 0.32, 0.9, 0.18, 0.3]
TRANSPARENT = {3, 7}

SCRIPT = {
    "LaHomeDefinition": "7400555d81fe49028c387281564c6b12",
    "LaHomeInstance": "392b98c8074c48678b0b144565259af3",
    "LaHomeTint": "914ed81591744ee8b7a74d74b774d6fb",
    "LaHomeInteriorCuller": "4182b45d3bf748f7bf5b9754345a471a",
    "LaHomeEntryMarker": "5e3d22d5d4e24523aed342441d5e464a",
    "LaHomeLotMarker": "da5cab2d305144d68d8610412a3d1129",
}

WALL_T = 0.18
CEIL = 2.7
DOOR_W = 1.0
DOOR_H = 2.1
INT_DOOR = 0.9
STATIC = 127


def guid_for(key: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, "gabagool-la-homes-a/" + key).hex


def write_meta(path: Path, guid: str, kind: str) -> None:
    if kind == "folder":
        text = (
            "fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\nDefaultImporter:\n"
            "  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        ) % guid
    elif kind == "prefab":
        text = (
            "fileFormatVersion: 2\nguid: %s\nPrefabImporter:\n  externalObjects: {}\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        ) % guid
    elif kind == "native":
        text = (
            "fileFormatVersion: 2\nguid: %s\nNativeFormatImporter:\n  externalObjects: {}\n"
            "  mainObjectFileID: %s\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        ) % (guid, "2100000" if path.suffix == ".mat" else "11400000")
    elif kind == "model":
        text = MODEL_META % guid
    else:
        text = (
            "fileFormatVersion: 2\nguid: %s\nDefaultImporter:\n  externalObjects: {}\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        ) % guid
    path.write_text(text)


MODEL_META = """fileFormatVersion: 2
guid: %s
ModelImporter:
  serializedVersion: 22200
  internalIDToNameTable: []
  externalObjects: {}
  materials:
    materialImportMode: 0
    materialName: 0
    materialSearch: 1
    materialLocation: 1
  animations:
    legacyGenerateAnimations: 4
    bakeSimulation: 0
    resampleCurves: 1
    optimizeGameObjects: 0
    removeConstantScaleCurves: 0
    motionNodeName: 
    animationImportErrors: 
    animationImportWarnings: 
    animationRetargetingWarnings: 
    animationDoRetargetingWarnings: 0
    importAnimatedCustomProperties: 0
    importConstraints: 0
    animationCompression: 1
    animationRotationError: 0.5
    animationPositionError: 0.5
    animationScaleError: 0.5
    animationWrapMode: 0
    extraExposedTransformPaths: []
    extraUserProperties: []
    clipAnimations: []
    isReadable: 0
  meshes:
    lODScreenPercentages: []
    globalScale: 1
    meshCompression: 2
    addColliders: 0
    useSRGBMaterialColor: 1
    sortHierarchyByName: 1
    importPhysicalCameras: 1
    importVisibility: 1
    importBlendShapes: 0
    importCameras: 0
    importLights: 0
    nodeNameCollisionStrategy: 1
    fileIdsGeneration: 1
    swapUVChannels: 0
    generateSecondaryUV: 0
    useFileUnits: 1
    keepQuads: 0
    weldVertices: 1
    bakeAxisConversion: 0
    preserveHierarchy: 0
    skinWeightsMode: 0
    maxBonesPerVertex: 4
    minBoneWeight: 0.001
    optimizeBones: 1
    meshOptimizationFlags: -1
    indexFormat: 0
    secondaryUVAngleDistortion: 8
    secondaryUVAreaDistortion: 15.000001
    secondaryUVHardAngle: 88
    secondaryUVMarginMethod: 1
    secondaryUVMinLightmapResolution: 40
    secondaryUVMinObjectScale: 1
    secondaryUVPackMargin: 4
    useFileScale: 1
    strictVertexDataChecks: 0
  tangentSpace:
    normalSmoothAngle: 60
    normalImportMode: 0
    tangentImportMode: 3
    normalCalculationMode: 4
    legacyComputeAllNormalsFromSmoothingGroupsWhenMeshHasBlendShapes: 0
    blendShapeNormalImportMode: 1
    normalSmoothingSource: 0
  referencedClips: []
  importAnimation: 0
  humanDescription:
    serializedVersion: 3
    human: []
    skeleton: []
    armTwist: 0.5
    foreArmTwist: 0.5
    upperLegTwist: 0.5
    legTwist: 0.5
    armStretch: 0.05
    legStretch: 0.05
    feetSpacing: 0
    globalScale: 1
    rootMotionBoneName: 
    hasTranslationDoF: 0
    hasExtraRoot: 0
    skeletonHasParents: 1
  lastHumanDescriptionAvatarSource: {instanceID: 0}
  autoGenerateAvatarMappingIfUnspecified: 1
  animationType: 0
  humanoidOversampling: 1
  avatarSetup: 0
  addHumanoidExtraRootOnlyWhenUsingAvatar: 1
  importBlendShapeDeformPercent: 1
  remapMaterialsIfMaterialImportModeIsNone: 0
  additionalBone: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""


class MeshBuf:
    def __init__(self) -> None:
        self.v: list[tuple[float, float, float]] = []
        self.n: list[tuple[float, float, float]] = []
        self.uv: list[tuple[float, float]] = []
        self.faces: list[list[tuple[int, int, int]]] = [[] for _ in SLOTS]
        self.tris = 0

    def add_box(self, cx, cy, cz, sx, sy, sz, slot: int) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        c = [
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz),
            (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ]
        self.quad(c[4], c[5], c[6], c[7], slot)
        self.quad(c[0], c[3], c[2], c[1], slot)
        self.quad(c[3], c[7], c[6], c[2], slot)
        self.quad(c[1], c[5], c[4], c[0], slot)
        self.quad(c[0], c[4], c[7], c[3], slot)
        self.quad(c[2], c[6], c[5], c[1], slot)

    def quad(self, a, b, c, d, slot: int) -> None:
        nx = (b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1])
        ny = (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2])
        nz = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / mag, ny / mag, nz / mag)
        i = len(self.v)
        for p, uv in ((a, (0, 0)), (b, (1, 0)), (c, (1, 1)), (d, (0, 1))):
            self.v.append(p)
            self.n.append(n)
            self.uv.append(uv)
        self.faces[slot].append((i, i + 1, i + 2))
        self.faces[slot].append((i, i + 2, i + 3))
        self.tris += 2

    def tri(self, a, b, c, slot: int) -> None:
        nx = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])
        ny = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
        nz = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / mag, ny / mag, nz / mag)
        i = len(self.v)
        for p, uv in ((a, (0, 0)), (b, (1, 0)), (c, (0.5, 1))):
            self.v.append(p)
            self.n.append(n)
            self.uv.append(uv)
        self.faces[slot].append((i, i + 1, i + 2))
        self.tris += 1

    def cylinder(self, cx, cy, cz, radius, height, sides, slot: int) -> None:
        y0, y1 = cy - height * 0.5, cy + height * 0.5
        ring0, ring1 = [], []
        for i in range(sides):
            a = (i / sides) * math.pi * 2
            x, z = cx + math.cos(a) * radius, cz + math.sin(a) * radius
            ring0.append((x, y0, z))
            ring1.append((x, y1, z))
        for i in range(sides):
            j = (i + 1) % sides
            self.quad(ring0[i], ring1[i], ring1[j], ring0[j], slot)

    def gable(self, ox, oy, oz, width, depth, rise, overhang, slot: int) -> None:
        hw, hd = width * 0.5 + overhang, depth * 0.5 + overhang
        l0, r0 = (ox - hw, oy, oz - hd), (ox + hw, oy, oz - hd)
        l1, r1 = (ox - hw, oy, oz + hd), (ox + hw, oy, oz + hd)
        ridge0, ridge1 = (ox, oy + rise, oz - hd), (ox, oy + rise, oz + hd)
        self.quad(l0, ridge0, ridge1, l1, slot)
        self.quad(r0, r1, ridge1, ridge0, slot)
        self.tri(l0, r0, ridge0, slot)
        self.tri(r1, l1, ridge1, slot)

    def barrel(self, ox, oy, oz, width, depth, rise, ribs, slot: int) -> None:
        hw, hd = width * 0.5, depth * 0.5
        for i in range(ribs):
            z0 = oz - hd + (i / ribs) * depth
            z1 = oz - hd + ((i + 1) / ribs) * depth
            a, b = (ox - hw, oy, z0), (ox + hw, oy, z0)
            c, d = (ox + hw, oy, z1), (ox - hw, oy, z1)
            ra, rb = (ox, oy + rise, z0), (ox, oy + rise, z1)
            self.quad(a, ra, rb, d, slot)
            self.quad(b, c, rb, ra, slot)

    def used_slots(self) -> list[int]:
        used = [i for i, f in enumerate(self.faces) if f]
        return used or [0]

    def write_obj(self, path: Path, name: str) -> None:
        lines = ["# Gabagool LA Homes Set A", "o " + name]
        for x, y, z in self.v:
            lines.append("v %.5f %.5f %.5f" % (x, y, z))
        for x, y, z in self.n:
            lines.append("vn %.5f %.5f %.5f" % (x, y, z))
        for u, v in self.uv:
            lines.append("vt %.5f %.5f" % (u, v))
        for slot in self.used_slots():
            lines.append("usemtl " + SLOTS[slot])
            for a, b, c in self.faces[slot]:
                lines.append(
                    "f %d/%d/%d %d/%d/%d %d/%d/%d"
                    % (a + 1, a + 1, a + 1, b + 1, b + 1, b + 1, c + 1, c + 1, c + 1)
                )
        path.write_text("\n".join(lines) + "\n")


def yard(m: MeshBuf, lot) -> None:
    m.add_box(0, -0.04, 0, lot[0], 0.08, lot[1], 8)


def walls_with_door(m: MeshBuf, w, d, h, holes: bool) -> None:
    hw, hd = w * 0.5, d * 0.5
    m.add_box(0, h * 0.5, hd - WALL_T * 0.5, w, h, WALL_T, 0)
    m.add_box(-hw + WALL_T * 0.5, h * 0.5, 0, WALL_T, h, d - WALL_T * 2, 0)
    m.add_box(hw - WALL_T * 0.5, h * 0.5, 0, WALL_T, h, d - WALL_T * 2, 0)
    zf = -hd + WALL_T * 0.5
    if not holes:
        m.add_box(0, h * 0.5, zf, w, h, WALL_T, 0)
        return
    side = (w - DOOR_W) * 0.5
    m.add_box(-hw + side * 0.5, h * 0.5, zf, side, h, WALL_T, 0)
    m.add_box(hw - side * 0.5, h * 0.5, zf, side, h, WALL_T, 0)
    lintel = h - DOOR_H
    m.add_box(0, DOOR_H + lintel * 0.5, zf, DOOR_W, lintel, WALL_T, 0)


def solid_shell(m: MeshBuf, w, h, d, roof_h) -> None:
    m.add_box(0, h * 0.5, 0, w, h, d, 0)
    m.add_box(0, h + roof_h * 0.5, 0, w + 0.3, roof_h, d + 0.3, 2)


def window(m, x, y, z, sx, sy, sz) -> None:
    m.add_box(x, y, z, sx, sy, sz, 3)


def furnish_living(m, ox, oy, oz) -> None:
    m.add_box(ox, oy + 0.28, oz, 2.1, 0.45, 0.85, 9)
    m.add_box(ox, oy + 0.55, oz - 0.32, 2.1, 0.4, 0.18, 9)
    m.add_box(ox, oy + 0.22, oz + 1.1, 1.1, 0.35, 0.6, 6)


def furnish_kitchen(m, ox, oy, oz) -> None:
    m.add_box(ox, oy + 0.45, oz, 2.2, 0.9, 0.62, 6)
    m.add_box(ox + 0.9, oy + 0.95, oz, 0.7, 1.8, 0.65, 9)
    m.add_box(ox - 0.4, oy + 0.4, oz + 1.1, 1.2, 0.75, 0.8, 6)


def furnish_bed(m, ox, oy, oz) -> None:
    m.add_box(ox, oy + 0.28, oz, 1.6, 0.4, 2.05, 9)
    m.add_box(ox, oy + 0.55, oz - 0.9, 1.6, 0.18, 0.28, 9)
    m.add_box(ox + 1.15, oy + 0.7, oz - 0.7, 0.5, 1.4, 0.45, 6)


def furnish_bath(m, ox, oy, oz) -> None:
    m.add_box(ox - 0.4, oy + 0.22, oz + 0.3, 0.4, 0.42, 0.55, 9)
    m.add_box(ox + 0.45, oy + 0.4, oz + 0.2, 0.55, 0.8, 0.45, 9)
    m.add_box(ox + 0.1, oy + 0.28, oz - 0.7, 1.5, 0.5, 0.7, 6)


def partition_x(m, x, z0, z1, h) -> None:
    zc, length = (z0 + z1) * 0.5, abs(z1 - z0)
    if length < INT_DOOR + 0.4:
        m.add_box(x, h * 0.5, zc, 0.1, h, length, 5)
        return
    side = (length - INT_DOOR) * 0.5
    m.add_box(x, h * 0.5, z0 + side * 0.5, 0.1, h, side, 5)
    m.add_box(x, h * 0.5, z1 - side * 0.5, 0.1, h, side, 5)
    m.add_box(x, DOOR_H + (h - DOOR_H) * 0.5, zc, 0.1, h - DOOR_H, INT_DOOR, 5)


def partition_z(m, z, x0, x1, h) -> None:
    xc, length = (x0 + x1) * 0.5, abs(x1 - x0)
    if length < INT_DOOR + 0.4:
        m.add_box(xc, h * 0.5, z, length, h, 0.1, 5)
        return
    side = (length - INT_DOOR) * 0.5
    m.add_box(x0 + side * 0.5, h * 0.5, z, side, h, 0.1, 5)
    m.add_box(x1 - side * 0.5, h * 0.5, z, side, h, 0.1, 5)
    m.add_box(xc, DOOR_H + (h - DOOR_H) * 0.5, z, INT_DOOR, h - DOOR_H, 0.1, 5)


def stairs(m, ox, oy, oz, rise) -> None:
    steps, run = 14, 0.26
    h = rise / steps
    for i in range(steps):
        m.add_box(ox, oy + h * (i + 0.5), oz + i * run, 1.0, h, run, 6)


def interior_rooms(m: MeshBuf, w, d, beds, two_story: bool) -> None:
    hw, hd = w * 0.5 - WALL_T, d * 0.5 - WALL_T
    m.add_box(0, 0.03, 0, w - WALL_T * 2, 0.06, d - WALL_T * 2, 4)
    m.add_box(0, CEIL + 0.04, 0, w - WALL_T * 2, 0.08, d - WALL_T * 2, 5)
    partition_x(m, -0.55, -hd + 0.2, 0.1, CEIL)
    partition_x(m, 0.55, -hd + 0.2, 0.1, CEIL)
    partition_z(m, 0.15, -hw, -0.7, CEIL)
    partition_z(m, 0.15, 0.7, hw, CEIL)
    furnish_living(m, -hw * 0.45, 0, -hd * 0.45)
    furnish_kitchen(m, hw * 0.45, 0, -hd * 0.4)
    furnish_bath(m, hw * 0.55, 0, hd * 0.15)
    furnish_bed(m, -hw * 0.45, 0, hd * 0.45)
    if beds >= 2:
        furnish_bed(m, 0.0, 0, hd * 0.5)
    if beds >= 3:
        furnish_bed(m, hw * 0.15, 0, hd * 0.55)
    if two_story:
        y = CEIL + 0.2
        m.add_box(0, y, 0, w - WALL_T * 2, 0.12, d - WALL_T * 2, 4)
        m.add_box(0, y + CEIL, 0, w - WALL_T * 2, 0.08, d - WALL_T * 2, 5)
        stairs(m, hw - 1.3, 0, -0.2, CEIL + 0.2)
        furnish_bed(m, -hw * 0.4, y, hd * 0.2)
        furnish_bath(m, hw * 0.4, y, -hd * 0.35)


def build_spanish_a():
    w, d, h = 10.2, 12.0, 2.95
    lot = (16.0, 22.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.barrel(0, h, 0, w + 0.5, d + 0.5, 1.15, 10, 2)
    l0.add_box(-DOOR_W * 0.5 - 0.08, DOOR_H * 0.45, -d * 0.5 - 0.05, 0.16, DOOR_H * 0.9, 0.28, 1)
    l0.add_box(DOOR_W * 0.5 + 0.08, DOOR_H * 0.45, -d * 0.5 - 0.05, 0.16, DOOR_H * 0.9, 0.28, 1)
    window(l0, -2.6, 1.5, -d * 0.5 - 0.02, 1.2, 1.3, 0.06)
    window(l0, 2.6, 1.5, -d * 0.5 - 0.02, 1.2, 1.3, 0.06)
    window(l0, -w * 0.5 - 0.02, 1.5, 1.5, 0.06, 1.2, 1.3)
    l0.add_box(0, 0.06, -d * 0.5 - 1.6, 4.2, 0.12, 2.4, 8)
    l0.cylinder(-3.4, 0.7, -d * 0.5 - 1.5, 0.18, 1.4, 8, 6)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.gable(0, h, 0, w, d, 1.05, 0.25, 2)
    solid_shell(l2, w, h, d, 0.9)
    interior_rooms(interior, w, d, 2, False)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.4)


def build_spanish_b():
    w, d, h = 12.0, 13.2, 5.85
    lot = (18.0, 26.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.barrel(0, h, 0, w + 0.6, d + 0.6, 1.25, 12, 2)
    l0.add_box(-DOOR_W * 0.5 - 0.1, DOOR_H * 0.45, -d * 0.5 - 0.05, 0.16, DOOR_H * 0.9, 0.3, 1)
    l0.add_box(DOOR_W * 0.5 + 0.1, DOOR_H * 0.45, -d * 0.5 - 0.05, 0.16, DOOR_H * 0.9, 0.3, 1)
    l0.add_box(0, 3.35, -d * 0.5 - 0.55, 4.4, 0.12, 1.1, 1)
    window(l0, -3.2, 1.55, -d * 0.5 - 0.02, 1.3, 1.35, 0.06)
    window(l0, 3.2, 1.55, -d * 0.5 - 0.02, 1.3, 1.35, 0.06)
    window(l0, -3.2, 4.3, -d * 0.5 - 0.02, 1.2, 1.2, 0.06)
    window(l0, 3.2, 4.3, -d * 0.5 - 0.02, 1.2, 1.2, 0.06)
    l0.add_box(0, 0.05, d * 0.5 + 2.2, 6, 0.1, 3.6, 8)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.gable(0, h, 0, w, d, 1.1, 0.3, 2)
    solid_shell(l2, w, h, d, 1.0)
    interior_rooms(interior, w, d, 3, True)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.4)


def build_craftsman_a():
    w, d, h = 9.2, 11.0, 2.9
    lot = (14.0, 20.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.gable(0, h, 0, w, d, 1.55, 0.55, 2)
    l0.add_box(0, 0.12, -d * 0.5 - 1.15, w * 0.92, 0.18, 2.2, 6)
    l0.add_box(0, 2.55, -d * 0.5 - 1.15, w * 0.96, 0.16, 2.3, 2)
    l0.add_box(-3.6, 1.25, -d * 0.5 - 2.05, 0.28, 2.3, 0.28, 1)
    l0.add_box(3.6, 1.25, -d * 0.5 - 2.05, 0.28, 2.3, 0.28, 1)
    window(l0, -2.5, 1.5, -d * 0.5 - 0.02, 1.4, 1.25, 0.06)
    window(l0, 2.5, 1.5, -d * 0.5 - 0.02, 1.4, 1.25, 0.06)
    l0.add_box(0, 1.05, -d * 0.5 - 0.04, DOOR_W + 0.16, DOOR_H + 0.1, 0.08, 1)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.gable(0, h, 0, w, d, 1.4, 0.4, 2)
    l1.add_box(0, 0.1, -d * 0.5 - 1.0, w * 0.9, 0.16, 2.0, 6)
    solid_shell(l2, w, h, d, 1.2)
    interior_rooms(interior, w, d, 2, False)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 2.2)


def build_craftsman_b():
    w, d, h = 11.0, 12.2, 3.05
    lot = (16.0, 22.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.gable(0, h, 0, w, d, 1.7, 0.6, 2)
    l0.add_box(0, h + 0.85, -d * 0.5 + 0.4, 2.4, 1.3, 1.6, 0)
    l0.gable(0, h + 1.4, -d * 0.5 + 0.4, 2.4, 1.6, 0.55, 0.15, 2)
    l0.add_box(0, 0.12, -d * 0.5 - 1.25, w, 0.18, 2.4, 6)
    l0.add_box(0, 2.6, -d * 0.5 - 1.25, w + 0.2, 0.16, 2.5, 2)
    l0.add_box(-4.4, 1.3, -d * 0.5 - 2.2, 0.32, 2.4, 0.32, 1)
    l0.add_box(4.4, 1.3, -d * 0.5 - 2.2, 0.32, 2.4, 0.32, 1)
    window(l0, -3.1, 1.55, -d * 0.5 - 0.02, 1.5, 1.3, 0.06)
    window(l0, 3.1, 1.55, -d * 0.5 - 0.02, 1.5, 1.3, 0.06)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.gable(0, h, 0, w, d, 1.5, 0.4, 2)
    solid_shell(l2, w, h, d, 1.3)
    interior_rooms(interior, w, d, 3, False)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 2.4)


def build_mcm_a():
    w, d, h = 12.4, 10.2, 2.85
    lot = (18.0, 24.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.add_box(0, h + 0.1, 0, w + 1.4, 0.18, d + 1.6, 2)
    l0.add_box(0, 1.4, d * 0.5 + 0.02, w * 0.72, 2.4, 0.06, 3)
    window(l0, -3.4, 1.5, -d * 0.5 - 0.02, 2.2, 1.5, 0.06)
    l0.add_box(w * 0.5 + 1.6, 1.2, -1.2, 3.0, 0.12, 5.4, 2)
    l0.add_box(w * 0.5 + 2.9, 0.6, -1.2, 0.16, 1.2, 0.16, 6)
    l0.add_box(-1.5, 0.08, d * 0.5 + 2.0, 6, 0.12, 3.2, 8)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.add_box(0, h + 0.1, 0, w + 1.0, 0.16, d + 1.1, 2)
    solid_shell(l2, w, h, d, 0.25)
    interior_rooms(interior, w, d, 2, False)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.4)


def build_mcm_b():
    w, d, h = 14.0, 11.4, 2.9
    lot = (20.0, 26.0)
    l0, l1, l2, interior = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    yard(l0, lot)
    walls_with_door(l0, w, d, h, True)
    l0.add_box(-1.2, h + 0.12, 0.2, w + 0.8, 0.18, d + 1.2, 2)
    l0.add_box(4.6, 1.45, 1.8, 4.4, 2.9, 6.2, 0)
    l0.add_box(4.6, 3.05, 1.8, 4.8, 0.16, 6.6, 2)
    l0.add_box(0.2, 1.45, d * 0.5 + 0.02, 8.5, 2.5, 0.06, 3)
    window(l0, -4.0, 1.55, -d * 0.5 - 0.02, 2.4, 1.55, 0.06)
    l0.add_box(-w * 0.5 - 1.8, 1.25, -2, 3.2, 0.12, 5.6, 2)
    yard(l1, lot)
    walls_with_door(l1, w, d, h, True)
    l1.add_box(0, h + 0.1, 0, w + 0.8, 0.16, d + 0.8, 2)
    l1.add_box(4.6, 1.45, 1.8, 4.4, 2.9, 6.2, 0)
    solid_shell(l2, w, h, d, 0.25)
    l2.add_box(4.6, 1.45, 1.8, 4.4, 2.9, 6.2, 0)
    interior_rooms(interior, w, d, 3, False)
    return l0, l1, l2, interior, (w, h + 0.2, d), lot, (0.0, 0.0, -d * 0.5 - 0.4)


SPECS = [
    dict(id="Home_Spanish_A", name="Casa Adobe", style=0, style_id="spanish_colonial_revival", variant=0,
         beds=2, baths=1, stories=1, sqm=112, buy=24000, rent=420,
         neighborhoods=["boyle_heights", "view_park_baldwin", "studio_city_valley", "eagle_rock_atwater", "mar_vista_palms"],
         builder=build_spanish_a),
    dict(id="Home_Spanish_B", name="Casa Patio", style=0, style_id="spanish_colonial_revival", variant=1,
         beds=3, baths=2, stories=2, sqm=168, buy=36000, rent=580,
         neighborhoods=["boyle_heights", "view_park_baldwin", "studio_city_valley", "eagle_rock_atwater", "bel_air_estates"],
         builder=build_spanish_b),
    dict(id="Home_Craftsman_A", name="Echo Court Bungalow", style=1, style_id="craftsman_bungalow", variant=0,
         beds=2, baths=1, stories=1, sqm=96, buy=22000, rent=390,
         neighborhoods=["echo_park", "eagle_rock_atwater", "mar_vista_palms", "mid_city", "inglewood_south_bay"],
         builder=build_craftsman_a),
    dict(id="Home_Craftsman_B", name="Highland Craftsman", style=1, style_id="craftsman_bungalow", variant=1,
         beds=3, baths=2, stories=1, sqm=128, buy=31000, rent=510,
         neighborhoods=["echo_park", "eagle_rock_atwater", "mar_vista_palms", "mid_city", "inglewood_south_bay"],
         builder=build_craftsman_b),
    dict(id="Home_MidCentury_A", name="Canyon Post-and-Beam", style=2, style_id="mid_century_modern", variant=0,
         beds=2, baths=2, stories=1, sqm=122, buy=42000, rent=640,
         neighborhoods=["hollywood_hills", "pacific_palisades", "studio_city_valley", "santa_monica_homes", "view_park_baldwin"],
         builder=build_mcm_a),
    dict(id="Home_MidCentury_B", name="Palms L-Plan", style=2, style_id="mid_century_modern", variant=1,
         beds=3, baths=2, stories=1, sqm=168, buy=54000, rent=780,
         neighborhoods=["hollywood_hills", "pacific_palisades", "studio_city_valley", "santa_monica_homes", "mar_vista_palms"],
         builder=build_mcm_b),
]

NEIGHBOR_NAME = {
    "bel_air_estates": "Bel Air Estates",
    "pacific_palisades": "Pacific Palisades",
    "hollywood_hills": "Hollywood Hills",
    "santa_monica_homes": "Santa Monica Homes",
    "studio_city_valley": "Studio City / Valley",
    "echo_park": "Echo Park",
    "mar_vista_palms": "Mar Vista / Palms",
    "mid_city": "Mid-City",
    "view_park_baldwin": "View Park / Baldwin",
    "eagle_rock_atwater": "Eagle Rock / Atwater",
    "inglewood_south_bay": "Inglewood / South Bay",
    "boyle_heights": "Boyle Heights",
}
NEIGHBOR_MUL = {
    "bel_air_estates": 2.4, "pacific_palisades": 2.1, "hollywood_hills": 1.9,
    "santa_monica_homes": 1.7, "studio_city_valley": 1.15, "echo_park": 1.2,
    "mar_vista_palms": 1.25, "mid_city": 1.05, "view_park_baldwin": 1.1,
    "eagle_rock_atwater": 1.0, "inglewood_south_bay": 0.9, "boyle_heights": 0.85,
}


def mat_yaml(name: str, color, metallic, smooth, transparent: bool) -> str:
    r, g, b, a = color
    surface = 1 if transparent else 0
    keywords = "  - _SURFACE_TYPE_TRANSPARENT" if transparent else ""
    render = "Transparent" if transparent else "Opaque"
    queue = 3000 if transparent else -1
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
  m_Shader: {{fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords:
{keywords}
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: {queue}
  stringTagMap:
    RenderType: {render}
  disabledShaderPasses: []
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
    - _MainTex:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Metallic: {metallic}
    - _Smoothness: {smooth}
    - _Surface: {surface}
    - _ZWrite: {0 if transparent else 1}
    m_Colors:
    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: {a}}}
    - _Color: {{r: {r}, g: {g}, b: {b}, a: {a}}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""


class Ids:
    def __init__(self) -> None:
        self.n = 200000

    def next(self) -> int:
        self.n += 1
        return self.n


def go_yaml(fid, name, comps, active=1, static=STATIC) -> str:
    lines = [
        f"--- !u!1 &{fid}",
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
        f"  m_IsActive: {active}",
    ]
    return "\n".join(lines)


def tr_yaml(fid, go, pos, rot, children, father) -> str:
    kids = "  m_Children: []" if not children else "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in children)
    x, y, z = pos
    rx, ry, rz, rw = rot
    return f"""--- !u!4 &{fid}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: {rx}, y: {ry}, z: {rz}, w: {rw}}}
  m_LocalPosition: {{x: {x}, y: {y}, z: {z}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
{kids}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}"""


def mf_yaml(fid, go, mesh_guid) -> str:
    return f"""--- !u!33 &{fid}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}"""


def mr_yaml(fid, go, mat_guids, shadows=1) -> str:
    mats = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in mat_guids)
    return f"""--- !u!23 &{fid}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_CastShadows: {shadows}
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
  m_AdditionalVertexStreams: {{fileID: 0}}"""


def box_yaml(fid, go, size) -> str:
    sx, sy, sz = size
    return f"""--- !u!65 &{fid}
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
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: {sx}, y: {sy}, z: {sz}}}
  m_Center: {{x: 0, y: 0, z: 0}}"""


def mb_yaml(fid, go, script_key, class_name, body: str) -> str:
    return f"""--- !u!114 &{fid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT[script_key]}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.{class_name}
{body}"""


def write_definition(spec, built, def_guid, prefab_guid) -> None:
    path = DEF / f"{spec['id']}.asset"
    tiers = []
    for nid in spec["neighborhoods"]:
        mul = NEIGHBOR_MUL[nid]
        tiers.append(
            "  - neighborhoodId: %s\n    displayName: %s\n    monthlyRent: %d\n    suggestedBuyPrice: %d"
            % (nid, NEIGHBOR_NAME[nid], round(spec["rent"] * mul), round(spec["buy"] * mul))
        )
    neigh = "\n".join("  - " + n for n in spec["neighborhoods"])
    lot = built[5]
    text = f"""%YAML 1.1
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
  m_Script: {{fileID: 11500000, guid: {SCRIPT['LaHomeDefinition']}, type: 3}}
  m_Name: {spec['id']}
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.LaHomeDefinition
  homeId: {spec['id']}
  displayName: {spec['name']}
  style: {spec['style']}
  kind: 0
  variantIndex: {spec['variant']}
  bedrooms: {spec['beds']}
  bathrooms: {spec['baths']}
  stories: {spec['stories']}
  unitCount: 1
  squareMeters: {spec['sqm']}
  ceilingHeightMeters: 2.7
  doorWidthMeters: 1
  suggestedBuyPrice: {spec['buy']}
  suggestedMonthlyRent: {spec['rent']}
  rentTiers:
{chr(10).join(tiers)}
  lotFootprint:
    widthMeters: {lot[0]}
    depthMeters: {lot[1]}
    yawDegrees: 0
  prefab: {{fileID: 100001, guid: {prefab_guid}, type: 3}}
  prefabPath: Assets/_Project/Homes/LA/Houses/Prefabs/{spec['id']}.prefab
  lod0Triangles: {built[0].tris}
  lod1Triangles: {built[1].tris}
  lod2Triangles: {built[2].tris}
  interiorTriangles: {built[3].tris}
  neighborhoods:
{neigh}
  canBuy: 1
  canRent: 1
"""
    path.write_text(text)
    write_meta(path.with_suffix(".asset.meta"), def_guid, "native")


def write_prefab(spec, built, mesh_guids, mat_guids, def_guid, prefab_guid) -> None:
    ids = Ids()
    chunks = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
    house = built[4]
    lot = built[5]
    entry = built[6]
    w, h, d = house

    root_go, root_tr = 100001, 100002
    inst_id, tint_id, cull_id = ids.next(), ids.next(), ids.next()
    ext_go, ext_tr, lod_id = ids.next(), ids.next(), ids.next()
    lod_parts = []
    lod_renderers = []
    for i, key in enumerate(("LOD0", "LOD1", "LOD2")):
        go, tr, mf, mr = ids.next(), ids.next(), ids.next(), ids.next()
        lod_parts.append((go, tr, mf, mr, key, mesh_guids[i], built[i].used_slots()))
        lod_renderers.append(mr)

    interior_go, interior_tr = ids.next(), ids.next()
    int_mesh_go, int_mesh_tr, int_mf, int_mr = ids.next(), ids.next(), ids.next(), ids.next()
    int_floor_go, int_floor_tr, int_floor_col = ids.next(), ids.next(), ids.next()

    cols = []
    col_specs = structure_colliders(w, h, d)
    for name, pos, size in col_specs:
        cols.append((ids.next(), ids.next(), ids.next(), name, pos, size))

    entry_go, entry_tr, entry_mb = ids.next(), ids.next(), ids.next()
    lot_go, lot_tr, lot_mb = ids.next(), ids.next(), ids.next()

    root_children = [ext_tr] + [c[1] for c in cols] + [interior_tr, entry_tr, lot_tr]
    chunks.append(go_yaml(root_go, spec["id"], [root_tr, inst_id, tint_id, cull_id]))
    chunks.append(tr_yaml(root_tr, root_go, (0, 0, 0), (0, 0, 0, 1), root_children, 0))

    # instance / tint / culler filled after we know renderer ids
    wall_rs, trim_rs, roof_rs = [], [], []
    for go, tr, mf, mr, key, guid, slots in lod_parts:
        if 0 in slots:
            wall_rs.append(mr)
        if 1 in slots:
            trim_rs.append(mr)
        if 2 in slots:
            roof_rs.append(mr)

    def rend_list(items):
        if not items:
            return "  wallRenderers: []"
        return None

    inst_body = f"""  definition: {{fileID: 11400000, guid: {def_guid}, type: 2}}
  homeId: {spec['id']}
  style: {spec['style']}
  kind: 0
  bedrooms: {spec['beds']}
  bathrooms: {spec['baths']}
  squareMeters: {spec['sqm']}
  suggestedBuyPrice: {spec['buy']}
  suggestedMonthlyRent: {spec['rent']}
  neighborhoodId: 
  entryMarker: {{fileID: {entry_tr}}}
  entry: {{fileID: {entry_mb}}}
  lotFootprintMarker: {{fileID: {lot_tr}}}
  lot: {{fileID: {lot_mb}}}
  interiorRoot: {{fileID: {interior_tr}}}
  lotSizeMeters: {{x: {lot[0]}, y: {lot[1]}}}
  doorWidthMeters: 1
  ceilingHeightMeters: 2.7
  canBuy: 1
  canRent: 1
  rentTiers: []"""
    chunks.append(mb_yaml(inst_id, root_go, "LaHomeInstance", "LaHomeInstance", inst_body))

    def renderer_array(name, items):
        if not items:
            return f"  {name}: []"
        return f"  {name}:\n" + "\n".join(f"  - {{fileID: {i}}}" for i in items)

    tint_body = "\n".join([
        renderer_array("wallRenderers", wall_rs),
        renderer_array("trimRenderers", trim_rs),
        renderer_array("roofRenderers", roof_rs),
        "  wallColor: {r: 0.93, g: 0.90, b: 0.82, a: 1}",
        "  trimColor: {r: 0.45, g: 0.32, b: 0.22, a: 1}",
        "  roofColor: {r: 0.62, g: 0.28, b: 0.18, a: 1}",
        f"  paletteIndex: {spec['variant']}",
    ])
    chunks.append(mb_yaml(tint_id, root_go, "LaHomeTint", "LaHomeTint", tint_body))
    cull_body = f"""  interiorRoot: {{fileID: {interior_go}}}
  enableRadiusMeters: 22
  disableRadiusMeters: 28
  startDisabled: 1"""
    chunks.append(mb_yaml(cull_id, root_go, "LaHomeInteriorCuller", "LaHomeInteriorCuller", cull_body))

    chunks.append(go_yaml(ext_go, "Exterior", [ext_tr, lod_id]))
    chunks.append(tr_yaml(ext_tr, ext_go, (0, 0, 0), (0, 0, 0, 1), [p[1] for p in lod_parts], root_tr))
    chunks.append(f"""--- !u!205 &{lod_id}
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {ext_go}}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {max(w, d, h)}
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: 0.28
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[0]}}}
  - screenRelativeHeight: 0.1
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[1]}}}
  - screenRelativeHeight: 0.02
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[2]}}}
  m_Enabled: 1""")

    for go, tr, mf, mr, key, guid, slots in lod_parts:
        chunks.append(go_yaml(go, key, [tr, mf, mr]))
        chunks.append(tr_yaml(tr, go, (0, 0, 0), (0, 0, 0, 1), [], ext_tr))
        chunks.append(mf_yaml(mf, go, guid))
        chunks.append(mr_yaml(mr, go, [mat_guids[s] for s in slots], 1))

    for go, tr, col, name, pos, size in cols:
        chunks.append(go_yaml(go, name, [tr, col]))
        chunks.append(tr_yaml(tr, go, pos, (0, 0, 0, 1), [], root_tr))
        chunks.append(box_yaml(col, go, size))

    chunks.append(go_yaml(interior_go, "Interior", [interior_tr], active=0, static=0))
    chunks.append(tr_yaml(interior_tr, interior_go, (0, 0, 0), (0, 0, 0, 1), [int_mesh_tr, int_floor_tr], root_tr))
    chunks.append(go_yaml(int_mesh_go, "InteriorMesh", [int_mesh_tr, int_mf, int_mr], static=0))
    chunks.append(tr_yaml(int_mesh_tr, int_mesh_go, (0, 0, 0), (0, 0, 0, 1), [], interior_tr))
    chunks.append(mf_yaml(int_mf, int_mesh_go, mesh_guids[3]))
    chunks.append(mr_yaml(int_mr, int_mesh_go, [mat_guids[s] for s in built[3].used_slots()], 0))
    chunks.append(go_yaml(int_floor_go, "Col_InteriorFloor", [int_floor_tr, int_floor_col], static=0))
    chunks.append(tr_yaml(int_floor_tr, int_floor_go, (0, 0.03, 0), (0, 0, 0, 1), [], interior_tr))
    chunks.append(box_yaml(int_floor_col, int_floor_go, (w - 0.4, 0.06, d - 0.4)))

    # entry faces -Z: rotation 180 yaw => (0, 1, 0, 0)
    chunks.append(go_yaml(entry_go, "Entry_FrontDoor", [entry_tr, entry_mb], static=0))
    chunks.append(tr_yaml(entry_tr, entry_go, entry, (0, 1, 0, 0), [], root_tr))
    chunks.append(mb_yaml(entry_mb, entry_go, "LaHomeEntryMarker", "LaHomeEntryMarker",
                          "  markerId: front_door\n  doorWidthMeters: 1\n  doorHeightMeters: 2.1\n  isPrimaryEntry: 1\n  unitIndex: 0"))
    chunks.append(go_yaml(lot_go, "LotFootprint", [lot_tr, lot_mb], static=0))
    chunks.append(tr_yaml(lot_tr, lot_go, (0, 0, 0), (0, 0, 0, 1), [], root_tr))
    chunks.append(mb_yaml(lot_mb, lot_go, "LaHomeLotMarker", "LaHomeLotMarker",
                          f"  widthMeters: {lot[0]}\n  depthMeters: {lot[1]}"))

    path = PREFAB / f"{spec['id']}.prefab"
    path.write_text("\n".join(chunks) + "\n")
    write_meta(path.with_suffix(".prefab.meta"), prefab_guid, "prefab")


def structure_colliders(w, h, d):
    t = WALL_T
    side = (w - DOOR_W) * 0.5
    lintel = max(0.2, h - DOOR_H)
    return [
        ("Col_Floor", (0, -0.05, 0), (w, 0.1, d)),
        ("Col_Back", (0, h * 0.5, d * 0.5 - t * 0.5), (w, h, t)),
        ("Col_Left", (-w * 0.5 + t * 0.5, h * 0.5, 0), (t, h, d)),
        ("Col_Right", (w * 0.5 - t * 0.5, h * 0.5, 0), (t, h, d)),
        ("Col_FrontL", (-w * 0.5 + side * 0.5, h * 0.5, -d * 0.5 + t * 0.5), (side, h, t)),
        ("Col_FrontR", (w * 0.5 - side * 0.5, h * 0.5, -d * 0.5 + t * 0.5), (side, h, t)),
        ("Col_Lintel", (0, DOOR_H + lintel * 0.5, -d * 0.5 + t * 0.5), (DOOR_W, lintel, t)),
    ]


def write_materials() -> list[str]:
    guids = []
    for i, name in enumerate(MAT_NAMES):
        path = MAT / f"{name}.mat"
        path.write_text(mat_yaml(name, MAT_COLORS[i], MAT_METAL[i], MAT_SMOOTH[i], i in TRANSPARENT))
        g = guid_for("mat/" + name)
        write_meta(path.with_suffix(".mat.meta"), g, "native")
        guids.append(g)
    return guids


def update_catalog(reports) -> None:
    data = json.loads(CATALOG.read_text())
    by_id = {r["id"]: r for r in reports}
    for prefab in data.get("prefabs", []):
        r = by_id.get(prefab["id"])
        if not r:
            continue
        prefab["lodTriangles"] = {
            "lod0": r["lod0"],
            "lod1": r["lod1"],
            "lod2": r["lod2"],
            "interior": r["interior"],
        }
        prefab["prefab"] = f"Assets/_Project/Homes/LA/Houses/Prefabs/{prefab['id']}.prefab"
        prefab["meshRoot"] = "Assets/_Project/Homes/LA/Houses/Meshes"
    CATALOG.write_text(json.dumps(data, indent=2) + "\n")


def main() -> None:
    for folder in (MESH, MAT, PREFAB, DEF):
        folder.mkdir(parents=True, exist_ok=True)
    mat_guids = write_materials()
    reports = []
    for spec in SPECS:
        built = spec["builder"]()
        mesh_guids = []
        for i, suffix in enumerate(("LOD0", "LOD1", "LOD2", "Interior")):
            mesh_path = MESH / f"{spec['id']}_{suffix}.obj"
            built[i].write_obj(mesh_path, f"{spec['id']}_{suffix}")
            g = guid_for("mesh/" + mesh_path.name)
            write_meta(mesh_path.with_suffix(".obj.meta"), g, "model")
            mesh_guids.append(g)
        prefab_guid = guid_for("prefab/" + spec["id"])
        def_guid = guid_for("def/" + spec["id"])
        write_definition(spec, built, def_guid, prefab_guid)
        write_prefab(spec, built, mesh_guids, mat_guids, def_guid, prefab_guid)
        reports.append({
            "id": spec["id"],
            "lod0": built[0].tris,
            "lod1": built[1].tris,
            "lod2": built[2].tris,
            "interior": built[3].tris,
        })
        print(spec["id"], reports[-1])
    update_catalog(reports)
    print("generated", len(reports), "houses")


if __name__ == "__main__":
    main()
