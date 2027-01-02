#!/usr/bin/env python3
"""Generate LA Set A landmark OBJs, materials, prefabs, and .meta files.

Used when the Unity Editor cannot be licensed in this environment.
The C# builder remains the in-editor rebuild path.
"""

from __future__ import annotations

import json
import math
import struct
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT / "Meshes"
MAT = ROOT / "Materials"
PREFAB = ROOT / "Prefabs"
MANIFEST = ROOT / "la_landmarks_setA.json"

MATS = [
    ("M_LA_SetA_White", (0.93, 0.93, 0.90), 0.05, 0.35),
    ("M_LA_SetA_Steel", (0.45, 0.47, 0.50), 0.75, 0.45),
    ("M_LA_SetA_Concrete", (0.62, 0.61, 0.58), 0.04, 0.28),
    ("M_LA_SetA_Copper", (0.28, 0.48, 0.40), 0.65, 0.42),
    ("M_LA_SetA_Glass", (0.18, 0.28, 0.34), 0.12, 0.88),
    ("M_LA_SetA_Silver", (0.78, 0.80, 0.82), 0.85, 0.72),
    ("M_LA_SetA_Limestone", (0.78, 0.74, 0.66), 0.02, 0.30),
    ("M_LA_SetA_Dark", (0.12, 0.13, 0.14), 0.20, 0.40),
    ("M_LA_SetA_Accent", (0.55, 0.42, 0.28), 0.15, 0.38),
]
MAT_WHITE, MAT_STEEL, MAT_CONCRETE, MAT_COPPER, MAT_GLASS, MAT_SILVER, MAT_LIME, MAT_DARK, MAT_ACCENT = range(9)

GLYPHS = {
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
}


def guid_for(path: Path) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, "gabagool-la-seta:" + str(path.relative_to(ROOT.parent.parent.parent.parent))).hex


def write_meta_folder(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_text(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_script(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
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


def write_meta_mat(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 2100000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_prefab(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "PrefabImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_mesh(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 4300000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_obj(path: Path) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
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
        "    isReadable: 0\n"
        "  meshes:\n"
        "    lODScreenPercentages: []\n"
        "    globalScale: 1\n"
        "    meshCompression: 2\n"
        "    addColliders: 0\n"
        "    useSRGBMaterialColor: 1\n"
        "    sortHierarchyByName: 1\n"
        "    importPhysicalCameras: 1\n"
        "    importVisibility: 1\n"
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
        "  assetBundleVariant: \n"
    )


class MeshBuf:
    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, tuple[int, int, int]]] = []

    def add_tri(self, mat: int, a, b, c) -> None:
        i = len(self.verts)
        self.verts.extend((a, b, c))
        self.faces.append((mat, (i + 1, i + 2, i + 3)))

    def add_quad(self, mat: int, a, b, c, d) -> None:
        self.add_tri(mat, a, b, c)
        self.add_tri(mat, a, c, d)

    def add_box(self, mat: int, cx, cy, cz, sx, sy, sz) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        p000 = (cx - hx, cy - hy, cz - hz)
        p001 = (cx - hx, cy - hy, cz + hz)
        p010 = (cx - hx, cy + hy, cz - hz)
        p011 = (cx - hx, cy + hy, cz + hz)
        p100 = (cx + hx, cy - hy, cz - hz)
        p101 = (cx + hx, cy - hy, cz + hz)
        p110 = (cx + hx, cy + hy, cz - hz)
        p111 = (cx + hx, cy + hy, cz + hz)
        self.add_quad(mat, p001, p011, p111, p101)
        self.add_quad(mat, p100, p110, p010, p000)
        self.add_quad(mat, p101, p111, p110, p100)
        self.add_quad(mat, p000, p010, p011, p001)
        self.add_quad(mat, p010, p110, p111, p011)
        self.add_quad(mat, p001, p101, p100, p000)

    def add_cylinder(self, mat, cx, cy, cz, radius, height, sides, cap=True) -> None:
        sides = max(6, sides)
        for i in range(sides):
            a0 = (i / sides) * math.tau
            a1 = ((i + 1) / sides) * math.tau
            b0 = (cx + math.cos(a0) * radius, cy, cz + math.sin(a0) * radius)
            b1 = (cx + math.cos(a1) * radius, cy, cz + math.sin(a1) * radius)
            t0 = (b0[0], cy + height, b0[2])
            t1 = (b1[0], cy + height, b1[2])
            self.add_quad(mat, b0, t0, t1, b1)
            if cap:
                self.add_tri(mat, (cx, cy + height, cz), t1, t0)
                self.add_tri(mat, (cx, cy, cz), b0, b1)

    def add_cone(self, mat, cx, cy, cz, radius, height, sides) -> None:
        sides = max(6, sides)
        tip = (cx, cy + height, cz)
        for i in range(sides):
            a0 = (i / sides) * math.tau
            a1 = ((i + 1) / sides) * math.tau
            b0 = (cx + math.cos(a0) * radius, cy, cz + math.sin(a0) * radius)
            b1 = (cx + math.cos(a1) * radius, cy, cz + math.sin(a1) * radius)
            self.add_tri(mat, b0, tip, b1)

    def add_dome(self, mat, cx, cy, cz, radius, height, sides, rings) -> None:
        sides = max(8, sides)
        rings = max(3, rings)
        for r in range(rings):
            v0 = r / rings
            v1 = (r + 1) / rings
            y0 = cy + math.sin(v0 * math.pi * 0.5) * height
            y1 = cy + math.sin(v1 * math.pi * 0.5) * height
            r0 = math.cos(v0 * math.pi * 0.5) * radius
            r1 = math.cos(v1 * math.pi * 0.5) * radius
            for i in range(sides):
                a0 = (i / sides) * math.tau
                a1 = ((i + 1) / sides) * math.tau
                p00 = (cx + math.cos(a0) * r0, y0, cz + math.sin(a0) * r0)
                p01 = (cx + math.cos(a1) * r0, y0, cz + math.sin(a1) * r0)
                p10 = (cx + math.cos(a0) * r1, y1, cz + math.sin(a0) * r1)
                p11 = (cx + math.cos(a1) * r1, y1, cz + math.sin(a1) * r1)
                if r1 < 0.001:
                    self.add_tri(mat, p00, p10, p01)
                else:
                    self.add_quad(mat, p00, p10, p11, p01)

    def add_letter(self, mat, ch, ox, oy, oz, width, height, depth) -> None:
        rows = GLYPHS[ch]
        cols = len(rows[0])
        cw = width / cols
        rh = height / len(rows)
        for r, row in enumerate(rows):
            col = 0
            while col < cols:
                if row[col] != "#":
                    col += 1
                    continue
                start = col
                while col < cols and row[col] == "#":
                    col += 1
                x0 = ox + start * cw
                x1 = ox + col * cw
                y1 = oy + height - r * rh
                y0 = y1 - rh
                self.add_box(mat, (x0 + x1) * 0.5, (y0 + y1) * 0.5, oz, x1 - x0, y1 - y0, depth)

    def add_sail(self, mat, origin, right, up, bulge, cols, rows) -> None:
        def pt(u, v):
            bend = math.sin(u * math.pi) * math.sin(v * math.pi)
            lift = math.sin(v * math.pi) * 0.15
            return (
                origin[0] + right[0] * u + up[0] * (v + lift) + bulge[0] * bend,
                origin[1] + right[1] * u + up[1] * (v + lift) + bulge[1] * bend,
                origin[2] + right[2] * u + up[2] * (v + lift) + bulge[2] * bend,
            )

        for y in range(rows):
            v0, v1 = y / rows, (y + 1) / rows
            for x in range(cols):
                u0, u1 = x / cols, (x + 1) / cols
                self.add_quad(mat, pt(u0, v0), pt(u0, v1), pt(u1, v1), pt(u1, v0))

    @property
    def tris(self) -> int:
        return len(self.faces)

    def grouped_faces(self) -> list[tuple[int, tuple[int, int, int]]]:
        buckets: dict[int, list[tuple[int, int, int]]] = {i: [] for i in range(len(MATS))}
        for mat, face in self.faces:
            buckets[mat].append(face)
        out = []
        for mat in range(len(MATS)):
            for face in buckets[mat]:
                out.append((mat, face))
        return out

    def write(self, path: Path) -> None:
        faces = self.grouped_faces()
        lines = [f"# {path.name}", f"o {path.stem}"]
        for x, y, z in self.verts:
            lines.append(f"v {x:.4f} {y:.4f} {z:.4f}")
        current = None
        for mat, (a, b, c) in faces:
            if mat != current:
                lines.append(f"usemtl {MATS[mat][0]}")
                current = mat
            lines.append(f"f {a} {b} {c}")
        path.write_text("\n".join(lines) + "\n")

    def used_materials(self) -> list[int]:
        used = []
        seen = set()
        for mat, _ in self.grouped_faces():
            if mat not in seen:
                used.append(mat)
                seen.add(mat)
        return used

    def write_asset(self, path: Path) -> None:
        faces = self.grouped_faces()
        # Rebuild compact vertex/index buffers with flat normals, grouped by material.
        positions = []
        normals = []
        uvs = []
        submeshes = []
        indices = []
        for mat in self.used_materials():
            start = len(indices)
            first_vertex = len(positions)
            for face_mat, (ia, ib, ic) in faces:
                if face_mat != mat:
                    continue
                tri = [self.verts[ia - 1], self.verts[ib - 1], self.verts[ic - 1]]
                ax, ay, az = tri[0]
                bx, by, bz = tri[1]
                cx, cy, cz = tri[2]
                nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay)
                ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
                nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                n = (nx / length, ny / length, nz / length)
                base = len(positions)
                for p in tri:
                    positions.append(p)
                    normals.append(n)
                    uvs.append((0.0, 0.0))
                    indices.append(base)
                    base += 1
            count = len(indices) - start
            submeshes.append((start, count, first_vertex, len(positions) - first_vertex, mat))

        vertex_count = len(positions)
        index_format = 1 if vertex_count > 65000 else 0
        if index_format == 0:
            index_bytes = b"".join(struct.pack("<H", i) for i in indices)
        else:
            index_bytes = b"".join(struct.pack("<I", i) for i in indices)

        # position3 + normal3 + tangent4 + uv2 = 12 floats
        vertex_bytes = bytearray()
        for i in range(vertex_count):
            px, py, pz = positions[i]
            nx, ny, nz = normals[i]
            vertex_bytes += struct.pack("<ffffffffffff", px, py, pz, nx, ny, nz, 1.0, 0.0, 0.0, 1.0, uvs[i][0], uvs[i][1])

        xs = [p[0] for p in positions]
        ys = [p[1] for p in positions]
        zs = [p[2] for p in positions]
        cx, cy, cz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
        ex, ey, ez = (max(xs) - min(xs)) * 0.5, (max(ys) - min(ys)) * 0.5, (max(zs) - min(zs)) * 0.5

        sub_yaml = []
        for start, count, first_vertex, vcount, _mat in submeshes:
            # local AABB of this submesh
            sl = positions[first_vertex:first_vertex + vcount]
            sxs = [p[0] for p in sl]
            sys = [p[1] for p in sl]
            szs = [p[2] for p in sl]
            scx = (min(sxs) + max(sxs)) * 0.5
            scy = (min(sys) + max(sys)) * 0.5
            scz = (min(szs) + max(szs)) * 0.5
            sex = (max(sxs) - min(sxs)) * 0.5
            sey = (max(sys) - min(sys)) * 0.5
            sez = (max(szs) - min(szs)) * 0.5
            first_byte = start * (2 if index_format == 0 else 4)
            sub_yaml.append(
                "  - serializedVersion: 2\n"
                f"    firstByte: {first_byte}\n"
                f"    indexCount: {count}\n"
                "    topology: 0\n"
                "    baseVertex: 0\n"
                f"    firstVertex: {first_vertex}\n"
                f"    vertexCount: {vcount}\n"
                "    localAABB:\n"
                f"      m_Center: {{x: {scx:.5f}, y: {scy:.5f}, z: {scz:.5f}}}\n"
                f"      m_Extent: {{x: {sex:.5f}, y: {sey:.5f}, z: {sez:.5f}}}"
            )

        empty_channel = "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 0"
        channels = [
            "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 3",
            "    - stream: 0\n      offset: 12\n      format: 0\n      dimension: 3",
            empty_channel,
            "    - stream: 0\n      offset: 24\n      format: 0\n      dimension: 4",
            "    - stream: 0\n      offset: 40\n      format: 0\n      dimension: 2",
        ] + [empty_channel] * 9

        path.write_text(
            "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!43 &4300000\n"
            "Mesh:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_Name: {path.stem}\n"
            "  serializedVersion: 11\n"
            "  m_SubMeshes:\n"
            + "\n".join(sub_yaml) + "\n"
            "  m_Shapes:\n"
            "    vertices: []\n"
            "    shapes: []\n"
            "    channels: []\n"
            "    fullWeights: []\n"
            "  m_BindPose: []\n"
            "  m_BoneNameHashes: \n"
            "  m_RootBoneNameHash: 0\n"
            "  m_BonesAABB: []\n"
            "  m_VariableBoneCountWeights:\n"
            "    m_Data: \n"
            "  m_MeshCompression: 0\n"
            "  m_IsReadable: 0\n"
            "  m_KeepVertices: 0\n"
            "  m_KeepIndices: 0\n"
            f"  m_IndexFormat: {index_format}\n"
            f"  m_IndexBuffer: {index_bytes.hex()}\n"
            "  m_VertexData:\n"
            "    serializedVersion: 3\n"
            f"    m_VertexCount: {vertex_count}\n"
            "    m_Channels:\n"
            + "\n".join(channels) + "\n"
            f"    m_DataSize: {len(vertex_bytes)}\n"
            f"    _typelessdata: {vertex_bytes.hex()}\n"
            "  m_CompressedMesh:\n"
            "    m_Vertices:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_UV:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Normals:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Tangents:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Weights:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_NormalSigns:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_TangentSigns:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_FloatColors:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_BoneIndices:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Triangles:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_UVInfo: 0\n"
            "  m_LocalAABB:\n"
            f"    m_Center: {{x: {cx:.5f}, y: {cy:.5f}, z: {cz:.5f}}}\n"
            f"    m_Extent: {{x: {ex:.5f}, y: {ey:.5f}, z: {ez:.5f}}}\n"
            "  m_MeshUsageFlags: 0\n"
            "  m_CookingOptions: 30\n"
            "  m_BakedConvexCollisionMesh: \n"
            "  m_BakedTriangleCollisionMesh: \n"
            "  m_MeshMetrics[0]: 1\n"
            "  m_MeshMetrics[1]: 1\n"
            "  m_MeshOptimizationFlags: 1\n"
            "  m_StreamData:\n"
            "    serializedVersion: 2\n"
            "    offset: 0\n"
            "    size: 0\n"
            "    path: \n"
        )


def hollywood(lod: int) -> MeshBuf:
    m = MeshBuf()
    letter_h, depth = 13.7, 1.15
    word = "HOLLYWOOD"
    widths = [10.4, 9.6, 8.2, 8.4, 10.6, 9.6, 9.6, 9.6, 9.8]
    gap = 2.15
    total = sum(widths) + gap * (len(widths) - 1)
    cursor = total * 0.5
    for i, ch in enumerate(word):
        w = widths[i]
        x = cursor - w
        if lod == 0:
            m.add_letter(MAT_WHITE, ch, x, 0.35, 0.0, w, letter_h, depth)
            m.add_box(MAT_STEEL, x + w * 0.22, letter_h * 0.48, -1.35, 0.28, letter_h * 0.96, 0.28)
            m.add_box(MAT_STEEL, x + w * 0.78, letter_h * 0.48, -1.35, 0.28, letter_h * 0.96, 0.28)
            m.add_box(MAT_STEEL, x + w * 0.5, 1.1, -1.35, w * 0.7, 0.18, 0.18)
            m.add_box(MAT_CONCRETE, x + w * 0.22, 0.18, -1.35, 0.9, 0.36, 0.9)
            m.add_box(MAT_CONCRETE, x + w * 0.78, 0.18, -1.35, 0.9, 0.36, 0.9)
        elif lod == 1:
            m.add_box(MAT_WHITE, x + w * 0.5, 0.35 + letter_h * 0.5, 0.0, w * 0.92, letter_h, depth)
        else:
            m.add_box(MAT_WHITE, x + w * 0.5, 0.35 + letter_h * 0.5, 0.0, w * 0.88, letter_h, 0.7)
        cursor = x - gap
    if lod == 1:
        m.add_box(MAT_STEEL, 0.0, 1.0, -1.3, total * 0.96, 0.2, 0.2)
    return m


def griffith(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_box(MAT_CONCRETE, 0, 0.35, 2, 78, 0.7, 62)
        m.add_box(MAT_WHITE, 0, 6.4, 0, 68, 12.0, 28)
        m.add_box(MAT_WHITE, 0, 8.2, 2.4, 22, 15.6, 24)
        m.add_cylinder(MAT_WHITE, -28.5, 0.7, 0, 7.4, 14.2, 16)
        m.add_cylinder(MAT_WHITE, 28.5, 0.7, 0, 7.4, 14.2, 16)
        m.add_dome(MAT_COPPER, 0, 16.0, 2.4, 11.4, 7.5, 20, 6)
        m.add_dome(MAT_COPPER, -28.5, 14.9, 0, 7.5, 4.6, 14, 4)
        m.add_dome(MAT_COPPER, 28.5, 14.9, 0, 7.5, 4.6, 14, 4)
        m.add_box(MAT_DARK, 0, 4.2, 14.2, 8.5, 6.4, 0.4)
        m.add_box(MAT_ACCENT, 0, 12.6, 0, 68.4, 0.45, 28.4)
        for i in range(-4, 5):
            if i == 0:
                continue
            m.add_box(MAT_GLASS, i * 6.4, 6.6, 14.15, 3.2, 4.4, 0.18)
        m.add_box(MAT_CONCRETE, 0, 0.55, 22, 36, 1.1, 16)
    elif lod == 1:
        m.add_box(MAT_WHITE, 0, 6.2, 0, 68, 12.4, 28)
        m.add_cylinder(MAT_WHITE, -28.5, 0, 0, 7.4, 14.2, 10)
        m.add_cylinder(MAT_WHITE, 28.5, 0, 0, 7.4, 14.2, 10)
        m.add_dome(MAT_COPPER, 0, 15.6, 2, 11.4, 7.6, 12, 4)
        m.add_dome(MAT_COPPER, -28.5, 14.2, 0, 7.5, 4.6, 10, 3)
        m.add_dome(MAT_COPPER, 28.5, 14.2, 0, 7.5, 4.6, 10, 3)
    else:
        m.add_box(MAT_WHITE, 0, 6, 0, 70, 12, 30)
        m.add_dome(MAT_COPPER, 0, 12, 1, 12, 11.5, 8, 3)
        m.add_box(MAT_WHITE, -28.5, 8, 0, 12, 16, 12)
        m.add_box(MAT_WHITE, 28.5, 8, 0, 12, 16, 12)
    return m


def capitol(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_box(MAT_LIME, 0, 3.2, 0, 34.5, 6.4, 52.5)
        m.add_box(MAT_DARK, 0, 2.4, 26.4, 10, 4.2, 0.5)
        m.add_cylinder(MAT_CONCRETE, 0, 6.4, 2.2, 11.9, 3.6, 24)
        m.add_cylinder(MAT_WHITE, 0, 10.0, 2.2, 14.0, 36.0, 28)
        for floor in range(12):
            y = 11.2 + floor * 2.9
            m.add_cylinder(MAT_ACCENT, 0, y, 2.2, 14.6, 0.28, 20, cap=False)
            m.add_cylinder(MAT_GLASS, 0, y + 0.35, 2.2, 13.85, 1.7, 20, cap=False)
        m.add_cylinder(MAT_WHITE, 0, 46.0, 2.2, 14.2, 1.4, 24)
        m.add_cylinder(MAT_DARK, 0, 47.5, 2.2, 13.1, 1.9, 20)
        m.add_cone(MAT_STEEL, 0, 47.4, 2.2, 1.15, 19.6, 8)
    elif lod == 1:
        m.add_box(MAT_LIME, 0, 3.2, 0, 34.5, 6.4, 52.5)
        m.add_cylinder(MAT_CONCRETE, 0, 6.4, 2.2, 11.9, 3.6, 14)
        m.add_cylinder(MAT_WHITE, 0, 10.0, 2.2, 14.0, 37.4, 16)
        m.add_cone(MAT_STEEL, 0, 47.4, 2.2, 1.15, 19.6, 6)
    else:
        m.add_box(MAT_LIME, 0, 3.2, 0, 34, 6.4, 52)
        m.add_cylinder(MAT_WHITE, 0, 6.4, 2, 14, 41, 10)
        m.add_cone(MAT_STEEL, 0, 47.4, 2, 1.2, 19.6, 5)
    return m


def disney(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_box(MAT_LIME, -8, 8, -18, 52, 16, 38)
        m.add_box(MAT_GLASS, 10, 7, 16, 28, 14, 18)
        m.add_sail(MAT_SILVER, (-28, 4, 8), (26, 0, 4), (0, 28, 0), (-8, 4, 14), 6, 5)
        m.add_sail(MAT_SILVER, (4, 5, 10), (24, 0, -6), (0, 30, 0), (10, 6, 12), 6, 5)
        m.add_sail(MAT_SILVER, (-18, 6, -8), (22, 0, 10), (0, 26, 0), (-6, 8, -12), 5, 4)
        m.add_sail(MAT_SILVER, (8, 4, -16), (20, 0, 8), (0, 24, 0), (12, 5, -8), 5, 4)
        m.add_sail(MAT_SILVER, (-6, 10, 2), (18, 0, 6), (2, 22, 0), (0, 8, 10), 5, 4)
        m.add_box(MAT_CONCRETE, 0, 0.4, 0, 96, 0.8, 78)
        m.add_box(MAT_ACCENT, 18, 1.2, 28, 22, 2.4, 10)
    elif lod == 1:
        m.add_box(MAT_LIME, -8, 8, -16, 52, 16, 38)
        m.add_sail(MAT_SILVER, (-26, 4, 6), (28, 0, 6), (0, 28, 0), (-8, 4, 12), 3, 3)
        m.add_sail(MAT_SILVER, (2, 5, 8), (24, 0, -4), (0, 30, 0), (10, 5, 10), 3, 3)
        m.add_sail(MAT_SILVER, (-10, 6, -10), (24, 0, 8), (0, 24, 0), (0, 6, -10), 3, 3)
    else:
        m.add_box(MAT_LIME, -6, 8, -12, 54, 16, 40)
        m.add_box(MAT_SILVER, 8, 16, 8, 36, 22, 28)
        m.add_box(MAT_SILVER, -16, 14, 4, 28, 20, 24)
    return m


def usbank(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_cylinder(MAT_CONCRETE, 0, 0, 0, 28.6, 18, 24)
        m.add_cylinder(MAT_GLASS, 0, 18, 0, 26.4, 210, 24, cap=False)
        m.add_cylinder(MAT_GLASS, 0, 228, 0, 22.2, 52, 20, cap=False)
        m.add_cylinder(MAT_CONCRETE, 0, 280, 0, 16.4, 18, 16)
        m.add_cylinder(MAT_STEEL, 0, 298, 0, 8.5, 8, 12)
        m.add_cone(MAT_STEEL, 0, 306, 0, 3.2, 4.3, 8)
        m.add_box(MAT_ACCENT, 0, 150, 0, 4.2, 260, 54)
        m.add_box(MAT_ACCENT, 0, 150, 0, 54, 260, 4.2)
        for i in range(18):
            m.add_cylinder(MAT_DARK, 0, 24 + i * 14.5, 0, 26.7, 0.45, 16, cap=False)
    elif lod == 1:
        m.add_cylinder(MAT_CONCRETE, 0, 0, 0, 28.6, 18, 14)
        m.add_cylinder(MAT_GLASS, 0, 18, 0, 26.2, 262, 14, cap=False)
        m.add_cylinder(MAT_CONCRETE, 0, 280, 0, 16, 22, 10)
        m.add_cone(MAT_STEEL, 0, 302, 0, 4, 8.3, 6)
    else:
        m.add_cylinder(MAT_GLASS, 0, 0, 0, 27, 298, 8, cap=False)
        m.add_cone(MAT_STEEL, 0, 298, 0, 6, 12.3, 5)
    return m


def crypto(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_cylinder(MAT_CONCRETE, 0, 0, -6, 58, 28, 28)
        m.add_cylinder(MAT_GLASS, 0, 8, 18, 46, 22, 24, cap=False)
        m.add_dome(MAT_DARK, 0, 28, -6, 60, 17.7, 24, 5)
        m.add_box(MAT_CONCRETE, -62, 10, -8, 28, 20, 36)
        m.add_box(MAT_CONCRETE, 58, 10, -10, 26, 20, 34)
        m.add_box(MAT_GLASS, 8, 12, 52, 54, 18, 16)
        m.add_box(MAT_ACCENT, 8, 22.5, 58, 36, 3.2, 1.2)
        m.add_box(MAT_CONCRETE, 0, 0.4, 0, 168, 0.8, 128)
        for i in range(-3, 4):
            m.add_box(MAT_STEEL, i * 8, 30.5, -6, 1.1, 1.1, 96)
    elif lod == 1:
        m.add_cylinder(MAT_CONCRETE, 0, 0, -6, 58, 28, 16)
        m.add_dome(MAT_DARK, 0, 28, -6, 60, 17.7, 14, 3)
        m.add_box(MAT_GLASS, 8, 12, 50, 54, 18, 16)
        m.add_box(MAT_CONCRETE, -60, 10, -8, 26, 20, 34)
        m.add_box(MAT_CONCRETE, 56, 10, -10, 24, 20, 32)
    else:
        m.add_cylinder(MAT_CONCRETE, 0, 0, -4, 60, 30, 10)
        m.add_dome(MAT_DARK, 0, 30, -4, 60, 15.7, 10, 2)
        m.add_box(MAT_GLASS, 6, 12, 48, 50, 16, 14)
    return m


BUILDERS = {
    "hollywood_sign": hollywood,
    "griffith_observatory": griffith,
    "capitol_records": capitol,
    "walt_disney_concert_hall": disney,
    "us_bank_tower": usbank,
    "crypto_com_arena": crypto,
}

PREFAB_NAMES = {
    "hollywood_sign": "LA_HollywoodSign",
    "griffith_observatory": "LA_GriffithObservatory",
    "capitol_records": "LA_CapitolRecords",
    "walt_disney_concert_hall": "LA_WaltDisneyConcertHall",
    "us_bank_tower": "LA_USBankTower",
    "crypto_com_arena": "LA_CryptoComArena",
}

COLLIDERS = {
    "hollywood_sign": [((0, 7.0, 0), (107, 13.7, 2.4))],
    "griffith_observatory": [((0, 6.2, 0), (68, 12.4, 28)), ((-28.5, 8, 0), (15, 16, 15)), ((28.5, 8, 0), (15, 16, 15)), ((0, 18, 2), (22, 10, 22))],
    "capitol_records": [((0, 3.2, 0), (34.5, 6.4, 52.5)), ((0, 28, 2.2), (28, 42, 28))],
    "walt_disney_concert_hall": [((-6, 10, -8), (70, 20, 52)), ((12, 14, 10), (40, 28, 32))],
    "us_bank_tower": [((0, 155.15, 0), (54, 310.3, 54))],
    "crypto_com_arena": [((0, 18, -4), (120, 36, 116)), ((8, 12, 50), (56, 24, 20))],
}


def write_material(name: str, color, metallic: float, smoothness: float) -> Path:
    path = MAT / f"{name}.mat"
    r, g, b = color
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
  m_Shader: {{fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}}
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
    - _SpecGlossMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _AlphaClip: 0
    - _Blend: 0
    - _BumpScale: 1
    - _Cull: 2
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
    )
    write_meta_mat(path)
    return path


def go_block(fid, name, comps, static=119):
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
        "  m_IsActive: 1",
    ]
    return "\n".join(lines)


def transform_block(fid, go, children, father):
    kids = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else "  []"
    if children:
        kids = "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in children)
    else:
        kids = "  m_Children: []"
    return f"""--- !u!4 &{fid}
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
{kids}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}"""


def write_prefab(rec, mesh_guids, lod_mat_guids, script_guid) -> Path:
    name = PREFAB_NAMES[rec["id"]]
    path = PREFAB / f"{name}.prefab"
    # fileIDs
    # 100001 root go, 100002 root tr, 100003 marker
    # 100010 visual go, 100011 visual tr, 100012 lodgroup
    # LOD i: go 100100+i*10, tr +1, filter +2, renderer +3
    # collision root 100200 / 100201
    # boxes start 100210
    parts = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
    lod_gos = [100100, 100110, 100120]
    col_items = COLLIDERS[rec["id"]]
    box_trs = [100211 + i * 10 for i in range(len(col_items))]
    parts.append(go_block(100001, name, [100002, 100003]))
    parts.append(transform_block(100002, 100001, [100011, 100201], 0))
    parts.append(
        f"""--- !u!114 &100003
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  id: {rec['id']}
  displayName: {rec['name']}
  lat: {rec['lat']}
  lon: {rec['lon']}
  headingDeg: {rec['heading_deg']}
  heightM: {rec['height_m']}
  footprintM: {{x: {rec['footprint_m'][0]}, y: {rec['footprint_m'][1]}}}"""
    )
    parts.append(go_block(100010, "Visual", [100011, 100012]))
    parts.append(transform_block(100011, 100010, [100101, 100111, 100121], 100002))
    size = max(rec["height_m"], rec["footprint_m"][0])
    parts.append(
        f"""--- !u!205 &100012
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {size}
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
  m_Enabled: 1"""
    )
    for i, lod_name in enumerate(("LOD0", "LOD1", "LOD2")):
        base = 100100 + i * 10
        parts.append(go_block(base, lod_name, [base + 1, base + 2, base + 3]))
        parts.append(transform_block(base + 1, base, [], 100011))
        parts.append(
            f"""--- !u!33 &{base + 2}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {base}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guids[i]}, type: 2}}"""
        )
        mats = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in lod_mat_guids[i])
        parts.append(
            f"""--- !u!23 &{base + 3}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {base}}}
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
  m_AdditionalVertexStreams: {{fileID: 0}}"""
        )

    parts.append(go_block(100200, "Collision", [100201]))
    parts.append(transform_block(100201, 100200, box_trs, 100002))
    for i, (center, size3) in enumerate(col_items):
        go = 100210 + i * 10
        tr = go + 1
        col = go + 2
        parts.append(go_block(go, "Box", [tr, col]))
        parts.append(transform_block(tr, go, [], 100201))
        parts.append(
            f"""--- !u!65 &{col}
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
  m_Size: {{x: {size3[0]}, y: {size3[1]}, z: {size3[2]}}}
  m_Center: {{x: {center[0]}, y: {center[1]}, z: {center[2]}}}"""
        )

    path.write_text("\n".join(parts) + "\n")
    write_meta_prefab(path)
    return path


def main() -> None:
    for folder in (
        ROOT.parent.parent,
        ROOT.parent,
        ROOT,
        MESH,
        MAT,
        PREFAB,
        ROOT / "Editor",
        ROOT / "Runtime",
    ):
        folder.mkdir(parents=True, exist_ok=True)
        write_meta_folder(folder)

    mat_guids = []
    for name, color, metallic, smoothness in MATS:
        path = write_material(name, color, metallic, smoothness)
        mat_guids.append(guid_for(path))

    script = ROOT / "Runtime" / "LaLandmarkMarker.cs"
    write_meta_script(script)
    script_guid = guid_for(script)

    for cs in (ROOT / "Editor").glob("*.cs"):
        write_meta_script(cs)
    for extra in (ROOT / "Editor").glob("*.py"):
        write_meta_text(extra)
    for doc in list(ROOT.glob("*.md")) + [MANIFEST]:
        write_meta_text(doc)

    manifest = json.loads(MANIFEST.read_text())
    for rec in manifest["landmarks"]:
        builder = BUILDERS[rec["id"]]
        mesh_guids = []
        lod_mat_guids = []
        tris = []
        for lod in range(3):
            mesh = builder(lod)
            obj_path = MESH / f"{rec['id']}_LOD{lod}.obj"
            asset_path = MESH / f"{rec['id']}_LOD{lod}.asset"
            mesh.write(obj_path)
            mesh.write_asset(asset_path)
            write_meta_mesh(asset_path)
            mesh_guids.append(guid_for(asset_path))
            lod_mat_guids.append([mat_guids[i] for i in mesh.used_materials()])
            tris.append(mesh.tris)
            print(f"{rec['id']} LOD{lod} tris={mesh.tris} mats={mesh.used_materials()}")
        rec["lod0_tris"], rec["lod1_tris"], rec["lod2_tris"] = tris
        rec["prefab"] = f"Assets/_Project/Landmarks/LA/SetA/Prefabs/{PREFAB_NAMES[rec['id']]}.prefab"
        write_prefab(rec, mesh_guids, lod_mat_guids, script_guid)

    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    write_meta_text(MANIFEST)
    print("generated Set A assets")


if __name__ == "__main__":
    main()
