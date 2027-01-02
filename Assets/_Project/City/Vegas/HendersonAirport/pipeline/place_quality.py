#!/usr/bin/env python3
"""Place quality V10 buildings: business shells with interior slots, homes as Vegas prefabs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))
from geom import guid_for  # noqa: E402

DATA = ROOT / "Assets/_Project/City/Data/vegas/henderson"
CELL_DIR = ROOT / "Assets/_Project/City/Vegas/Henderson/Cells"
HEADER = (ROOT / "Assets/_Project/City/Fremont/Cells/Fremont_Cell_3_0.unity").read_text().split("--- !u!1 &200001")[0]
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
CATEGORY = {
    "Bank": 0, "SyndicateBackroom": 1, "Nightclub": 2, "Bar": 3, "Restaurant": 4,
    "Retail": 5, "Office": 6, "Warehouse": 7, "SupplyHub": 8, "Casino": 9,
    "Showroom": 10, "Buffet": 11, "WeddingChapel": 12, "PawnShop": 13,
}
HOME_GUID = {
    "Home_Henderson_A": "43dfbcb905aa59b6b65ae4df718f1328",
    "Home_Henderson_B": "bf9759113ce150289720b1f956c5acf7",
    "Home_Summerlin_A": "c5839327483d594a8e6f5286cba97351",
    "Home_Summerlin_C": "d396f95a714f501e9a7693e722f294b3",
}


def yaw_quat(yaw_deg: float) -> tuple[float, float]:
    half = math.radians(yaw_deg) * 0.5
    return math.sin(half), math.cos(half)


def category_for(building: dict) -> int:
    interior = (building.get("interior") or {}).get("category")
    if building.get("key") == "N" or building.get("archetype") == "resort":
        return CATEGORY["Casino"]
    if building.get("style") == "airport_terminal":
        return CATEGORY["Retail"]
    return CATEGORY.get(interior or "Retail", 5)


def main() -> None:
    layout = json.loads((DATA / "layout.json").read_text())
    registry = json.loads((ROOT / "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json").read_text())
    meshes = json.loads((DATA / "ownable_meshes.json").read_text())
    mesh_by = {m["buildingId"]: m for m in meshes["meshes"]}
    by_id = {b["id"]: b for b in layout["buildings"]}
    mats = json.loads((ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Materials/material_guids.json").read_text())
    glass_upper = mats.get("glass_upper", mats["glass"])

    cells: dict[tuple[int, int], dict] = {}
    for rec in registry["records"]:
        if rec["region"] != "V10":
            continue
        building = by_id.get(rec["buildingId"])
        if building is None:
            continue
        cells.setdefault((building["cellX"], building["cellZ"]), {"homes": [], "businesses": []})
        if rec["kind"] == "home":
            cells[(building["cellX"], building["cellZ"])]["homes"].append((rec, building))
        else:
            cells[(building["cellX"], building["cellZ"])]["businesses"].append((rec, building))

    CELL_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for (cx, cz), group in sorted(cells.items()):
        name = f"Vegas_R10_Cell_{cx}_{cz}"
        parts = [HEADER]
        child_ids = []
        fid = 400000
        body = []
        for rec, building in group["businesses"]:
            mesh = mesh_by.get(building["id"])
            if mesh is None:
                continue
            go, tr, mf, mr = fid, fid + 1, fid + 2, fid + 3
            fid += 4
            child_ids.append(tr)
            guid = mesh["lods"]["0"]["guid"]
            body.append(f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mf}}}
  - component: {{fileID: {mr}}}
  m_Layer: 0
  m_Name: Bld_{building['id']}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {building['centerX'] - cx * 128:.3f}, y: 0, z: {building['centerZ'] - cz * 128:.3f}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 200002}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 4300000, guid: {guid}, type: 3}}
--- !u!23 &{mr}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_CastShadows: 1
  m_ReceiveShadows: 1
  m_Materials:
  - {{fileID: 2100000, guid: {mats['stucco']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['concrete']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['glass']}, type: 2}}
  - {{fileID: 2100000, guid: {glass_upper}, type: 2}}
  - {{fileID: 2100000, guid: {mats['metal']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['roof']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['trim']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['sign']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['neon']}, type: 2}}
  - {{fileID: 2100000, guid: {mats['interior']}, type: 2}}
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
""")
            door = building.get("door")
            if door:
                dgo, dtr, slot = fid, fid + 1, fid + 2
                fid += 3
                child_ids.append(dtr)
                qy, qw = yaw_quat(door["yawDeg"])
                fp = (building.get("interior") or {}).get("availableFootprint") or {"x": 10, "y": 3.6, "z": 14}
                body.append(f"""--- !u!1 &{dgo}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {dtr}}}
  - component: {{fileID: {slot}}}
  m_Layer: 0
  m_Name: Door_{building['id']}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{dtr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {dgo}}}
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
  m_GameObject: {{fileID: {dgo}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  category: {category_for(building)}
  availableFootprint: {{x: {fp['x']}, y: {fp['y']}, z: {fp['z']}}}
  seed: {building['seed']}
  registry: {{fileID: 0}}
  interiorParent: {{fileID: 0}}
  snapOnLoad: 1
""")
        for rec, building in group["homes"]:
            pick = building.get("homePick") or {}
            prefab_name = Path(pick.get("prefab") or "Home_Henderson_A.prefab").stem
            guid = HOME_GUID.get(prefab_name, HOME_GUID["Home_Henderson_A"])
            inst, stripped = fid, fid + 1
            fid += 2
            child_ids.append(stripped)
            yaw = float(building.get("yawDeg") or 0)
            qy, qw = yaw_quat(yaw)
            body.append(f"""--- !u!1001 &{inst}
PrefabInstance:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_Modification:
    serializedVersion: 3
    m_TransformParent: {{fileID: 200002}}
    m_Modifications:
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalPosition.x
      value: {building['centerX'] - cx * 128:.3f}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalPosition.y
      value: 0
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalPosition.z
      value: {building['centerZ'] - cz * 128:.3f}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalRotation.y
      value: {qy:.6f}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalRotation.w
      value: {qw:.6f}
      objectReference: {{fileID: 0}}
    - target: {{fileID: 100002, guid: {guid}, type: 3}}
      propertyPath: m_LocalEulerAnglesHint.y
      value: {yaw:.3f}
      objectReference: {{fileID: 0}}
    m_RemovedComponents: []
    m_RemovedGameObjects: []
    m_AddedGameObjects: []
    m_AddedComponents: []
  m_SourcePrefab: {{fileID: 100100000, guid: {guid}, type: 3}}
--- !u!4 &{stripped} stripped
Transform:
  m_CorrespondingSourceObject: {{fileID: 100002, guid: {guid}, type: 3}}
  m_PrefabInstance: {{fileID: {inst}}}
  m_PrefabAsset: {{fileID: 0}}
""")
        kids = "\n".join(f"  - {{fileID: {i}}}" for i in child_ids) if child_ids else "  []"
        parts.append(f"""--- !u!1 &200001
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
{kids}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
""")
        parts.extend(body)
        path = CELL_DIR / f"{name}.unity"
        path.write_text("".join(parts))
        path.with_suffix(".unity.meta").write_text(
            f"fileFormatVersion: 2\nguid: {guid_for('v10-scene:' + name)}\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
        written.append(name)
    (DATA / "quality_cells.json").write_text(json.dumps({"cells": written, "count": len(written)}, indent=2) + "\n")
    print(f"wrote {len(written)} quality cells")


if __name__ == "__main__":
    main()
