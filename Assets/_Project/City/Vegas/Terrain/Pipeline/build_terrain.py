#!/usr/bin/env python3
"""Build the Las Vegas valley terrain, washes, backdrop, PBR materials, and sky.

Reads USGS 3DEP from /tmp/vegas-dem, OSM washes from /tmp/vegas-osm, and CC0
maps from /tmp/vegas-tex and /tmp/vegas-hdri. Writes only under:
  Assets/_Project/City/Vegas/Terrain/
  Assets/_Project/City/Data/vegas/terrain/
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from georef import LocalFrame, load_georef  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]
TERRAIN = ROOT / "Assets/_Project/City/Vegas/Terrain"
DATA = ROOT / "Assets/_Project/City/Data/vegas/terrain"
DEM_DIR = Path("/tmp/vegas-dem")
TEX_DIR = Path("/tmp/vegas-tex")
HDRI_DIR = Path("/tmp/vegas-hdri")
OSM_WASHES = Path("/tmp/vegas-osm/washes.json")

SPACING = 32.0
TILE = 4096.0
COVER = {"west": -115.80, "east": -114.88, "south": 35.88, "north": 36.48}
FLATTEN = {"minX": -4600.0, "maxX": 2500.0, "minZ": -11150.0, "maxZ": 2700.0}
FLATTEN_BLEND = 700.0
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"
PANORAMIC_SHADER = "a82a7115119d4ab4a555e5b93d798e5b"

BACKDROPS = [
    {"id": "spring_mountains", "name": "Spring Mountains", "lat": 36.2716, "lon": -115.6953, "radius": 18000.0},
    {"id": "red_rock", "name": "Red Rock Canyon", "lat": 36.1356, "lon": -115.4272, "radius": 9000.0},
    {"id": "sunrise_mountain", "name": "Sunrise Mountain", "lat": 36.1660, "lon": -114.9780, "radius": 7000.0},
    {"id": "frenchman_mountain", "name": "Frenchman Mountain", "lat": 36.1900, "lon": -114.9800, "radius": 8000.0},
]


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-vegas-terrain:{path}".encode()).hexdigest()


def ensure_folder(rel: str) -> None:
    path = ROOT / rel
    path.mkdir(parents=True, exist_ok=True)
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        meta.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def write_meta_text(rel: str, body: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(f"fileFormatVersion: 2\nguid: {guid}\n{body}")
    return guid


def write_default_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "TextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_cs_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "MonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n"
        "  executionOrder: 0\n  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_shader_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "ShaderImporter:\n  externalObjects: {}\n  defaultTextures: []\n  nonModifiableTextures: []\n"
        "  ignoreFastBuildMode: 0\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_native_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "NativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 2100000\n  userData: \n"
        "  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_scene_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "DefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_bytes_meta(rel: str) -> str:
    return write_meta_text(
        rel,
        "TextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
    )


def write_obj_meta(rel: str, readable: int = 0) -> str:
    return write_meta_text(
        rel,
        f"""ModelImporter:
  serializedVersion: 22200
  internalIDToNameTable: []
  externalObjects: {{}}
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
    animationRetargetingWarnings: []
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
    isReadable: {readable}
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
    fileIdsGeneration: 2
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
  lastHumanDescriptionAvatarSource: {{instanceID: 0}}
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
""",
    )


def write_texture_meta(rel: str, kind: str, max_size: int, wrap: int = 0) -> str:
    srgb = 1 if kind in {"albedo", "splat", "impostor"} else 0
    tex_type = 1 if kind == "normal" else 0
    if kind == "hdri":
        srgb = 0
        wrap = 1
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        f"""fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: {srgb}
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 1
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: {max_size}
  textureSettings:
    serializedVersion: 2
    filterMode: 2
    aniso: 8
    mipBias: 0
    wrapU: {wrap}
    wrapV: {wrap}
    wrapW: {wrap}
  nPOTScale: 1
  lightmap: 0
  compressionQuality: 50
  spriteMode: 0
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: {1 if kind == "impostor" else 0}
  spriteTessellationDetail: -1
  textureType: {tex_type}
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  ignorePngGamma: 0
  applyGammaDecoding: 0
  swizzle: 50462976
  cookieLightType: 0
  platformSettings:
  - serializedVersion: 4
    buildTarget: DefaultTexturePlatform
    maxTextureSize: {max_size}
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    physicsShape: []
    bones: []
    spriteID: 
    internalID: 0
    vertices: []
    indices: 
    edges: []
    weights: []
    secondaryTextures: []
    nameFileIdTable: {{}}
  mipmapLimitGroupName: 
  pSDRemoveMatte: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    )
    return guid


class DemMosaic:
    def __init__(self) -> None:
        self.tiles = []
        for path in sorted(DEM_DIR.glob("USGS_1_n*.tif")):
            with tifffile.TiffFile(path) as tif:
                page = tif.pages[0]
                sx, sy, _ = page.tags["ModelPixelScaleTag"].value
                _, _, _, lon0, lat0, _ = page.tags["ModelTiepointTag"].value
                arr = page.asarray().astype(np.float32)
                nodata = float(page.tags["GDAL_NODATA"].value) if "GDAL_NODATA" in page.tags else -999999.0
                arr = np.where(arr <= nodata + 1.0, np.nan, arr)
                self.tiles.append(
                    {
                        "path": path,
                        "data": arr,
                        "sx": float(sx),
                        "sy": float(sy),
                        "lon0": float(lon0),
                        "lat0": float(lat0),
                    }
                )
        if not self.tiles:
            raise RuntimeError("no USGS 3DEP tiles in /tmp/vegas-dem")

    def sample(self, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        out = np.full(lat.shape, np.nan, dtype=np.float32)
        for tile in self.tiles:
            data = tile["data"]
            h, w = data.shape
            col = (lon - tile["lon0"]) / tile["sx"]
            row = (tile["lat0"] - lat) / tile["sy"]
            mask = (col >= 0) & (row >= 0) & (col < w - 1) & (row < h - 1) & np.isnan(out)
            if not np.any(mask):
                continue
            c = col[mask]
            r = row[mask]
            c0 = np.floor(c).astype(np.int32)
            r0 = np.floor(r).astype(np.int32)
            tx = (c - c0).astype(np.float32)
            tz = (r - r0).astype(np.float32)
            h00 = data[r0, c0]
            h10 = data[r0, c0 + 1]
            h01 = data[r0 + 1, c0]
            h11 = data[r0 + 1, c0 + 1]
            out[mask] = (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz
        if np.isnan(out).any():
            fill = float(np.nanmean(out))
            out = np.where(np.isnan(out), fill, out)
        return out


def flatten_weight(x: np.ndarray, z: np.ndarray) -> np.ndarray:
    dx = np.maximum(FLATTEN["minX"] - x, 0) + np.maximum(x - FLATTEN["maxX"], 0)
    dz = np.maximum(FLATTEN["minZ"] - z, 0) + np.maximum(z - FLATTEN["maxZ"], 0)
    dist = np.sqrt(dx * dx + dz * dz)
    t = np.clip(dist / FLATTEN_BLEND, 0.0, 1.0)
    return 1.0 - (t * t * (3.0 - 2.0 * t))


def rasterize_washes(frame: LocalFrame, xs: np.ndarray, zs: np.ndarray) -> np.ndarray:
    wash = np.zeros((zs.size, xs.size), dtype=np.float32)
    if not OSM_WASHES.exists():
        return wash
    payload = json.loads(OSM_WASHES.read_text())
    min_x = float(xs[0])
    min_z = float(zs[0])
    depth = {"river": 3.4, "stream": 2.2, "drain": 1.8, "canal": 2.6, "ditch": 1.2}
    width = {"river": 28.0, "stream": 16.0, "drain": 12.0, "canal": 18.0, "ditch": 8.0}
    for el in payload.get("elements", []):
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        tags = el.get("tags") or {}
        kind = tags.get("waterway", "drain")
        d = depth.get(kind, 1.6)
        w = width.get(kind, 12.0)
        pts = [frame.to_local(p["lat"], p["lon"]) for p in geom]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            length = math.hypot(x1 - x0, z1 - z0)
            steps = max(1, int(length / (SPACING * 0.5)))
            for i in range(steps + 1):
                t = i / steps
                x = x0 + (x1 - x0) * t
                z = z0 + (z1 - z0) * t
                cx = int(round((x - min_x) / SPACING))
                cz = int(round((z - min_z) / SPACING))
                rad = int(math.ceil(w / SPACING)) + 1
                for dz in range(-rad, rad + 1):
                    for dx in range(-rad, rad + 1):
                        ix = cx + dx
                        iz = cz + dz
                        if ix < 0 or iz < 0 or ix >= xs.size or iz >= zs.size:
                            continue
                        dist = math.hypot(dx * SPACING, dz * SPACING)
                        if dist > w:
                            continue
                        fall = 1.0 - dist / w
                        wash[iz, ix] = max(wash[iz, ix], d * fall * fall)
    return wash


def slope_map(heights: np.ndarray) -> np.ndarray:
    dz, dx = np.gradient(heights, SPACING, SPACING)
    return np.sqrt(dx * dx + dz * dz)


def write_obj(path: Path, verts: np.ndarray, uvs: np.ndarray, norms: np.ndarray, faces: np.ndarray) -> int:
    lines = ["# gabagool vegas terrain"]
    for v in verts:
        lines.append(f"v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}")
    for uv in uvs:
        lines.append(f"vt {uv[0]:.5f} {uv[1]:.5f}")
    for a, b, c in faces:
        lines.append(f"f {a}/{a} {b}/{b} {c}/{c}")
    path.write_text("\n".join(lines) + "\n")
    return int(faces.shape[0])


def grid_mesh(xs: np.ndarray, zs: np.ndarray, heights: np.ndarray, uv_scale: float) -> tuple:
    rows, cols = heights.shape
    xx, zz = np.meshgrid(xs, zs)
    verts = np.stack([xx, heights, zz], axis=-1).reshape(-1, 3)
    uvs = np.stack([xx / uv_scale, zz / uv_scale], axis=-1).reshape(-1, 2)
    dz, dx = np.gradient(heights, SPACING, SPACING)
    nx = -dx
    nz = -dz
    ny = np.ones_like(heights)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    norms = np.stack([nx * inv, ny * inv, nz * inv], axis=-1).reshape(-1, 3)
    faces = []
    for r in range(rows - 1):
        for c in range(cols - 1):
            i = r * cols + c + 1
            faces.append((i, i + cols, i + 1))
            faces.append((i + 1, i + cols, i + cols + 1))
    return verts, uvs, norms, np.asarray(faces, dtype=np.int32)


def downsample(heights: np.ndarray, factor: int) -> np.ndarray:
    return heights[::factor, ::factor]


def pack_mask(rough: Image.Image, ao: Image.Image, size: tuple[int, int]) -> Image.Image:
    rough_l = rough.convert("L").resize(size, Image.Resampling.LANCZOS)
    ao_l = ao.convert("L").resize(size, Image.Resampling.LANCZOS)
    metal = Image.new("L", size, 0)
    smooth = Image.eval(rough_l, lambda p: 255 - p)
    return Image.merge("RGBA", (metal, ao_l, Image.new("L", size, 0), smooth))


def save_jpg(img: Image.Image, path: Path, quality: int = 90) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, "JPEG", quality=quality, optimize=True)


def save_png(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def find_map(folder: Path, names: list[str]) -> Path | None:
    for name in names:
        p = folder / name
        if p.exists():
            return p
    return None


def pack_pbr_set(src: Path, dest_stem: str, mapping: dict[str, list[str]]) -> dict[str, str]:
    dest = TERRAIN / "Textures"
    size = (2048, 2048)
    albedo_p = find_map(src, mapping["albedo"])
    normal_p = find_map(src, mapping["normal"])
    rough_p = find_map(src, mapping["rough"])
    ao_p = find_map(src, mapping["ao"])
    height_p = find_map(src, mapping["height"])
    if not albedo_p or not normal_p or not rough_p:
        raise RuntimeError(f"missing PBR maps in {src}")
    albedo = Image.open(albedo_p).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    if dest_stem in {"Desert", "Gravel", "Wash", "Caliche"}:
        # desert dust / sun bleach grade on valley soils only
        arr = np.asarray(albedo).astype(np.float32)
        arr[..., 0] = np.clip(arr[..., 0] * 1.04 + 6.0, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] * 1.01 + 3.0, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] * 0.94, 0, 255)
        albedo = Image.fromarray(arr.astype(np.uint8), "RGB")
    normal = Image.open(normal_p).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    rough = Image.open(rough_p)
    ao = Image.open(ao_p) if ao_p else Image.new("L", size, 255)
    mask = pack_mask(rough, ao, size)
    occ = Image.merge("RGB", (Image.new("L", size, 0), ao.convert("L").resize(size, Image.Resampling.LANCZOS), Image.new("L", size, 0)))
    rels = {}
    albedo_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_stem}_Albedo.jpg"
    normal_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_stem}_Normal.jpg"
    mask_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_stem}_Mask.png"
    occ_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_stem}_Occlusion.jpg"
    save_jpg(albedo, ROOT / albedo_rel)
    save_jpg(normal, ROOT / normal_rel)
    save_png(mask, ROOT / mask_rel)
    save_jpg(occ, ROOT / occ_rel)
    rels["albedo"] = write_texture_meta(albedo_rel, "albedo", 2048)
    rels["normal"] = write_texture_meta(normal_rel, "normal", 2048)
    rels["mask"] = write_texture_meta(mask_rel, "mask", 2048)
    rels["occlusion"] = write_texture_meta(occ_rel, "occlusion", 2048)
    if height_p:
        height = Image.open(height_p).convert("L").resize(size, Image.Resampling.LANCZOS)
        height_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_stem}_Height.jpg"
        save_jpg(height, ROOT / height_rel)
        rels["height"] = write_texture_meta(height_rel, "height", 2048)
    return rels


def write_lit_material(rel: str, name: str, maps: dict[str, str], tiling: float, color=(1, 1, 1)) -> str:
    guid = guid_for(rel)
    (ROOT / rel).write_text(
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
  m_Shader: {{fileID: 4800000, guid: {URP_LIT}, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords:
  - _NORMALMAP
  - _METALLICSPECGLOSSMAP
  - _OCCLUSIONMAP
  - _PARALLAXMAP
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
        m_Texture: {{fileID: 2800000, guid: {maps["albedo"]}, type: 3}}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {maps["normal"]}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {{fileID: 2800000, guid: {maps["albedo"]}, type: 3}}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {{fileID: 2800000, guid: {maps["mask"]}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {{fileID: 2800000, guid: {maps["occlusion"]}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _ParallaxMap:
        m_Texture: {{fileID: 2800000, guid: {maps.get("height", maps["albedo"])}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _AlphaClip: 0
    - _Blend: 0
    - _BumpScale: 1.15
    - _Cull: 2
    - _Cutoff: 0.5
    - _DstBlend: 0
    - _EnvironmentReflections: 1
    - _Metallic: 0
    - _OcclusionStrength: 1
    - _Parallax: 0.02
    - _QueueOffset: 0
    - _ReceiveShadows: 1
    - _Smoothness: 0.18
    - _SpecularHighlights: 1
    - _SrcBlend: 1
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
    - _Color: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
    - _SpecColor: {{r: 0.2, g: 0.2, b: 0.2, a: 1}}
  m_BuildTextureStacks: []
"""
    )
    write_native_meta(rel)
    return guid


def write_sky_material(rel: str, name: str, hdri_guid: str, exposure: float, tint: tuple[float, float, float]) -> str:
    guid = guid_for(rel)
    (ROOT / rel).write_text(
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
  m_Shader: {{fileID: 4800000, guid: {PANORAMIC_SHADER}, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 0
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap: {{}}
  disabledShaderPasses: []
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _Tex:
        m_Texture: {{fileID: 2800000, guid: {hdri_guid}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Exposure: {exposure}
    - _Rotation: 0
    m_Colors:
    - _Tint: {{r: {tint[0]}, g: {tint[1]}, b: {tint[2]}, a: 1}}
  m_BuildTextureStacks: []
"""
    )
    write_native_meta(rel)
    return guid


def mesh_renderer_block(fid: int, go: int, mat_guid: str, shadows: int = 1) -> str:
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
  - {{fileID: 2100000, guid: {mat_guid}, type: 2}}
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
  m_AdditionalVertexStreams: {{fileID: 0}}
"""


def build_scene(tiles: list[dict], backdrops: list[dict], impostors: list[dict], mats: dict[str, str]) -> str:
    chunks = [
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n",
        """--- !u!29 &1
OcclusionCullingSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_OcclusionBakeSettings:
    smallestOccluder: 5
    smallestHole: 0.25
    backfaceThreshold: 100
  m_SceneGUID: 00000000000000000000000000000000
  m_OcclusionCullingData: {fileID: 0}
--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 10
  m_Fog: 1
  m_FogColor: {r: 0.78, g: 0.70, b: 0.58, a: 1}
  m_FogMode: 1
  m_FogDensity: 0.00018
  m_LinearFogStart: 1800
  m_LinearFogEnd: 28000
  m_AmbientSkyColor: {r: 0.42, g: 0.55, b: 0.78, a: 1}
  m_AmbientEquatorColor: {r: 0.62, g: 0.52, b: 0.42, a: 1}
  m_AmbientGroundColor: {r: 0.28, g: 0.22, b: 0.16, a: 1}
  m_AmbientIntensity: 1.08
  m_AmbientMode: 1
  m_SubtractiveShadowColor: {r: 0.42, g: 0.478, b: 0.627, a: 1}
  m_SkyboxMaterial: {fileID: 2100000, guid: %s, type: 2}
  m_HaloStrength: 0.5
  m_FlareStrength: 1
  m_FlareFadeSpeed: 3
  m_HaloTexture: {fileID: 0}
  m_SpotCookie: {fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 1
  m_CustomReflection: {fileID: 0}
  m_Sun: {fileID: 0}
  m_IndirectSpecularColor: {r: 0.18028378, g: 0.22571412, b: 0.30692285, a: 1}
  m_UseRadianceAmbientProbe: 0
"""
        % mats["sky_day"],
    ]
    next_id = 1000
    root_id = next_id
    next_id += 1
    root_tr = next_id
    next_id += 1
    child_trs = []
    objects = []

    def add_lod_object(name: str, lods: list[tuple[str, str]], mat: str, collider: bool, size: float) -> None:
        nonlocal next_id
        parent_go = next_id
        next_id += 1
        parent_tr = next_id
        next_id += 1
        lod_group = next_id
        next_id += 1
        child_trs.append(parent_tr)
        lod_children = []
        lod_renderers = []
        body = []
        for lod_name, mesh_guid in lods:
            go = next_id
            next_id += 1
            tr = next_id
            next_id += 1
            mf = next_id
            next_id += 1
            mr = next_id
            next_id += 1
            lod_children.append(tr)
            lod_renderers.append(mr)
            extra = ""
            comps = f"  - component: {{fileID: {tr}}}\n  - component: {{fileID: {mf}}}\n  - component: {{fileID: {mr}}}"
            if collider and lod_name == "LOD0":
                mc = next_id
                next_id += 1
                comps += f"\n  - component: {{fileID: {mc}}}"
                extra = f"""--- !u!64 &{mc}
MeshCollider:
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
  serializedVersion: 5
  m_Convex: 0
  m_CookingOptions: 30
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}
"""
            body.append(
                f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
{comps}
  m_Layer: 0
  m_Name: {lod_name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{tr}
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
  m_Children: []
  m_Father: {{fileID: {parent_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}
{mesh_renderer_block(mr, go, mat)}
{extra}"""
            )
        child_list = "\n".join(f"  - {{fileID: {tr}}}" for tr in lod_children)
        lod_block = "\n".join(
            f"  - screenRelativeHeight: {h}\n    fadeTransitionWidth: 0.15\n    renderers:\n    - renderer: {{fileID: {r}}}"
            for h, r in zip((0.28, 0.10, 0.02), lod_renderers)
        )
        objects.append(
            f"""--- !u!1 &{parent_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {parent_tr}}}
  - component: {{fileID: {lod_group}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{parent_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {parent_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
{child_list}
  m_Father: {{fileID: {root_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!205 &{lod_group}
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {parent_go}}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {size}
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
{lod_block}
  m_Enabled: 1
"""
            + "\n".join(body)
        )

    for tile in tiles:
        add_lod_object(tile["name"], tile["lods"], tile["material"], True, TILE)
    for item in backdrops:
        add_lod_object(item["name"], item["lods"], item["material"], False, item["size"])
    for item in impostors:
        go = next_id
        next_id += 1
        tr = next_id
        next_id += 1
        mf = next_id
        next_id += 1
        mr = next_id
        next_id += 1
        child_trs.append(tr)
        objects.append(
            f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mf}}}
  - component: {{fileID: {mr}}}
  m_Layer: 0
  m_Name: {item["name"]}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: {item["qy"]:.6f}, z: 0, w: {item["qw"]:.6f}}}
  m_LocalPosition: {{x: {item["x"]:.3f}, y: {item["y"]:.3f}, z: {item["z"]:.3f}}}
  m_LocalScale: {{x: {item["sx"]:.3f}, y: {item["sy"]:.3f}, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {root_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: {item["yaw"]:.3f}, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 10210, guid: 0000000000000000e000000000000000, type: 0}}
{mesh_renderer_block(mr, go, item["material"], 0)}
"""
        )

    children = "\n".join(f"  - {{fileID: {tr}}}" for tr in child_trs)
    chunks.append(
        f"""--- !u!1 &{root_id}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {root_tr}}}
  m_Layer: 0
  m_Name: Vegas_Terrain
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{root_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_id}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
{children}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    chunks.extend(objects)
    return "".join(chunks)


def make_impostor(heights: np.ndarray, xs: np.ndarray, zs: np.ndarray, cx: float, cz: float, radius: float, path: Path) -> tuple[float, float]:
    w, h = 512, 256
    img = np.zeros((h, w, 4), dtype=np.uint8)
    mask = (xs[None, :] - cx) ** 2 + (zs[:, None] - cz) ** 2 <= radius * radius
    local = np.where(mask, heights, np.nan)
    if np.all(np.isnan(local)):
        local = heights
    finite = local[np.isfinite(local)]
    hmin = float(np.min(finite))
    hmax = float(np.max(finite))
    # silhouette from +Z looking south: max height per x
    cols = []
    for i, x in enumerate(xs):
        col = local[:, i]
        if np.all(np.isnan(col)):
            cols.append(hmin)
        else:
            cols.append(float(np.nanmax(col)))
    cols = np.asarray(cols)
    x0 = max(0, int(np.searchsorted(xs, cx - radius)))
    x1 = min(len(xs) - 1, int(np.searchsorted(xs, cx + radius)))
    span = max(1, x1 - x0)
    for px in range(w):
        src = x0 + int(px / (w - 1) * span)
        y = cols[src]
        top = int((1.0 - (y - hmin) / max(1.0, hmax - hmin)) * (h - 8))
        top = max(0, min(h - 1, top))
        shade = 0.45 + 0.4 * ((y - hmin) / max(1.0, hmax - hmin))
        img[top:, px, 0] = int(168 * shade + 40)
        img[top:, px, 1] = int(132 * shade + 28)
        img[top:, px, 2] = int(96 * shade + 18)
        img[top:, px, 3] = 255
        if top > 0:
            img[top - 1 : top + 1, px, 3] = 180
    Image.fromarray(img, "RGBA").save(path)
    return hmax - hmin, radius * 2.0


def main() -> None:
    georef = load_georef()
    frame = LocalFrame(georef)
    for rel in [
        "Assets/_Project/City/Vegas",
        "Assets/_Project/City/Vegas/Terrain",
        "Assets/_Project/City/Vegas/Terrain/Pipeline",
        "Assets/_Project/City/Vegas/Terrain/Runtime",
        "Assets/_Project/City/Vegas/Terrain/Editor",
        "Assets/_Project/City/Vegas/Terrain/Materials",
        "Assets/_Project/City/Vegas/Terrain/Textures",
        "Assets/_Project/City/Vegas/Terrain/Meshes",
        "Assets/_Project/City/Vegas/Terrain/Meshes/Tiles",
        "Assets/_Project/City/Vegas/Terrain/Meshes/Backdrop",
        "Assets/_Project/City/Vegas/Terrain/Scenes",
        "Assets/_Project/City/Vegas/Terrain/Shaders",
        "Assets/_Project/City/Vegas/Terrain/Previews",
        "Assets/_Project/City/Vegas/Terrain/Docs",
        "Assets/_Project/City/Vegas/Terrain/Resources",
        "Assets/_Project/City/Vegas/Terrain/Resources/VegasTerrain",
        "Assets/_Project/City/Data/vegas",
        "Assets/_Project/City/Data/vegas/terrain",
    ]:
        ensure_folder(rel)

    print("sampling 3DEP", flush=True)
    dem = DemMosaic()
    min_x, min_z = frame.to_local(COVER["south"], COVER["west"])
    max_x, max_z = frame.to_local(COVER["north"], COVER["east"])
    # to_local uses lat/lon; west/south give min x/z
    xs = np.arange(min_x, max_x + SPACING * 0.5, SPACING, dtype=np.float64)
    zs = np.arange(min_z, max_z + SPACING * 0.5, SPACING, dtype=np.float64)
    xx, zz = np.meshgrid(xs, zs)
    lats = frame.origin_lat + zz / frame.m_lat
    lons = frame.origin_lon + xx / frame.m_lon
    raw = dem.sample(lats, lons)
    origin_h = float(dem.sample(np.array([[frame.origin_lat]]), np.array([[frame.origin_lon]]))[0, 0])
    heights = raw - origin_h
    weights = flatten_weight(xx, zz)
    heights = heights * (1.0 - weights)
    print("carving washes", flush=True)
    wash = rasterize_washes(frame, xs, zs)
    wash *= 1.0 - weights
    heights = heights - wash
    slopes = slope_map(heights)

    header = {
        "format": "gabagool.vegas_height_grid.v1",
        "originLat": frame.origin_lat,
        "originLon": frame.origin_lon,
        "originElevationMeters": origin_h,
        "minX": float(xs[0]),
        "minZ": float(zs[0]),
        "maxX": float(xs[-1]),
        "maxZ": float(zs[-1]),
        "spacingMeters": SPACING,
        "cols": int(xs.size),
        "rows": int(zs.size),
        "flatten": FLATTEN,
        "flattenBlendMeters": FLATTEN_BLEND,
        "sample": "SampleHeight(x,z) bilinear, Fremont local frame, Y up meters",
        "georefSource": georef["source"],
    }
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "height_grid.json").write_text(json.dumps(header, indent=2) + "\n")
    (DATA / "height_grid.f32").write_bytes(struct.pack("<" + "f" * heights.size, *heights.astype(np.float32).ravel()))
    write_default_meta("Assets/_Project/City/Data/vegas/terrain/height_grid.json")
    write_bytes_meta("Assets/_Project/City/Data/vegas/terrain/height_grid.f32")
    res_bytes = TERRAIN / "Resources/VegasTerrain/height_grid_f32.bytes"
    res_bytes.write_bytes((DATA / "height_grid.f32").read_bytes())
    write_bytes_meta("Assets/_Project/City/Vegas/Terrain/Resources/VegasTerrain/height_grid_f32.bytes")
    (TERRAIN / "Resources/VegasTerrain/height_grid_header.txt").write_text(json.dumps(header, indent=2) + "\n")
    write_default_meta("Assets/_Project/City/Vegas/Terrain/Resources/VegasTerrain/height_grid_header.txt")

    # ring offset report
    ring_samples = []
    max_abs = 0.0
    for x in range(int(FLATTEN["minX"]), int(FLATTEN["maxX"]) + 1, 256):
        for z in range(int(FLATTEN["minZ"]), int(FLATTEN["maxZ"]) + 1, 256):
            # nearest sample
            ix = int(round((x - xs[0]) / SPACING))
            iz = int(round((z - zs[0]) / SPACING))
            if 0 <= ix < xs.size and 0 <= iz < zs.size:
                y = float(heights[iz, ix])
                max_abs = max(max_abs, abs(y))
                if abs(x) < 1 and abs(z) < 1:
                    ring_samples.append({"x": x, "z": z, "y": y})
    offset_report = {
        "rings02FlattenAabb": FLATTEN,
        "maxAbsHeightInFlattenMeters": max_abs,
        "recommendedContentYOffset": 0.0,
        "note": "Rings 0-2 stay at Y=0. Terrain is flattened to the Fremont origin elevation so existing content does not need re-leveling.",
        "originElevationMeters": origin_h,
        "stripElevationMeters": float(
            dem.sample(np.array([[36.1147]]), np.array([[-115.1728]]))[0, 0]
        ),
    }
    (DATA / "ring_offset_report.json").write_text(json.dumps(offset_report, indent=2) + "\n")
    write_default_meta("Assets/_Project/City/Data/vegas/terrain/ring_offset_report.json")
    (DATA / "georef_used.json").write_text(json.dumps(georef, indent=2) + "\n")
    write_default_meta("Assets/_Project/City/Data/vegas/terrain/georef_used.json")

    print("packing PBR", flush=True)
    ph = {
        "albedo": ["{id}_diff_2k.jpg", "{id}_diff_1k.jpg"],
        "normal": ["{id}_nor_gl_2k.jpg", "{id}_nor_gl_1k.jpg"],
        "rough": ["{id}_rough_2k.jpg", "{id}_rough_1k.jpg"],
        "ao": ["{id}_ao_2k.jpg", "{id}_ao_1k.jpg"],
        "height": ["{id}_disp_2k.png", "{id}_disp_1k.png"],
    }
    acg = {
        "albedo": ["{id}_2K-JPG_Color.jpg"],
        "normal": ["{id}_2K-JPG_NormalGL.jpg"],
        "rough": ["{id}_2K-JPG_Roughness.jpg"],
        "ao": ["{id}_2K-JPG_AmbientOcclusion.jpg"],
        "height": ["{id}_2K-JPG_Displacement.jpg"],
    }

    def maps_for(folder: Path, ident: str, spec: dict) -> dict:
        return {k: [n.format(id=ident) for n in v] for k, v in spec.items()}

    sets = {
        "Desert": pack_pbr_set(TEX_DIR / "aerial_sand", "Desert", maps_for(TEX_DIR / "aerial_sand", "aerial_sand", ph)),
        "Gravel": pack_pbr_set(TEX_DIR / "gravel_floor", "Gravel", maps_for(TEX_DIR / "gravel_floor", "gravel_floor", ph)),
        "Lawn": pack_pbr_set(TEX_DIR / "leafy_grass", "Lawn", maps_for(TEX_DIR / "leafy_grass", "leafy_grass", ph)),
        "Wash": pack_pbr_set(TEX_DIR / "dirt_floor", "Wash", maps_for(TEX_DIR / "dirt_floor", "dirt_floor", ph)),
        "RedRock": pack_pbr_set(TEX_DIR / "sandstone_cracks", "RedRock", maps_for(TEX_DIR / "sandstone_cracks", "sandstone_cracks", ph)),
        "Mountain": pack_pbr_set(TEX_DIR / "rock_face_03", "Mountain", maps_for(TEX_DIR / "rock_face_03", "rock_face_03", ph)),
        "Caliche": pack_pbr_set(TEX_DIR / "Ground037", "Caliche", maps_for(TEX_DIR / "Ground037", "Ground037", acg)),
    }
    # 2K maps tiled every 2.0 m => 1024 px/m on hero ground
    mats = {}
    # Mesh UVs are world meters / 2.0, so tiling 1.0 yields 1024 px/m on 2K maps.
    mats["desert"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Desert.mat", "M_Vegas_Desert", sets["Desert"], 1.0)
    mats["gravel"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Gravel.mat", "M_Vegas_Gravel", sets["Gravel"], 1.0)
    mats["lawn"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Lawn.mat", "M_Vegas_Lawn", sets["Lawn"], 1.0)
    mats["wash"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Wash.mat", "M_Vegas_Wash", sets["Wash"], 1.0)
    mats["redrock"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_RedRock.mat", "M_Vegas_RedRock", sets["RedRock"], 1.0, (1.05, 0.92, 0.82))
    mats["mountain"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Mountain.mat", "M_Vegas_Mountain", sets["Mountain"], 1.0)
    mats["caliche"] = write_lit_material("Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Caliche.mat", "M_Vegas_Caliche", sets["Caliche"], 1.0)

    print("copying HDRI", flush=True)
    hdri_guids = {}
    for src_name, dest_name in [
        ("syferfontein_1d_clear_puresky_2k.hdr", "syferfontein_1d_clear_puresky_2k.hdr"),
        ("qwantani_noon_puresky_2k.hdr", "qwantani_noon_puresky_2k.hdr"),
        ("dikhololo_night_2k.hdr", "dikhololo_night_2k.hdr"),
        ("kloppenheim_06_puresky_2k.hdr", "kloppenheim_06_puresky_2k.hdr"),
    ]:
        src = HDRI_DIR / src_name
        rel = f"Assets/_Project/City/Vegas/Terrain/Textures/{dest_name}"
        shutil.copy2(src, ROOT / rel)
        hdri_guids[dest_name] = write_texture_meta(rel, "hdri", 2048, wrap=1)
    mats["sky_day"] = write_sky_material(
        "Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_SkyDay.mat",
        "M_Vegas_SkyDay",
        hdri_guids["syferfontein_1d_clear_puresky_2k.hdr"],
        1.05,
        (1.0, 0.98, 0.94),
    )
    mats["sky_night"] = write_sky_material(
        "Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_SkyNight.mat",
        "M_Vegas_SkyNight",
        hdri_guids["dikhololo_night_2k.hdr"],
        0.85,
        (0.72, 0.78, 1.0),
    )
    shutil.copy2(TERRAIN / "Materials/M_Vegas_SkyDay.mat", TERRAIN / "Resources/VegasTerrain/M_Vegas_SkyDay.mat")
    shutil.copy2(TERRAIN / "Materials/M_Vegas_SkyNight.mat", TERRAIN / "Resources/VegasTerrain/M_Vegas_SkyNight.mat")
    write_native_meta("Assets/_Project/City/Vegas/Terrain/Resources/VegasTerrain/M_Vegas_SkyDay.mat")
    write_native_meta("Assets/_Project/City/Vegas/Terrain/Resources/VegasTerrain/M_Vegas_SkyNight.mat")

    print("emitting tiles", flush=True)
    tiles = []
    tri_lod0 = tri_lod1 = tri_lod2 = 0
    x0 = float(xs[0])
    z0 = float(zs[0])
    tile_ix = 0
    valley_min_x, valley_min_z = frame.to_local(georef["south"], georef["west"])
    valley_max_x, valley_max_z = frame.to_local(georef["north"], georef["east"])
    skirt = 2048.0
    x = math.floor((valley_min_x - skirt) / TILE) * TILE
    x_end = valley_max_x + skirt
    z_end = valley_max_z + skirt
    while x < x_end:
        z = math.floor((valley_min_z - skirt) / TILE) * TILE
        while z < z_end:
            ix0 = max(0, int(round((x - x0) / SPACING)))
            iz0 = max(0, int(round((z - z0) / SPACING)))
            ix1 = min(xs.size - 1, int(round((x + TILE - x0) / SPACING)))
            iz1 = min(zs.size - 1, int(round((z + TILE - z0) / SPACING)))
            if ix1 - ix0 >= 2 and iz1 - iz0 >= 2:
                sub_h = heights[iz0 : iz1 + 1, ix0 : ix1 + 1]
                sub_x = xs[ix0 : ix1 + 1]
                sub_z = zs[iz0 : iz1 + 1]
                sub_s = slopes[iz0 : iz1 + 1, ix0 : ix1 + 1]
                sub_w = wash[iz0 : iz1 + 1, ix0 : ix1 + 1]
                mean_slope = float(np.mean(sub_s))
                mean_h = float(np.mean(sub_h))
                mean_wash = float(np.mean(sub_w))
                cx = 0.5 * (sub_x[0] + sub_x[-1])
                cz = 0.5 * (sub_z[0] + sub_z[-1])
                in_core = FLATTEN["minX"] <= cx <= FLATTEN["maxX"] and FLATTEN["minZ"] <= cz <= FLATTEN["maxZ"]
                if mean_wash > 0.35:
                    mat = mats["wash"]
                elif mean_slope > 0.28 or mean_h > 280:
                    mat = mats["redrock"] if cx < -18000 else mats["mountain"]
                elif in_core:
                    mat = mats["caliche"]
                elif mean_h < 40:
                    mat = mats["desert"]
                else:
                    mat = mats["gravel"]
                lods = []
                for lod, factor in (("LOD0", 1), ("LOD1", 2), ("LOD2", 4)):
                    h = sub_h[::factor, ::factor]
                    xx_ = sub_x[::factor]
                    zz_ = sub_z[::factor]
                    if h.shape[0] < 2 or h.shape[1] < 2:
                        h = sub_h
                        xx_ = sub_x
                        zz_ = sub_z
                    verts, uvs, norms, faces = grid_mesh(xx_, zz_, h, 2.0)
                    rel = f"Assets/_Project/City/Vegas/Terrain/Meshes/Tiles/tile_{tile_ix:03d}_{lod}.obj"
                    tris = write_obj(ROOT / rel, verts, uvs, norms, faces)
                    guid = write_obj_meta(rel, readable=1 if lod == "LOD0" else 0)
                    lods.append((lod, guid))
                    if lod == "LOD0":
                        tri_lod0 += tris
                    elif lod == "LOD1":
                        tri_lod1 += tris
                    else:
                        tri_lod2 += tris
                tiles.append({"name": f"TerrainTile_{tile_ix:03d}", "lods": lods, "material": mat})
                tile_ix += 1
            z += TILE
        x += TILE

    print("emitting backdrop", flush=True)
    backdrops = []
    impostors = []
    backdrop_tris = 0
    for spec in BACKDROPS:
        cx, cz = frame.to_local(spec["lat"], spec["lon"])
        radius = spec["radius"]
        ix0 = max(0, int(round((cx - radius - x0) / SPACING)))
        iz0 = max(0, int(round((cz - radius - z0) / SPACING)))
        ix1 = min(xs.size - 1, int(round((cx + radius - x0) / SPACING)))
        iz1 = min(zs.size - 1, int(round((cz + radius - z0) / SPACING)))
        lods = []
        for lod, factor in (("LOD0", 2), ("LOD1", 4), ("LOD2", 8)):
            h = heights[iz0 : iz1 + 1 : factor, ix0 : ix1 + 1 : factor]
            xx_ = xs[ix0 : ix1 + 1 : factor]
            zz_ = zs[iz0 : iz1 + 1 : factor]
            verts, uvs, norms, faces = grid_mesh(xx_, zz_, h, 4.0)
            rel = f"Assets/_Project/City/Vegas/Terrain/Meshes/Backdrop/{spec['id']}_{lod}.obj"
            tris = write_obj(ROOT / rel, verts, uvs, norms, faces)
            guid = write_obj_meta(rel)
            lods.append((lod, guid))
            backdrop_tris += tris
        mat = mats["redrock"] if spec["id"] == "red_rock" else mats["mountain"]
        backdrops.append({"name": spec["name"], "lods": lods, "material": mat, "size": radius * 2})
        impostor_rel = f"Assets/_Project/City/Vegas/Terrain/Textures/Impostor_{spec['id']}.png"
        height_span, width = make_impostor(heights, xs, zs, cx, cz, radius, ROOT / impostor_rel)
        iguid = write_texture_meta(impostor_rel, "impostor", 512, wrap=1)
        mat_rel = f"Assets/_Project/City/Vegas/Terrain/Materials/M_Vegas_Impostor_{spec['id']}.mat"
        # unlit textured quad material via URP Lit with albedo
        dummy_maps = {
            "albedo": iguid,
            "normal": sets["Mountain"]["normal"],
            "mask": sets["Mountain"]["mask"],
            "occlusion": sets["Mountain"]["occlusion"],
            "height": sets["Mountain"].get("height", sets["Mountain"]["albedo"]),
        }
        mguid = write_lit_material(mat_rel, f"M_Vegas_Impostor_{spec['id']}", dummy_maps, 1.0)
        yaw = math.degrees(math.atan2(-cx, -cz))
        rad = math.radians(yaw)
        impostors.append(
            {
                "name": f"Impostor_{spec['id']}",
                "x": cx,
                "y": float(np.nanmax(heights[iz0:iz1, ix0:ix1])) * 0.45,
                "z": cz,
                "sx": width,
                "sy": max(400.0, height_span * 1.15),
                "yaw": yaw,
                "qy": math.sin(rad * 0.5),
                "qw": math.cos(rad * 0.5),
                "material": mguid,
            }
        )

    print("writing scene", flush=True)
    scene_rel = "Assets/_Project/City/Vegas/Terrain/Scenes/Vegas_Terrain.unity"
    (ROOT / scene_rel).write_text(build_scene(tiles, backdrops, impostors, mats))
    write_scene_meta(scene_rel)

    manifest = {
        "id": "vegas_terrain",
        "scene": scene_rel,
        "heightSampler": {
            "python": "Assets/_Project/City/Vegas/Terrain/Pipeline/height_sampler.py",
            "csharp": "Gabagool.City.Vegas.Terrain.VegasTerrainHeightSampler.SampleHeight",
            "grid": "Assets/_Project/City/Data/vegas/terrain/height_grid.f32",
            "header": "Assets/_Project/City/Data/vegas/terrain/height_grid.json",
        },
        "tileCount": len(tiles),
        "backdropCount": len(backdrops),
        "impostorCount": len(impostors),
        "triangles": {"lod0": tri_lod0, "lod1": tri_lod1, "lod2": tri_lod2, "backdrop": backdrop_tris},
        "originElevationMeters": origin_h,
        "georef": georef,
    }
    (DATA / "terrain_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    write_default_meta("Assets/_Project/City/Data/vegas/terrain/terrain_manifest.json")
    (TERRAIN / "Pipeline/stage.json").write_text(
        json.dumps(
            {
                "id": "vegas_terrain",
                "bot": "Ricky-bot-17",
                "hook": "SampleHeight(x,z)",
                "build": "python3 Assets/_Project/City/Vegas/Terrain/Pipeline/build_terrain.py",
                "validate": "python3 Assets/_Project/City/Vegas/Terrain/Pipeline/validate_terrain.py",
            },
            indent=2,
        )
        + "\n"
    )
    write_default_meta("Assets/_Project/City/Vegas/Terrain/Pipeline/stage.json")
    print(json.dumps(manifest["triangles"]))
    print(f"tiles {len(tiles)} originH {origin_h:.2f} maxFlatten {max_abs:.3f}")


if __name__ == "__main__":
    main()
