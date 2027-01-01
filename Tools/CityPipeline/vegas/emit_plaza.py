#!/usr/bin/env python3
"""Emit the Ring 0 district shell, Downtown Plaza, load config, and bootstrap camera."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
# build_ring caches vegas/geom.py. emit_unity needs the parent pipeline geom.
_cached_geom = sys.modules.get("geom")
if _cached_geom is not None and not hasattr(_cached_geom, "BUILDING_SLOTS"):
    del sys.modules["geom"]
sys.path.insert(0, str(PIPELINE))

from emit_unity import (  # noqa: E402
    OBSTACLE,
    WALKABLE,
    SceneBuilder,
    guid_for,
    load_city_materials,
    write_meta,
    write_scene,
)
from spawn_plaza import build_spawn_plaza, default_spawn_from_plaza, home_spawn_table  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SPAWN_POINT_GUID = "55a265f7f37fa9e4c9d5e8750360eccf"
FAST_TRAVEL_GUID = "6676efbf9b685a283e2033ca12187004"


def _wrapper_ids(kind: str) -> tuple[str, int, int]:
    path = ROOT / "Assets/_Project/City/Prefabs/Wrappers" / f"{kind}.prefab"
    guid = (ROOT / "Assets/_Project/City/Prefabs/Wrappers" / f"{kind}.prefab.meta").read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def _yaw_quat(yaw_deg: float) -> tuple[float, float, float, float]:
    half = math.radians(yaw_deg) * 0.5
    return (0.0, math.sin(half), 0.0, math.cos(half))


def _inject_text_mesh(yaml: str, name: str, go: int, text: str) -> str:
    tm = 310001
    mr = 310002
    needle = f"  m_Name: {name}\n"
    idx = yaml.find(needle)
    if idx < 0:
        raise RuntimeError(f"Could not find {name} in district YAML")
    block_start = yaml.rfind("--- !u!1 &", 0, idx)
    insert_at = yaml.find("  m_Layer:", yaml.find("  m_Component:\n", block_start))
    yaml = yaml[:insert_at] + f"  - component: {{fileID: {tm}}}\n  - component: {{fileID: {mr}}}\n" + yaml[insert_at:]
    safe = text.replace("\\", "\\\\").replace('"', '\\"')
    extra = (
        f"--- !u!102 &{tm}\nTextMesh:\n  serializedVersion: 3\n  m_ObjectHideFlags: 0\n"
        f"  m_CorrespondingSourceObject: {{fileID: 0}}\n  m_PrefabInstance: {{fileID: 0}}\n"
        f"  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n  m_Text: \"{safe}\"\n"
        "  m_OffsetZ: 0\n  m_CharacterSize: 0.18\n  m_LineSpacing: 1\n  m_Anchor: 4\n  m_Alignment: 1\n"
        "  m_TabSize: 4\n  m_FontSize: 48\n  m_FontStyle: 1\n  m_RichText: 1\n"
        "  m_Font: {fileID: 10102, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_Color: {r: 1, g: 0.92, b: 0.55, a: 1}\n"
        f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
        "  m_Enabled: 1\n  m_CastShadows: 0\n  m_ReceiveShadows: 0\n  m_DynamicOccludee: 1\n"
        "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n"
        "  m_RayTracingMode: 2\n  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
        "  m_RayTracingAccelStructBuildFlags: 1\n  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n"
        "  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n"
        "  m_Materials:\n  - {fileID: 10100, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n  m_StaticBatchRoot: {fileID: 0}\n"
        "  m_ProbeAnchor: {fileID: 0}\n  m_LightProbeVolumeOverride: {fileID: 0}\n  m_ScaleInLightmap: 1\n"
        "  m_ReceiveGI: 1\n  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n"
        "  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
        "  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {fileID: 0}\n"
        "  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
        "  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {fileID: 0}\n"
    )
    roots = yaml.rfind("--- !u!1660057539")
    return yaml[:roots] + extra + yaml[roots:]


def _append_text_mesh(scene: SceneBuilder, parent_tr: int, text: str, pos, yaw: float) -> None:
    go = scene.ids.next()
    tr = scene.ids.next()
    tm = scene.ids.next()
    mr = scene.ids.next()
    qx, qy, qz, qw = _yaw_quat(yaw)
    scene.nodes[parent_tr]["children"].append(tr)
    scene.chunks.append(
        f"--- !u!1 &{go}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n  m_Component:\n"
        f"  - component: {{fileID: {tr}}}\n  - component: {{fileID: {tm}}}\n  - component: {{fileID: {mr}}}\n"
        f"  m_Layer: 0\n  m_Name: SignLabel\n  m_TagString: Untagged\n  m_Icon: {{fileID: 0}}\n"
        f"  m_NavMeshLayer: 0\n  m_StaticEditorFlags: 0\n  m_IsActive: 1\n"
    )
    scene.chunks.append(
        f"--- !u!4 &{tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
        f"  serializedVersion: 2\n  m_LocalRotation: {{x: {qx}, y: {qy}, z: {qz}, w: {qw}}}\n"
        f"  m_LocalPosition: {{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}}\n"
        f"  m_LocalScale: {{x: 1, y: 1, z: 1}}\n  m_ConstrainProportionsScale: 0\n  m_Children: []\n"
        f"  m_Father: {{fileID: {parent_tr}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: {yaw}, z: 0}}\n"
    )
    safe = text.replace("\\", "\\\\").replace('"', '\\"')
    scene.chunks.append(
        f"--- !u!102 &{tm}\nTextMesh:\n  serializedVersion: 3\n  m_ObjectHideFlags: 0\n"
        f"  m_CorrespondingSourceObject: {{fileID: 0}}\n  m_PrefabInstance: {{fileID: 0}}\n"
        f"  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n  m_Text: \"{safe}\"\n"
        "  m_OffsetZ: 0\n  m_CharacterSize: 0.18\n  m_LineSpacing: 1\n  m_Anchor: 4\n  m_Alignment: 1\n"
        "  m_TabSize: 4\n  m_FontSize: 48\n  m_FontStyle: 1\n  m_RichText: 1\n"
        "  m_Font: {fileID: 10102, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_Color: {r: 1, g: 0.92, b: 0.55, a: 1}\n"
    )
    scene.chunks.append(
        f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
        "  m_Enabled: 1\n  m_CastShadows: 0\n  m_ReceiveShadows: 0\n  m_DynamicOccludee: 1\n"
        "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n"
        "  m_RayTracingMode: 2\n  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
        "  m_RayTracingAccelStructBuildFlags: 1\n  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n"
        "  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n"
        "  m_Materials:\n  - {fileID: 10100, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n  m_StaticBatchRoot: {fileID: 0}\n"
        "  m_ProbeAnchor: {fileID: 0}\n  m_LightProbeVolumeOverride: {fileID: 0}\n  m_ScaleInLightmap: 1\n"
        "  m_ReceiveGI: 1\n  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n"
        "  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
        "  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {fileID: 0}\n"
        "  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
        "  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {fileID: 0}\n"
    )


def _inject_spawn_points(yaml: str, slot_nodes: list[tuple[str, int, int]]) -> str:
    extra = []
    for index, (name, slot, go) in enumerate(slot_nodes):
        mb = 300000 + index
        needle = f"  m_Name: {name}\n"
        idx = yaml.find(needle)
        if idx < 0:
            raise RuntimeError(f"Could not find {name} in district YAML")
        # Walk back to the GameObject component list for this object.
        block_start = yaml.rfind("--- !u!1 &", 0, idx)
        comp_key = "  m_Component:\n"
        comp_at = yaml.find(comp_key, block_start)
        insert_at = yaml.find("  m_Layer:", comp_at)
        yaml = yaml[:insert_at] + f"  - component: {{fileID: {mb}}}\n" + yaml[insert_at:]
        extra.append(
            f"--- !u!114 &{mb}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n"
            f"  m_CorrespondingSourceObject: {{fileID: 0}}\n  m_PrefabInstance: {{fileID: 0}}\n"
            f"  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n"
            f"  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {SPAWN_POINT_GUID}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Networking.SpawnPoint\n"
            f"  slotIndex: {slot}\n"
        )
    roots = yaml.rfind("--- !u!1660057539")
    return yaml[:roots] + "".join(extra) + yaml[roots:]


def emit_district_shell(layout: dict, cap: str = "Vegas_R00") -> dict:
    load_city_materials()
    plaza = layout.get("spawnPlaza") or build_spawn_plaza(layout)
    layout["spawnPlaza"] = plaza
    layout["spawn"] = default_spawn_from_plaza(plaza)

    guid, go, tr = _wrapper_ids("FastTravel_Marker")
    shell = SceneBuilder()
    root = shell.empty(f"{cap}_District", 0)
    ft = layout["fastTravel"]
    transit = layout["transitStop"]
    shell.add_prefab(root, guid, go, tr, "FastTravel_Marker", (ft["x"], ft["y"], ft["z"]), ft["yawDeg"])
    shell.add_prefab(root, guid, go, tr, "TransitStop_Marker", (transit["x"], transit["y"], transit["z"]), transit["yawDeg"])

    plaza_root = shell.empty("SpawnPlaza", root, pos=(plaza["x"], 0.0, plaza["z"]), yaw=plaza["yawDeg"])
    shell.box("PlazaPad", plaza_root, (0.0, 0.02, 0.0), (16.0, 0.04, 10.0), "sidewalk", WALKABLE)
    spawn_point = shell.empty("SpawnPoint", plaza_root, pos=(0.0, 0.2, 0.0), yaw=0.0)

    slot_nodes = []
    for slot in plaza["slots"]:
        local_x = slot["x"] - plaza["x"]
        local_z = slot["z"] - plaza["z"]
        # Convert world offset into plaza local space.
        yaw = math.radians(plaza["yawDeg"])
        tx, tz = math.sin(yaw), math.cos(yaw)
        rx, rz = tz, -tx
        lx = local_x * rx + local_z * rz
        lz = local_x * tx + local_z * tz
        slot_tr = shell.empty(slot["name"], plaza_root, pos=(lx, 0.2, lz), yaw=0.0)
        shell.box("Marker", slot_tr, (0.0, 0.03, 0.0), (0.7, 0.06, 0.7), "marker", WALKABLE)
        slot_nodes.append((slot["name"], int(slot["slot"]), shell.nodes[slot_tr]["go"]))

    sign = plaza["sign"]
    sign_dx = sign["x"] - plaza["x"]
    sign_dz = sign["z"] - plaza["z"]
    yaw = math.radians(plaza["yawDeg"])
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    sign_lx = sign_dx * rx + sign_dz * rz
    sign_lz = sign_dx * tx + sign_dz * tz
    sign_root = shell.empty("DowntownPlazaSign", plaza_root, pos=(sign_lx, 0.0, sign_lz), yaw=0.0)
    shell.box("Post", sign_root, (0.0, 1.2, 0.0), (0.12, 2.4, 0.12), "metal", OBSTACLE)
    shell.box("Board", sign_root, (0.0, 2.15, 0.0), (2.4, 0.7, 0.08), "sign", OBSTACLE)
    label_tr = shell.empty("SignLabel", sign_root, pos=(0.0, 2.15, 0.06), yaw=0.0)

    yaml = shell.dump()
    yaml = _inject_text_mesh(yaml, "SignLabel", shell.nodes[label_tr]["go"], "Downtown Plaza")
    yaml = _inject_spawn_points(yaml, slot_nodes)

    rel = f"Assets/_Project/City/Vegas/{cap}/{cap}_District.unity"
    meta = ROOT / (rel + ".meta")
    existing_guid = None
    if meta.exists():
        existing_guid = meta.read_text().split("guid: ")[1].splitlines()[0].strip()
    write_scene(rel, yaml)
    if existing_guid:
        write_meta(ROOT / rel, existing_guid, "scene")
    return plaza


def ring0_cell_names() -> list[str]:
    manifest = json.loads((ROOT / "Assets/_Project/City/Data/vegas_manifest.json").read_text())
    for ring in manifest.get("rings") or []:
        if ring.get("id") == "ring00":
            return [cell["sceneName"] for cell in ring.get("cells") or [] if cell.get("sceneName")]
    return []


def write_load_config(plaza: dict) -> None:
    path = ROOT / "Assets/_Project/City/Data/city_load_config.json"
    payload = {
        "startDistrict": "ring00",
        "loadRing0AtStart": True,
        "loadFremontAtStart": False,
        "excludeDistrictsAtStart": ["fremont"],
        "bootstrapScene": "City_Bootstrap",
        "attachCityToPlayScene": False,
        "defaultSpawn": "downtown_plaza",
        "homeSpawnFallback": "downtown_plaza",
        "untilHomeOwned": True,
        "plaza": {
            "id": plaza["id"],
            "name": plaza["name"],
            "street": plaza["street"],
            "x": plaza["x"],
            "z": plaza["z"],
        },
        "ring0Cells": ring0_cell_names(),
        "note": "Load Ring 0 only at city start. Held Fremont cells overlap the same downtown ground and must stay unloaded until Fremont is regenerated onto the 1:1 grid.",
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")
    write_meta(path, guid_for("Assets/_Project/City/Data/city_load_config.json"), "text")


def patch_manifest(layout: dict, plaza: dict) -> None:
    path = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
    manifest = json.loads(path.read_text())
    spawn = default_spawn_from_plaza(plaza)
    for ring in manifest.get("rings") or []:
        if ring.get("id") == "ring00":
            ring["spawn"] = spawn
            ring["spawnPlaza"] = plaza
            break
    manifest["defaultSpawn"] = {
        "id": plaza["id"],
        "untilHomeOwned": True,
        "street": plaza["street"],
        "x": plaza["x"],
        "y": plaza["y"],
        "z": plaza["z"],
        "slotCount": plaza["slotCount"],
    }
    manifest["playerSpawns"] = home_spawn_table(plaza)
    path.write_text(json.dumps(manifest, indent=2) + "\n")

    city_path = ROOT / "Assets/_Project/City/Data/city_manifest.json"
    city = json.loads(city_path.read_text())
    city["startLoad"] = {
        "district": "ring00",
        "loadFremont": False,
        "loadRing0": True,
        "defaultSpawn": plaza["id"],
        "config": "Assets/_Project/City/Data/city_load_config.json",
    }
    city_path.write_text(json.dumps(city, indent=2) + "\n")


def patch_bootstrap_camera(plaza: dict) -> None:
    path = ROOT / "Assets/_Project/City/City_Bootstrap.unity"
    text = path.read_text()
    cam = plaza["previewCamera"]
    old = "  m_LocalPosition: {x: 6, y: 2.35, z: -22}"
    new = f"  m_LocalPosition: {{x: {cam['x']}, y: {cam['y']}, z: {cam['z']}}}"
    if old not in text and new not in text:
        # Camera may already have been moved; replace the Main Camera position block.
        marker = "  m_Name: Main Camera"
        idx = text.find(marker)
        if idx < 0:
            raise RuntimeError("City_Bootstrap Main Camera not found")
        pos_at = text.find("  m_LocalPosition:", idx)
        pos_end = text.find("\n", pos_at)
        text = text[:pos_at] + new + text[pos_end:]
    else:
        text = text.replace(old, new, 1)
    path.write_text(text)


def ensure_layout_plaza(layout_path: Path) -> dict:
    layout = json.loads(layout_path.read_text())
    plaza = build_spawn_plaza(layout)
    layout["spawnPlaza"] = plaza
    layout["spawn"] = default_spawn_from_plaza(plaza)
    layout_path.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    return layout
