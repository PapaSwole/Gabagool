#!/usr/bin/env python3
"""Pack CC0 PBR maps into Assets/_Project/City and write Unity materials/metas."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "Assets/_Project/City/Textures"
MAT = ROOT / "Assets/_Project/City/Materials"
CACHE = Path("/tmp/city_tex")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def ensure_folder(rel: str) -> None:
    path = ROOT / rel
    path.mkdir(parents=True, exist_ok=True)
    meta = Path(str(path) + ".meta")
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


def save_jpg(img: Image.Image, path: Path, quality: int = 90) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, "JPEG", quality=quality, optimize=True)


def save_png(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def load_rgb(path: Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def pack_mask(rough: Image.Image, metal: Image.Image | None, size: tuple[int, int]) -> Image.Image:
    rough = rough.convert("L").resize(size, Image.Resampling.LANCZOS)
    if metal is None:
        metal_l = Image.new("L", size, 0)
    else:
        metal_l = metal.convert("L").resize(size, Image.Resampling.LANCZOS)
    r = metal_l
    g = Image.new("L", size, 0)
    b = Image.new("L", size, 0)
    # smoothness = 1 - roughness
    a = Image.eval(rough, lambda p: 255 - p)
    return Image.merge("RGBA", (r, g, b, a))


def pack_occlusion(ao: Image.Image, size: tuple[int, int]) -> Image.Image:
    ao_l = ao.convert("L").resize(size, Image.Resampling.LANCZOS)
    z = Image.new("L", size, 0)
    return Image.merge("RGB", (z, ao_l, z))


def write_material(
    rel: str,
    name: str,
    albedo: str | None,
    normal: str | None,
    mask: str | None,
    occlusion: str | None,
    color: tuple[float, float, float],
    metallic: float,
    smoothness: float,
    tiling: float,
    emission: tuple[float, float, float] | None = None,
    transparent: bool = False,
) -> str:
    guid = guid_for(rel)
    keywords = []
    if normal:
        keywords.append("_NORMALMAP")
    if mask:
        keywords.append("_METALLICSPECGLOSSMAP")
    if occlusion:
        keywords.append("_OCCLUSIONMAP")
    if emission:
        keywords.append("_EMISSION")
    kw = "\n".join(f"  - {k}" for k in keywords) if keywords else "  []"
    if keywords:
        kw_block = "  m_ValidKeywords:\n" + "\n".join(f"  - {k}" for k in keywords)
    else:
        kw_block = "  m_ValidKeywords: []"

    def tex(guid_or_none: str | None) -> str:
        if not guid_or_none:
            return "{fileID: 0}"
        return f"{{fileID: 2800000, guid: {guid_or_none}, type: 3}}"

    em = emission or (0.0, 0.0, 0.0)
    lightmap = 2 if emission else 4
    surface = 1 if transparent else 0
    src, dst, zw = (5, 10, 0) if transparent else (1, 0, 1)
    render_type = "Transparent" if transparent else "Opaque"
    queue = 3000 if transparent else -1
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
{kw_block}
  m_InvalidKeywords: []
  m_LightmapFlags: {lightmap}
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: {queue}
  stringTagMap:
    RenderType: {render_type}
  disabledShaderPasses:
  - MOTIONVECTORS
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _BaseMap:
        m_Texture: {tex(albedo)}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {tex(normal)}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {tex(albedo)}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {tex(mask)}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {tex(occlusion)}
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
    - _DstBlend: {dst}
    - _EnvironmentReflections: 1
    - _Metallic: {metallic}
    - _OcclusionStrength: 1
    - _QueueOffset: 0
    - _ReceiveShadows: 1
    - _Smoothness: {smoothness}
    - _SpecularHighlights: 1
    - _SrcBlend: {src}
    - _Surface: {surface}
    - _WorkflowMode: 1
    - _ZWrite: {zw}
    m_Colors:
    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: {1 if not transparent else 0.55}}}
    - _Color: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: {1 if not transparent else 0.55}}}
    - _EmissionColor: {{r: {em[0]}, g: {em[1]}, b: {em[2]}, a: 1}}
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


def extract_acg(zip_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)


def find_acg(folder: Path, suffix: str) -> Path | None:
    hits = list(folder.glob(f"*_{suffix}.jpg"))
    return hits[0] if hits else None


def pack_set(name: str, albedo: Path, normal: Path, rough: Path, ao: Path | None, metal: Path | None, max_size: int) -> dict:
    alb = load_rgb(albedo)
    size = alb.size
    nrm = load_rgb(normal).resize(size, Image.Resampling.LANCZOS)
    rgh = load_rgb(rough)
    ao_img = load_rgb(ao) if ao and ao.exists() else Image.new("RGB", size, (255, 255, 255))
    metal_img = load_rgb(metal) if metal and metal.exists() else None
    alb_rel = f"Assets/_Project/City/Textures/{name}_Albedo.jpg"
    nrm_rel = f"Assets/_Project/City/Textures/{name}_Normal.jpg"
    mask_rel = f"Assets/_Project/City/Textures/{name}_Mask.png"
    occ_rel = f"Assets/_Project/City/Textures/{name}_Occlusion.jpg"
    save_jpg(alb, ROOT / alb_rel)
    save_jpg(nrm, ROOT / nrm_rel)
    save_png(pack_mask(rgh, metal_img, size), ROOT / mask_rel)
    save_jpg(pack_occlusion(ao_img, size), ROOT / occ_rel, quality=85)
    return {
        "albedo": write_texture_meta(alb_rel, "albedo", max_size),
        "normal": write_texture_meta(nrm_rel, "normal", max_size),
        "mask": write_texture_meta(mask_rel, "mask", max_size),
        "occlusion": write_texture_meta(occ_rel, "mask", max_size),
        "paths": {"albedo": alb_rel, "normal": nrm_rel, "mask": mask_rel, "occlusion": occ_rel},
    }


def ensure_downloads() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "ph").mkdir(exist_ok=True)
    (CACHE / "acg").mkdir(exist_ok=True)

    def need(path: Path, url: str) -> None:
        if path.exists() and path.stat().st_size > 1000:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fetch(url))

    ph = {
        "brick_wall_001_1k": ("brick_wall_001", "1k", "diffuse"),
        "white_stucco_1k": ("white_stucco", "1k", "diff"),
        "concrete_1k": ("concrete", "1k", "diff"),
        "painted_metal_shutter_1k": ("painted_metal_shutter", "1k", "diff"),
        "metal_plate_1k": ("metal_plate", "1k", "diff"),
        "bitumen_1k": ("bitumen", "1k", "diff"),
        "asphalt_02_2k": ("asphalt_02", "2k", "diff"),
        "concrete_pavement_2k": ("concrete_pavement", "2k", "diff"),
        "painted_plaster_wall_1k": ("painted_plaster_wall", "1k", "diff"),
    }
    for folder, (aid, res, diff_name) in ph.items():
        dest = CACHE / "ph" / folder
        dest.mkdir(parents=True, exist_ok=True)
        base = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{res}/{aid}/{aid}"
        need(dest / "diffuse.jpg", f"{base}_{diff_name}_{res}.jpg")
        need(dest / "nor_gl.jpg", f"{base}_nor_gl_{res}.jpg")
        need(dest / "rough.jpg", f"{base}_rough_{res}.jpg")
        need(dest / "ao.jpg", f"{base}_ao_{res}.jpg")
        if aid == "metal_plate":
            need(dest / "metal.jpg", f"{base}_metal_{res}.jpg")

    acg_ids = [
        "Asphalt025C_2K-JPG",
        "Concrete034_2K-JPG",
        "Bricks084_1K-JPG",
        "PaintedPlaster017_1K-JPG",
        "PaintedMetal004_1K-JPG",
        "Metal032_1K-JPG",
    ]
    for spec in acg_ids:
        zpath = CACHE / "acg" / f"{spec}.zip"
        if not zpath.exists() or zpath.stat().st_size < 1000:
            zpath.write_bytes(fetch(f"https://ambientcg.com/get?file={spec}.zip"))
        extract_acg(zpath, CACHE / "acg" / spec)


def pack_all() -> dict:
    ensure_downloads()
    for folder in [
        "Assets/_Project/City",
        "Assets/_Project/City/Textures",
        "Assets/_Project/City/Materials",
        "Assets/_Project/City/Meshes",
        "Assets/_Project/City/Meshes/Fremont",
        "Assets/_Project/City/Meshes/Shared",
        "Assets/_Project/City/Lighting",
        "Assets/_Project/City/Shaders",
    ]:
        ensure_folder(folder)

    ph = CACHE / "ph"
    acg = CACHE / "acg"
    sets = {}
    sets["Brick"] = pack_set(
        "Brick",
        ph / "brick_wall_001_1k/diffuse.jpg",
        ph / "brick_wall_001_1k/nor_gl.jpg",
        ph / "brick_wall_001_1k/rough.jpg",
        ph / "brick_wall_001_1k/ao.jpg",
        None,
        1024,
    )
    sets["Stucco"] = pack_set(
        "Stucco",
        ph / "white_stucco_1k/diffuse.jpg",
        ph / "white_stucco_1k/nor_gl.jpg",
        ph / "white_stucco_1k/rough.jpg",
        ph / "white_stucco_1k/ao.jpg",
        None,
        1024,
    )
    sets["Plaster"] = pack_set(
        "Plaster",
        ph / "painted_plaster_wall_1k/diffuse.jpg",
        ph / "painted_plaster_wall_1k/nor_gl.jpg",
        ph / "painted_plaster_wall_1k/rough.jpg",
        ph / "painted_plaster_wall_1k/ao.jpg",
        None,
        1024,
    )
    sets["Concrete"] = pack_set(
        "Concrete",
        ph / "concrete_1k/diffuse.jpg",
        ph / "concrete_1k/nor_gl.jpg",
        ph / "concrete_1k/rough.jpg",
        ph / "concrete_1k/ao.jpg",
        None,
        1024,
    )
    sets["PaintedMetal"] = pack_set(
        "PaintedMetal",
        find_acg(acg / "PaintedMetal004_1K-JPG", "Color"),
        find_acg(acg / "PaintedMetal004_1K-JPG", "NormalGL"),
        find_acg(acg / "PaintedMetal004_1K-JPG", "Roughness"),
        None,
        find_acg(acg / "PaintedMetal004_1K-JPG", "Metalness"),
        1024,
    )
    sets["Metal"] = pack_set(
        "Metal",
        ph / "metal_plate_1k/diffuse.jpg",
        ph / "metal_plate_1k/nor_gl.jpg",
        ph / "metal_plate_1k/rough.jpg",
        ph / "metal_plate_1k/ao.jpg",
        ph / "metal_plate_1k/metal.jpg",
        1024,
    )
    sets["Roof"] = pack_set(
        "Roof",
        ph / "bitumen_1k/diffuse.jpg",
        ph / "bitumen_1k/nor_gl.jpg",
        ph / "bitumen_1k/rough.jpg",
        ph / "bitumen_1k/ao.jpg",
        None,
        1024,
    )
    sets["Asphalt"] = pack_set(
        "Asphalt",
        find_acg(acg / "Asphalt025C_2K-JPG", "Color"),
        find_acg(acg / "Asphalt025C_2K-JPG", "NormalGL"),
        find_acg(acg / "Asphalt025C_2K-JPG", "Roughness"),
        find_acg(acg / "Asphalt025C_2K-JPG", "AmbientOcclusion"),
        None,
        2048,
    )
    sets["Sidewalk"] = pack_set(
        "Sidewalk",
        find_acg(acg / "Concrete034_2K-JPG", "Color"),
        find_acg(acg / "Concrete034_2K-JPG", "NormalGL"),
        find_acg(acg / "Concrete034_2K-JPG", "Roughness"),
        None,
        None,
        2048,
    )
    # Extra PH maps kept for variation / attribution completeness.
    sets["AsphaltPH"] = pack_set(
        "AsphaltPH",
        ph / "asphalt_02_2k/diffuse.jpg",
        ph / "asphalt_02_2k/nor_gl.jpg",
        ph / "asphalt_02_2k/rough.jpg",
        ph / "asphalt_02_2k/ao.jpg",
        None,
        2048,
    )
    sets["SidewalkPH"] = pack_set(
        "SidewalkPH",
        ph / "concrete_pavement_2k/diffuse.jpg",
        ph / "concrete_pavement_2k/nor_gl.jpg",
        ph / "concrete_pavement_2k/rough.jpg",
        ph / "concrete_pavement_2k/ao.jpg",
        None,
        2048,
    )
    sets["BrickACG"] = pack_set(
        "BrickACG",
        find_acg(acg / "Bricks084_1K-JPG", "Color"),
        find_acg(acg / "Bricks084_1K-JPG", "NormalGL"),
        find_acg(acg / "Bricks084_1K-JPG", "Roughness"),
        find_acg(acg / "Bricks084_1K-JPG", "AmbientOcclusion"),
        None,
        1024,
    )
    sets["PlasterACG"] = pack_set(
        "PlasterACG",
        find_acg(acg / "PaintedPlaster017_1K-JPG", "Color"),
        find_acg(acg / "PaintedPlaster017_1K-JPG", "NormalGL"),
        find_acg(acg / "PaintedPlaster017_1K-JPG", "Roughness"),
        None,
        None,
        1024,
    )

    guids = {}
    specs = [
        ("M_City_Brick", "Brick", (0.92, 0.88, 0.82), 0.0, 0.28, 0.5),
        ("M_City_BrickAlt", "BrickACG", (0.9, 0.86, 0.8), 0.0, 0.26, 0.5),
        ("M_City_Stucco", "Stucco", (0.96, 0.93, 0.86), 0.0, 0.32, 0.45),
        ("M_City_Plaster", "Plaster", (0.93, 0.86, 0.74), 0.0, 0.3, 0.45),
        ("M_City_PlasterAlt", "PlasterACG", (0.9, 0.84, 0.76), 0.0, 0.3, 0.45),
        ("M_City_Concrete", "Concrete", (0.78, 0.77, 0.74), 0.0, 0.22, 0.4),
        ("M_City_PaintedMetal", "PaintedMetal", (0.85, 0.85, 0.82), 0.15, 0.45, 0.7),
        ("M_City_Metal", "Metal", (0.7, 0.71, 0.72), 0.85, 0.55, 0.8),
        ("M_City_Roof", "Roof", (0.35, 0.34, 0.33), 0.0, 0.18, 0.35),
        ("M_City_Asphalt", "Asphalt", (0.55, 0.55, 0.55), 0.0, 0.18, 0.25),
        ("M_City_Sidewalk", "Sidewalk", (0.82, 0.8, 0.76), 0.0, 0.2, 0.35),
        ("M_City_Interior", "Plaster", (0.86, 0.84, 0.78), 0.0, 0.25, 0.4),
        ("M_City_Trim", "Concrete", (0.72, 0.68, 0.6), 0.0, 0.35, 0.6),
        ("M_City_Curb", "Concrete", (0.7, 0.69, 0.66), 0.0, 0.2, 0.5),
    ]
    for name, set_name, color, metal, smooth, tiling in specs:
        s = sets[set_name]
        rel = f"Assets/_Project/City/Materials/{name}.mat"
        guids[name] = write_material(
            rel, name, s["albedo"], s["normal"], s["mask"], s["occlusion"], color, metal, smooth, tiling
        )

    guids["M_City_Glass"] = write_material(
        "Assets/_Project/City/Materials/M_City_Glass.mat",
        "M_City_Glass",
        None,
        None,
        None,
        None,
        (0.18, 0.28, 0.32),
        0.08,
        0.94,
        1.0,
    )
    guids["M_City_Lane"] = write_material(
        "Assets/_Project/City/Materials/M_City_Lane.mat",
        "M_City_Lane",
        None,
        None,
        None,
        None,
        (0.92, 0.9, 0.78),
        0.0,
        0.25,
        1.0,
    )
    guids["M_City_Neon"] = write_material(
        "Assets/_Project/City/Materials/M_City_Neon.mat",
        "M_City_Neon",
        None,
        None,
        None,
        None,
        (1.0, 0.35, 0.55),
        0.0,
        0.6,
        1.0,
        emission=(4.5, 0.6, 1.8),
    )
    guids["M_City_Sign"] = write_material(
        "Assets/_Project/City/Materials/M_City_Sign.mat",
        "M_City_Sign",
        None,
        None,
        None,
        None,
        (0.85, 0.18, 0.16),
        0.05,
        0.4,
        1.0,
        emission=(0.35, 0.05, 0.04),
    )
    guids["M_City_Lamp"] = write_material(
        "Assets/_Project/City/Materials/M_City_Lamp.mat",
        "M_City_Lamp",
        None,
        None,
        None,
        None,
        (1.0, 0.92, 0.7),
        0.0,
        0.7,
        1.0,
        emission=(2.2, 1.8, 1.1),
    )
    guids["M_City_Ground"] = write_material(
        "Assets/_Project/City/Materials/M_City_Ground.mat",
        "M_City_Ground",
        sets["Concrete"]["albedo"],
        sets["Concrete"]["normal"],
        sets["Concrete"]["mask"],
        sets["Concrete"]["occlusion"],
        (0.55, 0.5, 0.42),
        0.0,
        0.12,
        0.15,
    )
    guids["M_City_Counter"] = write_material(
        "Assets/_Project/City/Materials/M_City_Counter.mat",
        "M_City_Counter",
        sets["PaintedMetal"]["albedo"],
        sets["PaintedMetal"]["normal"],
        sets["PaintedMetal"]["mask"],
        sets["PaintedMetal"]["occlusion"],
        (0.45, 0.28, 0.16),
        0.05,
        0.4,
        0.8,
    )

    (ROOT / "Assets/_Project/City/Materials/material_guids.json").write_text(json.dumps(guids, indent=2) + "\n")
    print(f"Packed {len(sets)} texture sets and {len(guids)} materials")
    weathered = ROOT / "Tools/CityPipeline/fabio_pbr_weathered/generate_library.py"
    if weathered.exists():
        import runpy
        runpy.run_path(str(weathered), run_name="__fabio_pbr_weathered__")
    return guids


if __name__ == "__main__":
    pack_all()
