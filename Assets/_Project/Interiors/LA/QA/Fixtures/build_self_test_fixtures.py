#!/usr/bin/env python3
"""Write pass/fail kit fixtures used by validate_la_interiors.py --self-test."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
FIX = Path(__file__).resolve().parent
APPLIER_GUID = "c4e8a91b2d704f6a9e13b5c708192a03"


def guid_for(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    return hashlib.md5(f"gabagool-la-int-8:{rel}".encode()).hexdigest()


def meta(path: Path, importer: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(path)}\n"
        f"{importer}:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
    )


def box(fid_go, fid_tr, fid_col, name, pos, size, father, trigger=0):
    x, y, z = pos
    sx, sy, sz = size
    return f"""--- !u!1 &{fid_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {fid_tr}}}
  - component: {{fileID: {fid_col}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{fid_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {x}, y: {y}, z: {z}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!65 &{fid_col}
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid_go}}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: {trigger}
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: {sx}, y: {sy}, z: {sz}}}
  m_Center: {{x: 0, y: 0, z: 0}}
"""


def kit_yaml(name: str, opening, blocker: bool) -> str:
    ow, oh = opening
    children = [100011, 100021, 100031, 100041, 100051, 100061, 100071, 100081]
    if blocker:
        children.append(100091)
    child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in children)
    parts = [
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n",
        f"""--- !u!1 &100001
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 100002}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &100002
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100001}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
{child_lines}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!1 &100010
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: 100011}}
  - component: {{fileID: 100012}}
  m_Layer: 0
  m_Name: DoorSocket
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &100011
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 100002}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!114 &100012
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 100010}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {APPLIER_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: 
  openingSize: {{x: {ow}, y: {oh}}}
  isMainEntrance: 1
""",
        box(100020, 100021, 100022, "Floor", (0, -0.05, 4), (6, 0.1, 8), 100002),
        box(100030, 100031, 100032, "Wall_Left", (-3, 1.8, 4), (0.2, 3.6, 8), 100002),
        box(100040, 100041, 100042, "Wall_Right", (3, 1.8, 4), (0.2, 3.6, 8), 100002),
        box(100050, 100051, 100052, "Wall_Back", (0, 1.8, 8), (6, 3.6, 0.2), 100002),
        box(100060, 100061, 100062, "Wall_FrontLeft", (-2.1, 1.8, 0), (1.8, 3.6, 0.2), 100002),
        box(100070, 100071, 100072, "Wall_FrontRight", (2.1, 1.8, 0), (1.8, 3.6, 0.2), 100002),
        box(100080, 100081, 100082, "Counter", (0, 0.55, 5.2), (2.0, 1.1, 0.7), 100002),
    ]
    if blocker:
        parts.append(box(100090, 100091, 100092, "Crate_InDoor", (0, 0.5, 0.7), (1.2, 1.0, 0.8), 100002))
    return "".join(parts)


def main() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    passed = FIX / "LA_Kit_SelfTest_Pass.prefab"
    failed = FIX / "LA_Kit_SelfTest_Fail.prefab"
    passed.write_text(kit_yaml("LA_Kit_SelfTest_Pass", (2.4, 2.8), False), encoding="utf-8")
    failed.write_text(kit_yaml("LA_Kit_SelfTest_Fail", (2.0, 2.2), True), encoding="utf-8")
    meta(passed, "PrefabImporter")
    meta(failed, "PrefabImporter")
    script = Path(__file__)
    meta(script, "TextScriptImporter")
    print("Wrote self-test fixtures.")


if __name__ == "__main__":
    main()
