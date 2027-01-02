#!/usr/bin/env python3
"""Write Unity .meta files for the Vegas lighting deliverable."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
LIGHTING = ROOT / "Assets/_Project/City/Vegas/Lighting"
DATA = ROOT / "Assets/_Project/City/Data/vegas"
DATA_LIGHTING = DATA / "lighting"

FOLDER_META = """fileFormatVersion: 2
guid: {guid}
folderAsset: yes
DefaultImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

CS_META = """fileFormatVersion: 2
guid: {guid}
MonoImporter:
  externalObjects: {{}}
  serializedVersion: 2
  defaultReferences: []
  executionOrder: {order}
  icon: {{instanceID: 0}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

TEXT_META = """fileFormatVersion: 2
guid: {guid}
TextScriptImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

NATIVE_META = """fileFormatVersion: 2
guid: {guid}
NativeFormatImporter:
  externalObjects: {{}}
  mainObjectFileID: {file_id}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

HDR_META = """fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: 0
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
    wrapV: 1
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
  textureType: 0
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

PNG_META = HDR_META.replace("sRGBTexture: 0", "sRGBTexture: 1").replace(
    "generateCubemap: 6", "generateCubemap: 0"
).replace("textureShape: 1", "textureShape: 0").replace("wrapU: 0", "wrapU: 1").replace(
    "maxTextureSize: 2048", "maxTextureSize: 2048"
)

OBJ_META = """fileFormatVersion: 2
guid: {guid}
ModelImporter:
  serializedVersion: 22200
  internalIDToNameTable: []
  externalObjects: {{}}
  materials:
    materialImportMode: 0
    materialName: 0
    materialSearch: 1
    materialLocation: 1
  animations:
    legacyGenerateAnimations: 4
    bakeSimulation: 0
    resampleCurves: 1
    optimizeGameObjects: 0
    removeConstantScaleCurves: 0
    motionNodeName: 
    rigImportErrors: 
    rigImportWarnings: 
    animationImportErrors: 
    animationImportWarnings: 
    animationRetargetingWarnings: 
    animationDoRetargetingWarnings: 0
    importAnimatedCustomProperties: 0
    importConstraints: 0
    animationCompression: 1
    animationRotationError: 0.5
    animationPositionError: 0.5
    animationScaleError: 0.5
    animationWrapMode: 0
    extraExposedTransformPaths: []
    extraUserProperties: []
    clipAnimations: []
    isReadable: 0
  meshes:
    lODScreenPercentages: []
    globalScale: 1
    meshCompression: 2
    addColliders: 0
    useSRGBMaterialColor: 1
    sortHierarchyByName: 1
    importPhysicalCameras: 1
    importVisibility: 1
    importBlendShapes: 1
    importCameras: 1
    importLights: 1
    nodeNameCollisionStrategy: 1
    fileIdsGeneration: 2
    swapUVChannels: 0
    generateSecondaryUV: 0
    useFileUnits: 1
    keepQuads: 0
    weldVertices: 1
    bakeAxisConversion: 0
    preserveHierarchy: 0
    skinWeightsMode: 0
    maxBonesPerVertex: 4
    minBoneWeight: 0.001
    optimizeBones: 1
    meshOptimizationFlags: -1
    indexFormat: 0
    secondaryUVAngleDistortion: 8
    secondaryUVAreaDistortion: 15.000001
    secondaryUVHardAngle: 88
    secondaryUVMarginMethod: 1
    secondaryUVMinLightmapResolution: 40
    secondaryUVMinObjectScale: 1
    secondaryUVPackMargin: 4
    useFileScale: 1
    strictVertexDataChecks: 0
  tangentSpace:
    normalSmoothAngle: 60
    normalImportMode: 0
    tangentImportMode: 3
    normalCalculationMode: 4
    legacyComputeAllNormalsFromSmoothingGroupsWhenMeshHasBlendShapes: 0
    blendShapeNormalImportMode: 1
    normalSmoothingSource: 0
  referencedClips: []
  importAnimation: 0
  humanDescription:
    serializedVersion: 3
    human: []
    skeleton: []
    armTwist: 0.5
    foreArmTwist: 0.5
    upperLegTwist: 0.5
    legTwist: 0.5
    armStretch: 0.05
    legStretch: 0.05
    feetSpacing: 0
    globalScale: 1
    rootMotionBoneName: 
    hasTranslationDoF: 0
    hasExtraRoot: 0
    skeletonHasParents: 1
  lastHumanDescriptionAvatarSource: {{instanceID: 0}}
  autoGenerateAvatarMappingIfUnspecified: 1
  animationType: 0
  humanoidOversampling: 1
  avatarSetup: 0
  addHumanoidExtraRootOnlyWhenUsingAvatar: 1
  importBlendShapeDeformPercent: 1
  remapMaterialsIfMaterialImportModeIsNone: 0
  additionalBone: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""

# Keep the coordinator folder GUID so Data/vegas does not collide on merge.
FIXED_GUIDS = {
    "Assets/_Project/City/Data/vegas": "9d634b13b50938a14ce4535143db24f3",
}

CS_ORDER = {
    "VegasLightingBootstrap.cs": -40,
    "VegasValleyLoader.cs": -30,
    "VegasLightingRig.cs": 90,
    "VegasLodImpostorRuntime.cs": 40,
}


def guid_for(rel: str) -> str:
    if rel in FIXED_GUIDS:
        return FIXED_GUIDS[rel]
    return hashlib.md5(f"ricky-bot-18-vegas-lighting:{rel}".encode()).hexdigest()


def write_meta(path: Path, contents: str) -> None:
    meta = path.with_name(path.name + ".meta") if path.suffix or path.is_dir() else Path(str(path) + ".meta")
    if path.is_dir():
        meta = Path(str(path) + ".meta")
    if meta.exists() and path.name == "vegas":
        return
    meta.write_text(contents)


def ensure_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        meta.write_text(FOLDER_META.format(guid=guid_for(rel)))


def meta_for_file(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    guid = guid_for(rel)
    suffix = path.suffix.lower()
    if suffix == ".cs":
        order = CS_ORDER.get(path.name, 0)
        text = CS_META.format(guid=guid, order=order)
    elif suffix in {".md", ".json", ".py", ".txt", ".geojson"}:
        text = TEXT_META.format(guid=guid)
    elif suffix == ".asset":
        text = NATIVE_META.format(guid=guid, file_id=11400000)
    elif suffix == ".mat":
        text = NATIVE_META.format(guid=guid, file_id=2100000)
    elif suffix == ".hdr":
        text = HDR_META.format(guid=guid)
    elif suffix == ".png":
        text = PNG_META.format(guid=guid)
    elif suffix == ".obj":
        text = OBJ_META.format(guid=guid)
    else:
        text = TEXT_META.format(guid=guid)
    meta = Path(str(path) + ".meta")
    meta.write_text(text)


def main() -> None:
    ensure_folder(DATA)
    for folder in [
        LIGHTING,
        LIGHTING / "Profiles",
        LIGHTING / "Hdri",
        LIGHTING / "Materials",
        LIGHTING / "Runtime",
        LIGHTING / "Editor",
        LIGHTING / "Pipeline",
        LIGHTING / "Previews",
        LIGHTING / "Generated",
        LIGHTING / "Resources",
        LIGHTING / "Resources" / "VegasLighting",
        DATA_LIGHTING,
    ]:
        ensure_folder(folder)

    roots = [LIGHTING, DATA_LIGHTING]
    for root in roots:
        for path in sorted(root.rglob("*")):
            if path.name.endswith(".meta"):
                continue
            if path.is_dir():
                ensure_folder(path)
            elif path.is_file():
                meta_for_file(path)
    print("metas written")


if __name__ == "__main__":
    main()
