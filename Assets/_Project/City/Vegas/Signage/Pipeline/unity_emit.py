#!/usr/bin/env python3
"""Unity YAML emitters for the Vegas signage kit."""

from __future__ import annotations

import uuid
from pathlib import Path

NS = uuid.NAMESPACE_URL


def guid_for(rel: str) -> str:
    return uuid.uuid5(NS, "gabagool-vegas-signage:" + rel.replace("\\", "/")).hex


def write_meta_folder(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_text(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_script(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        "  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_mat(path: Path, rel: str) -> None:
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


def write_meta_prefab(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "PrefabImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_mesh(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 4300000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_tex(path: Path, rel: str, *, normal: bool = False, srgb: bool = True) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextureImporter:\n"
        "  internalIDToNameTable: []\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 13\n"
        "  mipmaps:\n"
        "    mipMapMode: 0\n"
        "    enableMipMap: 1\n"
        f"    sRGBTexture: {1 if srgb and not normal else 0}\n"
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
        "  assetBundleVariant: \n"
    )


def write_material(
    path: Path,
    name: str,
    *,
    albedo: str,
    normal: str,
    mask: str,
    occlusion: str | None,
    color,
    metallic: float,
    smoothness: float,
    emission=None,
    emission_map: str | None = None,
    tiling: float = 1.0,
) -> None:
    er, eg, eb = emission or (0.0, 0.0, 0.0)
    keywords = ["_NORMALMAP", "_METALLICSPECGLOSSMAP"]
    if occlusion:
        keywords.append("_OCCLUSIONMAP")
    if emission and (er + eg + eb) > 0.01:
        keywords.append("_EMISSION")
    kw = "\n".join(f"  - {k}" for k in keywords)
    occ = occlusion or ""
    emit_tex = emission_map or ""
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
  m_Name: {name}
  m_Shader: {{fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords:
{kw}
  m_InvalidKeywords: []
  m_LightmapFlags: {2 if '_EMISSION' in keywords else 4}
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
        m_Texture: {{fileID: {2800000 if emit_tex else 0}, guid: {emit_tex or 0}, type: 3}}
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
        m_Texture: {{fileID: {2800000 if occ else 0}, guid: {occ or 0}, type: 3}}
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
    - _EmissionColor: {{r: {er}, g: {eg}, b: {eb}, a: 1}}
    - _SpecColor: {{r: 0.2, g: 0.2, b: 0.2, a: 1}}
  m_BuildTextureStacks: []
"""
    )


def go_block(fid, name, comps, static=119):
    lines = [
        f"--- !u!1 &{fid}",
        "GameObject:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        "  serializedVersion: 6",
        "  m_Component:",
    ]
    for c in comps:
        lines.append(f"  - component: {{fileID: {c}}}")
    lines += [
        "  m_Layer: 0",
        f"  m_Name: {name}",
        "  m_TagString: Untagged",
        "  m_Icon: {fileID: 0}",
        "  m_NavMeshLayer: 0",
        f"  m_StaticEditorFlags: {static}",
        "  m_IsActive: 1",
    ]
    return "\n".join(lines)


def transform_block(fid, go, children, father):
    if children:
        kids = "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in children)
    else:
        kids = "  m_Children: []"
    return f"""--- !u!4 &{fid}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
{kids}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}"""


def write_prefab(
    path: Path,
    name: str,
    mesh_guids: list[str],
    lod_mat_guids: list[list[str]],
    marker_guid: str,
    slot_guid: str,
    size: float,
    collider,
) -> None:
    parts = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
    parts.append(go_block(100001, name, [100002, 100003, 100004]))
    children_root = [100011]
    if collider:
        children_root.append(100201)
    parts.append(transform_block(100002, 100001, children_root, 0))
    parts.append(
        f"""--- !u!114 &100003
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {marker_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  kitId: {name}
--- !u!114 &100004
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {slot_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  slotId: 
  businessId: 
  ownerName: 
  defaultLabel: 
  category: 
  ownable: 0"""
    )
    lod_children = [100101, 100111, 100121, 100131]
    parts.append(go_block(100010, "Visual", [100011, 100012]))
    parts.append(transform_block(100011, 100010, lod_children, 100002))
    parts.append(
        f"""--- !u!205 &100012
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {size}
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: 0.28
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100103}}
  - screenRelativeHeight: 0.1
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100113}}
  - screenRelativeHeight: 0.02
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: 100123}}
  - screenRelativeHeight: 0.005
    fadeTransitionWidth: 0.15
    renderers:
    - renderer: {{fileID: 100133}}
  m_Enabled: 1"""
    )
    for i, lod_name in enumerate(("LOD0", "LOD1", "LOD2", "Impostor")):
        base = 100100 + i * 10
        parts.append(go_block(base, lod_name, [base + 1, base + 2, base + 3]))
        parts.append(transform_block(base + 1, base, [], 100011))
        parts.append(
            f"""--- !u!33 &{base + 2}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {base}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guids[i]}, type: 2}}"""
        )
        mats = "\n".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}" for g in lod_mat_guids[i])
        parts.append(
            f"""--- !u!23 &{base + 3}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {base}}}
  m_Enabled: 1
  m_CastShadows: {0 if lod_name == 'Impostor' else 1}
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RayTracingAccelStructBuildFlagsOverride: 0
  m_RayTracingAccelStructBuildFlags: 1
  m_SmallMeshCulling: 1
  m_ForceMeshLod: -1
  m_MeshLodSelectionBias: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
{mats}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_GlobalIlluminationMeshLod: 0
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_MaskInteraction: 0
  m_AdditionalVertexStreams: {{fileID: 0}}"""
        )
    if collider:
        center, size3 = collider
        parts.append(go_block(100200, "Collision", [100201]))
        parts.append(transform_block(100201, 100200, [100211], 100002))
        parts.append(go_block(100210, "Box", [100211, 100212]))
        parts.append(transform_block(100211, 100210, [], 100201))
        parts.append(
            f"""--- !u!65 &100212
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100210}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: {size3[0]}, y: {size3[1]}, z: {size3[2]}}}
  m_Center: {{x: {center[0]}, y: {center[1]}, z: {center[2]}}}"""
        )
    path.write_text("\n".join(parts) + "\n")
