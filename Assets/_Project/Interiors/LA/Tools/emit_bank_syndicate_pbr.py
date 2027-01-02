#!/usr/bin/env python3
"""CC0 photoscan PBR materials for First LA Bank and Syndicate kits."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "Assets/_Project/Interiors/LA/Bank/Materials"
OUT_SYN = ROOT / "Assets/_Project/Interiors/LA/Syndicate/Materials"
SHADER = "afecd65ccb16eb6d33920c649a03036f"  # Gabagool/Weathered PBR

# albedo, normal, mask
TEX = {
    "plaster": ("bac4c85a4f0d45f68a3b27de2831dee2", "2b271b464b2c4fadba893d4d0f889437", "067e0bf3df3042c2848d8223c8ff8d1f"),
    "stucco": ("d8005069e87e4980b72655b3525e4cc1", "d1534cd6c2f74528868b6243e1bc7327", "c470aaa5e27e41d49bf415bc3e4cdf89"),
    "clay": ("a63a731e7ccd4e73a0eb971aba272d11", "9df7c8f78ff24be3a19fa8580abe3852", "597a45139fe54302b59a5ddb29fdcc30"),
    "concrete": ("fdb32858ea7442c3a14c74b797be38d4", "3131f051faae4f0d92577d898ad5fb78", "29e41742d21b41a79a6cb9704312e325"),
    "tile": ("e9f3a6334a684ea29959bcaae9ff6620", "4cf4e68d76454b539eca4b8da68c3c7f", "b4dbf4c8d00b4fb4bd6f90658dd5eb06"),
    "metal": ("143b62e4561645a9b0d279ec1afa61de", "12d760bea626409690ea7e9c6c824f82", "383f9ef762bc4830b43a5f093f97aa67"),
}

MATS = {
    "M_LA_Bank_Marble": ("tile", 2.2, 0.04, 0.72, (0.92, 0.90, 0.86), False),
    "M_LA_Bank_Plaster": ("stucco", 2.0, 0.0, 0.28, (0.96, 0.95, 0.92), False),
    "M_LA_Bank_Cream": ("plaster", 1.8, 0.0, 0.26, (0.90, 0.84, 0.74), False),
    "M_LA_Bank_Metal": ("metal", 1.4, 0.85, 0.62, (0.78, 0.76, 0.70), False),
    "M_LA_Bank_GoldEmit": ("metal", 1.2, 0.7, 0.55, (0.95, 0.78, 0.32), True),
    "M_LA_Bank_Screen": ("metal", 1.0, 0.2, 0.8, (0.25, 0.85, 0.55), True),
    "M_LA_Syn_Plaster": ("clay", 2.0, 0.0, 0.22, (0.78, 0.70, 0.62), False),
    "M_LA_Syn_Tile": ("tile", 2.6, 0.02, 0.38, (0.72, 0.70, 0.66), False),
    "M_LA_Syn_Concrete": ("concrete", 2.4, 0.04, 0.30, (0.55, 0.54, 0.52), False),
    "M_LA_Syn_Metal": ("metal", 1.5, 0.8, 0.5, (0.62, 0.64, 0.66), False),
    "M_LA_Syn_Neon": ("metal", 1.0, 0.1, 0.7, (1.0, 0.35, 0.55), True),
    "M_LA_Syn_WarmLamp": ("plaster", 1.0, 0.0, 0.4, (1.0, 0.82, 0.55), True),
    "M_LA_WindowCard": ("plaster", 1.0, 0.0, 0.2, (0.7, 0.68, 0.62), False),
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-int:{path}".encode()).hexdigest()


def write_mat(folder: Path, name: str, spec) -> str:
    key, tile, metal, smooth, color, emit = spec
    albedo, normal, mask = TEX[key]
    rel = folder.relative_to(ROOT).as_posix() + "/" + name + ".mat"
    guid = guid_for(rel)
    emission = ""
    keywords = ""
    light_flags = 4
    if emit:
        keywords = "  - _EMISSION\n"
        light_flags = 2
        emission = f"    - _EmissionColor: {{r: {color[0]*2.4:.3f}, g: {color[1]*2.4:.3f}, b: {color[2]*2.4:.3f}, a: 1}}\n"
    else:
        emission = "    - _EmissionColor: {r: 0, g: 0, b: 0, a: 1}\n"
    body = f"""%YAML 1.1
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
  m_ValidKeywords:
{keywords}  m_InvalidKeywords: []
  m_LightmapFlags: {light_flags}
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
        m_Texture: {{fileID: 2800000, guid: {albedo}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {normal}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MaskMap:
        m_Texture: {{fileID: 2800000, guid: {mask}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0Albedo:
        m_Texture: {{fileID: 2800000, guid: {albedo}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0BumpMap:
        m_Texture: {{fileID: 2800000, guid: {normal}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0MaskMap:
        m_Texture: {{fileID: 2800000, guid: {mask}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Cc0Blend: 1.0
    - _BumpScale: 1.15
    - _Cull: 2
    - _Metallic: {metal}
    - _Smoothness: {smooth}
    - _TileMeters: {tile}
    m_Colors:
    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}
{emission}  m_BuildTextureStacks: []
"""
    path = folder / f"{name}.mat"
    path.write_text(body)
    path.with_suffix(".mat.meta").write_text(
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


def folder_meta(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    rel = path.relative_to(ROOT).as_posix()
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


def main() -> None:
    folder_meta(OUT)
    folder_meta(OUT_SYN)
    guids = {}
    for name, spec in MATS.items():
        folder = OUT if "Bank" in name or name == "M_LA_WindowCard" else OUT_SYN
        if name == "M_LA_WindowCard":
            folder = OUT
        guids[name] = write_mat(folder, name, spec)
        print(name, guids[name])
    (ROOT / "Assets/_Project/Interiors/LA/Tools/pbr_guids.txt").write_text(
        "\n".join(f"{k}={v}" for k, v in guids.items()) + "\n"
    )


if __name__ == "__main__":
    main()
