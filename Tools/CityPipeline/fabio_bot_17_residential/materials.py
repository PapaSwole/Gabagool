#!/usr/bin/env python3
"""Procedural PBR maps and shared URP materials for residential homes."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/City/FabioBot17"
TEX = SLICE / "Textures"
MAT = SLICE / "Resources" / "FabioBot17Residential"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"
SIZE = 512


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-fabio-bot-17:{path}".encode()).hexdigest()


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


def write_texture_meta(rel: str, kind: str, max_size: int = 512) -> str:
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


def _noise(rng: np.random.Generator, scale: float) -> np.ndarray:
    grid = rng.random((int(SIZE / scale) + 2, int(SIZE / scale) + 2))
    ys = np.linspace(0, grid.shape[0] - 1.001, SIZE)
    xs = np.linspace(0, grid.shape[1] - 1.001, SIZE)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    n00 = grid[y0[:, None], x0[None, :]]
    n10 = grid[y0[:, None], x0[None, :] + 1]
    n01 = grid[y0[:, None] + 1, x0[None, :]]
    n11 = grid[y0[:, None] + 1, x0[None, :] + 1]
    return (n00 * (1 - fx) + n10 * fx) * (1 - fy) + (n01 * (1 - fx) + n11 * fx) * fy


def _fbm(rng: np.random.Generator) -> np.ndarray:
    acc = np.zeros((SIZE, SIZE), dtype=np.float64)
    amp = 1.0
    total = 0.0
    for scale in (64, 32, 16, 8, 4):
        acc += _noise(rng, scale) * amp
        total += amp
        amp *= 0.5
    return acc / total


def _height_to_normal(height: np.ndarray, strength: float = 4.0) -> np.ndarray:
    dy, dx = np.gradient(height * strength)
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack((nx / length, ny / length, nz / length), axis=-1)
    return ((n * 0.5 + 0.5) * 255.0).clip(0, 255).astype(np.uint8)


def _save_rgb(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(arr.astype(np.uint8), "RGB").save(path, "JPEG", quality=90, optimize=True)


def _pack_mask(rough: np.ndarray, metal: np.ndarray, ao: np.ndarray) -> Image.Image:
    r = Image.fromarray(metal.clip(0, 255).astype(np.uint8), "L")
    g = Image.fromarray(ao.clip(0, 255).astype(np.uint8), "L")
    b = Image.new("L", (SIZE, SIZE), 0)
    a = Image.fromarray((255 - rough).clip(0, 255).astype(np.uint8), "L")
    return Image.merge("RGBA", (r, g, b, a))


def _write_set(stem: str, albedo: np.ndarray, height: np.ndarray, rough: np.ndarray, metal: np.ndarray, ao: np.ndarray, n_strength: float) -> dict:
    TEX.mkdir(parents=True, exist_ok=True)
    albedo_rel = f"Assets/_Project/City/FabioBot17/Textures/{stem}_Albedo.jpg"
    normal_rel = f"Assets/_Project/City/FabioBot17/Textures/{stem}_Normal.jpg"
    mask_rel = f"Assets/_Project/City/FabioBot17/Textures/{stem}_Mask.png"
    occ_rel = f"Assets/_Project/City/FabioBot17/Textures/{stem}_Occlusion.jpg"
    _save_rgb(ROOT / albedo_rel, albedo)
    _save_rgb(ROOT / normal_rel, _height_to_normal(height, n_strength))
    _pack_mask(rough, metal, ao).save(ROOT / mask_rel, "PNG", optimize=True)
    occ = np.stack((np.zeros_like(ao), ao, np.zeros_like(ao)), axis=-1)
    _save_rgb(ROOT / occ_rel, occ)
    return {
        "albedo": write_texture_meta(albedo_rel, "albedo"),
        "normal": write_texture_meta(normal_rel, "normal"),
        "mask": write_texture_meta(mask_rel, "mask"),
        "occlusion": write_texture_meta(occ_rel, "occlusion"),
    }


def generate_textures() -> dict:
    rng = np.random.default_rng(17)
    fbm = _fbm(rng)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    streaks = np.clip((yy / SIZE) * 0.42 + 0.18 * _noise(rng, 8), 0, 1)
    out = {}

    # Sun-bleached stucco with hairline cracks.
    cracks = (_noise(rng, 6) > 0.82) & (_noise(rng, 3) > 0.55)
    bleach = 0.62 + 0.38 * fbm
    stucco = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    stucco[..., 0] = 214 * bleach
    stucco[..., 1] = 196 * bleach
    stucco[..., 2] = 168 * bleach
    stucco[cracks] *= 0.78
    stucco *= (1.0 - 0.16 * streaks[..., None])
    stucco_h = 0.52 + 0.18 * fbm
    stucco_h[cracks] = 0.28
    stucco_r = 155 + 45 * (1.0 - fbm)
    stucco_ao = np.where(cracks, 150, 225).astype(np.float64)
    out["Stucco"] = _write_set("Stucco", stucco, stucco_h, stucco_r, np.zeros_like(stucco_r), stucco_ao, 3.4)

    warm = stucco.copy()
    warm[..., 0] = np.clip(warm[..., 0] * 1.04, 0, 255)
    warm[..., 1] = np.clip(warm[..., 1] * 0.90, 0, 255)
    warm[..., 2] = np.clip(warm[..., 2] * 0.78, 0, 255)
    out["StuccoWarm"] = _write_set("StuccoWarm", warm, stucco_h, stucco_r, np.zeros_like(stucco_r), stucco_ao, 3.4)

    # Red clay barrel tiles: overlapping half-cylinders.
    barrel = 0.5 + 0.5 * np.sin((xx % 20) / 20.0 * np.pi)
    course = ((yy % 16) < 2).astype(np.float64)
    clay = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    clay[..., 0] = 148 + 36 * barrel + 10 * fbm
    clay[..., 1] = 62 + 18 * barrel + 8 * fbm
    clay[..., 2] = 42 + 10 * barrel + 6 * fbm
    clay *= (0.86 + 0.14 * barrel)[..., None]
    clay[course > 0.5] *= 0.72
    clay *= (1.0 - 0.12 * streaks[..., None])
    clay_h = 0.28 + 0.55 * barrel
    clay_h[course > 0.5] = 0.16
    clay_r = 95 + 50 * (1.0 - barrel) + 20 * (1.0 - fbm)
    clay_ao = 150 + 70 * barrel
    clay_ao[course > 0.5] = 110
    out["ClayTile"] = _write_set("ClayTile", clay, clay_h, clay_r, np.zeros_like(clay_r), clay_ao, 6.2)

    # Board-formed concrete for mid-century walls and slabs.
    boards = 0.5 + 0.5 * np.sin(yy / 16.0)
    concrete = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    base = 156 + 26 * fbm
    concrete[..., 0] = base * 0.98
    concrete[..., 1] = base * 0.97
    concrete[..., 2] = base * 0.93
    concrete *= (0.88 + 0.12 * boards)[..., None]
    holes = ((xx % 88) - 44) ** 2 + ((yy % 68) - 34) ** 2 < 9
    concrete[holes] *= 0.7
    conc_h = 0.45 + 0.18 * fbm + 0.08 * boards
    conc_h[holes] = 0.16
    conc_r = 170 + 40 * (1.0 - fbm)
    conc_ao = 200 + 35 * fbm
    conc_ao[holes] = 120
    out["Concrete"] = _write_set("Concrete", concrete, conc_h, conc_r, np.zeros_like(conc_r), conc_ao, 3.4)

    glass = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    glass[..., 0] = 34 + 12 * fbm
    glass[..., 1] = 62 + 16 * fbm
    glass[..., 2] = 70 + 14 * fbm
    pane = ((xx % 78) < 2) | ((yy % 96) < 2)
    glass[pane] *= 0.74
    glass_h = 0.5 + 0.04 * fbm
    glass_r = 16 + 20 * fbm
    glass_r[pane] = 68
    glass_m = np.full((SIZE, SIZE), 16.0)
    glass_ao = np.full((SIZE, SIZE), 245.0)
    out["Glass"] = _write_set("Glass", glass, glass_h, glass_r, glass_m, glass_ao, 1.1)

    brush = 0.5 + 0.5 * np.sin(xx * 1.7 + 8 * fbm)
    alum = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    tone = 170 + 20 * brush + 10 * fbm
    alum[..., 0] = tone
    alum[..., 1] = tone + 2
    alum[..., 2] = tone + 6
    alum_h = 0.5 + 0.08 * brush
    alum_r = 52 + 38 * (1.0 - brush)
    alum_m = np.full((SIZE, SIZE), 228.0)
    alum_ao = 210 + 28 * brush
    out["Aluminum"] = _write_set("Aluminum", alum, alum_h, alum_r, alum_m, alum_ao, 2.3)

    trim = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    trim[..., 0] = 222 + 12 * fbm
    trim[..., 1] = 210 + 12 * fbm
    trim[..., 2] = 188 + 10 * fbm
    trim_h = 0.5 + 0.16 * fbm
    trim_r = 118 + 36 * (1 - fbm)
    trim_ao = 222 + 18 * fbm
    out["Trim"] = _write_set("Trim", trim, trim_h, trim_r, np.zeros_like(trim_r), trim_ao, 2.8)

    wood = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    grain = 0.5 + 0.5 * np.sin(yy * 0.35 + 6 * fbm)
    wood[..., 0] = 92 + 28 * grain
    wood[..., 1] = 58 + 18 * grain
    wood[..., 2] = 34 + 10 * grain
    wood_h = 0.45 + 0.2 * grain
    wood_r = 140 + 40 * (1 - grain)
    wood_ao = 190 + 30 * grain
    out["Wood"] = _write_set("Wood", wood, wood_h, wood_r, np.zeros_like(wood_r), wood_ao, 2.6)

    court = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    paver = ((xx % 42) < 2) | ((yy % 42) < 2)
    court[..., 0] = 168 + 18 * fbm
    court[..., 1] = 150 + 16 * fbm
    court[..., 2] = 124 + 12 * fbm
    court[paver] *= 0.7
    court_h = 0.48 + 0.16 * fbm
    court_h[paver] = 0.22
    court_r = 175 + 30 * (1 - fbm)
    court_ao = np.where(paver, 140, 220).astype(np.float64)
    out["Courtyard"] = _write_set("Courtyard", court, court_h, court_r, np.zeros_like(court_r), court_ao, 3.0)

    grime = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    grime[..., 0] = 40 + 10 * fbm
    grime[..., 1] = 36 + 8 * fbm
    grime[..., 2] = 30 + 8 * fbm
    grime_h = 0.35 + 0.2 * fbm
    grime_r = 210 + 20 * fbm
    grime_ao = 90 + 40 * fbm
    out["Grime"] = _write_set("Grime", grime, grime_h, grime_r, np.zeros_like(grime_r), grime_ao, 2.0)
    return out


def write_material(rel: str, name: str, maps: dict, color, metallic: float, smoothness: float, tiling: float) -> str:
    guid = guid_for(rel)
    (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)

    def tex(g: str) -> str:
        return f"{{fileID: 2800000, guid: {g}, type: 3}}"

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
        m_Texture: {tex(maps["albedo"])}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {tex(maps["normal"])}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {tex(maps["albedo"])}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {tex(maps["mask"])}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {tex(maps["occlusion"])}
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
    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
    - _Color: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
    - _EmissionColor: {{r: 0.0, g: 0.0, b: 0.0, a: 1}}
    - _SpecColor: {{r: 0.2, g: 0.2, b: 0.2, a: 1}}
  m_BuildTextureStacks: []
"""
    )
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


def generate_materials() -> dict:
    for rel in [
        "Assets/_Project/City/FabioBot17",
        "Assets/_Project/City/FabioBot17/Textures",
        "Assets/_Project/City/FabioBot17/Resources",
        "Assets/_Project/City/FabioBot17/Resources/FabioBot17Residential",
        "Assets/_Project/City/Runtime/FabioBot17",
    ]:
        ensure_folder(rel)
    maps = generate_textures()
    specs = {
        "M_Home_Stucco": ("Stucco", (1.0, 1.0, 1.0), 0.0, 0.26, 0.45),
        "M_Home_StuccoWarm": ("StuccoWarm", (1.0, 1.0, 1.0), 0.0, 0.24, 0.45),
        "M_Home_ClayTile": ("ClayTile", (1.0, 1.0, 1.0), 0.0, 0.38, 0.85),
        "M_Home_Concrete": ("Concrete", (1.0, 1.0, 1.0), 0.0, 0.22, 0.4),
        "M_Home_Glass": ("Glass", (0.62, 0.82, 0.86), 0.06, 0.90, 1.0),
        "M_Home_Aluminum": ("Aluminum", (1.0, 1.0, 1.0), 0.86, 0.62, 1.2),
        "M_Home_Trim": ("Trim", (1.0, 1.0, 1.0), 0.0, 0.34, 0.5),
        "M_Home_Wood": ("Wood", (1.0, 1.0, 1.0), 0.0, 0.28, 0.7),
        "M_Home_Courtyard": ("Courtyard", (1.0, 1.0, 1.0), 0.0, 0.20, 0.55),
        "M_Home_Grime": ("Grime", (1.0, 1.0, 1.0), 0.0, 0.12, 0.6),
    }
    guids = {}
    for name, (stem, color, metal, smooth, tiling) in specs.items():
        rel = f"Assets/_Project/City/FabioBot17/Resources/FabioBot17Residential/{name}.mat"
        guids[name] = write_material(rel, name, maps[stem], color, metal, smooth, tiling)
    return guids
