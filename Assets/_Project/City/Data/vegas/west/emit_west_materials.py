#!/usr/bin/env python3
"""Write Vegas West URP Lit materials bound to CC0 albedo, normal, mask, and AO."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
MAT_DIR = ROOT / "Assets/_Project/City/Vegas/West/Materials"
TEX_DIR = ROOT / "Assets/_Project/City/Vegas/West/Textures/travertine"
SHADER = "933532a4fcc9baf4fa0491de14d08ed7"


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-vegas-west:{path}".encode()).hexdigest()


def write_meta(path: Path, guid: str, kind: str) -> None:
    if kind == "folder":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "mat":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 2100000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    else:
        normal = kind == "normal"
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextureImporter:\n"
            "  internalIDToNameTable: []\n"
            "  externalObjects: {}\n"
            "  serializedVersion: 13\n"
            "  mipmaps:\n"
            "    mipMapMode: 0\n"
            "    enableMipMap: 1\n"
            f"    sRGBTexture: {0 if normal or kind == 'linear' else 1}\n"
            "    linearTexture: 0\n"
            "    fadeOut: 0\n"
            "    borderMipMap: 0\n"
            "    mipMapsPreserveCoverage: 0\n"
            "    alphaTestReferenceValue: 0.5\n"
            "    mipMapFadeDistanceStart: 1\n"
            "    mipMapFadeDistanceEnd: 3\n"
            "  bumpmap:\n"
            "    convertToNormalMap: 0\n"
            "    externalNormalMap: 0\n"
            "    heightScale: 0.25\n"
            "    normalMapFilter: 0\n"
            "    flipGreenChannel: 0\n"
            "  isReadable: 0\n"
            "  streamingMipmaps: 1\n"
            "  streamingMipmapsPriority: 0\n"
            "  grayScaleToAlpha: 0\n"
            "  generateCubemap: 6\n"
            "  cubemapConvolution: 0\n"
            "  seamlessCubemap: 0\n"
            "  textureFormat: 1\n"
            "  maxTextureSize: 1024\n"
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
            "    maxTextureSize: 1024\n"
            "    resizeAlgorithm: 0\n"
            "    textureFormat: -1\n"
            "    textureCompression: 1\n"
            "    compressionQuality: 50\n"
            "    crunchedCompression: 0\n"
            "    allowsAlphaSplitting: 0\n"
            "    overridden: 0\n"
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
            "  assetBundleVariant: \n"
        )
    path.write_text(body)


def tex_ref(guid: str | None, scale: float = 0.5) -> str:
    if not guid:
        return "        m_Texture: {fileID: 0}\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}"
    return (
        f"        m_Texture: {{fileID: 2800000, guid: {guid}, type: 3}}\n"
        f"        m_Scale: {{x: {scale}, y: {scale}}}\n"
        "        m_Offset: {x: 0, y: 0}"
    )


def material_yaml(name, albedo, normal, mask, ao, color, metallic, smoothness, scale) -> str:
    keywords = []
    if normal:
        keywords.append("_NORMALMAP")
    if mask:
        keywords.append("_METALLICSPECGLOSSMAP")
    if ao:
        keywords.append("_OCCLUSIONMAP")
    kw = "\n".join(f"  - {k}" for k in keywords) if keywords else "  []"
    if keywords:
        kw_block = "  m_ValidKeywords:\n" + kw
    else:
        kw_block = "  m_ValidKeywords: []"
    r, g, b = color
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
  m_Shader: {{fileID: 4800000, guid: {SHADER}, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
{kw_block}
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
{tex_ref(albedo, scale)}
    - _BumpMap:
{tex_ref(normal, 1)}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
{tex_ref(albedo, scale)}
    - _MetallicGlossMap:
{tex_ref(mask, 1)}
    - _OcclusionMap:
{tex_ref(ao, 1)}
    - _SpecGlossMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _BumpScale: 1
    - _Cull: 2
    - _EnvironmentReflections: 1
    - _Metallic: {metallic}
    - _OcclusionStrength: 1
    - _Smoothness: {smoothness}
    - _SpecularHighlights: 1
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _Color: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
  m_BuildTextureStacks: []
"""


def ensure_travertine_metas() -> dict[str, str]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    folder = TEX_DIR.parent
    folder_meta = Path(str(folder) + ".meta")
    if not folder_meta.exists():
        write_meta(folder_meta, guid_for("Assets/_Project/City/Vegas/West/Textures"), "folder")
    trav_meta = Path(str(TEX_DIR) + ".meta")
    if not trav_meta.exists():
        write_meta(trav_meta, guid_for("Assets/_Project/City/Vegas/West/Textures/travertine"), "folder")
    kinds = {
        "travertine_albedo.jpg": "color",
        "travertine_normal.jpg": "normal",
        "travertine_mask.png": "linear",
        "travertine_ao.jpg": "linear",
        "travertine_roughness.jpg": "linear",
    }
    guids = {}
    for name, kind in kinds.items():
        path = TEX_DIR / name
        if not path.exists():
            raise SystemExit(f"missing {path}")
        meta = Path(str(path) + ".meta")
        guid = guid_for(f"Assets/_Project/City/Vegas/West/Textures/travertine/{name}")
        write_meta(meta, guid, kind)
        guids[name] = guid
    return guids


def main() -> None:
    MAT_DIR.mkdir(parents=True, exist_ok=True)
    mat_folder_meta = Path(str(MAT_DIR) + ".meta")
    write_meta(mat_folder_meta, guid_for("Assets/_Project/City/Vegas/West/Materials"), "folder")
    trav = ensure_travertine_metas()
    # Existing CC0 GUIDs already committed with the pack.
    specs = {
        "stucco": ("M_West_Stucco", "d8005069e87e4980b72655b3525e4cc1", "d1534cd6c2f74528868b6243e1bc7327", "c470aaa5e27e41d49bf415bc3e4cdf89", "3408c335fb1c48478fc785729d720aa0", (0.93, 0.88, 0.78), 0.0, 0.28, 0.5),
        "plaster": ("M_West_Plaster", "a63a731e7ccd4e73a0eb971aba272d11", "9df7c8f78ff24be3a19fa8580abe3852", "597a45139fe54302b59a5ddb29fdcc30", "36f57c0b9da04da1a83da8f47aed14e2", (0.86, 0.78, 0.66), 0.0, 0.32, 0.5),
        "trim": ("M_West_Trim", "bac4c85a4f0d45f68a3b27de2831dee2", "2b271b464b2c4fadba893d4d0f889437", "067e0bf3df3042c2848d8223c8ff8d1f", "91dba8503efa44a6807403eead8b4c7a", (0.78, 0.72, 0.62), 0.0, 0.4, 0.7),
        "concrete": ("M_West_Concrete", "fdb32858ea7442c3a14c74b797be38d4", "3131f051faae4f0d92577d898ad5fb78", "29e41742d21b41a79a6cb9704312e325", "70c19a200ab34942ba8cc575b98c21c8", (0.72, 0.70, 0.66), 0.0, 0.35, 0.45),
        "travertine": ("M_West_Travertine", trav["travertine_albedo.jpg"], trav["travertine_normal.jpg"], trav["travertine_mask.png"], trav["travertine_ao.jpg"], (0.90, 0.84, 0.72), 0.02, 0.42, 0.4),
        "tile": ("M_West_Tile", "fdc24d97e24d42cc87cf18aebfed8a06", "cc599e9e80584de0b5dcbcea68928911", "9f512cc2abd84a9991864ea1a132f2de", "fc07454ef07a4310b59b2f7877c7398b", (0.72, 0.38, 0.24), 0.0, 0.38, 0.55),
        "roof": ("M_West_Roof", "3fe087d27b2c4085affc6d3703171fdc", "7d8af5d0db10495e8a8f646007941ccb", "3fa66684f8aa435f961f6351322bc1a8", None, (0.55, 0.52, 0.48), 0.0, 0.3, 0.4),
        "metal": ("M_West_Metal", "143b62e4561645a9b0d279ec1afa61de", "12d760bea626409690ea7e9c6c824f82", "383f9ef762bc4830b43a5f093f97aa67", None, (0.62, 0.60, 0.56), 0.85, 0.55, 0.8),
        "bronze": ("M_West_Bronze", "143b62e4561645a9b0d279ec1afa61de", "12d760bea626409690ea7e9c6c824f82", "383f9ef762bc4830b43a5f093f97aa67", None, (0.55, 0.36, 0.16), 0.9, 0.62, 0.8),
        "street": ("M_West_Asphalt", "3d684372e25f4537a9b72e0b43589d12", "2bd3e9e044af4322a1c0a61d7427e26f", "1421a438b7af483483013159340075b0", "578ed7b646714fee848b60500ab14da5", (0.35, 0.34, 0.33), 0.0, 0.22, 0.25),
        "sidewalk": ("M_West_Sidewalk", "96171c3cd8b64ce68b65c20649a43de5", "317c5f0293944aae97d1b4bef9b4ec72", "6d9b425649814e15b13173dd54ef7266", "eb5e47057565412c87000dc0f1f7b544", (0.70, 0.66, 0.58), 0.0, 0.28, 0.35),
        "ground": ("M_West_Ground", "fdb32858ea7442c3a14c74b797be38d4", "3131f051faae4f0d92577d898ad5fb78", "29e41742d21b41a79a6cb9704312e325", "70c19a200ab34942ba8cc575b98c21c8", (0.62, 0.52, 0.38), 0.0, 0.18, 0.2),
        "glass": ("M_West_Glass", None, None, None, None, (0.22, 0.32, 0.36), 0.12, 0.94, 1),
        "goldglass": ("M_West_GoldGlass", None, None, None, None, (0.55, 0.40, 0.18), 0.35, 0.92, 1),
        "foliage": ("M_West_Foliage", None, None, None, None, (0.18, 0.32, 0.14), 0.0, 0.25, 1),
        "brick": ("M_West_Brick", "a63a731e7ccd4e73a0eb971aba272d11", "9df7c8f78ff24be3a19fa8580abe3852", "597a45139fe54302b59a5ddb29fdcc30", "36f57c0b9da04da1a83da8f47aed14e2", (0.62, 0.40, 0.32), 0.0, 0.3, 0.5),
    }
    guids = {}
    for slot, (name, albedo, normal, mask, ao, color, metal, smooth, scale) in specs.items():
        rel = f"Assets/_Project/City/Vegas/West/Materials/{name}.mat"
        path = ROOT / rel
        path.write_text(material_yaml(name, albedo, normal, mask, ao, color, metal, smooth, scale))
        guid = guid_for(rel)
        write_meta(Path(str(path) + ".meta"), guid, "mat")
        guids[slot] = guid
    out = MAT_DIR / "west_material_guids.json"
    out.write_text(json.dumps(guids, indent=2))
    print(json.dumps(guids, indent=2))


if __name__ == "__main__":
    main()
