#!/usr/bin/env python3
"""Procedural PBR maps and shared URP materials for Downtown Deco / glass towers."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/City/FabioBot15"
TEX = SLICE / "Textures"
MAT = SLICE / "Resources" / "FabioBot15Downtown"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"
SIZE = 512


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-fabio-bot-15:{path}".encode()).hexdigest()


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
    rgb = ((n * 0.5 + 0.5) * 255.0).clip(0, 255).astype(np.uint8)
    return rgb


def _save_rgb(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(arr.astype(np.uint8), "RGB").save(path, "JPEG", quality=90, optimize=True)


def _save_l(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(arr.clip(0, 255).astype(np.uint8), "L").save(path, "PNG", optimize=True)


def _pack_mask(rough: np.ndarray, metal: np.ndarray, ao: np.ndarray) -> Image.Image:
    r = Image.fromarray(metal.clip(0, 255).astype(np.uint8), "L")
    g = Image.fromarray(ao.clip(0, 255).astype(np.uint8), "L")
    b = Image.new("L", (SIZE, SIZE), 0)
    a = Image.fromarray((255 - rough).clip(0, 255).astype(np.uint8), "L")
    return Image.merge("RGBA", (r, g, b, a))


def _write_set(stem: str, albedo: np.ndarray, height: np.ndarray, rough: np.ndarray, metal: np.ndarray, ao: np.ndarray, n_strength: float) -> dict:
    TEX.mkdir(parents=True, exist_ok=True)
    albedo_rel = f"Assets/_Project/City/FabioBot15/Textures/{stem}_Albedo.jpg"
    normal_rel = f"Assets/_Project/City/FabioBot15/Textures/{stem}_Normal.jpg"
    mask_rel = f"Assets/_Project/City/FabioBot15/Textures/{stem}_Mask.png"
    occ_rel = f"Assets/_Project/City/FabioBot15/Textures/{stem}_Occlusion.jpg"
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
    rng = np.random.default_rng(15)
    fbm = _fbm(rng)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    out = {}

    # Sun-bleached terracotta glaze with grout joints.
    grout = ((xx % 64) < 3) | ((yy % 32) < 3)
    bleach = 0.55 + 0.45 * fbm
    terra = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    terra[..., 0] = 168 * bleach + 18 * fbm
    terra[..., 1] = 86 * bleach + 10 * fbm
    terra[..., 2] = 58 * bleach + 8 * fbm
    terra[grout] *= 0.62
    terra_h = 0.55 + 0.25 * fbm
    terra_h[grout] = 0.18
    terra_r = 140 + 50 * (1.0 - fbm)
    terra_r[grout] = 210
    terra_ao = np.where(grout, 140, 230).astype(np.float64)
    # Grime streaks from the top of the tile, used as shared weathering.
    streaks = np.clip((yy / SIZE) * 0.35 + 0.15 * _noise(rng, 8), 0, 1)
    terra *= (1.0 - 0.18 * streaks[..., None])
    out["Terracotta"] = _write_set("Terracotta", terra, terra_h, terra_r, np.zeros_like(terra_r), terra_ao, 5.0)

    # Board-formed concrete with horizontal form boards and tie holes.
    boards = 0.5 + 0.5 * np.sin(yy / 18.0)
    concrete = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    base = 150 + 28 * fbm
    concrete[..., 0] = base * 0.98
    concrete[..., 1] = base * 0.97
    concrete[..., 2] = base * 0.93
    concrete *= (0.88 + 0.12 * boards)[..., None]
    holes = ((xx % 96) - 48) ** 2 + ((yy % 72) - 36) ** 2 < 10
    concrete[holes] *= 0.7
    conc_h = 0.45 + 0.2 * fbm + 0.08 * boards
    conc_h[holes] = 0.15
    conc_r = 175 + 40 * (1.0 - fbm)
    conc_ao = 200 + 40 * fbm
    conc_ao[holes] = 120
    out["Concrete"] = _write_set("Concrete", concrete, conc_h, conc_r, np.zeros_like(conc_r), conc_ao, 3.5)

    # Blue-green curtain-wall glass with faint pane dirt.
    glass = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    glass[..., 0] = 28 + 10 * fbm
    glass[..., 1] = 78 + 18 * fbm
    glass[..., 2] = 86 + 16 * fbm
    pane = ((xx % 85) < 2) | ((yy % 110) < 2)
    glass[pane] *= 0.75
    glass_h = 0.5 + 0.04 * fbm
    glass_r = 18 + 22 * fbm
    glass_r[pane] = 70
    glass_m = np.full((SIZE, SIZE), 18.0)
    glass_ao = np.full((SIZE, SIZE), 245.0)
    out["Glass"] = _write_set("Glass", glass, glass_h, glass_r, glass_m, glass_ao, 1.2)

    # Brushed aluminum mullions.
    brush = 0.5 + 0.5 * np.sin(xx * 1.7 + 8 * fbm)
    alum = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    tone = 168 + 22 * brush + 10 * fbm
    alum[..., 0] = tone
    alum[..., 1] = tone + 2
    alum[..., 2] = tone + 6
    alum_h = 0.5 + 0.08 * brush
    alum_r = 55 + 40 * (1.0 - brush)
    alum_m = np.full((SIZE, SIZE), 230.0)
    alum_ao = 210 + 30 * brush
    out["Aluminum"] = _write_set("Aluminum", alum, alum_h, alum_r, alum_m, alum_ao, 2.4)

    # Cream ornamental trim / crown.
    trim = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    trim[..., 0] = 206 + 16 * fbm
    trim[..., 1] = 190 + 14 * fbm
    trim[..., 2] = 162 + 12 * fbm
    trim_h = 0.5 + 0.2 * fbm
    trim_r = 120 + 40 * (1 - fbm)
    trim_ao = 220 + 20 * fbm
    out["Trim"] = _write_set("Trim", trim, trim_h, trim_r, np.zeros_like(trim_r), trim_ao, 3.0)

    # Aged downtown roof membrane.
    roof = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    roof[..., 0] = 62 + 18 * fbm
    roof[..., 1] = 60 + 16 * fbm
    roof[..., 2] = 56 + 14 * fbm
    roof_h = 0.4 + 0.3 * fbm
    roof_r = 190 + 30 * (1 - fbm)
    roof_ao = 180 + 40 * fbm
    out["Roof"] = _write_set("Roof", roof, roof_h, roof_r, np.zeros_like(roof_r), roof_ao, 2.8)

    # Recessed window glass, slightly darker than curtain wall.
    win = glass.copy()
    win *= 0.72
    win_r = glass_r + 12
    out["Window"] = _write_set("Window", win, glass_h, win_r, glass_m, glass_ao, 1.0)

    # Dark AO / grime band for wall bases and sill streaks.
    grime = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    grime[..., 0] = 38 + 10 * fbm
    grime[..., 1] = 34 + 8 * fbm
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
        "Assets/_Project/City/FabioBot15",
        "Assets/_Project/City/FabioBot15/Textures",
        "Assets/_Project/City/FabioBot15/Resources",
        "Assets/_Project/City/FabioBot15/Resources/FabioBot15Downtown",
        "Assets/_Project/City/Runtime/FabioBot15",
    ]:
        ensure_folder(rel)
    maps = generate_textures()
    specs = {
        "M_Downtown_Terracotta": ("Terracotta", (1.0, 1.0, 1.0), 0.0, 0.28, 0.35),
        "M_Downtown_Concrete": ("Concrete", (1.0, 1.0, 1.0), 0.0, 0.22, 0.4),
        "M_Downtown_Glass": ("Glass", (0.72, 0.95, 0.98), 0.08, 0.92, 1.0),
        "M_Downtown_Aluminum": ("Aluminum", (1.0, 1.0, 1.0), 0.86, 0.62, 1.2),
        "M_Downtown_Trim": ("Trim", (1.0, 1.0, 1.0), 0.0, 0.34, 0.5),
        "M_Downtown_Roof": ("Roof", (1.0, 1.0, 1.0), 0.04, 0.18, 0.45),
        "M_Downtown_Window": ("Window", (0.55, 0.78, 0.82), 0.06, 0.88, 1.0),
        "M_Downtown_Grime": ("Grime", (1.0, 1.0, 1.0), 0.0, 0.12, 0.6),
    }
    guids = {}
    for name, (stem, color, metal, smooth, tiling) in specs.items():
        rel = f"Assets/_Project/City/FabioBot15/Resources/FabioBot15Downtown/{name}.mat"
        guids[name] = write_material(rel, name, maps[stem], color, metal, smooth, tiling)
    return guids
