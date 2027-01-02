#!/usr/bin/env python3
"""Procedural PBR maps and shared URP materials for Fabio-bot-18 street level."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/City/FabioBot18"
TEX = SLICE / "Textures"
MAT = SLICE / "Resources" / "FabioBot18Street"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"
SIZE = 512

MATERIALS = {
    "M_Street_Sidewalk": ("Sidewalk", 0.42, 0.18, 0.0),
    "M_Street_Joint": ("Joint", 0.55, 0.12, 0.0),
    "M_Street_Curb": ("Curb", 0.48, 0.16, 0.0),
    "M_Street_Alley": ("Alley", 0.28, 0.14, 0.0),
    "M_Street_PalmTrunk": ("PalmTrunk", 0.7, 0.22, 0.0),
    "M_Street_PalmFrond": ("PalmFrond", 0.55, 0.18, 0.0),
    "M_Street_PoleWood": ("PoleWood", 0.65, 0.2, 0.0),
    "M_Street_Wire": ("Wire", 1.2, 0.42, 0.72),
    "M_Street_Dumpster": ("Dumpster", 0.5, 0.38, 0.55),
    "M_Street_DumpsterLid": ("DumpsterLid", 0.6, 0.28, 0.62),
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-fabio-bot-18:{path}".encode()).hexdigest()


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


def write_script_meta(rel: str, execution_order: int = 0) -> None:
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        f"  executionOrder: {execution_order}\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_text_meta(rel: str) -> None:
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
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


def write_material_meta(rel: str) -> str:
    guid = guid_for(rel)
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
    albedo_rel = f"Assets/_Project/City/FabioBot18/Textures/{stem}_Albedo.jpg"
    normal_rel = f"Assets/_Project/City/FabioBot18/Textures/{stem}_Normal.jpg"
    mask_rel = f"Assets/_Project/City/FabioBot18/Textures/{stem}_Mask.png"
    occ_rel = f"Assets/_Project/City/FabioBot18/Textures/{stem}_Occlusion.jpg"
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
    rng = np.random.default_rng(18)
    fbm = _fbm(rng)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    out = {}

    # Sun-bleached sidewalk concrete with faint aggregate and expansion-joint dirt.
    joints = ((xx % 96) < 3) | ((yy % 128) < 3)
    bleach = 0.72 + 0.28 * fbm
    sidewalk = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    sidewalk[..., 0] = 188 * bleach
    sidewalk[..., 1] = 184 * bleach
    sidewalk[..., 2] = 172 * bleach
    sidewalk[joints] *= 0.55
    grit = _noise(rng, 4)
    sidewalk *= (0.92 + 0.08 * grit)[..., None]
    side_h = 0.52 + 0.18 * fbm
    side_h[joints] = 0.16
    side_r = 168 + 42 * (1.0 - fbm)
    side_r[joints] = 220
    side_ao = np.where(joints, 120, 220 + 20 * fbm)
    out["Sidewalk"] = _write_set("Sidewalk", sidewalk, side_h, side_r, np.zeros_like(side_r), side_ao, 4.2)

    joint = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    joint[..., 0] = 78 + 18 * fbm
    joint[..., 1] = 74 + 16 * fbm
    joint[..., 2] = 68 + 14 * fbm
    joint_h = 0.22 + 0.1 * fbm
    joint_r = 210 + 20 * (1.0 - fbm)
    joint_ao = 90 + 30 * fbm
    out["Joint"] = _write_set("Joint", joint, joint_h, joint_r, np.zeros_like(joint_r), joint_ao, 3.0)

    curb = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    curb_base = 158 + 22 * fbm
    curb[..., 0] = curb_base * 0.99
    curb[..., 1] = curb_base * 0.97
    curb[..., 2] = curb_base * 0.92
    curb_face = yy > 340
    curb[curb_face] *= 0.82
    curb_h = 0.48 + 0.16 * fbm
    curb_h[curb_face] *= 0.85
    curb_r = 160 + 36 * (1.0 - fbm)
    curb_ao = 190 + 30 * fbm
    curb_ao[curb_face] = 130
    out["Curb"] = _write_set("Curb", curb, curb_h, curb_r, np.zeros_like(curb_r), curb_ao, 3.6)

    cracks = (_noise(rng, 6) > 0.78) & (_noise(rng, 18) > 0.45)
    alley = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    alley_base = 62 + 18 * fbm
    alley[..., 0] = alley_base * 1.02
    alley[..., 1] = alley_base * 0.98
    alley[..., 2] = alley_base * 0.92
    alley[cracks] *= 0.62
    oil = _noise(rng, 22) > 0.82
    alley[oil] *= 0.7
    alley_h = 0.4 + 0.22 * fbm
    alley_h[cracks] = 0.12
    alley_r = 188 + 30 * (1.0 - fbm)
    alley_ao = 170 + 40 * fbm
    alley_ao[cracks] = 100
    out["Alley"] = _write_set("Alley", alley, alley_h, alley_r, np.zeros_like(alley_r), alley_ao, 4.8)

    rings = 0.5 + 0.5 * np.sin(yy / 7.5)
    trunk = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    trunk[..., 0] = 118 * (0.7 + 0.3 * fbm) + 18 * rings
    trunk[..., 1] = 82 * (0.7 + 0.3 * fbm) + 10 * rings
    trunk[..., 2] = 48 * (0.7 + 0.3 * fbm)
    trunk_h = 0.4 + 0.25 * rings + 0.12 * fbm
    trunk_r = 175 + 30 * (1.0 - fbm)
    trunk_ao = 180 + 40 * rings
    out["PalmTrunk"] = _write_set("PalmTrunk", trunk, trunk_h, trunk_r, np.zeros_like(trunk_r), trunk_ao, 5.5)

    veins = np.abs(np.sin(xx / 9.0 + yy / 40.0))
    frond = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    frond[..., 0] = 42 + 28 * fbm + 10 * veins
    frond[..., 1] = 92 + 36 * fbm + 18 * veins
    frond[..., 2] = 34 + 16 * fbm
    frond_h = 0.45 + 0.2 * veins + 0.1 * fbm
    frond_r = 150 + 40 * (1.0 - fbm)
    frond_ao = 200 + 30 * veins
    out["PalmFrond"] = _write_set("PalmFrond", frond, frond_h, frond_r, np.zeros_like(frond_r), frond_ao, 4.0)

    grain = 0.5 + 0.5 * np.sin(xx / 5.5 + 0.4 * np.sin(yy / 28.0))
    wood = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    wood[..., 0] = 92 + 28 * grain + 12 * fbm
    wood[..., 1] = 68 + 18 * grain + 8 * fbm
    wood[..., 2] = 42 + 10 * grain
    wood_h = 0.42 + 0.22 * grain
    wood_r = 170 + 35 * (1.0 - grain)
    wood_ao = 185 + 30 * grain
    out["PoleWood"] = _write_set("PoleWood", wood, wood_h, wood_r, np.zeros_like(wood_r), wood_ao, 4.4)

    wire = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    wire[..., 0] = 38 + 10 * fbm
    wire[..., 1] = 38 + 10 * fbm
    wire[..., 2] = 40 + 10 * fbm
    wire_h = 0.5 + 0.04 * fbm
    wire_r = 70 + 30 * fbm
    wire_m = np.full((SIZE, SIZE), 210.0)
    wire_ao = 210 + 20 * fbm
    out["Wire"] = _write_set("Wire", wire, wire_h, wire_r, wire_m, wire_ao, 2.2)

    rust = _noise(rng, 10)
    dump = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    dump[..., 0] = 46 + 18 * fbm + 40 * np.clip(rust - 0.7, 0, 1)
    dump[..., 1] = 78 + 16 * fbm
    dump[..., 2] = 52 + 12 * fbm
    dump_h = 0.5 + 0.12 * fbm
    dump_r = 95 + 50 * fbm
    dump_m = np.full((SIZE, SIZE), 160.0)
    dump_ao = 190 + 30 * fbm
    out["Dumpster"] = _write_set("Dumpster", dump, dump_h, dump_r, dump_m, dump_ao, 3.2)

    lid = dump * 0.72
    lid_r = dump_r + 20
    out["DumpsterLid"] = _write_set("DumpsterLid", lid, dump_h, lid_r, dump_m, dump_ao, 3.0)
    return out


def write_material(name: str, maps: dict, tiling: float, smoothness: float, metallic: float) -> None:
    MAT.mkdir(parents=True, exist_ok=True)
    rel = f"Assets/_Project/City/FabioBot18/Resources/FabioBot18Street/{name}.mat"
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
    - _BaseColor: {{r: 1.0, g: 1.0, b: 1.0, a: 1}}
    - _Color: {{r: 1.0, g: 1.0, b: 1.0, a: 1}}
    - _EmissionColor: {{r: 0.0, g: 0.0, b: 0.0, a: 1}}
    - _SpecColor: {{r: 0.2, g: 0.2, b: 0.2, a: 1}}
  m_BuildTextureStacks: []
"""
    )
    write_material_meta(rel)


def build_assets() -> None:
    for rel in [
        "Assets/_Project/City/FabioBot18",
        "Assets/_Project/City/FabioBot18/Textures",
        "Assets/_Project/City/FabioBot18/Resources",
        "Assets/_Project/City/FabioBot18/Resources/FabioBot18Street",
        "Assets/_Project/City/Runtime/FabioBot18",
        "Tools/CityPipeline/fabio_bot_18",
    ]:
        ensure_folder(rel)

    maps = generate_textures()
    for name, (stem, tiling, smoothness, metallic) in MATERIALS.items():
        write_material(name, maps[stem], tiling, smoothness, metallic)
