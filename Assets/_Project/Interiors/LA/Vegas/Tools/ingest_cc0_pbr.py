#!/usr/bin/env python3
"""Unpack ambientCG 2K CC0 zips into Vegas PBR textures and URP Lit materials."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[6]
VEGAS = ROOT / "Assets/_Project/Interiors/LA/Vegas"
TEX = VEGAS / "Textures"
MATS = VEGAS / "Materials"
SRC = Path("/tmp/cc0dl")

SETS = {
    "Carpet016": {"mat": "M_Vegas_Carpet", "metal": 0.0, "smooth": 0.18, "hero": False},
    "Marble012": {"mat": "M_Vegas_Marble", "metal": 0.05, "smooth": 0.72, "hero": True},
    "WoodFloor051": {"mat": "M_Vegas_WoodFloor", "metal": 0.0, "smooth": 0.42, "hero": False},
    "Wood062": {"mat": "M_Vegas_Millwork", "metal": 0.0, "smooth": 0.38, "hero": False},
    "Fabric051": {"mat": "M_Vegas_Fabric", "metal": 0.0, "smooth": 0.22, "hero": False},
    "Leather024": {"mat": "M_Vegas_Leather", "metal": 0.0, "smooth": 0.46, "hero": False},
    "Tiles074": {"mat": "M_Vegas_Tile", "metal": 0.02, "smooth": 0.55, "hero": False},
    "Metal032": {"mat": "M_Vegas_Metal", "metal": 0.85, "smooth": 0.62, "hero": False},
    "PaintedPlaster017": {"mat": "M_Vegas_Plaster", "metal": 0.0, "smooth": 0.28, "hero": False},
}


def guid_for(path: str) -> str:
    return hashlib.md5(("fabio-la-int-6-vegas-pbr:" + path).encode("utf-8")).hexdigest()


def write_folder_meta(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
    )


def write_tex_meta(path: Path, normal: bool, srgb: bool) -> str:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    guid = guid_for(rel)
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "TextureImporter:\n"
        "  internalIDToNameTable: []\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 13\n"
        "  mipmaps:\n"
        "    mipMapMode: 0\n"
        "    enableMipMap: 1\n"
        f"    sRGBTexture: {1 if srgb else 0}\n"
        "    linearTexture: 0\n"
        "    fadeOut: 0\n"
        "    borderMipMap: 0\n"
        "    mipMapsPreserveCoverage: 0\n"
        "    alphaTestReferenceValue: 0.5\n"
        "    mipMapFadeDistanceStart: 1\n"
        "    mipMapFadeDistanceEnd: 3\n"
        "  bumpmap:\n"
        "    convertToNormalMap: 0\n"
        f"    externalNormalMap: {1 if normal else 0}\n"
        "    heightScale: 0.25\n"
        "    normalMapFilter: 0\n"
        "    flipGreenChannel: 0\n"
        "  isReadable: 0\n"
        "  streamingMipmaps: 1\n"
        "  streamingMipmapsPriority: 0\n"
        "  vTOnly: 0\n"
        "  ignoreMipmapLimit: 0\n"
        "  grayScaleToAlpha: 0\n"
        "  generateCubemap: 6\n"
        "  cubemapConvolution: 0\n"
        "  seamlessCubemap: 0\n"
        "  textureFormat: 1\n"
        "  maxTextureSize: 2048\n"
        "  textureSettings:\n"
        "    serializedVersion: 2\n"
        "    filterMode: 2\n"
        "    aniso: 8\n"
        "    mipBias: 0\n"
        "    wrapU: 0\n"
        "    wrapV: 0\n"
        "    wrapW: 0\n"
        "  nPOTScale: 1\n"
        "  lightmap: 0\n"
        "  compressionQuality: 50\n"
        "  spriteMode: 0\n"
        "  spriteExtrude: 1\n"
        "  spriteMeshType: 1\n"
        "  alignment: 0\n"
        "  spritePivot: {x: 0.5, y: 0.5}\n"
        "  spritePixelsToUnits: 100\n"
        "  spriteBorder: {x: 0, y: 0, z: 0, w: 0}\n"
        "  spriteGenerateFallbackPhysicsShape: 1\n"
        "  alphaUsage: 1\n"
        "  alphaIsTransparency: 0\n"
        "  spriteTessellationDetail: -1\n"
        f"  textureType: {1 if normal else 0}\n"
        "  textureShape: 1\n"
        "  singleChannelComponent: 0\n"
        "  flipbookRows: 1\n"
        "  flipbookColumns: 1\n"
        "  maxTextureSizeSet: 0\n"
        "  compressionQualitySet: 0\n"
        "  textureFormatSet: 0\n"
        "  ignorePngGamma: 0\n"
        "  applyGammaDecoding: 0\n"
        "  swizzle: 50462976\n"
        "  cookieLightType: 0\n"
        "  platformSettings:\n"
        "  - serializedVersion: 4\n"
        "    buildTarget: DefaultTexturePlatform\n"
        "    maxTextureSize: 2048\n"
        "    resizeAlgorithm: 0\n"
        "    textureFormat: -1\n"
        "    textureCompression: 1\n"
        "    compressionQuality: 50\n"
        "    crunchedCompression: 0\n"
        "    allowsAlphaSplitting: 0\n"
        "    overridden: 0\n"
        "    ignorePlatformSupport: 0\n"
        "    androidETC2FallbackOverride: 0\n"
        "    forceMaximumCompressionQuality_BC6H_BC7: 0\n"
        "  spriteSheet:\n"
        "    serializedVersion: 2\n"
        "    sprites: []\n"
        "    outline: []\n"
        "    physicsShape: []\n"
        "    bones: []\n"
        "    spriteID: \n"
        "    internalID: 0\n"
        "    vertices: []\n"
        "    indices: \n"
        "    edges: []\n"
        "    weights: []\n"
        "    secondaryTextures: []\n"
        "    nameFileIdTable: {}\n"
        "  mipmapLimitGroupName: \n"
        "  pSDRemoveMatte: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
    )
    return guid


def write_mat_meta(path: Path) -> str:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    guid = guid_for(rel)
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 2100000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
    )
    return guid


def find_member(zf: zipfile.ZipFile, suffix: str) -> str | None:
    for name in zf.namelist():
        if name.endswith(suffix):
            return name
    return None


def extract_map(zf: zipfile.ZipFile, suffix: str, dest: Path) -> Path | None:
    member = find_member(zf, suffix)
    if not member:
        return None
    dest.write_bytes(zf.read(member))
    return dest


def pack_mask(rough: Path | None, ao: Path | None, metal: Path | None, dest: Path, metal_fallback: float) -> None:
    if rough:
        rimg = Image.open(rough).convert("L")
    else:
        rimg = Image.new("L", (2048, 2048), 160)
    size = rimg.size
    aoimg = Image.open(ao).convert("L").resize(size) if ao else Image.new("L", size, 255)
    if metal:
        mimg = Image.open(metal).convert("L").resize(size)
    else:
        mimg = Image.new("L", size, int(metal_fallback * 255))
    smooth = rimg.point(lambda v: 255 - v)
    Image.merge("RGBA", (mimg, aoimg, Image.new("L", size, 0), smooth)).save(dest)


def material_yaml(name, albedo, normal, mask, height, metallic, smoothness) -> str:
    keywords = ["_NORMALMAP", "_METALLICSPECGLOSSMAP"]
    if height:
        keywords.append("_PARALLAXMAP")
    kw = "\n".join(f"  - {k}" for k in keywords)
    height_line = (
        f"    - _ParallaxMap:\n        m_Texture: {{fileID: 2800000, guid: {height}, type: 3}}\n"
        "        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n"
        if height
        else ""
    )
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
{kw}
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
        m_Texture: {{fileID: 2800000, guid: {albedo}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {normal}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {{fileID: 2800000, guid: {mask}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {{fileID: 2800000, guid: {mask}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
{height_line}    - _MainTex:
        m_Texture: {{fileID: 2800000, guid: {albedo}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Metallic: {metallic}
    - _Smoothness: {smoothness}
    - _BumpScale: 1
    - _Parallax: 0.02
    - _OcclusionStrength: 1
    - _Surface: 0
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: 1, g: 1, b: 1, a: 1}}
    - _Color: {{r: 1, g: 1, b: 1, a: 1}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""


def main() -> None:
    TEX.mkdir(parents=True, exist_ok=True)
    MATS.mkdir(parents=True, exist_ok=True)
    write_folder_meta(TEX)
    write_folder_meta(MATS)
    guids = {}
    for asset, info in SETS.items():
        zpath = SRC / f"{asset}.zip"
        folder = TEX / asset
        folder.mkdir(parents=True, exist_ok=True)
        write_folder_meta(folder)
        with zipfile.ZipFile(zpath) as zf:
            albedo = extract_map(zf, "_Color.jpg", folder / f"{asset}_Albedo.jpg")
            normal = extract_map(zf, "_NormalGL.jpg", folder / f"{asset}_Normal.jpg")
            rough = extract_map(zf, "_Roughness.jpg", folder / f"{asset}_Roughness.jpg")
            ao = extract_map(zf, "_AmbientOcclusion.jpg", folder / f"{asset}_AO.jpg")
            height = extract_map(zf, "_Displacement.jpg", folder / f"{asset}_Height.jpg")
            metal = extract_map(zf, "_Metalness.jpg", folder / f"{asset}_Metalness.jpg")
        if albedo is None or normal is None:
            raise SystemExit(f"missing maps for {asset}")
        ag = write_tex_meta(albedo, False, True)
        ng = write_tex_meta(normal, True, False)
        if rough:
            write_tex_meta(rough, False, False)
        if ao:
            write_tex_meta(ao, False, False)
        hg = write_tex_meta(height, False, False) if height else None
        if metal:
            write_tex_meta(metal, False, False)
        mask = folder / f"{asset}_Mask.png"
        pack_mask(rough, ao, metal, mask, info["metal"])
        mg = write_tex_meta(mask, False, False)
        mat_path = MATS / f"{info['mat']}.mat"
        mat_path.write_text(
            material_yaml(info["mat"], ag, ng, mg, hg, info["metal"], info["smooth"]),
            encoding="utf-8",
        )
        guids[info["mat"]] = write_mat_meta(mat_path)
        print("ingested", asset, guids[info["mat"]])

    # Wear decal atlas from carpet AO, used as a grime overlay source.
    wear = TEX / "T_Vegas_WearDecal.jpg"
    ao = Image.open(TEX / "Carpet016" / "Carpet016_AO.jpg").convert("L").resize((1024, 1024))
    Image.merge("RGB", (ao, ao, ao)).save(wear, quality=85)
    write_tex_meta(wear, False, False)
    (VEGAS / "Tools" / "pbr_material_guids.json").write_text(
        __import__("json").dumps(guids, indent=2), encoding="utf-8"
    )
    print("wrote", len(guids), "PBR materials")


if __name__ == "__main__":
    main()
