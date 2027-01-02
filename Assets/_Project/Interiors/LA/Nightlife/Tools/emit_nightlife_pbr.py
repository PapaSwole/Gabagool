#!/usr/bin/env python3
"""Write nightlife URP Lit materials that sample in-repo CC0 photoscanned maps."""
from __future__ import annotations

import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Nightlife/Materials")

# guid, albedo, normal, mask, ao, tiling, metallic, smoothness, color
MATS = {
    "M_Nightlife_Pbr_Plaster": {
        "guid": "b71c0e11b2d34f56a7890abcde200001",
        "albedo": "bac4c85a4f0d45f68a3b27de2831dee2",
        "normal": "2b271b464b2c4fadba893d4d0f889437",
        "mask": "067e0bf3df3042c2848d8223c8ff8d1f",
        "ao": "91dba8503efa44a6807403eead8b4c7a",
        "tile": 2.4,
        "metal": 0.02,
        "smooth": 0.28,
        "color": (0.92, 0.88, 0.84),
    },
    "M_Nightlife_Pbr_ClayWall": {
        "guid": "b71c0e11b2d34f56a7890abcde200002",
        "albedo": "a63a731e7ccd4e73a0eb971aba272d11",
        "normal": "9df7c8f78ff24be3a19fa8580abe3852",
        "mask": "597a45139fe54302b59a5ddb29fdcc30",
        "ao": "a63a731e7ccd4e73a0eb971aba272d11",
        "tile": 2.2,
        "metal": 0.0,
        "smooth": 0.22,
        "color": (0.78, 0.62, 0.52),
    },
    "M_Nightlife_Pbr_Brick": {
        "guid": "b71c0e11b2d34f56a7890abcde200003",
        "albedo": "fc670b7eb4a14355a4f24d7852cacc89",
        "normal": "ba1eaee2c7be4573a2ada4a4f21a86b4",
        "mask": "93d430112b494860ab332cc209b7cb85",
        "ao": "fc670b7eb4a14355a4f24d7852cacc89",
        "tile": 1.8,
        "metal": 0.0,
        "smooth": 0.24,
        "color": (1, 1, 1),
    },
    "M_Nightlife_Pbr_TileFloor": {
        "guid": "b71c0e11b2d34f56a7890abcde200004",
        "albedo": "e9f3a6334a684ea29959bcaae9ff6620",
        "normal": "4cf4e68d76454b539eca4b8da68c3c7f",
        "mask": "b4dbf4c8d00b4fb4bd6f90658dd5eb06",
        "ao": "76e9ddcc93cf46d38439944008c5cb58",
        "tile": 3.0,
        "metal": 0.04,
        "smooth": 0.42,
        "color": (1, 1, 1),
    },
    "M_Nightlife_Pbr_Concrete": {
        "guid": "b71c0e11b2d34f56a7890abcde200005",
        "albedo": "fdb32858ea7442c3a14c74b797be38d4",
        "normal": "3131f051faae4f0d92577d898ad5fb78",
        "mask": "29e41742d21b41a79a6cb9704312e325",
        "ao": "70c19a200ab34942ba8cc575b98c21c8",
        "tile": 2.6,
        "metal": 0.05,
        "smooth": 0.34,
        "color": (0.85, 0.84, 0.82),
    },
    "M_Nightlife_Pbr_Metal": {
        "guid": "b71c0e11b2d34f56a7890abcde200006",
        "albedo": "143b62e4561645a9b0d279ec1afa61de",
        "normal": "12d760bea626409690ea7e9c6c824f82",
        "mask": "383f9ef762bc4830b43a5f093f97aa67",
        "ao": "143b62e4561645a9b0d279ec1afa61de",
        "tile": 1.6,
        "metal": 0.82,
        "smooth": 0.62,
        "color": (0.75, 0.76, 0.78),
    },
    "M_Nightlife_Pbr_Ceiling": {
        "guid": "b71c0e11b2d34f56a7890abcde200007",
        "albedo": "a4f10dbf32ed4e379fcc1ac89adb12a2",
        "normal": "b150e9d283164b3daa462d7f2a2a604b",
        "mask": "531988adfb7f4cb3ab96401342358909",
        "ao": "74b647d10fce4da49af1106af291f607",
        "tile": 2.0,
        "metal": 0.0,
        "smooth": 0.18,
        "color": (0.55, 0.52, 0.50),
    },
    "M_Nightlife_Pbr_Millwork": {
        "guid": "b71c0e11b2d34f56a7890abcde200008",
        "albedo": "3fe087d27b2c4085affc6d3703171fdc",
        "normal": "7d8af5d0db10495e8a8f646007941ccb",
        "mask": "3fa66684f8aa435f961f6351322bc1a8",
        "ao": "3fe087d27b2c4085affc6d3703171fdc",
        "tile": 1.4,
        "metal": 0.08,
        "smooth": 0.38,
        "color": (0.42, 0.28, 0.18),
    },
}


def tex(guid: str, tile: float) -> str:
    return (
        f"        m_Texture: {{fileID: 2800000, guid: {guid}, type: 3}}\n"
        f"        m_Scale: {{x: {tile}, y: {tile}}}\n"
        f"        m_Offset: {{x: 0, y: 0}}"
    )


def write_mat(name: str, spec: dict) -> None:
    c = spec["color"]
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
  m_Shader: {{fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords:
  - _NORMALMAP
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
{tex(spec['albedo'], spec['tile'])}
    - _BumpMap:
{tex(spec['normal'], spec['tile'])}
    - _MetallicGlossMap:
{tex(spec['mask'], spec['tile'])}
    - _OcclusionMap:
{tex(spec['ao'], spec['tile'])}
    - _MainTex:
{tex(spec['albedo'], spec['tile'])}
    m_Ints: []
    m_Floats:
    - _BumpScale: 1
    - _Metallic: {spec['metal']}
    - _Smoothness: {spec['smooth']}
    - _OcclusionStrength: 1
    - _Surface: 0
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {c[0]}, g: {c[1]}, b: {c[2]}, a: 1}}
    - _Color: {{r: {c[0]}, g: {c[1]}, b: {c[2]}, a: 1}}
    - _EmissionColor: {{r: 0, g: 0, b: 0, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""
    path = os.path.join(OUT, name + ".mat")
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {spec['guid']}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 2100000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for name, spec in MATS.items():
        write_mat(name, spec)
        print("wrote", name, spec["guid"])


if __name__ == "__main__":
    main()
