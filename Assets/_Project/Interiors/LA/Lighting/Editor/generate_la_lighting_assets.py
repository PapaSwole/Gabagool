#!/usr/bin/env python3
"""Emit committed URP lighting YAML for LA interiors (no Unity license required)."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
LIGHTING = ROOT / "Assets/_Project/Interiors/LA/Lighting"

SCRIPT_PRESET = "c4e8a91b2d704f6a9e13b5c708192a01"
SCRIPT_CATALOG = "c4e8a91b2d704f6a9e13b5c708192a02"
SCRIPT_APPLIER = "c4e8a91b2d704f6a9e13b5c708192a03"
SCRIPT_BUILDER = "c4e8a91b2d704f6a9e13b5c708192a04"
SCRIPT_ENFORCER = "c4e8a91b2d704f6a9e13b5c708192a05"
SCRIPT_QAMENU = "c4e8a91b2d704f6a9e13b5c708192a06"

VOLUME_PROFILE = "d7fd9488000d3734a9e00ee676215985"
TONEMAP = "97c23e3b12dc18c42a140437e53d3951"
BLOOM = "0b2db86121404754db890f4c8dfe81b2"
VIGNETTE = "899c54efeace73346a0a16faa3afe726"
COLOR = "66f335fb1ffd8684294ad653bf1c7564"
WHITE = "221518ef91623a7438a71fef23660601"
SPLIT = "70afe9e12c7a7ed47911bb608a23a8ff"
VOLUME = "172515602e62fb746b5d573b38a5fe58"
URALIGHT = "474bcb49853aa07438625e644c072ee6"

CATEGORIES = {
    "Bank": dict(exposure=0.12, contrast=8, saturation=2, temperature=-8, bloom=0.16, vignette=0.10, filt=(0.92, 0.96, 1.0), realtime=2, baked=1.55),
    "SyndicateBackroom": dict(exposure=-0.08, contrast=12, saturation=6, temperature=14, bloom=0.22, vignette=0.22, filt=(1.0, 0.86, 0.70), realtime=2, baked=1.15),
    "Nightclub": dict(exposure=-0.12, contrast=14, saturation=16, temperature=6, bloom=0.42, vignette=0.22, filt=(0.92, 0.78, 1.0), realtime=4, baked=1.20),
    "Bar": dict(exposure=0.04, contrast=10, saturation=10, temperature=14, bloom=0.32, vignette=0.16, filt=(1.0, 0.88, 0.72), realtime=3, baked=1.25),
    "Restaurant": dict(exposure=0.06, contrast=8, saturation=6, temperature=10, bloom=0.20, vignette=0.12, filt=(1.0, 0.93, 0.82), realtime=2, baked=1.35),
    "Retail": dict(exposure=0.12, contrast=8, saturation=4, temperature=2, bloom=0.18, vignette=0.10, filt=(1.0, 0.97, 0.92), realtime=2, baked=1.55),
    "Office": dict(exposure=0.12, contrast=7, saturation=2, temperature=-8, bloom=0.14, vignette=0.10, filt=(0.94, 0.97, 1.0), realtime=2, baked=1.55),
    "Warehouse": dict(exposure=0.02, contrast=9, saturation=2, temperature=-4, bloom=0.16, vignette=0.12, filt=(0.90, 0.93, 0.96), realtime=2, baked=1.30),
    "SupplyHub": dict(exposure=0.04, contrast=8, saturation=3, temperature=2, bloom=0.16, vignette=0.12, filt=(0.96, 0.94, 0.86), realtime=2, baked=1.35),
    # Vegas categories appended by Fabio-LA-int-6. Casino floors have no windows,
    # warm low ceilings, and bright table/slot pools rather than a wash of realtime lights.
    "Casino": dict(exposure=-0.06, contrast=12, saturation=10, temperature=16, bloom=0.36, vignette=0.18, filt=(1.0, 0.86, 0.68), realtime=6, baked=1.10),
    "Showroom": dict(exposure=0.10, contrast=10, saturation=8, temperature=4, bloom=0.28, vignette=0.12, filt=(1.0, 0.94, 0.86), realtime=4, baked=1.50),
    "Buffet": dict(exposure=0.08, contrast=8, saturation=6, temperature=12, bloom=0.22, vignette=0.12, filt=(1.0, 0.92, 0.78), realtime=3, baked=1.40),
    "WeddingChapel": dict(exposure=0.06, contrast=7, saturation=4, temperature=10, bloom=0.20, vignette=0.14, filt=(1.0, 0.93, 0.84), realtime=3, baked=1.30),
    "PawnShop": dict(exposure=0.02, contrast=11, saturation=5, temperature=8, bloom=0.18, vignette=0.16, filt=(1.0, 0.90, 0.76), realtime=2, baked=1.25),
}

CASINO_SIZES = {
    "S": dict(footprint=(6.0, 3.6, 8.0), baked=4, realtime=3, probe_h=(1.0, 2.2), ceiling_y=2.9),
    "M": dict(footprint=(10.0, 3.6, 14.0), baked=8, realtime=4, probe_h=(1.0, 2.2), ceiling_y=2.9),
    "L": dict(footprint=(16.0, 3.6, 24.0), baked=12, realtime=6, probe_h=(1.0, 2.2), ceiling_y=2.9),
}

SIZES = {
    "S": dict(footprint=(6.0, 3.6, 8.0), baked=2, realtime=2, probe_h=(1.2, 2.6)),
    "M": dict(footprint=(10.0, 3.6, 14.0), baked=4, realtime=3, probe_h=(1.2, 2.6)),
    "L": dict(footprint=(16.0, 7.2, 24.0), baked=6, realtime=4, probe_h=(1.2, 2.6, 5.2)),
}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-int-8:{path}".encode()).hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def folder_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def mono_meta(path: Path, guid: str, execution_order: int = 0) -> None:
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        f"  executionOrder: {execution_order}\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def native_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 11400000\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def prefab_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "PrefabImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def lighting_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "NativeFormatImporter:\n"
        "  externalObjects: {}\n"
        "  mainObjectFileID: 850595691\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def default_meta(path: Path) -> None:
    rel = path.relative_to(ROOT).as_posix()
    write(
        Path(str(path) + ".meta"),
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )


def profile_yaml(name: str, tune: dict) -> str:
    r, g, b = tune["filt"]
    bloom_threshold = 0.72 if name == "Casino" else 0.82 if name in ("Nightclub", "Bar", "Showroom") else 0.95
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {VOLUME_PROFILE}, type: 3}}
  m_Name: LA_Interior_{name}
  m_EditorClassIdentifier: 
  components:
  - {{fileID: 1001}}
  - {{fileID: 1002}}
  - {{fileID: 1003}}
  - {{fileID: 1004}}
  - {{fileID: 1005}}
  - {{fileID: 1006}}
--- !u!114 &1001
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {TONEMAP}, type: 3}}
  m_Name: Tonemapping
  m_EditorClassIdentifier: 
  active: 1
  mode:
    m_OverrideState: 1
    m_Value: 2
  neutralHDRRangeReductionMode:
    m_OverrideState: 0
    m_Value: 2
  acesPreset:
    m_OverrideState: 1
    m_Value: 3
  hueShiftAmount:
    m_OverrideState: 0
    m_Value: 0
  detectPaperWhite:
    m_OverrideState: 0
    m_Value: 0
  paperWhite:
    m_OverrideState: 0
    m_Value: 300
  detectBrightnessLimits:
    m_OverrideState: 0
    m_Value: 1
  minNits:
    m_OverrideState: 0
    m_Value: 0.005
  maxNits:
    m_OverrideState: 0
    m_Value: 1000
--- !u!114 &1002
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {BLOOM}, type: 3}}
  m_Name: Bloom
  m_EditorClassIdentifier: 
  active: 1
  skipIterations:
    m_OverrideState: 1
    m_Value: 1
  threshold:
    m_OverrideState: 1
    m_Value: {bloom_threshold}
  intensity:
    m_OverrideState: 1
    m_Value: {tune["bloom"]}
  scatter:
    m_OverrideState: 1
    m_Value: 0.7
  clamp:
    m_OverrideState: 1
    m_Value: 65472
  tint:
    m_OverrideState: 1
    m_Value: {{r: {r}, g: {g}, b: {b}, a: 1}}
  highQualityFiltering:
    m_OverrideState: 1
    m_Value: 1
  downscale:
    m_OverrideState: 0
    m_Value: 0
  maxIterations:
    m_OverrideState: 0
    m_Value: 6
  dirtTexture:
    m_OverrideState: 0
    m_Value: {{fileID: 0}}
    dimension: 1
  dirtIntensity:
    m_OverrideState: 0
    m_Value: 0
--- !u!114 &1003
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {VIGNETTE}, type: 3}}
  m_Name: Vignette
  m_EditorClassIdentifier: 
  active: 1
  color:
    m_OverrideState: 1
    m_Value: {{r: 0.06, g: 0.05, b: 0.07, a: 1}}
  center:
    m_OverrideState: 0
    m_Value: {{x: 0.5, y: 0.5}}
  intensity:
    m_OverrideState: 1
    m_Value: {tune["vignette"]}
  smoothness:
    m_OverrideState: 1
    m_Value: 0.4
  rounded:
    m_OverrideState: 0
    m_Value: 0
--- !u!114 &1004
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {COLOR}, type: 3}}
  m_Name: ColorAdjustments
  m_EditorClassIdentifier: 
  active: 1
  postExposure:
    m_OverrideState: 1
    m_Value: {tune["exposure"]}
  contrast:
    m_OverrideState: 1
    m_Value: {tune["contrast"]}
  colorFilter:
    m_OverrideState: 1
    m_Value: {{r: {r}, g: {g}, b: {b}, a: 1}}
  hueShift:
    m_OverrideState: 1
    m_Value: 0
  saturation:
    m_OverrideState: 1
    m_Value: {tune["saturation"]}
--- !u!114 &1005
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {WHITE}, type: 3}}
  m_Name: WhiteBalance
  m_EditorClassIdentifier: 
  active: 1
  temperature:
    m_OverrideState: 1
    m_Value: {tune["temperature"]}
  tint:
    m_OverrideState: 1
    m_Value: 0
--- !u!114 &1006
MonoBehaviour:
  m_ObjectHideFlags: 3
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SPLIT}, type: 3}}
  m_Name: SplitToning
  m_EditorClassIdentifier: 
  active: 1
  shadows:
    m_OverrideState: 1
    m_Value: {{r: 0.46, g: 0.48, b: 0.54, a: 1}}
  highlights:
    m_OverrideState: 1
    m_Value: {{r: {min(1.0, r + 0.04)}, g: {min(1.0, g + 0.02)}, b: {min(1.0, b)}, a: 1}}
  balance:
    m_OverrideState: 1
    m_Value: 0
"""


def preset_yaml(name: str, tune: dict, profile_guid: str) -> str:
    r, g, b = tune["filt"]
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT_PRESET}, type: 3}}
  m_Name: LA_Interior_{name}_Lighting
  m_EditorClassIdentifier: 
  categoryName: {name}
  volumeProfile: {{fileID: 11400000, guid: {profile_guid}, type: 2}}
  ambientSkyColor: {{r: {r * 0.45:.3f}, g: {g * 0.45:.3f}, b: {b * 0.45:.3f}, a: 1}}
  ambientEquatorColor: {{r: {r * 0.32:.3f}, g: {g * 0.32:.3f}, b: {b * 0.32:.3f}, a: 1}}
  ambientGroundColor: {{r: 0.14, g: 0.13, b: 0.12, a: 1}}
  bakedLightColor: {{r: {r}, g: {g}, b: {b}, a: 1}}
  bakedLightIntensity: {tune["baked"]}
  bakedLightTemperature: {6500 + tune["temperature"] * 40}
  maxRealtimeLights: {tune["realtime"]}
  reflectionIntensity: {1.05 if name in ("Bank", "Retail") else 0.9}
  probeSpacing: {1.6 if name == "Casino" else 2}
  ceilingHeight: {3.2 if name == "Casino" else 3.6}
"""


def catalog_yaml(preset_guids: list[str]) -> str:
    lines = "\n".join(f"  - {{fileID: 11400000, guid: {g}, type: 2}}" for g in preset_guids)
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT_CATALOG}, type: 3}}
  m_Name: LAInteriorLightingCatalog
  m_EditorClassIdentifier: 
  presets:
{lines}
"""


def lighting_settings_yaml() -> str:
    return """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!850595691 &850595691
LightingSettings:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_Name: LA_Interior_BakedLighting
  serializedVersion: 10
  m_EnableBakedLightmaps: 1
  m_EnableRealtimeLightmaps: 0
  m_RealtimeEnvironmentLighting: 1
  m_BounceScale: 1
  m_AlbedoBoost: 1
  m_IndirectOutputScale: 1
  m_UsingShadowmask: 1
  m_BakeBackend: 1
  m_LightmapMaxSize: 1024
  m_LightmapSizeFixed: 0
  m_UseMipmapLimits: 1
  m_BakeResolution: 40
  m_Padding: 2
  m_LightmapCompression: 3
  m_LightmapPackingMode: 1
  m_LightmapPackingMethod: 0
  m_XAtlasPackingAttempts: 16384
  m_XAtlasBruteForce: 0
  m_XAtlasBlockAlign: 0
  m_XAtlasRepackUnderutilizedLightmaps: 1
  m_AO: 1
  m_AOMaxDistance: 1
  m_CompAOExponent: 1
  m_CompAOExponentDirect: 0
  m_ExtractAO: 0
  m_MixedBakeMode: 2
  m_LightmapsBakeMode: 1
  m_FilterMode: 1
  m_LightmapParameters: {fileID: 15204, guid: 0000000000000000f000000000000000, type: 0}
  m_ExportTrainingData: 0
  m_EnableWorkerProcessBaking: 1
  m_TrainingDataDestination: TrainingData
  m_RealtimeResolution: 2
  m_ForceWhiteAlbedo: 0
  m_ForceUpdates: 0
  m_PVRCulling: 1
  m_PVRSampling: 1
  m_PVRDirectSampleCount: 32
  m_PVRSampleCount: 512
  m_PVREnvironmentSampleCount: 256
  m_PVREnvironmentReferencePointCount: 2048
  m_LightProbeSampleCountMultiplier: 4
  m_PVRBounces: 2
  m_PVRMinBounces: 2
  m_PVREnvironmentImportanceSampling: 1
  m_PVRFilteringMode: 1
  m_PVRDenoiserTypeDirect: 1
  m_PVRDenoiserTypeIndirect: 1
  m_PVRDenoiserTypeAO: 1
  m_PVRFilterTypeDirect: 0
  m_PVRFilterTypeIndirect: 0
  m_PVRFilterTypeAO: 0
  m_PVRFilteringGaussRadiusDirect: 1
  m_PVRFilteringGaussRadiusIndirect: 5
  m_PVRFilteringGaussRadiusAO: 2
  m_PVRFilteringAtrousPositionSigmaDirect: 0.5
  m_PVRFilteringAtrousPositionSigmaIndirect: 2
  m_PVRFilteringAtrousPositionSigmaAO: 1
  m_RespectSceneVisibilityWhenBakingGI: 0
"""


def probe_positions(footprint, heights) -> list[tuple[float, float, float]]:
    fx, _, fz = footprint
    spacing = 2.0
    nx = max(2, int(round(fx / spacing)) + 1)
    nz = max(2, int(round(fz / spacing)) + 1)
    pts = []
    for iz in range(nz):
        z = 0.6 + (fz - 1.2) * (0.5 if nz == 1 else iz / (nz - 1))
        for ix in range(nx):
            x = (-fx * 0.5 + 0.6) + (fx - 1.2) * (0.5 if nx == 1 else ix / (nx - 1))
            for y in heights:
                pts.append((x, y, z))
    return pts


def go_block(fid: int, name: str, components: list[int], static_flags: int = 0) -> str:
    comps = "\n".join(f"  - component: {{fileID: {c}}}" for c in components)
    return f"""--- !u!1 &{fid}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
{comps}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {static_flags}
  m_IsActive: 1
"""


def transform_block(fid: int, go: int, pos, children: list[int], father: int) -> str:
    kids = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else ""
    child_field = f"  m_Children:\n{kids}" if children else "  m_Children: []"
    x, y, z = pos
    return f"""--- !u!4 &{fid}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {x}, y: {y}, z: {z}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
{child_field}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""


def light_block(fid: int, go: int, baked: bool, rng: float, intensity: float) -> str:
    mapping = 2 if baked else 1
    return f"""--- !u!108 &{fid}
Light:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  serializedVersion: 11
  m_Type: 2
  m_Color: {{r: 1, g: 0.96, b: 0.90, a: 1}}
  m_Intensity: {intensity}
  m_Range: {rng}
  m_SpotAngle: 30
  m_InnerSpotAngle: 21.80208
  m_CookieSize: 10
  m_Shadows:
    m_Type: 2
    m_Resolution: -1
    m_CustomResolution: -1
    m_Strength: 0.85
    m_Bias: 0.05
    m_NormalBias: 0.4
    m_NearPlane: 0.2
    m_CullingMatrixOverride:
      e00: 1
      e01: 0
      e02: 0
      e03: 0
      e10: 0
      e11: 1
      e12: 0
      e13: 0
      e20: 0
      e21: 0
      e22: 1
      e23: 0
      e30: 0
      e31: 0
      e32: 0
      e33: 1
    m_UseCullingMatrixOverride: 0
  m_Cookie: {{fileID: 0}}
  m_DrawHalo: 0
  m_Flare: {{fileID: 0}}
  m_RenderMode: 0
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingLayerMask: 1
  m_Lightmapping: {mapping}
  m_LightShadowCasterMode: 0
  m_AreaSize: {{x: 1, y: 1}}
  m_BounceIntensity: 1
  m_ColorTemperature: 4200
  m_UseColorTemperature: 1
  m_BoundingSphereOverride: {{x: 0, y: 0, z: 0, w: 0}}
  m_UseBoundingSphereOverride: 0
  m_UseViewFrustumForShadowCasterCull: 1
  m_ForceVisible: 0
  m_ShadowRadius: 0
  m_ShadowAngle: 0
"""


def uralight_block(fid: int, go: int) -> str:
    return f"""--- !u!114 &{fid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {URALIGHT}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  m_Version: 3
  m_UsePipelineSettings: 1
  m_AdditionalLightsShadowResolutionTier: 2
  m_LightLayerMask: 1
  m_RenderingLayers: 1
  m_CustomShadowLayers: 0
  m_ShadowLayerMask: 1
  m_ShadowRenderingLayers: 1
  m_LightCookieSize: {{x: 1, y: 1}}
  m_LightCookieOffset: {{x: 0, y: 0}}
  m_SoftShadowQuality: 3
"""


def rig_yaml(size_id: str, spec: dict, catalog_guid: str, profile_guid: str) -> str:
    fx, fy, fz = spec["footprint"]
    probes = probe_positions(spec["footprint"], spec["probe_h"])
    probe_lines = "\n".join(f"  - {{x: {x:.4f}, y: {y:.4f}, z: {z:.4f}}}" for x, y, z in probes)

    # fileIDs
    root_go, root_tr, root_applier = 100001, 100002, 100003
    vol_go, vol_tr, vol_comp, vol_box = 100010, 100011, 100012, 100013
    probe_go, probe_tr, probe_comp = 100020, 100021, 100022
    refl_go, refl_tr, refl_comp = 100030, 100031, 100032

    child_trs = [vol_tr, probe_tr, refl_tr]
    parts = ["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"]

    baked_ids = []
    next_id = 100100
    for i in range(spec["baked"]):
        baked_ids.append((next_id, next_id + 1, next_id + 2, next_id + 3, i))
        child_trs.append(next_id + 1)
        next_id += 10

    fill_go, fill_tr, fill_light, fill_ura = next_id, next_id + 1, next_id + 2, next_id + 3
    child_trs.append(fill_tr)

    parts.append(go_block(root_go, f"LA_InteriorLightRig_{size_id}", [root_tr, root_applier]))
    parts.append(transform_block(root_tr, root_go, (0, 0, 0), child_trs, 0))
    parts.append(
        f"""--- !u!114 &{root_applier}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT_APPLIER}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  catalog: {{fileID: 11400000, guid: {catalog_guid}, type: 2}}
  categoryOverride: Retail
  volume: {{fileID: {vol_comp}}}
  reflectionProbe: {{fileID: {refl_comp}}}
  maxRealtimeLights: {spec["realtime"]}
"""
    )

    parts.append(go_block(vol_go, "CategoryVolume", [vol_tr, vol_comp, vol_box]))
    parts.append(transform_block(vol_tr, vol_go, (0, fy * 0.5, fz * 0.5), [], root_tr))
    parts.append(
        f"""--- !u!114 &{vol_comp}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {vol_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {VOLUME}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  m_IsGlobal: 0
  priority: 10
  blendDistance: 0.75
  weight: 1
  sharedProfile: {{fileID: 11400000, guid: {profile_guid}, type: 2}}
--- !u!65 &{vol_box}
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {vol_go}}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 1
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: {fx + 0.4}, y: {fy + 0.4}, z: {fz + 0.4}}}
  m_Center: {{x: 0, y: 0, z: 0}}
"""
    )

    parts.append(go_block(probe_go, "LightProbeGroup", [probe_tr, probe_comp]))
    parts.append(transform_block(probe_tr, probe_go, (0, 0, 0), [], root_tr))
    parts.append(
        f"""--- !u!220 &{probe_comp}
LightProbeGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {probe_go}}}
  m_Enabled: 1
  m_SourcePositions:
{probe_lines}
  m_Dering: 1
"""
    )

    parts.append(go_block(refl_go, "ReflectionProbe", [refl_tr, refl_comp]))
    parts.append(transform_block(refl_tr, refl_go, (0, fy * 0.5, fz * 0.5), [], root_tr))
    parts.append(
        f"""--- !u!215 &{refl_comp}
ReflectionProbe:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {refl_go}}}
  m_Enabled: 1
  serializedVersion: 2
  m_Type: 0
  m_Mode: 0
  m_RefreshMode: 0
  m_TimeSlicingMode: 0
  m_Resolution: {256 if size_id == "L" else 128}
  m_UpdateFrequency: 0
  m_BoxSize: {{x: {fx}, y: {fy}, z: {fz}}}
  m_BoxOffset: {{x: 0, y: 0, z: 0}}
  m_NearClip: 0.3
  m_FarClip: 40
  m_ShadowDistance: 20
  m_ClearFlags: 1
  m_BackGroundColor: {{r: 0.18, g: 0.17, b: 0.16, a: 0}}
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_IntensityMultiplier: 1
  m_BlendDistance: 1
  m_HDR: 1
  m_BoxProjection: 1
  m_RenderDynamicObjects: 0
  m_UseOcclusionCulling: 1
  m_Importance: 1
  m_CustomBakedTexture: {{fileID: 0}}
"""
    )

    rng = 6.0 if size_id == "S" else 8.0
    ceiling_y = spec.get("ceiling_y", min(3.3, fy - 0.3))
    casino = "ceiling_y" in spec
    for go, tr, light, ura, i in baked_ids:
        if casino:
            cols = 2 if size_id == "S" else 3 if size_id == "M" else 4
            col = i % cols
            row = i // cols
            rows = max(1, (spec["baked"] + cols - 1) // cols)
            x = ((col + 0.5) / cols - 0.5) * (fx - 1.2)
            z = 0.8 + (fz - 1.6) * ((row + 0.5) / rows)
            y = ceiling_y
            intensity = 1.85
            light_range = 4.2
            light_name = f"BakedPool_{i}"
        else:
            x = 0.0
            z = fz * ((i + 1) / (spec["baked"] + 1))
            y = ceiling_y
            intensity = 1.4
            light_range = rng
            light_name = f"BakedCeiling_{i}"
        parts.append(go_block(go, light_name, [tr, light, ura], static_flags=127))
        parts.append(transform_block(tr, go, (x, y, z), [], root_tr))
        parts.append(light_block(light, go, True, light_range, intensity))
        parts.append(uralight_block(ura, go))

    fill_name = "RealtimePool" if casino else "RealtimeFill"
    parts.append(go_block(fill_go, fill_name, [fill_tr, fill_light, fill_ura]))
    parts.append(transform_block(fill_tr, fill_go, (0, 2.2 if casino else 2.4, fz * 0.35), [], root_tr))
    parts.append(light_block(fill_light, fill_go, False, 5.5 if casino else 7.0, 1.15 if casino else 0.85))
    parts.append(uralight_block(fill_ura, fill_go))
    return "".join(parts)


def ensure_folder_metas() -> None:
    folders = [
        ROOT / "Assets/_Project/Interiors/LA",
        LIGHTING,
        LIGHTING / "Runtime",
        LIGHTING / "Editor",
        LIGHTING / "Profiles",
        LIGHTING / "Prefabs",
        LIGHTING / "Settings",
        LIGHTING / "Presets",
        LIGHTING / "Resources",
        LIGHTING / "Resources/GabagoolLA",
        ROOT / "Assets/_Project/Interiors/LA/QA",
        ROOT / "Assets/_Project/Interiors/LA/QA/Editor",
        ROOT / "Assets/_Project/Interiors/LA/QA/Fixtures",
        ROOT / "Assets/_Project/Interiors/LA/Docs",
    ]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
        meta = Path(str(folder) + ".meta")
        if not meta.exists():
            folder_meta(folder)


def main() -> None:
    ensure_folder_metas()

    runtime = LIGHTING / "Runtime"
    editor = LIGHTING / "Editor"
    qa_editor = ROOT / "Assets/_Project/Interiors/LA/QA/Editor"
    mono_meta(runtime / "LAInteriorLightingPreset.cs", SCRIPT_PRESET)
    mono_meta(runtime / "LAInteriorLightingCatalog.cs", SCRIPT_CATALOG)
    mono_meta(runtime / "LAInteriorLightingApplier.cs", SCRIPT_APPLIER)
    mono_meta(editor / "LAInteriorLightingBuilder.cs", SCRIPT_BUILDER)
    mono_meta(qa_editor / "LAInteriorPerfEnforcer.cs", SCRIPT_ENFORCER)
    mono_meta(qa_editor / "LAInteriorQaMenu.cs", SCRIPT_QAMENU)

    preset_guids = []
    retail_profile = None
    for name, tune in CATEGORIES.items():
        profile_path = LIGHTING / "Profiles" / f"LA_Interior_{name}.asset"
        write(profile_path, profile_yaml(name, tune))
        native_meta(profile_path)
        profile_guid = guid_for(profile_path.relative_to(ROOT).as_posix())
        if name == "Retail":
            retail_profile = profile_guid

        preset_path = LIGHTING / "Presets" / f"LA_Interior_{name}_Lighting.asset"
        write(preset_path, preset_yaml(name, tune, profile_guid))
        native_meta(preset_path)
        preset_guids.append(guid_for(preset_path.relative_to(ROOT).as_posix()))

    catalog_path = LIGHTING / "Presets" / "LAInteriorLightingCatalog.asset"
    write(catalog_path, catalog_yaml(preset_guids))
    native_meta(catalog_path)
    catalog_guid = guid_for(catalog_path.relative_to(ROOT).as_posix())

    resources_catalog = LIGHTING / "Resources/GabagoolLA" / "LAInteriorLightingCatalog.asset"
    write(resources_catalog, catalog_yaml(preset_guids))
    native_meta(resources_catalog)

    settings_path = LIGHTING / "Settings" / "LA_Interior_BakedLighting.lighting"
    write(settings_path, lighting_settings_yaml())
    lighting_meta(settings_path)

    for size_id, spec in SIZES.items():
        rig_path = LIGHTING / "Prefabs" / f"LA_InteriorLightRig_{size_id}.prefab"
        write(rig_path, rig_yaml(size_id, spec, catalog_guid, retail_profile))
        prefab_meta(rig_path)

    casino_profile = guid_for((LIGHTING / "Profiles" / "LA_Interior_Casino.asset").relative_to(ROOT).as_posix())
    for size_id, spec in CASINO_SIZES.items():
        rig_path = LIGHTING / "Prefabs" / f"LA_InteriorLightRig_Casino_{size_id}.prefab"
        write(rig_path, rig_yaml(size_id, spec, catalog_guid, casino_profile))
        prefab_meta(rig_path)

    for extra in [
        LIGHTING / "README.md",
        LIGHTING / "Editor" / "generate_la_lighting_assets.py",
        ROOT / "Assets/_Project/Interiors/LA/QA/README.md",
        ROOT / "Assets/_Project/Interiors/LA/QA/validate_la_interiors.py",
        ROOT / "Assets/_Project/Interiors/LA/Docs/KOTA_DIFFS.md",
        ROOT / "Assets/_Project/Interiors/LA/Docs/CREDITS.md",
    ]:
        if extra.exists() and not Path(str(extra) + ".meta").exists():
            default_meta(extra)

    print("Generated LA interior lighting assets.")


if __name__ == "__main__":
    main()
