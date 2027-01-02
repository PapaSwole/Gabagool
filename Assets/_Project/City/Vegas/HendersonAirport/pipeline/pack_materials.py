#!/usr/bin/env python3
"""Pack Henderson PBR masks and write URP materials from the downloaded CC0 maps."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))
from geom import guid_for  # noqa: E402

ART = ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Art/CC0"
MAT_DIR = ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Materials"
URP_LIT = "933532a4fcc9baf4fa0491de14d08ed7"

SETS = {
    "stucco": ("white_stucco", (0.93, 0.88, 0.78), 0.0),
    "concrete": ("brushed_concrete", (0.78, 0.74, 0.68), 0.0),
    "glass": ("metal_plate", (0.78, 0.64, 0.32), 0.2),
    "metal": ("metal_plate", (0.46, 0.33, 0.22), 0.8),
    "roof": ("clay_plaster", (0.55, 0.42, 0.34), 0.0),
    "trim": ("marble_01", (0.86, 0.82, 0.74), 0.0),
    "sign": ("marble_01", (0.95, 0.9, 0.75), 0.15),
    "neon": ("metal_plate", (1.0, 0.45, 0.2), 0.2),
    "asphalt": ("worn_asphalt", (0.35, 0.34, 0.33), 0.0),
    "sidewalk": ("brushed_concrete", (0.72, 0.7, 0.66), 0.0),
}


def tex_meta(path: Path, guid: str, normal: bool = False) -> None:
    Path(str(path) + ".meta").write_text(
        f"""fileFormatVersion: 2
guid: {guid}
TextureImporter:
  serializedVersion: 12
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: {0 if normal or path.name.endswith('Mask.png') or 'rough' in path.name or 'nor' in path.name or path.name.endswith('ao_2k.jpg') else 1}
  bumpmap:
    convertToNormalMap: 0
  textureType: {1 if normal else 0}
  textureShape: 1
  maxTextureSize: 2048
  textureCompression: 1
  alphaUsage: 1
  alphaIsTransparency: 0
"""
    )


def pack_mask(asset: str) -> Path:
    folder = ART / asset
    rough = Image.open(folder / f"{asset}_rough_2k.jpg").convert("L")
    ao_path = folder / f"{asset}_ao_2k.jpg"
    ao = Image.open(ao_path).convert("L") if ao_path.exists() else Image.new("L", rough.size, 255)
    if ao.size != rough.size:
        ao = ao.resize(rough.size)
    metal = Image.new("L", rough.size, 0)
    smooth = rough.point(lambda v: 255 - v)
    mask = Image.merge("RGBA", (metal, ao, Image.new("L", rough.size, 0), smooth))
    out = folder / f"{asset}_Mask.png"
    mask.save(out)
    return out


def write_mat(name: str, albedo: str, normal: str, mask: str, tint, metallic: float) -> str:
    guid = guid_for(f"henderson-mat:{name}")
    path = MAT_DIR / f"M_Henderson_{name}.mat"
    r, g, b = tint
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
  m_Name: M_Henderson_{name}
  m_Shader: {{fileID: 4800000, guid: {URP_LIT}, type: 3}}
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap:
    RenderType: Opaque
  disabledShaderPasses: []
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
    m_Ints: []
    m_Floats:
    - _Metallic: {metallic}
    - _Smoothness: 0.45
    - _BumpScale: 1
    m_Colors:
    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: 1}}
"""
    )
    Path(str(path) + ".meta").write_text(f"fileFormatVersion: 2\nguid: {guid}\nNativeFormatImporter:\n  externalObjects: {{}}\n  mainObjectFileID: 2100000\n")
    return guid


def main() -> None:
    MAT_DIR.mkdir(parents=True, exist_ok=True)
    guids = {}
    packed = {}
    for slot, (asset, tint, metallic) in SETS.items():
        folder = ART / asset
        if asset not in packed:
            for kind, normal in (("diff", False), ("nor_gl", True), ("rough", False), ("ao", False)):
                path = folder / f"{asset}_{kind}_2k.jpg"
                if path.exists():
                    tex_meta(path, guid_for(str(path.relative_to(ROOT))), normal)
            mask = pack_mask(asset)
            tex_meta(mask, guid_for(str(mask.relative_to(ROOT))))
            packed[asset] = True
        albedo = guid_for(str((folder / f"{asset}_diff_2k.jpg").relative_to(ROOT)))
        normal = guid_for(str((folder / f"{asset}_nor_gl_2k.jpg").relative_to(ROOT)))
        mask = guid_for(str((folder / f"{asset}_Mask.png").relative_to(ROOT)))
        guids[slot] = write_mat(slot, albedo, normal, mask, tint, metallic)
    (MAT_DIR / "material_guids.json").write_text(json.dumps(guids, indent=2) + "\n")
    print(json.dumps(guids, indent=2))


if __name__ == "__main__":
    main()
