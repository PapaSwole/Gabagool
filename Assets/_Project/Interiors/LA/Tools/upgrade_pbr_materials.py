#!/usr/bin/env python3
"""Write 2K texture metas, pack URP masks, and retarget LA office/warehouse materials."""
from __future__ import annotations

import os
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
LA = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA")
TEX = os.path.join(LA, "Textures")
NS = uuid.UUID("c0ffee00-1a04-4b04-9e04-0ff1ce4a1a04")


def guid_for(path: str) -> str:
    return uuid.uuid5(NS, os.path.relpath(path, ROOT).replace("\\", "/")).hex


def write_meta(path: str, normal: bool = False, linear: bool = False) -> str:
    rel_guid = guid_for(path)
    srgb = 0 if (normal or linear) else 1
    tex_type = 1 if normal else 0
    body = f"""fileFormatVersion: 2
guid: {rel_guid}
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
  maxTextureSize: 2048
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
    maxTextureSize: 2048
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
  - serializedVersion: 4
    buildTarget: Standalone
    maxTextureSize: 2048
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
  spritePackingTag: 
  pSDRemoveMatte: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    with open(path + ".meta", "w", encoding="utf-8") as f:
        f.write(body)
    return rel_guid


def folder_meta(path: str) -> None:
    meta = path + ".meta"
    if os.path.isfile(meta):
        return
    with open(meta, "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(path)}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def pack_masks() -> None:
    import bpy  # type: ignore

    for folder in sorted(os.listdir(TEX)):
        src = os.path.join(TEX, folder)
        if not os.path.isdir(src):
            continue
        arm = os.path.join(src, f"{folder}_ARM.jpg")
        rough = os.path.join(src, f"{folder}_Roughness.jpg")
        metal = os.path.join(src, f"{folder}_Metalness.jpg")
        ao = os.path.join(src, f"{folder}_AO.jpg")
        out = os.path.join(src, f"{folder}_Mask.png")
        if os.path.isfile(arm):
            img = bpy.data.images.load(arm)
            w, h = img.size
            px = list(img.pixels)
            # Poly Haven ARM: R=AO, G=Roughness, B=Metalness. URP mask: R=metal, G=AO, A=smoothness.
            out_px = [0.0] * (w * h * 4)
            for i in range(w * h):
                ao_v = px[i * 4]
                rough_v = px[i * 4 + 1]
                metal_v = px[i * 4 + 2]
                out_px[i * 4] = metal_v
                out_px[i * 4 + 1] = ao_v
                out_px[i * 4 + 2] = 0.0
                out_px[i * 4 + 3] = 1.0 - rough_v
            dst = bpy.data.images.new(folder + "_Mask", w, h, alpha=True)
            dst.pixels = out_px
            dst.filepath_raw = out
            dst.file_format = "PNG"
            dst.save()
            bpy.data.images.remove(img)
            bpy.data.images.remove(dst)
        elif os.path.isfile(rough):
            img_r = bpy.data.images.load(rough)
            w, h = img_r.size
            rp = list(img_r.pixels)
            mp = list(bpy.data.images.load(metal).pixels) if os.path.isfile(metal) else None
            out_px = [0.0] * (w * h * 4)
            for i in range(w * h):
                metal_v = mp[i * 4] if mp else 0.0
                out_px[i * 4] = metal_v
                out_px[i * 4 + 1] = 1.0
                out_px[i * 4 + 2] = 0.0
                out_px[i * 4 + 3] = 1.0 - rp[i * 4]
            dst = bpy.data.images.new(folder + "_Mask", w, h, alpha=True)
            dst.pixels = out_px
            dst.filepath_raw = out
            dst.file_format = "PNG"
            dst.save()
        print("mask", out)


def write_all_metas() -> dict:
    folder_meta(TEX)
    guids = {}
    for dirpath, _, files in os.walk(TEX):
        folder_meta(dirpath)
        for fn in files:
            if not fn.lower().endswith((".jpg", ".png")):
                continue
            path = os.path.join(dirpath, fn)
            normal = "_Normal." in fn
            linear = any(tag in fn for tag in ("_Mask.", "_Roughness.", "_AO.", "_Height.", "_ARM.", "_Metalness."))
            guids[os.path.relpath(path, TEX)] = write_meta(path, normal=normal, linear=linear)
    return guids


def rewrite_material(mat_path: str, name: str, albedo: str, normal: str, mask: str, ao: str, height: str,
                     color, metallic: float, smoothness: float, tiling: float, emission=None) -> None:
    er, eg, eb = emission if emission else (0, 0, 0)
    keywords = "[_EMISSION, _NORMALMAP, _METALLICSPECGLOSSMAP, _OCCLUSIONMAP, _PARALLAXMAP]" if not emission else "[_EMISSION, _NORMALMAP, _METALLICSPECGLOSSMAP, _OCCLUSIONMAP, _PARALLAXMAP]"
    if not emission:
        keywords = "[_NORMALMAP, _METALLICSPECGLOSSMAP, _OCCLUSIONMAP, _PARALLAXMAP]"
    r, g, b = color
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
  m_ValidKeywords: {keywords}
  m_InvalidKeywords: []
  m_LightmapFlags: {2 if emission else 4}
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
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 2800000, guid: {normal}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _EmissionMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _MainTex:
        m_Texture: {{fileID: 2800000, guid: {albedo}, type: 3}}
        m_Scale: {{x: {tiling}, y: {tiling}}}
        m_Offset: {{x: 0, y: 0}}
    - _MetallicGlossMap:
        m_Texture: {{fileID: 2800000, guid: {mask}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _OcclusionMap:
        m_Texture: {{fileID: 2800000, guid: {ao}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    - _ParallaxMap:
        m_Texture: {{fileID: 2800000, guid: {height}, type: 3}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _BumpScale: 1
    - _Cull: 2
    - _Metallic: {metallic}
    - _OcclusionStrength: 1
    - _Parallax: 0.02
    - _Smoothness: {smoothness}
    - _Surface: 0
    - _WorkflowMode: 1
    - _ZWrite: 1
    m_Colors:
    - _BaseColor: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _Color: {{r: {r}, g: {g}, b: {b}, a: 1}}
    - _EmissionColor: {{r: {er}, g: {eg}, b: {eb}, a: 1}}
  m_BuildTextureStacks: []
  m_AllowLocking: 1
"""
    with open(mat_path, "w", encoding="utf-8") as f:
        f.write(body)


def g(guids, rel):
    return guids[rel]


def main() -> None:
    pack_masks()
    guids = write_all_metas()

    def maps(folder):
        return (
            g(guids, f"{folder}/{folder}_Albedo.jpg"),
            g(guids, f"{folder}/{folder}_Normal.jpg"),
            g(guids, f"{folder}/{folder}_Mask.png"),
            g(guids, f"{folder}/{folder}_AO.jpg") if os.path.isfile(os.path.join(TEX, folder, f"{folder}_AO.jpg")) else g(guids, f"{folder}/{folder}_Albedo.jpg"),
            g(guids, f"{folder}/{folder}_Height.jpg"),
        )

    office = os.path.join(LA, "Office", "Materials")
    wh = os.path.join(LA, "Warehouse", "Materials")
    specs = [
        (os.path.join(office, "M_LA_Office_Plaster.mat"), "M_LA_Office_Plaster", "painted_plaster_wall", (0.92, 0.90, 0.86), 0.0, 0.35, 2.0, None),
        (os.path.join(office, "M_LA_Office_WarmWall.mat"), "M_LA_Office_WarmWall", "painted_plaster_wall", (0.72, 0.28, 0.24), 0.0, 0.32, 2.0, None),
        (os.path.join(office, "M_LA_Office_Carpet.mat"), "M_LA_Office_Carpet", "dirty_carpet", (0.55, 0.18, 0.16), 0.0, 0.18, 3.0, None),
        (os.path.join(office, "M_LA_Office_WoodFloor.mat"), "M_LA_Office_WoodFloor", "wood_floor", (1, 1, 1), 0.0, 0.42, 2.4, None),
        (os.path.join(office, "M_LA_Fabric_Teal.mat"), "M_LA_Fabric_Teal", "velour_velvet", (0.45, 0.12, 0.14), 0.0, 0.28, 2.0, None),
        (os.path.join(office, "M_LA_Accent_Amber.mat"), "M_LA_Accent_Amber", "wood_table", (1, 1, 1), 0.05, 0.45, 1.5, None),
        (os.path.join(office, "M_LA_Accent_Blue.mat"), "M_LA_Accent_Blue", "fabric_leather_01", (0.25, 0.32, 0.48), 0.0, 0.3, 1.5, None),
        (os.path.join(office, "M_LA_Plant.mat"), "M_LA_Plant", "rough_linen", (0.35, 0.55, 0.28), 0.0, 0.2, 2.0, None),
        (os.path.join(office, "M_LA_Office_Screen.mat"), "M_LA_Office_Screen", "Metal009", (0.2, 0.35, 0.5), 0.4, 0.8, 1.0, (0.25, 0.45, 0.8)),
        (os.path.join(office, "M_LA_Office_Emit.mat"), "M_LA_Office_Emit", "painted_plaster_wall", (1, 0.95, 0.85), 0.0, 0.55, 1.0, (1.0, 0.86, 0.62)),
        (os.path.join(wh, "M_LA_WH_Concrete.mat"), "M_LA_WH_Concrete", "brushed_concrete", (1, 1, 1), 0.0, 0.32, 3.2, None),
        (os.path.join(wh, "M_LA_WH_Brick.mat"), "M_LA_WH_Brick", "painted_plaster_wall", (0.62, 0.42, 0.34), 0.0, 0.24, 2.2, None),
        (os.path.join(wh, "M_LA_Cardboard.mat"), "M_LA_Cardboard", "Cardboard001", (1, 1, 1), 0.0, 0.18, 1.4, None),
        (os.path.join(wh, "M_LA_Van_White.mat"), "M_LA_Van_White", "Metal009", (0.9, 0.9, 0.92), 0.55, 0.62, 1.2, None),
        (os.path.join(wh, "M_LA_Van_Blue.mat"), "M_LA_Van_Blue", "Metal009", (0.28, 0.4, 0.62), 0.55, 0.58, 1.2, None),
        (os.path.join(wh, "M_LA_Emit_Cool.mat"), "M_LA_Emit_Cool", "Metal009", (0.85, 0.9, 1), 0.2, 0.6, 1.0, (0.72, 0.82, 1.0)),
    ]
    # Extra millwork / marble / leather materials used by the upgraded generator.
    extras = [
        (os.path.join(office, "M_LA_Wood_Millwork.mat"), "M_LA_Wood_Millwork", "wood_table", (1, 1, 1), 0.0, 0.48, 1.6, None),
        (os.path.join(office, "M_LA_Marble_Counter.mat"), "M_LA_Marble_Counter", "marble_01", (1, 1, 1), 0.05, 0.72, 1.2, None),
        (os.path.join(office, "M_LA_Leather.mat"), "M_LA_Leather", "brown_leather", (1, 1, 1), 0.0, 0.4, 1.8, None),
        (os.path.join(wh, "M_LA_Linen.mat"), "M_LA_Linen", "rough_linen", (0.92, 0.9, 0.86), 0.0, 0.22, 2.2, None),
        (os.path.join(wh, "M_LA_Metal.mat"), "M_LA_Metal", "Metal009", (0.75, 0.76, 0.78), 0.85, 0.55, 1.5, None),
    ]
    for path, name, folder, color, metal, smooth, tiling, emit in specs + extras:
        alb, nrm, mask, ao, height = maps(folder)
        rewrite_material(path, name, alb, nrm, mask, ao, height, color, metal, smooth, tiling, emit)
        if not os.path.isfile(path + ".meta"):
            with open(path + ".meta", "w", encoding="utf-8") as f:
                f.write(
                    "fileFormatVersion: 2\n"
                    f"guid: {guid_for(path)}\n"
                    "NativeFormatImporter:\n"
                    "  externalObjects: {}\n"
                    "  mainObjectFileID: 2100000\n"
                    "  userData: \n"
                    "  assetBundleName: \n"
                    "  assetBundleVariant: \n"
                )
        print("material", name)


if __name__ == "__main__":
    main()
