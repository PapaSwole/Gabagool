#!/usr/bin/env python3
"""Generate the Fabio-bot-13 weathered PBR library and retarget city materials.

Shared tiling textures only. No per-building unique maps.
Does not write grime/AO overlays; that is a separate slice.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/Art/FabioPbrWeathered"
TEX = SLICE / "Textures"
MAT = SLICE / "Materials"
RES = SLICE / "Resources"
CITY_MAT = ROOT / "Assets/_Project/City/Materials"
GUIDS_PATH = CITY_MAT / "material_guids.json"
SHADER_REL = "Assets/_Project/Art/FabioPbrWeathered/Shaders/GabagoolWeatheredPbr.shader"
LIB_SCRIPT_REL = "Assets/_Project/Art/FabioPbrWeathered/Runtime/FabioPbrWeatheredLibrary.cs"

# Existing city GUIDs must stay stable so prefabs and scenes keep their assignments.
CITY_GUIDS = {
    "M_City_Stucco": "2b0e6d3163301f54346820b573f76891",
    "M_City_Plaster": "a3d842f00a7da555615938ee5adc3faf",
    "M_City_PlasterAlt": "5b1da3f0c3a7c3bdf0c39ea1b913fa6b",
    "M_City_Concrete": "6c6bd8b6257f0954d93b1bf25aae0252",
    "M_City_Metal": "fd9aa3058116b801e88d5114242b8cf3",
    "M_City_Roof": "6ceca8640a76aa66307dd57fee7063d2",
    "M_City_Asphalt": "7f8a2ac33f50f9fe00c76b37f979fb6a",
    "M_City_Glass": "09260523a4a30758a387afe4d0b5dfe4",
    "M_City_Trim": "b6de60374bc372b8edd9de410791e62e",
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"fabio-pbr-weathered:{path}".encode()).hexdigest()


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


def write_texture_meta(rel: str, kind: str, max_size: int) -> str:
    guid = guid_for(rel)
    srgb = 1 if kind == "albedo" else 0
    tex_type = 1 if kind == "normal" else 0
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
    wrapU: 0
    wrapV: 0
    wrapW: 0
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
  alphaIsTransparency: 0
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


def write_script_meta(rel: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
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
    return guid


def write_shader_meta(rel: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "ShaderImporter:\n"
        "  externalObjects: {}\n"
        "  defaultTextures: []\n"
        "  nonModifiableTextures: []\n"
        "  ignoreFastBuildMode: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )
    return guid


def write_native_meta(rel: str, guid: str | None = None) -> str:
    guid = guid or guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 2100000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )
    return guid


def fade(t: np.ndarray) -> np.ndarray:
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def hash2(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    n = ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF).astype(np.float32) / 16777215.0


def value_noise(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = fade(x - x0)
    fy = fade(y - y0)
    v00 = hash2(x0, y0, seed)
    v10 = hash2(x0 + 1, y0, seed)
    v01 = hash2(x0, y0 + 1, seed)
    v11 = hash2(x0 + 1, y0 + 1, seed)
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy


def fbm(x: np.ndarray, y: np.ndarray, seed: int, octaves: int = 5, lac: float = 2.03, gain: float = 0.5) -> np.ndarray:
    total = np.zeros_like(x, dtype=np.float32)
    amp = 1.0
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        total += amp * value_noise(x * freq, y * freq, seed + i * 19)
        norm += amp
        amp *= gain
        freq *= lac
    return total / max(norm, 1e-6)


def wrap_grids(size: int) -> tuple[np.ndarray, np.ndarray]:
    u = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    return np.meshgrid(u, v)


def height_to_normal(height: np.ndarray, strength: float) -> np.ndarray:
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack((nx * inv, ny * inv, nz * inv), axis=-1)
    rgb = np.clip(n * 0.5 + 0.5, 0.0, 1.0)
    return (rgb * 255.0 + 0.5).astype(np.uint8)


def to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)


def save_maps(name: str, albedo: np.ndarray, height: np.ndarray, roughness: np.ndarray, metal: np.ndarray, size: int, nstr: float) -> dict:
    TEX.mkdir(parents=True, exist_ok=True)
    albedo_rel = f"Assets/_Project/Art/FabioPbrWeathered/Textures/{name}_Albedo.jpg"
    normal_rel = f"Assets/_Project/Art/FabioPbrWeathered/Textures/{name}_Normal.jpg"
    mask_rel = f"Assets/_Project/Art/FabioPbrWeathered/Textures/{name}_Mask.png"
    Image.fromarray(to_u8(albedo), "RGB").save(ROOT / albedo_rel, "JPEG", quality=90, optimize=True)
    Image.fromarray(height_to_normal(height, nstr), "RGB").save(ROOT / normal_rel, "JPEG", quality=92, optimize=True)
    r = to_u8(np.clip(metal, 0, 1))
    g = np.full((size, size), 255, dtype=np.uint8)
    b = np.zeros((size, size), dtype=np.uint8)
    a = to_u8(1.0 - np.clip(roughness, 0, 1))
    Image.fromarray(np.dstack((r, g, b, a)), "RGBA").save(ROOT / mask_rel, "PNG", optimize=True)
    return {
        "albedo": write_texture_meta(albedo_rel, "albedo", size),
        "normal": write_texture_meta(normal_rel, "normal", size),
        "mask": write_texture_meta(mask_rel, "mask", size),
        "size": size,
        "rough_min": float(roughness.min()),
        "rough_max": float(roughness.max()),
        "metal_max": float(metal.max()),
    }


def gen_stucco(size: int, tint: tuple[float, float, float], seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    pits = fbm(uu * 28.0, vv * 28.0, seed, 6)
    blotch = fbm(uu * 4.2, vv * 4.2, seed + 3, 5)
    bleach = fbm(uu * 1.6, vv * 2.4, seed + 7, 4)
    crack = np.clip((fbm(uu * 9.0, vv * 9.0, seed + 11, 4) - 0.62) * 4.0, 0, 1)
    height = pits * 0.55 + blotch * 0.25 - crack * 0.35
    base = np.array(tint, dtype=np.float32)
    sun = np.clip(bleach * 1.15, 0, 1)[..., None]
    dirt = np.clip(1.0 - blotch, 0, 1)[..., None]
    albedo = base * (0.78 + 0.34 * pits[..., None])
    albedo = albedo * (1.0 - 0.18 * dirt) + sun * np.array([0.10, 0.09, 0.07], dtype=np.float32)
    albedo = albedo * (1.0 - 0.22 * crack[..., None])
    albedo = np.clip(albedo, 0.04, 0.98)
    roughness = np.clip(0.62 + 0.34 * pits + 0.18 * crack - 0.16 * bleach, 0.42, 0.98)
    metal = np.zeros((size, size), dtype=np.float32)
    return albedo, height, roughness, metal


def gen_board_concrete(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    boards = 8.0
    board_id = np.floor(vv * boards)
    local = vv * boards - board_id
    seam = np.clip(1.0 - np.minimum(local, 1.0 - local) * 18.0, 0, 1)
    grain = fbm(uu * 18.0, board_id * 3.7 + vv * 2.0, seed, 5)
    pore = fbm(uu * 42.0, vv * 42.0, seed + 5, 4)
    weather = fbm(uu * 3.0, vv * 3.0, seed + 9, 4)
    height = grain * 0.35 + pore * 0.2 - seam * 0.85
    gray = 0.46 + 0.16 * grain + 0.08 * pore - 0.18 * seam - 0.10 * weather
    albedo = np.stack((gray * 1.02, gray * 0.99, gray * 0.93), axis=-1)
    albedo = np.clip(albedo, 0.08, 0.86)
    roughness = np.clip(0.48 + 0.38 * pore + 0.22 * seam + 0.12 * weather - 0.10 * grain, 0.32, 0.96)
    metal = np.zeros((size, size), dtype=np.float32)
    return albedo, height, roughness, metal


def gen_brushed_aluminum(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    brush = fbm(uu * 2.0, vv * 90.0, seed, 4)
    fine = fbm(uu * 4.0, vv * 180.0, seed + 4, 3)
    scratch = np.clip((fbm(uu * 6.0, vv * 40.0, seed + 8, 3) - 0.72) * 5.0, 0, 1)
    height = brush * 0.45 + fine * 0.25 - scratch * 0.2
    tone = 0.62 + 0.16 * brush + 0.08 * fine - 0.10 * scratch
    albedo = np.stack((tone * 0.96, tone * 0.98, tone * 1.02), axis=-1)
    albedo = np.clip(albedo, 0.28, 0.92)
    roughness = np.clip(0.16 + 0.38 * brush + 0.22 * scratch, 0.08, 0.72)
    metal = np.clip(0.82 + 0.16 * (1.0 - scratch) - 0.10 * brush, 0.55, 1.0)
    return albedo, height, roughness, metal


def gen_asphalt(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    binder = fbm(uu * 6.0, vv * 6.0, seed, 5)
    agg = fbm(uu * 36.0, vv * 36.0, seed + 2, 5)
    chips = np.clip((fbm(uu * 70.0, vv * 70.0, seed + 6, 3) - 0.58) * 3.2, 0, 1)
    crack = np.clip((fbm(uu * 7.5, vv * 7.5, seed + 10, 4) - 0.68) * 5.5, 0, 1)
    patch = fbm(uu * 2.2, vv * 2.2, seed + 14, 3)
    height = agg * 0.45 + chips * 0.35 - crack * 0.55
    dark = 0.10 + 0.10 * binder + 0.16 * agg + 0.14 * chips - 0.08 * crack
    fade = 0.08 * patch
    albedo = np.stack((dark + fade * 0.9, dark + fade * 0.85, dark + fade * 0.7), axis=-1)
    albedo = np.clip(albedo, 0.03, 0.42)
    roughness = np.clip(0.58 + 0.30 * agg + 0.18 * crack - 0.22 * chips - 0.10 * patch, 0.28, 0.97)
    metal = np.zeros((size, size), dtype=np.float32)
    return albedo, height, roughness, metal


def gen_terracotta(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    clay = fbm(uu * 10.0, vv * 10.0, seed, 5)
    grout_u = np.minimum(np.mod(uu * 6.0, 1.0), 1.0 - np.mod(uu * 6.0, 1.0))
    grout_v = np.minimum(np.mod(vv * 10.0, 1.0), 1.0 - np.mod(vv * 10.0, 1.0))
    grout = np.clip(1.0 - np.minimum(grout_u, grout_v) * 16.0, 0, 1)
    fade = fbm(uu * 2.5, vv * 2.5, seed + 4, 4)
    height = clay * 0.3 - grout * 0.7
    r = 0.62 + 0.16 * clay - 0.18 * grout + 0.08 * fade
    g = 0.28 + 0.10 * clay - 0.10 * grout + 0.06 * fade
    b = 0.18 + 0.06 * clay - 0.06 * grout
    albedo = np.clip(np.stack((r, g, b), axis=-1), 0.05, 0.9)
    roughness = np.clip(0.46 + 0.32 * clay + 0.22 * grout - 0.10 * fade, 0.30, 0.94)
    metal = np.zeros((size, size), dtype=np.float32)
    return albedo, height, roughness, metal


def gen_curtain_glass(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    pane_u = np.mod(uu * 4.0, 1.0)
    pane_v = np.mod(vv * 6.0, 1.0)
    mull = np.clip(
        np.maximum(
            1.0 - np.minimum(pane_u, 1.0 - pane_u) * 28.0,
            1.0 - np.minimum(pane_v, 1.0 - pane_v) * 28.0,
        ),
        0,
        1,
    )
    dirt = fbm(uu * 5.0, vv * 8.0, seed, 5)
    streak = fbm(uu * 18.0, vv * 2.0, seed + 3, 4)
    height = -mull * 0.8 + dirt * 0.08
    glass = np.array([0.10, 0.28, 0.30], dtype=np.float32)
    albedo = glass * (0.82 + 0.22 * dirt[..., None])
    albedo = albedo * (1.0 - 0.18 * streak[..., None])
    frame = np.array([0.55, 0.58, 0.60], dtype=np.float32)
    albedo = albedo * (1.0 - mull[..., None]) + frame * mull[..., None]
    albedo = np.clip(albedo, 0.03, 0.8)
    roughness = np.clip(0.04 + 0.22 * dirt + 0.18 * streak + 0.35 * mull, 0.02, 0.78)
    metal = np.clip(0.08 + 0.78 * mull, 0.0, 1.0)
    return albedo, height, roughness, metal


def gen_barrel_tile(size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    uu, vv = wrap_grids(size)
    cols = 6.0
    rows = 8.0
    stagger = np.mod(np.floor(vv * rows), 2.0) * 0.5
    cu = uu * cols + stagger
    cv = vv * rows
    fu = cu - np.floor(cu)
    fv = cv - np.floor(cv)
    barrel = np.sin(np.clip(fu, 0, 1) * np.pi)
    overlap = np.clip((0.22 - fv) * 6.0, 0, 1)
    scallop = np.clip((fv - 0.78) * 8.0, 0, 1) * (0.55 + 0.45 * barrel)
    gap = np.clip(1.0 - np.minimum(fu, 1.0 - fu) * 12.0, 0, 1)
    clay = fbm(uu * 14.0, vv * 14.0, seed, 5)
    fade = fbm(uu * 2.0, vv * 2.0, seed + 5, 4)
    height = barrel * 0.95 - gap * 0.55 + overlap * 0.25 - scallop * 0.2 + clay * 0.12
    r = 0.56 + 0.20 * barrel + 0.08 * clay - 0.14 * gap + 0.06 * fade - 0.08 * overlap
    g = 0.20 + 0.09 * barrel + 0.05 * clay - 0.07 * gap
    b = 0.11 + 0.04 * barrel
    albedo = np.clip(np.stack((r, g, b), axis=-1), 0.04, 0.88)
    roughness = np.clip(0.40 + 0.28 * clay + 0.20 * gap + 0.10 * (1.0 - barrel) - 0.08 * fade, 0.26, 0.92)
    metal = np.zeros((size, size), dtype=np.float32)
    return albedo, height, roughness, metal


def write_material(
    rel: str,
    name: str,
    shader_guid: str,
    maps: dict,
    color: tuple[float, float, float],
    metallic: float,
    smoothness: float,
    tile_meters: float,
    guid: str | None = None,
) -> str:
    guid = guid or guid_for(rel)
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
  m_Shader: {{fileID: 4800000, guid: {shader_guid}, type: 3}}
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
  disabledShaderPasses: []
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _BaseMap:
        m_Texture: {{fileID: 2800000, guid: {maps['albedo']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {maps['normal']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MaskMap:
        m_Texture: {{fileID: 2800000, guid: {maps['mask']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _BumpScale: 1.15
    - _Cull: 2
    - _Metallic: {metallic}
    - _Smoothness: {smoothness}
    - _TileMeters: {tile_meters}
    m_Colors:
    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
  m_BuildTextureStacks: []
"""
    )
    write_native_meta(rel, guid)
    return guid


def write_library_asset(script_guid: str, mats: dict[str, str]) -> None:
    rel = "Assets/_Project/Art/FabioPbrWeathered/Resources/FabioPbrWeatheredLibrary.asset"

    def refs(names: list[str]) -> str:
        return "\n".join(f"  - {{fileID: 2100000, guid: {mats[n]}, type: 2}}" for n in names)

    (ROOT / rel).write_text(
        f"""%YAML 1.1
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
  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}
  m_Name: FabioPbrWeatheredLibrary
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Art.FabioPbrWeathered.FabioPbrWeatheredLibrary
  stuccoTints:
{refs(['M_Pbr_Stucco_Cream', 'M_Pbr_Stucco_Sand', 'M_Pbr_Stucco_Peach', 'M_Pbr_Stucco_Sage', 'M_Pbr_Stucco_White', 'M_Pbr_Stucco_Rose'])}
  boardConcrete: {{fileID: 2100000, guid: {mats['M_Pbr_Concrete_Board']}, type: 2}}
  brushedAluminum: {{fileID: 2100000, guid: {mats['M_Pbr_Aluminum_Brushed']}, type: 2}}
  agedAsphalt: {{fileID: 2100000, guid: {mats['M_Pbr_Asphalt_Aged']}, type: 2}}
  terracotta: {{fileID: 2100000, guid: {mats['M_Pbr_Terracotta']}, type: 2}}
  curtainGlass: {{fileID: 2100000, guid: {mats['M_Pbr_Glass_Curtain']}, type: 2}}
  barrelTile: {{fileID: 2100000, guid: {mats['M_Pbr_Tile_Barrel']}, type: 2}}
  weatheredRoof: {{fileID: 2100000, guid: {mats['M_Pbr_Roof_Weathered']}, type: 2}}
"""
    )
    meta = ROOT / (rel + ".meta")
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 11400000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_preview(sets: dict[str, dict]) -> None:
    names = list(sets)
    tile = 128
    cols = 4
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile, rows * tile), (20, 20, 20))
    for i, name in enumerate(names):
        img = Image.open(TEX / f"{name}_Albedo.jpg").convert("RGB").resize((tile, tile), Image.Resampling.LANCZOS)
        sheet.paste(img, ((i % cols) * tile, (i // cols) * tile))
    preview = SLICE / "preview_albedo.png"
    sheet.save(preview)
    write_texture_meta("Assets/_Project/Art/FabioPbrWeathered/preview_albedo.png", "albedo", 1024)


def generate() -> dict:
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered")
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered/Textures")
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered/Materials")
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered/Resources")
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered/Runtime")
    ensure_folder("Assets/_Project/Art/FabioPbrWeathered/Shaders")

    shader_guid = write_shader_meta(SHADER_REL)
    lib_guid = write_script_meta(LIB_SCRIPT_REL)
    write_script_meta("Assets/_Project/Art/FabioPbrWeathered/Runtime/FabioPbrWeatheredApplier.cs")

    specs = {
        "StuccoCream": (1024, lambda s: gen_stucco(s, (0.90, 0.84, 0.70), 11), 7.5),
        "StuccoSand": (1024, lambda s: gen_stucco(s, (0.86, 0.74, 0.54), 21), 7.5),
        "StuccoPeach": (1024, lambda s: gen_stucco(s, (0.90, 0.70, 0.58), 31), 7.5),
        "StuccoSage": (1024, lambda s: gen_stucco(s, (0.70, 0.76, 0.64), 41), 7.5),
        "StuccoWhite": (1024, lambda s: gen_stucco(s, (0.93, 0.91, 0.86), 51), 7.5),
        "StuccoRose": (1024, lambda s: gen_stucco(s, (0.84, 0.64, 0.62), 61), 7.5),
        "ConcreteBoard": (1024, lambda s: gen_board_concrete(s, 71), 8.0),
        "AluminumBrushed": (1024, lambda s: gen_brushed_aluminum(s, 81), 10.0),
        "AsphaltAged": (2048, lambda s: gen_asphalt(s, 91), 12.0),
        "Terracotta": (1024, lambda s: gen_terracotta(s, 101), 9.0),
        "GlassCurtain": (1024, lambda s: gen_curtain_glass(s, 111), 5.5),
        "TileBarrel": (1024, lambda s: gen_barrel_tile(s, 121), 8.5),
        "RoofWeathered": (1024, lambda s: gen_asphalt(s, 131), 10.0),
    }

    packed = {}
    contrast = {}
    for name, (size, fn, nstr) in specs.items():
        albedo, height, roughness, metal = fn(size)
        packed[name] = save_maps(name, albedo, height, roughness, metal, size, nstr)
        contrast[name] = packed[name]

    mat_specs = [
        ("M_Pbr_Stucco_Cream", "StuccoCream", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Stucco_Sand", "StuccoSand", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Stucco_Peach", "StuccoPeach", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Stucco_Sage", "StuccoSage", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Stucco_White", "StuccoWhite", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Stucco_Rose", "StuccoRose", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_Pbr_Concrete_Board", "ConcreteBoard", (1, 1, 1), 0.0, 1.0, 2.8),
        ("M_Pbr_Aluminum_Brushed", "AluminumBrushed", (1, 1, 1), 1.0, 1.0, 1.6),
        ("M_Pbr_Asphalt_Aged", "AsphaltAged", (1, 1, 1), 0.0, 1.0, 4.0),
        ("M_Pbr_Terracotta", "Terracotta", (1, 1, 1), 0.0, 1.0, 2.2),
        ("M_Pbr_Glass_Curtain", "GlassCurtain", (1, 1, 1), 0.15, 1.0, 3.2),
        ("M_Pbr_Tile_Barrel", "TileBarrel", (1, 1, 1), 0.0, 1.0, 1.8),
        ("M_Pbr_Roof_Weathered", "RoofWeathered", (0.85, 0.84, 0.82), 0.0, 1.0, 3.5),
    ]
    mats = {}
    for name, set_name, color, metal, smooth, tile in mat_specs:
        rel = f"Assets/_Project/Art/FabioPbrWeathered/Materials/{name}.mat"
        mats[name] = write_material(rel, name, shader_guid, packed[set_name], color, metal, smooth, tile)

    # Retarget existing assignment-path materials in place. GUIDs stay the same.
    city_map = [
        ("M_City_Stucco", "StuccoCream", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_City_Plaster", "StuccoSand", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_City_PlasterAlt", "StuccoPeach", (1, 1, 1), 0.0, 1.0, 2.4),
        ("M_City_Concrete", "ConcreteBoard", (1, 1, 1), 0.0, 1.0, 2.8),
        ("M_City_Metal", "AluminumBrushed", (1, 1, 1), 1.0, 1.0, 1.6),
        ("M_City_Roof", "RoofWeathered", (0.85, 0.84, 0.82), 0.0, 1.0, 3.5),
        ("M_City_Asphalt", "AsphaltAged", (1, 1, 1), 0.0, 1.0, 4.0),
        ("M_City_Glass", "GlassCurtain", (1, 1, 1), 0.15, 1.0, 3.2),
        ("M_City_Trim", "Terracotta", (1, 1, 1), 0.0, 1.0, 2.2),
    ]
    for name, set_name, color, metal, smooth, tile in city_map:
        rel = f"Assets/_Project/City/Materials/{name}.mat"
        write_material(rel, name, shader_guid, packed[set_name], color, metal, smooth, tile, guid=CITY_GUIDS[name])

    write_library_asset(lib_guid, mats)
    write_preview(packed)

    guids = json.loads(GUIDS_PATH.read_text()) if GUIDS_PATH.exists() else {}
    for name, guid in mats.items():
        guids[name] = guid
    for name, guid in CITY_GUIDS.items():
        guids[name] = guid
    GUIDS_PATH.write_text(json.dumps(guids, indent=2) + "\n")

    report = {
        "materials": mats,
        "city": CITY_GUIDS,
        "contrast": {k: {"rough_min": v["rough_min"], "rough_max": v["rough_max"], "metal_max": v["metal_max"]} for k, v in contrast.items()},
    }
    (SLICE / "library_manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Generated {len(packed)} weathered PBR sets and {len(mats)} library materials")
    return report


if __name__ in ("__main__", "__fabio_pbr_weathered__"):
    generate()
