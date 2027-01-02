#!/usr/bin/env python3
"""Emit additive cell scenes, door anchors, and interior slots for the Henderson region."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))
from geom import guid_for  # noqa: E402

DATA = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport"
CELL_DIR = ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Cells"
HEADER = (ROOT / "Assets/_Project/City/Fremont/Cells/Fremont_Cell_3_0.unity").read_text().split("--- !u!1 &200001")[0]

MAT = {
    "stucco": None,
}

SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
CATEGORY = {
    "Bank": 0,
    "SyndicateBackroom": 1,
    "Nightclub": 2,
    "Bar": 3,
    "Restaurant": 4,
    "Retail": 5,
    "Office": 6,
    "Warehouse": 7,
    "SupplyHub": 8,
}


def meta(path: Path, guid: str, kind: str) -> None:
    if kind == "scene":
        body = f"""fileFormatVersion: 2
guid: {guid}
DefaultImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    else:
        body = f"""fileFormatVersion: 2
guid: {guid}
folderAsset: yes
DefaultImporter:
  externalObjects: {{}}
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    path.write_text(body)


def yaw_quat(yaw_deg: float) -> tuple[float, float]:
    half = math.radians(yaw_deg) * 0.5
    return math.sin(half), math.cos(half)


def main() -> None:
    layout = json.loads((DATA / "layout.json").read_text())
    manifest = json.loads((DATA / "mesh_manifest.json").read_text())
    mats = json.loads((ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Materials/material_guids.json").read_text())
    CELL_DIR.mkdir(parents=True, exist_ok=True)
    meta(CELL_DIR.parent / "Cells.meta", guid_for("henderson-cells-folder"), "folder")
    buildings_by_cell = {}
    for b in layout["buildings"]:
        buildings_by_cell.setdefault((b["cellX"], b["cellZ"]), []).append(b)

    written = []
    for cell in manifest["cells"]:
        cx, cz = cell["x"], cell["z"]
        name = f"Vegas_R08_Cell_{cx}_{cz}"
        lod0 = cell["lods"]["0"]
        # One combined LOD0 mesh. LOD1/2 stay as assets for the editor LOD setup.
        fid = 300000
        parts = [HEADER]
        parts.append(
            f"""--- !u!1 &200001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 200002}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &200002
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 200001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {cx * 128}, y: 0, z: {cz * 128}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
  - {{fileID: 200004}}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!1 &200003
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 200004}}
  - component: {{fileID: 200005}}
  - component: {{fileID: 200006}}
  m_Layer: 0
  m_Name: CellMesh_LOD0
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &200004
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 200003}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 200002}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &200005
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 200003}}
  m_Mesh: {{fileID: 4300000, guid: {lod0['guid']}, type: 3}}
--- !u!23 &200006
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 200003}}
  m_Enabled: 1
  m_CastShadows: 1
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_Materials:
  - {{fileID: 2100000, guid: {mats['stucco']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['concrete']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['glass']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['metal']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['roof']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['trim']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['sign']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['neon']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['asphalt']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['sidewalk']}, type: 2}}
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
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
        )
        child_ids = []
        for b in buildings_by_cell.get((cx, cz), []):
            door = b.get("door")
            if not door or not b.get("interior"):
                continue
            go, tr, slot = fid, fid + 1, fid + 2
            fid += 3
            child_ids.append(tr)
            qy, qw = yaw_quat(door["yawDeg"])
            interior = b["interior"]
            fp = interior["availableFootprint"]
            cat = CATEGORY.get(interior["category"], 5)
            parts.append(
                f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {slot}}}
  m_Layer: 0
  m_Name: Door_{b['id']}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: {qy:.6f}, z: 0, w: {qw:.6f}}}
  m_LocalPosition: {{x: {door['x'] - cx * 128:.3f}, y: 0, z: {door['z'] - cz * 128:.3f}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 200002}}
  m_LocalEulerAnglesHint: {{x: 0, y: {door['yawDeg']}, z: 0}}
--- !u!114 &{slot}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  category: {cat}
  availableFootprint: {{x: {fp['x']}, y: {fp['y']}, z: {fp['z']}}}
  seed: {interior['seed']}
  registry: {{fileID: 0}}
  interiorParent: {{fileID: 0}}
  snapOnLoad: 1
"""
            )
        if child_ids:
            # Patch root children list.
            text = "".join(parts)
            kids = "\n".join(f"  - {{fileID: {i}}}" for i in [200004] + child_ids)
            text = text.replace("  m_Children:\n  - {fileID: 200004}", "  m_Children:\n" + kids, 1)
        else:
            text = "".join(parts)
        path = CELL_DIR / f"{name}.unity"
        path.write_text(text)
        meta(Path(str(path) + ".meta"), guid_for(f"henderson-scene:{name}"), "scene")
        written.append(name)
    (DATA / "cells.json").write_text(json.dumps({"cells": written}, indent=2) + "\n")
    print(f"wrote {len(written)} scenes", flush=True)


if __name__ == "__main__":
    main()
