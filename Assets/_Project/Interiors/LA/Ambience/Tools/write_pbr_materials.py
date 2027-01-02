#!/usr/bin/env python3
"""Write ambience PBR materials that reuse existing CC0 maps."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
AMB = ROOT / "Assets/_Project/Interiors/LA/Ambience"
SHADER = "afecd65ccb16eb6d33920c649a03036f"

MATS = {
    "M_LA_Amb_BrushedMetal": {
        "albedo": "143b62e4561645a9b0d279ec1afa61de",
        "normal": "12d760bea626409690ea7e9c6c824f82",
        "mask": "383f9ef762bc4830b43a5f093f97aa67",
        "metallic": 1.0,
        "tile": 0.8,
    },
    "M_LA_Amb_Plaster": {
        "albedo": "a4f10dbf32ed4e379fcc1ac89adb12a2",
        "normal": "b150e9d283164b3daa462d7f2a2a604b",
        "mask": "531988adfb7f4cb3ab96401342358909",
        "metallic": 0.0,
        "tile": 1.6,
    },
    "M_LA_Amb_Concrete": {
        "albedo": "3fe087d27b2c4085affc6d3703171fdc",
        "normal": "7d8af5d0db10495e8a8f646007941ccb",
        "mask": "3fa66684f8aa435f961f6351322bc1a8",
        "metallic": 0.0,
        "tile": 1.2,
    },
    "M_LA_Amb_Brick": {
        "albedo": "fc670b7eb4a14355a4f24d7852cacc89",
        "normal": "ba1eaee2c7be4573a2ada4a4f21a86b4",
        "mask": "93d430112b494860ab332cc209b7cb85",
        "metallic": 0.0,
        "tile": 1.8,
    },
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-int-7:{path}".encode()).hexdigest()


def write_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 2100000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_mat(path: Path, name: str, spec: dict) -> None:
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
        m_Texture: {{fileID: 2800000, guid: {spec['albedo']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {spec['normal']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MaskMap:
        m_Texture: {{fileID: 2800000, guid: {spec['mask']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0Albedo:
        m_Texture: {{fileID: 2800000, guid: {spec['albedo']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0BumpMap:
        m_Texture: {{fileID: 2800000, guid: {spec['normal']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _Cc0MaskMap:
        m_Texture: {{fileID: 2800000, guid: {spec['mask']}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _Cc0Blend: 1.0
    - _BumpScale: 1.15
    - _Cull: 2
    - _Metallic: {spec['metallic']}
    - _Smoothness: 1.0
    - _TileMeters: {spec['tile']}
    m_Colors:
    - _BaseColor: {{r: 1, g: 1, b: 1, a: 1}}
  m_BuildTextureStacks: []
"""
    path.write_text(body)
    write_meta(path)


def main() -> None:
    folders = [AMB / "Materials", AMB / "Resources" / "LAInteriorAmbience"]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
        rel = folder.relative_to(ROOT).as_posix()
        meta = Path(str(folder) + ".meta")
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
    for name, spec in MATS.items():
        write_mat(AMB / "Materials" / f"{name}.mat", name, spec)
        write_mat(AMB / "Resources" / "LAInteriorAmbience" / f"{name}.mat", name, spec)
    print("wrote", len(MATS), "PBR materials")


if __name__ == "__main__":
    main()
