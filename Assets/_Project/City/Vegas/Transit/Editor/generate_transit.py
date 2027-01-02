#!/usr/bin/env python3
"""Build the Vegas transit layer: monorail, Loop portals, Strip ped bridges, Deuce stops.

Writes only under:
  Assets/_Project/City/Vegas/Transit/
  Assets/_Project/City/Data/vegas/transit/

Georeference prefers coordinator vegas.json (Fremont origin). Strip fallback is
used only when that file is absent.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSIT = HERE.parent
REPO = TRANSIT.parents[4]
MESH = TRANSIT / "Meshes"
MAT = TRANSIT / "Materials"
PREFAB = TRANSIT / "Prefabs"
SCENE = TRANSIT / "Scenes"
DATA = REPO / "Assets/_Project/City/Data/vegas/transit"
LAYOUT_ROOT = REPO / "Assets/_Project/City/Data"

# Weathered PBR (Fabio) — reuse, do not replace.
SHADER = "afecd65ccb16eb6d33920c649a03036f"

# CC0 maps already in the repo (PR #61). GUID, not path.
TEX = {
    "concrete_alb": "fdb32858ea7442c3a14c74b797be38d4",
    "concrete_nrm": "3131f051faae4f0d92577d898ad5fb78",
    "concrete_msk": "29e41742d21b41a79a6cb9704312e325",
    "metal_alb": "143b62e4561645a9b0d279ec1afa61de",
    "metal_nrm": "12d760bea626409690ea7e9c6c824f82",
    "metal_msk": "383f9ef762bc4830b43a5f093f97aa67",
    "stucco_alb": "d8005069e87e4980b72655b3525e4cc1",
    "stucco_nrm": "d1534cd6c2f74528868b6243e1bc7327",
    "stucco_msk": "c470aaa5e27e41d49bf415bc3e4cdf89",
    "pave_alb": "96171c3cd8b64ce68b65c20649a43de5",
    "pave_nrm": "317c5f0293944aae97d1b4bef9b4ec72",
    "pave_msk": "6d9b425649814e15b13173dd54ef7266",
    "plaster_alb": "a63a731e7ccd4e73a0eb971aba272d11",
    "plaster_nrm": "9df7c8f78ff24be3a19fa8580abe3852",
    "plaster_msk": "597a45139fe54302b59a5ddb29fdcc30",
    "terra_alb": "e9f3a6334a684ea29959bcaae9ff6620",
    "terra_nrm": "4cf4e68d76454b539eca4b8da68c3c7f",
    "terra_msk": "b4dbf4c8d00b4fb4bd6f90658dd5eb06",
    "paint_alb": "bac4c85a4f0d45f68a3b27de2831dee2",
    "paint_nrm": "2b271b464b2c4fadba893d4d0f889437",
    "paint_msk": "067e0bf3df3042c2848d8223c8ff8d1f",
}

MATS = [
    # name, albedo, normal, mask, tint, metallic, smoothness, tile_m, cc0_blend
    ("M_Transit_Concrete", "concrete_alb", "concrete_nrm", "concrete_msk", (0.78, 0.76, 0.72), 0.04, 0.28, 1.6, 1.0),
    ("M_Transit_Steel", "metal_alb", "metal_nrm", "metal_msk", (0.55, 0.57, 0.60), 0.82, 0.48, 1.2, 1.0),
    ("M_Transit_PaintedSteel", "paint_alb", "paint_nrm", "paint_msk", (0.22, 0.24, 0.28), 0.35, 0.42, 1.4, 1.0),
    ("M_Transit_Stucco", "stucco_alb", "stucco_nrm", "stucco_msk", (0.90, 0.86, 0.78), 0.02, 0.22, 1.8, 1.0),
    ("M_Transit_Deck", "pave_alb", "pave_nrm", "pave_msk", (0.70, 0.68, 0.64), 0.03, 0.24, 1.5, 1.0),
    ("M_Transit_Travertine", "terra_alb", "terra_nrm", "terra_msk", (0.82, 0.74, 0.62), 0.04, 0.38, 1.4, 1.0),
    ("M_Transit_Glass", "plaster_alb", "plaster_nrm", "plaster_msk", (0.18, 0.28, 0.34), 0.12, 0.92, 2.4, 0.35),
    ("M_Transit_GoldGlass", "metal_alb", "metal_nrm", "metal_msk", (0.72, 0.55, 0.22), 0.88, 0.86, 1.8, 0.55),
    ("M_Transit_Bronze", "metal_alb", "metal_nrm", "metal_msk", (0.48, 0.32, 0.18), 0.78, 0.52, 1.1, 0.85),
    ("M_Transit_Neon", "paint_alb", "paint_nrm", "paint_msk", (0.95, 0.82, 0.35), 0.10, 0.70, 1.0, 0.25),
    ("M_Transit_Dark", "paint_alb", "paint_nrm", "paint_msk", (0.10, 0.11, 0.12), 0.25, 0.35, 1.3, 0.70),
]
MAT_INDEX = {name: i for i, (name, *_) in enumerate(MATS)}
(
    MAT_CONCRETE,
    MAT_STEEL,
    MAT_PAINT,
    MAT_STUCCO,
    MAT_DECK,
    MAT_TRAVERTINE,
    MAT_GLASS,
    MAT_GOLD,
    MAT_BRONZE,
    MAT_NEON,
    MAT_DARK,
) = range(len(MATS))

WALKABLE = 127
BEAM_LEN = 24.0
BEAM_Y = 8.6
TRACK_OFFSET = 2.35
COLUMN_SPACING = 27.0
CLEARANCE_M = 5.2
ROAD_PAD = 0.45

LOOP_STATIONS = [
    ("lvcc_central_ug", "LVCC Central (Underground)", 36.131306, -115.152700, 18.0),
    ("lvcc_south", "LVCC South", 36.128194, -115.146588, 12.0),
    ("lvcc_west", "LVCC West", 36.133067, -115.159774, 200.0),
    ("lvcc_riviera", "LVCC Riviera", 36.135855, -115.159595, 200.0),
    ("resorts_world", "Resorts World", 36.133389, -115.166444, 90.0),
    ("westgate_loop", "Westgate Loop", 36.135760, -115.152395, 10.0),
    ("encore", "Encore", 36.129318, -115.163459, 90.0),
    ("lvcc_central_plaza", "LVCC Central Plaza", 36.130912, -115.153235, 18.0),
    ("fontainebleau", "Fontainebleau", 36.1408, -115.1585, 90.0),
    ("sahara_loop", "Sahara Loop", 36.1420, -115.1553, 0.0),
]

PED_CROSSINGS = [
    ("tropicana", "Tropicana / Las Vegas Blvd", 36.100636, -115.172900, True),
    ("harmon", "Harmon / Las Vegas Blvd", 36.10890, -115.17340, False),
    ("flamingo", "Flamingo / Las Vegas Blvd", 36.11490, -115.17280, True),
    ("spring_mountain", "Spring Mountain / Las Vegas Blvd", 36.12538, -115.17051, False),
]


def guid_for(path: Path) -> str:
    rel = str(path.relative_to(REPO)).replace("\\", "/")
    return uuid.uuid5(uuid.NAMESPACE_URL, "gabagool-vegas-transit:" + rel).hex


def write_meta_folder(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        "folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n"
        "  assetBundleName: \n  assetBundleVariant: \n"
    )


def write_meta(path: Path, kind: str) -> None:
    guid = guid_for(path)
    if kind == "script":
        body = (
            "MonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n"
            "  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "text":
        body = (
            "TextScriptImporter:\n  externalObjects: {}\n  userData: \n"
            "  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "mat":
        body = (
            "NativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 2100000\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "mesh":
        body = (
            "NativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 4300000\n"
            "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "prefab":
        body = (
            "PrefabImporter:\n  externalObjects: {}\n  userData: \n"
            "  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "scene":
        body = (
            "DefaultImporter:\n  externalObjects: {}\n  userData: \n"
            "  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "obj":
        body = (
            "ModelImporter:\n  serializedVersion: 22200\n  internalIDToNameTable: []\n"
            "  externalObjects: {}\n  materials:\n    materialImportMode: 0\n"
            "    materialName: 0\n    materialSearch: 1\n    materialLocation: 1\n"
            "  animations:\n    legacyGenerateAnimations: 4\n    bakeSimulation: 0\n"
            "    resampleCurves: 1\n    optimizeGameObjects: 0\n    removeConstantScaleCurves: 0\n"
            "    motionNodeName: \n    animationImportErrors: \n    animationImportWarnings: \n"
            "    animationRetargetingWarnings: \n    animationDoRetargetingWarnings: 0\n"
            "    importAnimatedCustomProperties: 0\n    importConstraints: 0\n"
            "    animationCompression: 1\n    animationRotationError: 0.5\n"
            "    animationPositionError: 0.5\n    animationScaleError: 0.5\n"
            "    animationWrapMode: 0\n    extraExposedTransformPaths: []\n"
            "    extraUserProperties: []\n    clipAnimations: []\n    isReadable: 0\n"
            "  meshes:\n    lODScreenPercentages: []\n    globalScale: 1\n"
            "    meshCompression: 2\n    addColliders: 0\n    useSRGBMaterialColor: 1\n"
            "    sortHierarchyByName: 1\n    importPhysicalCameras: 1\n    importVisibility: 1\n"
            "    importBlendShapes: 0\n    importCameras: 0\n    importLights: 0\n"
            "    nodeNameCollisionStrategy: 1\n    fileIdsGeneration: 2\n    swapUVChannels: 0\n"
            "    generateSecondaryUV: 0\n    useFileUnits: 1\n    keepQuads: 0\n    weldVertices: 1\n"
            "    bakeAxisConversion: 0\n    preserveHierarchy: 0\n    skinWeightsMode: 0\n"
            "    maxBonesPerVertex: 4\n    minBoneWeight: 0.001\n    optimizeBones: 1\n"
            "    meshOptimizationFlags: -1\n    indexFormat: 0\n    secondaryUVAngleDistortion: 8\n"
            "    secondaryUVAreaDistortion: 15.000001\n    secondaryUVHardAngle: 88\n"
            "    secondaryUVMarginMethod: 1\n    secondaryUVMinLightmapResolution: 40\n"
            "    secondaryUVMinObjectScale: 1\n    secondaryUVPackMargin: 4\n    useFileScale: 1\n"
            "    strictVertexDataChecks: 0\n  tangentSpace:\n    normalSmoothAngle: 60\n"
            "    normalImportMode: 0\n    tangentImportMode: 3\n    normalCalculationMode: 4\n"
            "    legacyComputeAllNormalsFromSmoothingGroupsWhenMeshHasBlendShapes: 0\n"
            "    blendShapeNormalImportMode: 1\n    normalSmoothingSource: 0\n"
            "  referencedClips: []\n  importAnimation: 0\n  humanDescription:\n"
            "    serializedVersion: 3\n    human: []\n    skeleton: []\n    armTwist: 0.5\n"
            "    foreArmTwist: 0.5\n    upperLegTwist: 0.5\n    legTwist: 0.5\n    armStretch: 0.05\n"
            "    legStretch: 0.05\n    feetSpacing: 0\n    globalScale: 1\n    rootMotionBoneName: \n"
            "    hasTranslationDoF: 0\n    hasExtraRoot: 0\n    skeletonHasParents: 1\n"
            "  lastHumanDescriptionAvatarSource: {instanceID: 0}\n"
            "  autoGenerateAvatarMappingIfUnspecified: 1\n  animationType: 0\n"
            "  humanoidOversampling: 1\n  avatarSetup: 0\n  addHumanoidExtraRootOnlyWhenUsingAvatar: 1\n"
            "  importBlendShapeDeformPercent: 1\n  remapMaterialsIfMaterialImportModeIsNone: 0\n"
            "  additionalBone: 0\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    elif kind == "png":
        body = (
            "TextureImporter:\n  internalIDToNameTable: []\n  externalObjects: {}\n"
            "  serializedVersion: 13\n  mipmaps:\n    mipMapMode: 0\n    enableMipMap: 1\n"
            "    sRGBTexture: 1\n    linearTexture: 0\n    fadeOut: 0\n    borderMipMap: 0\n"
            "    mipMapsPreserveCoverage: 0\n    alphaTestReferenceValue: 0.5\n"
            "    mipMapFadeDistanceStart: 1\n    mipMapFadeDistanceEnd: 3\n"
            "  bumpmap:\n    convertToNormalMap: 0\n    externalNormalMap: 0\n    heightScale: 0.25\n"
            "    normalMapFilter: 0\n    flipGreenChannel: 0\n  isReadable: 0\n  streamingMipmaps: 1\n"
            "  streamingMipmapsPriority: 0\n  vTOnly: 0\n  ignoreMipmapLimit: 0\n  grayScaleToAlpha: 0\n"
            "  generateCubemap: 6\n  cubemapConvolution: 0\n  seamlessCubemap: 0\n  textureFormat: 1\n"
            "  maxTextureSize: 2048\n  textureSettings:\n    serializedVersion: 2\n    filterMode: 1\n"
            "    aniso: 4\n    mipBias: 0\n    wrapU: 0\n    wrapV: 0\n    wrapW: 0\n"
            "  nPOTScale: 1\n  lightmap: 0\n  compressionQuality: 50\n  spriteMode: 0\n"
            "  spriteExtrude: 1\n  spriteMeshType: 1\n  alignment: 0\n  spritePivot: {x: 0.5, y: 0.5}\n"
            "  spritePixelsToUnits: 100\n  spriteBorder: {x: 0, y: 0, z: 0, w: 0}\n"
            "  spriteGenerateFallbackPhysicsShape: 1\n  alphaUsage: 1\n  alphaIsTransparency: 0\n"
            "  spriteTessellationDetail: -1\n  textureType: 0\n  textureShape: 1\n  singleChannelComponent: 0\n"
            "  flipbookRows: 1\n  flipbookColumns: 1\n  maxTextureSizeSet: 0\n  compressionQualitySet: 0\n"
            "  textureFormatSet: 0\n  ignorePngGamma: 0\n  applyGammaDecoding: 0\n  swizzle: 50462976\n"
            "  cookieLightType: 0\n  platformSettings: []\n  spriteSheet:\n    serializedVersion: 2\n"
            "    sprites: []\n    outline: []\n    physicsShape: []\n    bones: []\n    spriteID: \n"
            "    internalID: 0\n    vertices: []\n    indices: \n    edges: []\n    weights: []\n"
            "    secondaryTextures: []\n    nameFileIdTable: {}\n  mipmapLimitGroupName: \n"
            "  pSDRemoveMatte: 0\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
    else:
        raise ValueError(kind)
    Path(str(path) + ".meta").write_text(f"fileFormatVersion: 2\nguid: {guid}\n{body}")


class Frame:
    def __init__(self, lat: float, lon: float, source: str, path: str, m_lat: float, m_lon: float):
        self.lat = lat
        self.lon = lon
        self.source = source
        self.path = path
        self.m_lat = m_lat
        self.m_lon = m_lon

    def to_world(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.lon) * self.m_lon, (lat - self.lat) * self.m_lat


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


def resolve_frame() -> Frame:
    candidates = [
        REPO / "config/cities/vegas.json",
        REPO / "Tools/CityPipeline/city/vegas.json",
        REPO / "Assets/_Project/City/Data/vegas/vegas_georeference.json",
    ]
    for path in candidates:
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        lat = data.get("originLat")
        lon = data.get("originLon")
        if lat is None and isinstance(data.get("worldOrigin"), dict):
            lat = data["worldOrigin"].get("lat")
            lon = data["worldOrigin"].get("lon")
        if lat is None:
            continue
        m_lat, m_lon = meters_per_degree(float(lat))
        mpd = data.get("metersPerDegreeAtOrigin")
        if isinstance(mpd, dict):
            m_lat = float(mpd.get("lat", m_lat))
            m_lon = float(mpd.get("lon", m_lon))
        return Frame(float(lat), float(lon), "vegas.json", str(path), m_lat, m_lon)
    # Coordinator published Fremont as the valley origin. Strip is only a
    # landmark fallback and is not used once the Fremont frame is known.
    lat, lon = 36.17005, -115.14155
    return Frame(lat, lon, "fallback-fremont-equirectangular", "", 110962.131, 89969.807)


class MeshBuf:
    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.faces: list[tuple[int, tuple[int, int, int]]] = []

    def _add_vert(self, p, uv) -> int:
        self.verts.append(p)
        self.uvs.append(uv)
        return len(self.verts)

    def add_tri(self, mat: int, a, b, c, uva=(0, 0), uvb=(1, 0), uvc=(1, 1)) -> None:
        ia = self._add_vert(a, uva)
        ib = self._add_vert(b, uvb)
        ic = self._add_vert(c, uvc)
        self.faces.append((mat, (ia, ib, ic)))

    def add_quad(self, mat: int, a, b, c, d) -> None:
        def uv(p, q):
            dx, dy, dz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
            return math.sqrt(dx * dx + dy * dy + dz * dz)

        u = uv(a, d)
        v = uv(a, b)
        self.add_tri(mat, a, b, c, (0, 0), (0, v), (u, v))
        self.add_tri(mat, a, c, d, (0, 0), (u, v), (u, 0))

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

    @property
    def tris(self) -> int:
        return len(self.faces)

    def used_materials(self) -> list[int]:
        used, seen = [], set()
        for mat, _ in self.faces:
            if mat not in seen:
                used.append(mat)
                seen.add(mat)
        return used

    def write_obj(self, path: Path) -> None:
        lines = [f"# {path.name}", f"o {path.stem}"]
        for x, y, z in self.verts:
            lines.append(f"v {x:.4f} {y:.4f} {z:.4f}")
        for u, v in self.uvs:
            lines.append(f"vt {u:.4f} {v:.4f}")
        current = None
        for mat, (a, b, c) in self.faces:
            if mat != current:
                lines.append(f"usemtl {MATS[mat][0]}")
                current = mat
            lines.append(f"f {a}/{a} {b}/{b} {c}/{c}")
        path.write_text("\n".join(lines) + "\n")

    def write_asset(self, path: Path) -> None:
        positions, normals, uvs, indices, submeshes = [], [], [], [], []
        for mat in self.used_materials():
            start = len(indices)
            first_vertex = len(positions)
            for face_mat, (ia, ib, ic) in self.faces:
                if face_mat != mat:
                    continue
                tri = [self.verts[ia - 1], self.verts[ib - 1], self.verts[ic - 1]]
                tuv = [self.uvs[ia - 1], self.uvs[ib - 1], self.uvs[ic - 1]]
                ax, ay, az = tri[0]
                bx, by, bz = tri[1]
                cx, cy, cz = tri[2]
                nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay)
                ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
                nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                n = (nx / length, ny / length, nz / length)
                base = len(positions)
                for p, uv in zip(tri, tuv):
                    positions.append(p)
                    normals.append(n)
                    uvs.append(uv)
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
        vertex_bytes = bytearray()
        for i in range(vertex_count):
            px, py, pz = positions[i]
            nx, ny, nz = normals[i]
            vertex_bytes += struct.pack(
                "<ffffffffffff", px, py, pz, nx, ny, nz, 1.0, 0.0, 0.0, 1.0, uvs[i][0], uvs[i][1]
            )
        xs = [p[0] for p in positions]
        ys = [p[1] for p in positions]
        zs = [p[2] for p in positions]
        cx, cy, cz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
        ex, ey, ez = (max(xs) - min(xs)) * 0.5, (max(ys) - min(ys)) * 0.5, (max(zs) - min(zs)) * 0.5
        sub_yaml = []
        for start, count, first_vertex, vcount, _mat in submeshes:
            sl = positions[first_vertex : first_vertex + vcount]
            sxs = [p[0] for p in sl]
            sys_ = [p[1] for p in sl]
            szs = [p[2] for p in sl]
            scx = (min(sxs) + max(sxs)) * 0.5
            scy = (min(sys_) + max(sys_)) * 0.5
            scz = (min(szs) + max(szs)) * 0.5
            sex = (max(sxs) - min(sxs)) * 0.5
            sey = (max(sys_) - min(sys_)) * 0.5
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
        empty = "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 0"
        channels = [
            "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 3",
            "    - stream: 0\n      offset: 12\n      format: 0\n      dimension: 3",
            empty,
            "    - stream: 0\n      offset: 24\n      format: 0\n      dimension: 4",
            "    - stream: 0\n      offset: 40\n      format: 0\n      dimension: 2",
        ] + [empty] * 9
        path.write_text(
            "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!43 &4300000\nMesh:\n  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_Name: {path.stem}\n  serializedVersion: 11\n  m_SubMeshes:\n"
            + "\n".join(sub_yaml)
            + "\n  m_Shapes:\n    vertices: []\n    shapes: []\n    channels: []\n    fullWeights: []\n"
            "  m_BindPose: []\n  m_BoneNameHashes: \n  m_RootBoneNameHash: 0\n  m_BonesAABB: []\n"
            "  m_VariableBoneCountWeights:\n    m_Data: \n  m_MeshCompression: 0\n  m_IsReadable: 0\n"
            "  m_KeepVertices: 0\n  m_KeepIndices: 0\n"
            f"  m_IndexFormat: {index_format}\n  m_IndexBuffer: {index_bytes.hex()}\n"
            "  m_VertexData:\n    serializedVersion: 3\n"
            f"    m_VertexCount: {vertex_count}\n    m_Channels:\n"
            + "\n".join(channels)
            + "\n"
            f"    m_DataSize: {len(vertex_bytes)}\n    _typelessdata: {vertex_bytes.hex()}\n"
            "  m_CompressedMesh:\n    m_Vertices:\n      m_NumItems: 0\n      m_Range: 0\n      m_Start: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_UV:\n      m_NumItems: 0\n      m_Range: 0\n      m_Start: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_Normals:\n      m_NumItems: 0\n      m_Range: 0\n      m_Start: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_Tangents:\n      m_NumItems: 0\n      m_Range: 0\n      m_Start: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_Weights:\n      m_NumItems: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_NormalSigns:\n      m_NumItems: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_TangentSigns:\n      m_NumItems: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_FloatColors:\n      m_NumItems: 0\n      m_Range: 0\n      m_Start: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_BoneIndices:\n      m_NumItems: 0\n      m_Data: \n      m_BitSize: 0\n"
            "    m_Triangles:\n      m_NumItems: 0\n      m_Data: \n      m_BitSize: 0\n    m_UVInfo: 0\n"
            "  m_LocalAABB:\n"
            f"    m_Center: {{x: {cx:.5f}, y: {cy:.5f}, z: {cz:.5f}}}\n"
            f"    m_Extent: {{x: {ex:.5f}, y: {ey:.5f}, z: {ez:.5f}}}\n"
            "  m_MeshUsageFlags: 0\n  m_CookingOptions: 30\n  m_BakedConvexCollisionMesh: \n"
            "  m_BakedTriangleCollisionMesh: \n  m_MeshMetrics[0]: 1\n  m_MeshMetrics[1]: 1\n"
            "  m_MeshOptimizationFlags: 1\n  m_StreamData:\n    serializedVersion: 2\n    offset: 0\n    size: 0\n    path: \n"
        )


def kit_beam(lod: int) -> MeshBuf:
    m = MeshBuf()
    length = BEAM_LEN
    if lod == 0:
        m.add_box(MAT_CONCRETE, 0, 0.15, 0, 0.78, 1.55, length)
        m.add_box(MAT_STEEL, 0, 0.98, 0, 0.42, 0.12, length * 0.98)
        m.add_box(MAT_PAINT, 0.42, 0.10, 0, 0.08, 1.35, length)
        m.add_box(MAT_PAINT, -0.42, 0.10, 0, 0.08, 1.35, length)
        m.add_box(MAT_DARK, 0.28, -0.55, 0, 0.16, 0.18, length * 0.96)
        for i in range(8):
            z = -length * 0.5 + 1.5 + i * 3.0
            m.add_box(MAT_STEEL, 0, -0.62, z, 0.70, 0.10, 0.12)
        m.add_box(MAT_NEON, 0.46, 0.55, 0, 0.04, 0.08, length * 0.9)
    elif lod == 1:
        m.add_box(MAT_CONCRETE, 0, 0.15, 0, 0.78, 1.55, length)
        m.add_box(MAT_STEEL, 0, 0.98, 0, 0.42, 0.12, length)
    else:
        m.add_box(MAT_CONCRETE, 0, 0.1, 0, 0.8, 1.5, length)
    return m


def kit_column(lod: int) -> MeshBuf:
    m = MeshBuf()
    h = BEAM_Y - 0.7
    if lod == 0:
        m.add_box(MAT_CONCRETE, 0, 0.35, 0, 2.4, 0.7, 2.4)
        m.add_cylinder(MAT_CONCRETE, 0, 0.7, 0, 0.72, h - 1.3, 12)
        m.add_box(MAT_CONCRETE, 0, h - 0.35, 0, 2.8, 0.7, 1.6)
        m.add_box(MAT_STEEL, 0, h + 0.05, 0, 3.1, 0.18, 1.8)
        m.add_box(MAT_BRONZE, 0, 1.4, 0.74, 0.9, 0.12, 0.08)
        m.add_cylinder(MAT_PAINT, 1.15, 0.7, 1.15, 0.08, 1.1, 8)
        m.add_cylinder(MAT_PAINT, -1.15, 0.7, 1.15, 0.08, 1.1, 8)
    elif lod == 1:
        m.add_box(MAT_CONCRETE, 0, 0.3, 0, 2.2, 0.6, 2.2)
        m.add_cylinder(MAT_CONCRETE, 0, 0.6, 0, 0.7, h - 1.1, 8)
        m.add_box(MAT_CONCRETE, 0, h - 0.3, 0, 2.6, 0.6, 1.5)
    else:
        m.add_box(MAT_CONCRETE, 0, h * 0.5, 0, 1.5, h, 1.5)
    return m


def kit_station(lod: int) -> MeshBuf:
    m = MeshBuf()
    # Island platform along local Z, elevated.
    if lod == 0:
        m.add_box(MAT_TRAVERTINE, 0, BEAM_Y + 0.15, 0, 8.4, 0.35, 72.0)
        m.add_box(MAT_DECK, 0, BEAM_Y + 0.34, 0, 7.6, 0.06, 70.0)
        m.add_box(MAT_NEON, 0, BEAM_Y + 0.38, 3.55, 7.4, 0.04, 0.12)
        m.add_box(MAT_NEON, 0, BEAM_Y + 0.38, -3.55, 7.4, 0.04, 0.12)
        for z in (-30, -18, -6, 6, 18, 30):
            m.add_cylinder(MAT_STEEL, 0, BEAM_Y + 0.35, z, 0.16, 4.4, 8)
            m.add_box(MAT_GLASS, 3.7, BEAM_Y + 1.5, z, 0.08, 2.2, 8.5)
            m.add_box(MAT_GLASS, -3.7, BEAM_Y + 1.5, z, 0.08, 2.2, 8.5)
        m.add_box(MAT_STEEL, 0, BEAM_Y + 4.7, 0, 9.2, 0.18, 74.0)
        m.add_box(MAT_GOLD, 0, BEAM_Y + 4.55, 0, 8.6, 0.08, 72.5)
        m.add_box(MAT_STUCCO, 0, BEAM_Y + 5.15, 0, 3.2, 0.7, 18.0)
        # Stair / escalator towers sit off the platform ends, later nudged in placement.
        for z, sign in ((38.5, 1), (-38.5, -1)):
            m.add_box(MAT_CONCRETE, 6.4, BEAM_Y * 0.5, z, 3.2, BEAM_Y, 6.5)
            m.add_box(MAT_GLASS, 6.4, BEAM_Y * 0.55, z + sign * 0.2, 2.6, BEAM_Y * 0.7, 5.4)
            for step in range(14):
                y = 0.4 + step * (BEAM_Y / 14.0)
                m.add_box(MAT_STEEL, 6.4, y, z - sign * (2.4 - step * 0.32), 2.2, 0.08, 0.34)
            m.add_box(MAT_BRONZE, 6.4, BEAM_Y + 0.4, z, 3.4, 0.12, 6.7)
        m.add_box(MAT_PAINT, -5.6, BEAM_Y + 1.2, 0, 1.4, 2.2, 2.0)
        m.add_box(MAT_NEON, 0, BEAM_Y + 5.6, 0, 2.4, 0.35, 8.0)
        for z in range(-32, 33, 4):
            m.add_box(MAT_BRONZE, 3.95, BEAM_Y + 0.85, z, 0.06, 0.9, 0.06)
            m.add_box(MAT_BRONZE, -3.95, BEAM_Y + 0.85, z, 0.06, 0.9, 0.06)
            m.add_box(MAT_GLASS, 3.95, BEAM_Y + 1.15, z + 1.8, 0.04, 0.7, 3.4)
            m.add_box(MAT_GLASS, -3.95, BEAM_Y + 1.15, z + 1.8, 0.04, 0.7, 3.4)
        for z in (-24, -8, 8, 24):
            m.add_box(MAT_PAINT, 1.6, BEAM_Y + 0.7, z, 1.8, 0.12, 0.55)
            m.add_box(MAT_DARK, -2.4, BEAM_Y + 1.3, z, 0.7, 1.6, 0.45)
            m.add_box(MAT_STEEL, 0, BEAM_Y + 4.35, z, 8.8, 0.08, 0.12)
        m.add_box(MAT_TRAVERTINE, 0, BEAM_Y - 0.15, 0, 9.0, 0.25, 73.0)
    elif lod == 1:
        m.add_box(MAT_TRAVERTINE, 0, BEAM_Y + 0.2, 0, 8.2, 0.4, 72.0)
        m.add_box(MAT_STEEL, 0, BEAM_Y + 4.6, 0, 9.0, 0.2, 73.0)
        m.add_box(MAT_CONCRETE, 6.4, BEAM_Y * 0.5, 38.5, 3.0, BEAM_Y, 6.2)
        m.add_box(MAT_CONCRETE, 6.4, BEAM_Y * 0.5, -38.5, 3.0, BEAM_Y, 6.2)
    else:
        m.add_box(MAT_CONCRETE, 0, BEAM_Y + 2.2, 0, 9.0, 4.6, 74.0)
    return m


def kit_train(lod: int) -> MeshBuf:
    m = MeshBuf()
    # Four-car consist along Z.
    cars = 4 if lod < 2 else 1
    length = 16.2 if lod < 2 else 64.0
    for i in range(cars):
        z = (i - (cars - 1) * 0.5) * 16.6
        if lod == 0:
            m.add_box(MAT_PAINT, 0, 1.55, z, 2.7, 2.5, length)
            m.add_box(MAT_GOLD, 0, 2.55, z, 2.55, 0.55, length * 0.92)
            m.add_box(MAT_GLASS, 1.38, 1.85, z, 0.06, 1.15, length * 0.78)
            m.add_box(MAT_GLASS, -1.38, 1.85, z, 0.06, 1.15, length * 0.78)
            m.add_box(MAT_DARK, 0, 0.35, z, 2.2, 0.45, length * 0.9)
            m.add_box(MAT_NEON, 0, 2.95, z, 1.4, 0.12, 3.2)
            for dz in (-5.5, 0, 5.5):
                m.add_box(MAT_STEEL, 1.40, 1.2, z + dz, 0.08, 2.0, 1.1)
        elif lod == 1:
            m.add_box(MAT_PAINT, 0, 1.55, z, 2.7, 2.6, length)
            m.add_box(MAT_GLASS, 0, 2.2, z, 2.5, 0.9, length * 0.8)
        else:
            m.add_box(MAT_PAINT, 0, 1.6, 0, 2.7, 2.6, length)
    return m


def kit_loop(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_box(MAT_TRAVERTINE, 0, 0.08, 0, 14.0, 0.16, 18.0)
        m.add_box(MAT_CONCRETE, 0, -1.4, 4.5, 6.4, 2.8, 8.0)
        m.add_box(MAT_DARK, 0, -1.2, 4.5, 5.6, 2.4, 7.2)
        m.add_box(MAT_STUCCO, 0, 3.3, -2.2, 12.4, 0.28, 10.5)
        m.add_box(MAT_STEEL, 0, 3.55, -2.2, 12.8, 0.16, 10.9)
        for x in (-5.4, 5.4):
            m.add_cylinder(MAT_STEEL, x, 0.16, -6.4, 0.14, 3.2, 8)
            m.add_cylinder(MAT_STEEL, x, 0.16, 2.0, 0.14, 3.2, 8)
        m.add_box(MAT_GLASS, 0, 1.7, -7.3, 11.6, 3.0, 0.08)
        m.add_box(MAT_GLASS, -6.1, 1.7, -2.2, 0.08, 3.0, 10.0)
        m.add_box(MAT_GLASS, 6.1, 1.7, -2.2, 0.08, 3.0, 10.0)
        m.add_box(MAT_BRONZE, 0, 3.85, -7.4, 4.8, 0.7, 0.18)
        m.add_box(MAT_NEON, 0, 3.85, -7.52, 4.2, 0.28, 0.06)
        for x in (-4.5, -1.5, 1.5, 4.5):
            m.add_cylinder(MAT_PAINT, x, 0.16, -8.4, 0.12, 0.9, 8)
        m.add_box(MAT_DECK, 0, 0.18, -2.0, 4.2, 0.04, 8.0)
        for i in range(8):
            m.add_box(MAT_STEEL, 0, -0.15 - i * 0.28, 1.2 + i * 0.7, 5.2, 0.08, 0.55)
        m.add_box(MAT_TRAVERTINE, -5.8, 0.35, -2.0, 0.35, 0.7, 8.0)
        m.add_box(MAT_TRAVERTINE, 5.8, 0.35, -2.0, 0.35, 0.7, 8.0)
        m.add_box(MAT_PAINT, 4.6, 1.1, -6.6, 1.2, 1.8, 0.4)
        m.add_cylinder(MAT_BRONZE, -4.8, 0.16, -6.8, 0.18, 1.2, 8)
    elif lod == 1:
        m.add_box(MAT_CONCRETE, 0, 0.1, 0, 13.5, 0.2, 17.5)
        m.add_box(MAT_STUCCO, 0, 3.3, -2.0, 12.0, 0.3, 10.0)
        m.add_box(MAT_CONCRETE, 0, -1.3, 4.4, 6.2, 2.6, 7.6)
    else:
        m.add_box(MAT_CONCRETE, 0, 1.6, 0, 13.0, 3.4, 17.0)
    return m


def kit_bridge(lod: int) -> MeshBuf:
    m = MeshBuf()
    span = 28.0
    deck_y = CLEARANCE_M + 0.45
    if lod == 0:
        m.add_box(MAT_STEEL, 0, deck_y - 0.35, 0, 4.6, 0.7, span)
        m.add_box(MAT_DECK, 0, deck_y + 0.08, 0, 4.2, 0.16, span - 0.4)
        m.add_box(MAT_TRAVERTINE, 0, deck_y + 0.18, 0, 3.8, 0.05, span - 0.8)
        for z in [i * 2.0 - span * 0.5 + 1.0 for i in range(14)]:
            m.add_box(MAT_STEEL, 2.15, deck_y + 0.7, z, 0.08, 1.15, 0.08)
            m.add_box(MAT_STEEL, -2.15, deck_y + 0.7, z, 0.08, 1.15, 0.08)
        m.add_box(MAT_GLASS, 2.15, deck_y + 0.85, 0, 0.05, 0.95, span - 0.6)
        m.add_box(MAT_GLASS, -2.15, deck_y + 0.85, 0, 0.05, 0.95, span - 0.6)
        m.add_box(MAT_BRONZE, 2.15, deck_y + 1.35, 0, 0.08, 0.08, span)
        m.add_box(MAT_BRONZE, -2.15, deck_y + 1.35, 0, 0.08, 0.08, span)
        m.add_box(MAT_STEEL, 0, deck_y + 2.55, 0, 4.8, 0.12, span - 1.0)
        m.add_box(MAT_GOLD, 0, deck_y + 2.42, 0, 4.4, 0.06, span - 1.4)
        for z in (-10, 0, 10):
            m.add_cylinder(MAT_STEEL, 2.0, deck_y + 0.2, z, 0.09, 2.3, 8)
            m.add_cylinder(MAT_STEEL, -2.0, deck_y + 0.2, z, 0.09, 2.3, 8)
        m.add_box(MAT_NEON, 0, deck_y + 2.7, 0, 1.6, 0.18, 4.0)
        for z in [i * 1.0 - span * 0.5 + 0.5 for i in range(28)]:
            m.add_box(MAT_STEEL, 2.15, deck_y + 0.55, z, 0.04, 0.85, 0.04)
            m.add_box(MAT_STEEL, -2.15, deck_y + 0.55, z, 0.04, 0.85, 0.04)
        m.add_box(MAT_CONCRETE, 0, deck_y - 0.85, 0, 1.2, 0.35, span)
        m.add_box(MAT_BRONZE, 0, deck_y + 0.22, 1.7, 0.08, 0.08, span - 1.0)
        m.add_box(MAT_BRONZE, 0, deck_y + 0.22, -1.7, 0.08, 0.08, span - 1.0)
    elif lod == 1:
        m.add_box(MAT_STEEL, 0, deck_y - 0.3, 0, 4.5, 0.65, span)
        m.add_box(MAT_DECK, 0, deck_y + 0.1, 0, 4.1, 0.18, span)
        m.add_box(MAT_GLASS, 2.1, deck_y + 0.8, 0, 0.06, 1.0, span)
        m.add_box(MAT_GLASS, -2.1, deck_y + 0.8, 0, 0.06, 1.0, span)
    else:
        m.add_box(MAT_STEEL, 0, deck_y, 0, 4.6, 1.2, span)
    return m


def kit_bridge_tower(lod: int) -> MeshBuf:
    m = MeshBuf()
    h = CLEARANCE_M + 0.5
    if lod == 0:
        m.add_box(MAT_CONCRETE, 0, h * 0.5, 0, 5.4, h, 6.2)
        m.add_box(MAT_STUCCO, 0, h * 0.55, 0, 5.0, h * 0.85, 5.8)
        m.add_box(MAT_GLASS, 2.55, h * 0.55, 0, 0.08, h * 0.7, 4.6)
        m.add_box(MAT_TRAVERTINE, 0, 0.12, 0, 6.2, 0.24, 7.0)
        for step in range(16):
            y = 0.25 + step * (h / 16.0)
            m.add_box(MAT_STEEL, 0, y, -2.4 + step * 0.28, 2.4, 0.08, 0.32)
        m.add_box(MAT_BRONZE, 0, h + 0.15, 0, 5.6, 0.14, 6.4)
        m.add_box(MAT_NEON, 0, h + 0.55, 2.9, 2.2, 0.4, 0.1)
        m.add_cylinder(MAT_STEEL, 2.2, 0.2, 2.6, 0.18, h, 8)
    elif lod == 1:
        m.add_box(MAT_CONCRETE, 0, h * 0.5, 0, 5.2, h, 6.0)
        m.add_box(MAT_STUCCO, 0, h * 0.5, 0, 4.8, h * 0.8, 5.6)
    else:
        m.add_box(MAT_CONCRETE, 0, h * 0.5, 0, 5.2, h, 6.0)
    return m


def kit_deuce(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod == 0:
        m.add_box(MAT_TRAVERTINE, 0, 0.08, 0, 4.6, 0.16, 2.2)
        m.add_box(MAT_STEEL, 0, 2.55, 0, 4.8, 0.12, 2.4)
        m.add_box(MAT_GOLD, 0, 2.42, 0, 4.5, 0.06, 2.15)
        for x in (-2.1, 2.1):
            m.add_cylinder(MAT_STEEL, x, 0.16, -0.95, 0.07, 2.4, 8)
            m.add_cylinder(MAT_STEEL, x, 0.16, 0.95, 0.07, 2.4, 8)
        m.add_box(MAT_GLASS, 0, 1.35, -1.05, 4.2, 2.1, 0.05)
        m.add_box(MAT_GLASS, -2.25, 1.35, 0, 0.05, 2.1, 1.9)
        m.add_box(MAT_GLASS, 2.25, 1.35, 0, 0.05, 2.1, 1.9)
        m.add_box(MAT_PAINT, 0, 0.55, 0.55, 2.4, 0.12, 0.55)
        m.add_box(MAT_BRONZE, 0, 0.95, 0.55, 2.4, 0.7, 0.08)
        m.add_box(MAT_NEON, 0, 2.85, 0, 1.8, 0.35, 0.12)
        m.add_box(MAT_DARK, 1.9, 0.7, 0.7, 0.45, 1.1, 0.45)
        m.add_box(MAT_STEEL, -1.9, 1.3, 0.85, 0.08, 2.2, 0.08)
        m.add_box(MAT_NEON, -1.9, 2.35, 0.85, 0.7, 0.9, 0.06)
        m.add_box(MAT_STEEL, 0, 2.62, 0, 4.9, 0.05, 2.5)
        for x in (-1.6, -0.8, 0.0, 0.8, 1.6):
            m.add_box(MAT_BRONZE, x, 2.48, 1.15, 0.04, 0.04, 0.9)
        m.add_box(MAT_GLASS, 0, 1.9, 1.08, 4.0, 0.9, 0.04)
        m.add_cylinder(MAT_PAINT, 2.0, 0.16, -0.7, 0.16, 0.85, 8)
    elif lod == 1:
        m.add_box(MAT_STEEL, 0, 2.5, 0, 4.6, 0.12, 2.3)
        m.add_box(MAT_GLASS, 0, 1.3, -1.0, 4.1, 2.0, 0.06)
        m.add_box(MAT_TRAVERTINE, 0, 0.08, 0, 4.4, 0.16, 2.1)
    else:
        m.add_box(MAT_STEEL, 0, 1.3, 0, 4.4, 2.6, 2.2)
    return m


def kit_impostor(kind: str) -> MeshBuf:
    m = MeshBuf()
    sizes = {
        "beam": (0.8, 1.6, BEAM_LEN),
        "column": (1.6, BEAM_Y, 1.6),
        "station": (9.0, 6.0, 74.0),
        "train": (2.8, 3.0, 66.0),
        "loop": (14.0, 4.0, 18.0),
        "bridge": (4.8, 3.2, 28.0),
        "tower": (5.4, CLEARANCE_M + 1.0, 6.2),
        "deuce": (4.6, 2.8, 2.3),
    }
    sx, sy, sz = sizes[kind]
    m.add_box(MAT_CONCRETE, 0, sy * 0.5, 0, sx, sy, sz)
    return m


KITS = {
    "beam": kit_beam,
    "column": kit_column,
    "station": kit_station,
    "train": kit_train,
    "loop": kit_loop,
    "bridge": kit_bridge,
    "tower": kit_bridge_tower,
    "deuce": kit_deuce,
}

PREFAB_NAMES = {
    "beam": "VT_MonorailBeam",
    "column": "VT_MonorailColumn",
    "station": "VT_MonorailStation",
    "train": "VT_MonorailTrain",
    "loop": "VT_LoopPortal",
    "bridge": "VT_PedBridgeSpan",
    "tower": "VT_PedBridgeTower",
    "deuce": "VT_DeuceShelter",
}

COLLIDERS = {
    "beam": [((0, 0.15, 0), (0.9, 1.7, BEAM_LEN))],
    "column": [((0, 0.35, 0), (2.4, 0.7, 2.4)), ((0, BEAM_Y * 0.5, 0), (1.5, BEAM_Y - 0.8, 1.5))],
    "station": [
        ((0, BEAM_Y + 0.2, 0), (8.4, 0.4, 72.0)),
        ((6.4, BEAM_Y * 0.5, 38.5), (3.2, BEAM_Y, 6.5)),
        ((6.4, BEAM_Y * 0.5, -38.5), (3.2, BEAM_Y, 6.5)),
    ],
    "train": [((0, 1.6, 0), (2.8, 2.8, 66.0))],
    "loop": [((0, 1.6, -2.0), (12.4, 3.2, 12.0))],
    "bridge": [((0, CLEARANCE_M + 0.5, 0), (4.4, 0.4, 28.0))],
    "tower": [((0, (CLEARANCE_M + 0.5) * 0.5, 0), (5.4, CLEARANCE_M + 0.5, 6.2))],
    "deuce": [((0, 1.3, 0), (4.6, 2.6, 2.2))],
}


def write_material(name: str, alb: str, nrm: str, msk: str, tint, metallic, smoothness, tile, blend) -> Path:
    path = MAT / f"{name}.mat"
    r, g, b = tint
    path.write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n"
        "  serializedVersion: 8\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
        f"  m_Name: {name}\n  m_Shader: {{fileID: 4800000, guid: {SHADER}, type: 3}}\n"
        "  m_Parent: {fileID: 0}\n  m_ModifiedSerializedProperties: 0\n  m_ValidKeywords: []\n"
        "  m_InvalidKeywords: []\n  m_LightmapFlags: 4\n  m_EnableInstancingVariants: 1\n"
        "  m_DoubleSidedGI: 0\n  m_CustomRenderQueue: -1\n  stringTagMap:\n    RenderType: Opaque\n"
        "  disabledShaderPasses: []\n  m_LockedProperties: \n  m_SavedProperties:\n    serializedVersion: 3\n"
        "    m_TexEnvs:\n"
        f"    - _BaseMap:\n        m_Texture: {{fileID: 2800000, guid: {TEX[alb]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        f"    - _BumpMap:\n        m_Texture: {{fileID: 2800000, guid: {TEX[nrm]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        f"    - _MaskMap:\n        m_Texture: {{fileID: 2800000, guid: {TEX[msk]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        f"    - _Cc0Albedo:\n        m_Texture: {{fileID: 2800000, guid: {TEX[alb]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        f"    - _Cc0BumpMap:\n        m_Texture: {{fileID: 2800000, guid: {TEX[nrm]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        f"    - _Cc0MaskMap:\n        m_Texture: {{fileID: 2800000, guid: {TEX[msk]}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        "    m_Ints: []\n    m_Floats:\n"
        "    - _BumpScale: 1.15\n"
        f"    - _Cc0Blend: {blend}\n    - _Cull: 2\n    - _Metallic: {metallic}\n"
        f"    - _Smoothness: {smoothness}\n    - _TileMeters: {tile}\n"
        "    m_Colors:\n"
        f"    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: 1}}\n  m_BuildTextureStacks: []\n"
    )
    write_meta(path, "mat")
    return path


def go_block(fid, name, comps, static=WALKABLE) -> str:
    cl = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
    return (
        f"--- !u!1 &{fid}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n"
        f"  m_Component:\n{cl}\n  m_Layer: 0\n  m_Name: {name}\n  m_TagString: Untagged\n"
        f"  m_Icon: {{fileID: 0}}\n  m_NavMeshLayer: 0\n  m_StaticEditorFlags: {static}\n  m_IsActive: 1"
    )


def tr_block(fid, go, children, father, pos=(0, 0, 0), yaw=0.0) -> str:
    half = math.radians(yaw) * 0.5
    qy, qw = math.sin(half), math.cos(half)
    kids = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else ""
    child_block = f"  m_Children:\n{kids}\n" if children else "  m_Children: []\n"
    return (
        f"--- !u!4 &{fid}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
        f"  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: {qy:.6f}, z: 0, w: {qw:.6f}}}\n"
        f"  m_LocalPosition: {{x: {pos[0]:.4f}, y: {pos[1]:.4f}, z: {pos[2]:.4f}}}\n"
        f"  m_LocalScale: {{x: 1, y: 1, z: 1}}\n  m_ConstrainProportionsScale: 0\n"
        f"{child_block}  m_Father: {{fileID: {father}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: {yaw:.3f}, z: 0}}"
    )


def write_prefab(kind: str, mesh_guids: list[str], mat_guids: list[list[str]], script_guid: str) -> Path:
    name = PREFAB_NAMES[kind]
    path = PREFAB / f"{name}.prefab"
    parts = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
    lod_gos = [100100, 100110, 100120, 100130]
    col_items = COLLIDERS[kind]
    box_trs = [100211 + i * 10 for i in range(len(col_items))]
    parts.append(go_block(100001, name, [100002, 100003]))
    parts.append(tr_block(100002, 100001, [100011, 100201], 0))
    parts.append(
        f"--- !u!114 &100003\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: 100001}}\n"
        f"  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}\n"
        f"  m_Name: \n  m_EditorClassIdentifier: \n  id: {kind}\n  displayName: {name}\n  lat: 0\n  lon: 0\n"
        f"  headingDeg: 0\n  heightM: 1\n  footprintM: {{x: 1, y: 1}}"
    )
    parts.append(go_block(100010, "Visual", [100011, 100012]))
    parts.append(tr_block(100011, 100010, [100101, 100111, 100121, 100131], 100002))
    parts.append(
        "--- !u!205 &100012\nLODGroup:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 100010}\n"
        "  serializedVersion: 2\n  m_LocalReferencePoint: {x: 0, y: 0, z: 0}\n  m_Size: 24\n  m_FadeMode: 1\n"
        "  m_AnimateCrossFading: 1\n  m_LastLODIsBillboard: 0\n  m_LODs:\n"
        "  - screenRelativeHeight: 0.28\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {fileID: 100103}\n"
        "  - screenRelativeHeight: 0.1\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {fileID: 100113}\n"
        "  - screenRelativeHeight: 0.04\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {fileID: 100123}\n"
        "  - screenRelativeHeight: 0.012\n    fadeTransitionWidth: 0.15\n    renderers:\n    - renderer: {fileID: 100133}\n"
        "  m_Enabled: 1"
    )
    for i, lod_name in enumerate(("LOD0", "LOD1", "LOD2", "Impostor")):
        base = 100100 + i * 10
        parts.append(go_block(base, lod_name, [base + 1, base + 2, base + 3]))
        parts.append(tr_block(base + 1, base, [], 100011))
        parts.append(
            f"--- !u!33 &{base + 2}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {base}}}\n"
            f"  m_Mesh: {{fileID: 4300000, guid: {mesh_guids[i]}, type: 2}}"
        )
        mats = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in mat_guids[i])
        parts.append(
            f"--- !u!23 &{base + 3}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {base}}}\n"
            "  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n"
            "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n"
            "  m_RayTracingMode: 2\n  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
            "  m_RayTracingAccelStructBuildFlags: 1\n  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n"
            "  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n"
            f"  m_Materials:\n{mats}\n  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n"
            "  m_StaticBatchRoot: {fileID: 0}\n  m_ProbeAnchor: {fileID: 0}\n  m_LightProbeVolumeOverride: {fileID: 0}\n"
            "  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n"
            "  m_ImportantGI: 0\n  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
            "  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {fileID: 0}\n"
            "  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
            "  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {fileID: 0}"
        )
    parts.append(go_block(100200, "Collision", [100201]))
    parts.append(tr_block(100201, 100200, box_trs, 100002))
    for i, (center, size3) in enumerate(col_items):
        go = 100210 + i * 10
        tr = go + 1
        col = go + 2
        parts.append(go_block(go, "Box", [tr, col], static=0))
        parts.append(tr_block(tr, go, [], 100201, pos=center))
        parts.append(
            f"--- !u!65 &{col}\nBoxCollider:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            "  m_Material: {fileID: 0}\n  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            "  m_ExcludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n  m_LayerOverridePriority: 0\n"
            "  m_IsTrigger: 0\n  m_ProvidesContacts: 0\n  m_Enabled: 1\n  serializedVersion: 3\n"
            f"  m_Size: {{x: {size3[0]}, y: {size3[1]}, z: {size3[2]}}}\n  m_Center: {{x: 0, y: 0, z: 0}}"
        )
    path.write_text("\n".join(parts) + "\n")
    write_meta(path, "prefab")
    return path


def polyline_samples(points: list[tuple[float, float]], spacing: float):
    if len(points) < 2:
        return []
    out = []
    carry = 0.0
    for i in range(len(points) - 1):
        x0, z0 = points[i]
        x1, z1 = points[i + 1]
        dx, dz = x1 - x0, z1 - z0
        seg = math.hypot(dx, dz)
        if seg < 1e-4:
            continue
        yaw = math.degrees(math.atan2(dx, dz))
        dist = carry
        while dist <= seg:
            t = dist / seg
            out.append((x0 + dx * t, z0 + dz * t, yaw, dx / seg, dz / seg))
            dist += spacing
        carry = dist - seg
    return out


def layout_paths():
    paths = []
    ring00 = LAYOUT_ROOT / "ring00_layout.json"
    if ring00.exists():
        paths.append(ring00)
    ring01_dir = LAYOUT_ROOT / "ring01"
    if ring01_dir.exists():
        paths.extend(sorted(ring01_dir.glob("s*_layout.json")))
    elif (LAYOUT_ROOT / "ring01_layout.json").exists():
        paths.append(LAYOUT_ROOT / "ring01_layout.json")
    ring02 = LAYOUT_ROOT / "ring02"
    if ring02.exists():
        paths.extend(sorted(ring02.glob("*_layout.json")))
    return paths


def load_roads_and_stops():
    roads = []
    stops = []
    blvd = []
    seen_roads = set()
    seen_stops = set()
    for path in layout_paths():
        data = json.loads(path.read_text())
        for road in data.get("roads") or []:
            rid = road.get("id") or json.dumps(road.get("points"), sort_keys=True)
            if rid in seen_roads:
                continue
            seen_roads.add(rid)
            pts = [(p["x"], p["z"]) for p in road.get("points") or []]
            if len(pts) >= 2:
                roads.append((pts, float(road.get("width") or 8.0), road.get("name") or "", road.get("highway") or ""))
                name = road.get("name") or ""
                if "Las Vegas Boulevard" in name and "Freeway" not in name:
                    blvd.extend(pts)
        for item in data.get("dressing") or []:
            if item.get("kind") != "bus_stop":
                continue
            sid = item.get("id") or f"{item.get('x')},{item.get('z')}"
            if sid in seen_stops:
                continue
            seen_stops.add(sid)
            stops.append(item)
    return roads, stops, blvd


class RoadIndex:
    def __init__(self, roads, cell=64.0):
        self.cell = cell
        self.buckets = {}
        for pts, width, name, highway in roads:
            if highway in {"footway", "path", "steps", "pedestrian", "cycleway"}:
                continue
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                pad = width * 0.5 + ROAD_PAD + 8.0
                minx, maxx = min(ax, bx) - pad, max(ax, bx) + pad
                minz, maxz = min(az, bz) - pad, max(az, bz) + pad
                x0, x1 = int(math.floor(minx / cell)), int(math.floor(maxx / cell))
                z0, z1 = int(math.floor(minz / cell)), int(math.floor(maxz / cell))
                seg = (ax, az, bx, bz, width)
                for ix in range(x0, x1 + 1):
                    for iz in range(z0, z1 + 1):
                        self.buckets.setdefault((ix, iz), []).append(seg)

    def hits(self, x, z, radius) -> bool:
        ix, iz = int(math.floor(x / self.cell)), int(math.floor(z / self.cell))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for ax, az, bx, bz, width in self.buckets.get((ix + dx, iz + dz), ()):
                    if dist_point_seg(x, z, ax, az, bx, bz) < width * 0.5 + ROAD_PAD + radius:
                        return True
        return False


def dist_point_seg(px, pz, ax, az, bx, bz) -> float:
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-8:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def hits_road(x, z, roads, radius) -> bool:
    index = roads if isinstance(roads, RoadIndex) else RoadIndex(roads)
    return index.hits(x, z, radius)


def nudge_off_road(x, z, roads, radius, tries=28, step=1.5):
    index = roads if isinstance(roads, RoadIndex) else RoadIndex(roads)
    if not index.hits(x, z, radius):
        return x, z, True
    for i in range(1, tries + 1):
        for ang in range(0, 360, 15):
            rad = math.radians(ang)
            nx = x + math.cos(rad) * (step * i)
            nz = z + math.sin(rad) * (step * i)
            if not index.hits(nx, nz, radius):
                return nx, nz, True
    return x, z, False


def nearest_blvd(x, z, blvd):
    best = 1e9
    for px, pz in blvd:
        d = (px - x) ** 2 + (pz - z) ** 2
        if d < best:
            best = d
    return math.sqrt(best)


def heading_of(dx, dz) -> float:
    return math.degrees(math.atan2(dx, dz))


def build_placements(frame: Frame, roads, stops, blvd):
    geo = json.loads((DATA / "monorail_centerline.geojson").read_text())
    line = None
    stations = []
    for feat in geo["features"]:
        if feat["properties"].get("kind") == "line":
            line = [frame.to_world(lat, lon) for lon, lat in feat["geometry"]["coordinates"]]
        elif feat["properties"].get("kind") == "station":
            lon, lat = feat["geometry"]["coordinates"]
            stations.append((feat["id"], feat["properties"]["name"], lat, lon, feat["properties"].get("order", 0)))
    placements = []
    # Dual-track beams
    samples = polyline_samples(line, BEAM_LEN)
    for x, z, yaw, tx, tz in samples:
        rx, rz = tz, -tx
        for side, tag in ((-1, "L"), (1, "R")):
            placements.append(
                {
                    "id": f"beam_{tag}_{len(placements)}",
                    "kind": "beam",
                    "name": f"Monorail beam {tag}",
                    "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['beam']}.prefab",
                    "lat": 0,
                    "lon": 0,
                    "x": x + rx * TRACK_OFFSET * side,
                    "y": BEAM_Y,
                    "z": z + rz * TRACK_OFFSET * side,
                    "heading_deg": yaw,
                    "footprint_m": [0.9, BEAM_LEN],
                    "height_m": 1.7,
                    "elevated": True,
                    "clear_footprint_xz": [
                        {"x": -0.5, "z": -BEAM_LEN * 0.5},
                        {"x": 0.5, "z": -BEAM_LEN * 0.5},
                        {"x": 0.5, "z": BEAM_LEN * 0.5},
                        {"x": -0.5, "z": BEAM_LEN * 0.5},
                    ],
                }
            )
    # Columns
    col_samples = polyline_samples(line, COLUMN_SPACING)
    skipped = 0
    for i, (x, z, yaw, tx, tz) in enumerate(col_samples):
        nx, nz, ok = nudge_off_road(x, z, roads, 1.3)
        if not ok:
            skipped += 1
            continue
        lat = frame.lat + nz / frame.m_lat
        lon = frame.lon + nx / frame.m_lon
        placements.append(
            {
                "id": f"column_{i}",
                "kind": "column",
                "name": "Monorail column",
                "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['column']}.prefab",
                "lat": lat,
                "lon": lon,
                "x": nx,
                "y": 0.0,
                "z": nz,
                "heading_deg": yaw,
                "footprint_m": [2.4, 2.4],
                "height_m": BEAM_Y,
                "elevated": False,
                "clear_footprint_xz": [
                    {"x": -1.3, "z": -1.3},
                    {"x": 1.3, "z": -1.3},
                    {"x": 1.3, "z": 1.3},
                    {"x": -1.3, "z": 1.3},
                ],
            }
        )
    # Stations
    for sid, name, lat, lon, order in stations:
        x, z = frame.to_world(lat, lon)
        # Heading from nearest line sample
        yaw = 0.0
        best = 1e9
        for sx, sz, syaw, *_ in samples:
            d = (sx - x) ** 2 + (sz - z) ** 2
            if d < best:
                best = d
                yaw = syaw
        placements.append(
            {
                "id": f"station_{sid}",
                "kind": "station",
                "name": name,
                "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['station']}.prefab",
                "lat": lat,
                "lon": lon,
                "x": x,
                "y": 0.0,
                "z": z,
                "heading_deg": yaw,
                "footprint_m": [12.0, 78.0],
                "height_m": BEAM_Y + 6.0,
                "elevated": True,
                "order": order,
                "clear_footprint_xz": [
                    {"x": -6.5, "z": -40.0},
                    {"x": 8.5, "z": -40.0},
                    {"x": 8.5, "z": 40.0},
                    {"x": -6.5, "z": 40.0},
                ],
            }
        )
    # Two trains
    if samples:
        for idx, sample in enumerate((samples[len(samples) // 3], samples[(2 * len(samples)) // 3])):
            x, z, yaw, tx, tz = sample
            rx, rz = tz, -tx
            placements.append(
                {
                    "id": f"train_{idx}",
                    "kind": "train",
                    "name": "Monorail train",
                    "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['train']}.prefab",
                    "lat": frame.lat + z / frame.m_lat,
                    "lon": frame.lon + x / frame.m_lon,
                    "x": x + rx * TRACK_OFFSET,
                    "y": BEAM_Y + 0.95,
                    "z": z + rz * TRACK_OFFSET,
                    "heading_deg": yaw,
                    "footprint_m": [2.8, 66.0],
                    "height_m": 3.0,
                    "elevated": True,
                    "clear_footprint_xz": [
                        {"x": -1.5, "z": -33},
                        {"x": 1.5, "z": -33},
                        {"x": 1.5, "z": 33},
                        {"x": -1.5, "z": 33},
                    ],
                }
            )
    # Loop portals
    for sid, name, lat, lon, heading in LOOP_STATIONS:
        x, z = frame.to_world(lat, lon)
        nx, nz, ok = nudge_off_road(x, z, roads, 7.0, tries=36, step=1.6)
        if not ok:
            continue
        placements.append(
            {
                "id": f"loop_{sid}",
                "kind": "loop",
                "name": name,
                "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['loop']}.prefab",
                "lat": lat,
                "lon": lon,
                "x": nx,
                "y": 0.0,
                "z": nz,
                "heading_deg": heading,
                "footprint_m": [14.0, 18.0],
                "height_m": 4.2,
                "elevated": False,
                "nudged": (nx, nz) != (x, z),
                "clear_footprint_xz": [
                    {"x": -7.2, "z": -9.2},
                    {"x": 7.2, "z": -9.2},
                    {"x": 7.2, "z": 9.2},
                    {"x": -7.2, "z": 9.2},
                ],
            }
        )
    # Ped bridges
    for cid, name, lat, lon, boxed in PED_CROSSINGS:
        x, z = frame.to_world(lat, lon)
        spans = [
            (0.0, 18.0, 0.0),
            (0.0, -18.0, 180.0),
            (18.0, 0.0, 90.0),
            (-18.0, 0.0, 270.0),
        ]
        if not boxed:
            spans = [(0.0, 16.0, 0.0), (0.0, -16.0, 180.0)]
        for i, (dx, dz, yaw) in enumerate(spans):
            placements.append(
                {
                    "id": f"bridge_{cid}_{i}",
                    "kind": "bridge",
                    "name": f"{name} span {i+1}",
                    "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['bridge']}.prefab",
                    "lat": lat,
                    "lon": lon,
                    "x": x + dx,
                    "y": 0.0,
                    "z": z + dz,
                    "heading_deg": yaw,
                    "footprint_m": [4.8, 28.0],
                    "height_m": CLEARANCE_M + 3.0,
                    "elevated": True,
                    "clear_footprint_xz": [
                        {"x": -2.5, "z": -14},
                        {"x": 2.5, "z": -14},
                        {"x": 2.5, "z": 14},
                        {"x": -2.5, "z": 14},
                    ],
                }
            )
        corners = [(22, 22), (22, -22), (-22, 22), (-22, -22)] if boxed else [(20, 16), (-20, -16)]
        for i, (dx, dz) in enumerate(corners):
            tx, tz, ok = nudge_off_road(x + dx, z + dz, roads, 3.2, tries=30, step=1.4)
            if not ok:
                continue
            placements.append(
                {
                    "id": f"tower_{cid}_{i}",
                    "kind": "tower",
                    "name": f"{name} access {i+1}",
                    "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['tower']}.prefab",
                    "lat": frame.lat + tz / frame.m_lat,
                    "lon": frame.lon + tx / frame.m_lon,
                    "x": tx,
                    "y": 0.0,
                    "z": tz,
                    "heading_deg": heading_of(dx, dz),
                    "footprint_m": [6.2, 7.0],
                    "height_m": CLEARANCE_M + 1.2,
                    "elevated": False,
                    "clear_footprint_xz": [
                        {"x": -3.2, "z": -3.6},
                        {"x": 3.2, "z": -3.6},
                        {"x": 3.2, "z": 3.6},
                        {"x": -3.2, "z": 3.6},
                    ],
                }
            )
    # Deuce stops: OSM bus_stop dressing near Las Vegas Boulevard on the Strip.
    deuce = []
    for item in stops:
        x, z = float(item["x"]), float(item["z"])
        if nearest_blvd(x, z, blvd) > 42.0:
            continue
        if z > -2800 or z < -9200:
            continue
        nx, nz, ok = nudge_off_road(x, z, roads, 1.15, tries=20, step=1.1)
        if not ok:
            continue
        deuce.append((item, nx, nz))
    # Dedup within 18 m
    kept = []
    for item, x, z in deuce:
        if any((x - kx) ** 2 + (z - kz) ** 2 < 18 ** 2 for _, kx, kz in kept):
            continue
        kept.append((item, x, z))
    for item, x, z in kept:
        lat = frame.lat + z / frame.m_lat
        lon = frame.lon + x / frame.m_lon
        placements.append(
            {
                "id": f"deuce_{item.get('id', len(placements))}",
                "kind": "deuce",
                "name": item.get("name") or "Deuce stop",
                "prefab": f"Assets/_Project/City/Vegas/Transit/Prefabs/{PREFAB_NAMES['deuce']}.prefab",
                "lat": lat,
                "lon": lon,
                "x": x,
                "y": 0.0,
                "z": z,
                "heading_deg": float(item.get("yawDeg") or 0.0),
                "footprint_m": [4.6, 2.2],
                "height_m": 2.9,
                "elevated": False,
                "clear_footprint_xz": [
                    {"x": -2.4, "z": -1.2},
                    {"x": 2.4, "z": -1.2},
                    {"x": 2.4, "z": 1.2},
                    {"x": -2.4, "z": 1.2},
                ],
            }
        )
    return placements, skipped, len(kept)


def write_scene(placements, mesh_lookup, mat_guids_by_kind) -> Path:
    path = SCENE / "Vegas_Transit.unity"
    parts = [
        "%YAML 1.1",
        "%TAG !u! tag:unity3d.com,2011:",
        "--- !u!29 &1\nOcclusionCullingSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n"
        "  m_OcclusionBakeSettings:\n    smallestOccluder: 5\n    smallestHole: 0.25\n    backfaceThreshold: 100\n"
        "  m_SceneGUID: 00000000000000000000000000000000\n  m_OcclusionCullingData: {fileID: 0}",
        "--- !u!104 &2\nRenderSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 10\n  m_Fog: 0\n"
        "  m_FogColor: {r: 0.5, g: 0.5, b: 0.5, a: 1}\n  m_FogMode: 3\n  m_FogDensity: 0.01\n"
        "  m_LinearFogStart: 0\n  m_LinearFogEnd: 300\n  m_AmbientSkyColor: {r: 0.55, g: 0.58, b: 0.62, a: 1}\n"
        "  m_AmbientEquatorColor: {r: 0.42, g: 0.42, b: 0.4, a: 1}\n  m_AmbientGroundColor: {r: 0.22, g: 0.21, b: 0.19, a: 1}\n"
        "  m_AmbientIntensity: 1\n  m_AmbientMode: 1\n  m_SubtractiveShadowColor: {r: 0.42, g: 0.478, b: 0.627, a: 1}\n"
        "  m_SkyboxMaterial: {fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}\n"
        "  m_HaloStrength: 0.5\n  m_FlareStrength: 3\n  m_FlareFadeSpeed: 3\n  m_HaloTexture: {fileID: 0}\n"
        "  m_SpotCookie: {fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_DefaultReflectionMode: 0\n  m_DefaultReflectionResolution: 128\n  m_ReflectionBounces: 1\n"
        "  m_ReflectionIntensity: 1\n  m_CustomReflection: {fileID: 0}\n  m_Sun: {fileID: 0}\n"
        "  m_UseRadianceAmbientProbe: 0",
        "--- !u!157 &3\nLightmapSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 12\n  m_GIWorkflowMode: 1\n"
        "  m_GISettings:\n    serializedVersion: 2\n    m_BounceScale: 1\n    m_IndirectOutputScale: 1\n"
        "    m_AlbedoBoost: 1\n    m_EnvironmentLightingMode: 0\n    m_EnableBakedLightmaps: 0\n    m_EnableRealtimeLightmaps: 0\n"
        "  m_LightmapEditorSettings:\n    serializedVersion: 12\n    m_Resolution: 2\n    m_BakeResolution: 40\n"
        "    m_AtlasSize: 1024\n    m_AO: 0\n    m_AOMaxDistance: 1\n    m_CompAOExponent: 1\n    m_CompAOExponentDirect: 0\n"
        "    m_ExtractAmbientOcclusion: 0\n    m_Padding: 2\n    m_LightmapParameters: {fileID: 0}\n    m_LightmapsBakeMode: 1\n"
        "    m_TextureCompression: 1\n    m_FinalGather: 0\n    m_FinalGatherFiltering: 1\n    m_FinalGatherRayCount: 256\n"
        "    m_ReflectionCompression: 2\n    m_MixedBakeMode: 2\n    m_BakeBackend: 1\n    m_PVRSampling: 1\n"
        "    m_PVRDirectSampleCount: 32\n    m_PVRSampleCount: 512\n    m_PVRBounces: 2\n    m_PVREnvironmentSampleCount: 256\n"
        "    m_PVREnvironmentReferencePointCount: 2048\n    m_PVRFilteringMode: 1\n    m_PVRDenoiserTypeDirect: 1\n"
        "    m_PVRDenoiserTypeIndirect: 1\n    m_PVRDenoiserTypeAO: 1\n    m_PVRFilterTypeDirect: 0\n    m_PVRFilterTypeIndirect: 0\n"
        "    m_PVRFilterTypeAO: 0\n    m_PVREnvironmentMIS: 1\n    m_PVRCulling: 1\n    m_PVRFilteringGaussRadiusDirect: 1\n"
        "    m_PVRFilteringGaussRadiusIndirect: 5\n    m_PVRFilteringGaussRadiusAO: 2\n    m_PVRFilteringAtrousPositionSigmaDirect: 0.5\n"
        "    m_PVRFilteringAtrousPositionSigmaIndirect: 2\n    m_PVRFilteringAtrousPositionSigmaAO: 1\n    m_ExportTrainingData: 0\n"
        "    m_TrainingDataDestination: TrainingData\n    m_LightProbeSampleCountMultiplier: 4\n  m_LightingDataAsset: {fileID: 0}\n"
        "  m_LightingSettings: {fileID: 0}",
        "--- !u!196 &4\nNavMeshSettings:\n  serializedVersion: 2\n  m_ObjectHideFlags: 0\n  m_BuildSettings:\n"
        "    serializedVersion: 3\n    agentTypeID: 0\n    agentRadius: 0.5\n    agentHeight: 2\n    agentSlope: 45\n"
        "    agentClimb: 0.4\n    ledgeDropHeight: 0\n    maxJumpAcrossDistance: 0\n    minRegionArea: 2\n"
        "    manualCellSize: 0\n    cellSize: 0.16666667\n    manualTileSize: 0\n    tileSize: 256\n    buildHeightMesh: 0\n"
        "    maxJobWorkers: 0\n    preserveTilesOutsideBounds: 0\n    debug:\n      m_Flags: 0\n  m_NavMeshData: {fileID: 0}",
    ]
    root_go, root_tr = 100000, 100001
    child_trs = []
    fid = 200000
    body = []
    for rec in placements:
        go, tr, mf, mr = fid, fid + 1, fid + 2, fid + 3
        fid += 10
        child_trs.append(tr)
        kind = rec["kind"]
        mesh_guid = mesh_lookup[kind][0]
        mats = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in mat_guids_by_kind[kind][0])
        body.append(go_block(go, rec["id"], [tr, mf, mr]))
        body.append(tr_block(tr, go, [], root_tr, pos=(rec["x"], rec["y"], rec["z"]), yaw=rec["heading_deg"]))
        body.append(
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 2}}"
        )
        body.append(
            f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            "  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n"
            "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n"
            "  m_RayTracingMode: 2\n  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
            "  m_RayTracingAccelStructBuildFlags: 1\n  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n"
            "  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n"
            f"  m_Materials:\n{mats}\n  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n"
            "  m_StaticBatchRoot: {fileID: 0}\n  m_ProbeAnchor: {fileID: 0}\n  m_LightProbeVolumeOverride: {fileID: 0}\n"
            "  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n"
            "  m_ImportantGI: 0\n  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
            "  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {fileID: 0}\n"
            "  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
            "  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {fileID: 0}"
        )
    parts.append(go_block(root_go, "Vegas_Transit", [root_tr]))
    parts.append(tr_block(root_tr, root_go, child_trs, 0))
    parts.extend(body)
    path.write_text("\n".join(parts) + "\n")
    write_meta(path, "scene")
    return path


def main() -> int:
    for folder in (MESH, MAT, PREFAB, SCENE, DATA, TRANSIT / "Previews", TRANSIT / "Docs"):
        folder.mkdir(parents=True, exist_ok=True)
        write_meta_folder(folder)

    frame = resolve_frame()
    print(f"georef source={frame.source} origin={frame.lat},{frame.lon} path={frame.path}")

    mat_guids = []
    for spec in MATS:
        path = write_material(*spec)
        mat_guids.append(guid_for(path))

    mesh_lookup = {}
    mat_guids_by_kind = {}
    tri_report = {}
    for kind, builder in KITS.items():
        mesh_lookup[kind] = []
        mat_guids_by_kind[kind] = []
        lod_tris = []
        for lod, suffix in enumerate(("LOD0", "LOD1", "LOD2")):
            buf = builder(lod)
            obj = MESH / f"{kind}_{suffix}.obj"
            asset = MESH / f"{kind}_{suffix}.asset"
            buf.write_obj(obj)
            buf.write_asset(asset)
            write_meta(obj, "obj")
            write_meta(asset, "mesh")
            mesh_lookup[kind].append(guid_for(asset))
            used = [mat_guids[i] for i in buf.used_materials()]
            mat_guids_by_kind[kind].append(used)
            lod_tris.append(buf.tris)
        imp = kit_impostor(kind)
        obj = MESH / f"{kind}_Impostor.obj"
        asset = MESH / f"{kind}_Impostor.asset"
        imp.write_obj(obj)
        imp.write_asset(asset)
        write_meta(obj, "obj")
        write_meta(asset, "mesh")
        mesh_lookup[kind].append(guid_for(asset))
        mat_guids_by_kind[kind].append([mat_guids[i] for i in imp.used_materials()])
        lod_tris.append(imp.tris)
        tri_report[kind] = lod_tris
        print(f"kit {kind} tris {lod_tris}")

    script = TRANSIT / "Runtime" / "VegasTransitMarker.cs"
    script_guid = guid_for(script) if script.exists() else "0" * 32
    if script.exists():
        write_meta(script, "script")
        script_guid = guid_for(script)

    for kind in KITS:
        write_prefab(kind, mesh_lookup[kind], mat_guids_by_kind[kind], script_guid)

    roads, stops, blvd = load_roads_and_stops()
    print(f"roads {len(roads)} stops {len(stops)} blvd_pts {len(blvd)}")
    placements, skipped_cols, deuce_n = build_placements(frame, RoadIndex(roads), stops, blvd)
    write_scene(placements, mesh_lookup, mat_guids_by_kind)

    counts = {}
    for rec in placements:
        counts[rec["kind"]] = counts.get(rec["kind"], 0) + 1

    manifest = {
        "format": "gabagool.vegas.transit.v1",
        "version": 1,
        "georef": {
            "source": frame.source,
            "path": frame.path,
            "originLat": frame.lat,
            "originLon": frame.lon,
            "axis_x": "east",
            "axis_z": "north",
            "meters_per_unit": 1.0,
            "projection": "equirectangular",
            "heading_convention": "heading_deg is Unity yaw and compass heading of local +Z (0=north, 90=east)",
        },
        "counts": counts,
        "skippedColumns": skipped_cols,
        "items": placements,
        "lodTris": tri_report,
        "notes": "Elevated monorail and ped-bridge decks keep 5.2 m road clearance. Ground pieces are nudged off road polygons. Freeway decks are owned by bot-12.",
    }
    man_path = DATA / "vegas_transit_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n")
    write_meta(man_path, "text")
    geo_meta = DATA / "monorail_centerline.geojson"
    write_meta(geo_meta, "text")
    used = {
        "originLat": frame.lat,
        "originLon": frame.lon,
        "source": frame.source,
        "path": frame.path,
        "m_lat": frame.m_lat,
        "m_lon": frame.m_lon,
    }
    used_path = DATA / "georef_used.json"
    used_path.write_text(json.dumps(used, indent=2) + "\n")
    write_meta(used_path, "text")
    print("counts", counts, "deuce", deuce_n, "skipped_columns", skipped_cols)
    print("wrote", man_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
