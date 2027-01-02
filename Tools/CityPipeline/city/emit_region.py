#!/usr/bin/env python3
"""Emit BusinessProperty records and LA storefront interior door anchors.

Each storefront door anchor gets Gabagool.Interiors.LA.LAStorefrontInteriorSlot
with category, availableFootprint, and seed. Forward points into the building.
The slot loads Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

CITY = Path(__file__).resolve().parent
ROOT = CITY.parents[2]
sys.path.insert(0, str(CITY))

from config import load_city, region_feature  # noqa: E402
from interiors import (  # noqa: E402
    REGISTRY_GUID,
    SLOT_SCRIPT_GUID,
    slot_record,
    yaw_quat,
)

# Block01 owns 0-3. LA ids start at 16 and stay unique in this registry.
INDEX_BASE = 16


def guid_for(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def write_meta(path: Path, guid: str) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def emit_door_scene(region: str, folder: str, slots: list[dict]) -> Path:
    """One up-front scene of door anchors. Each anchor's +Z points into the building."""
    city_folder = "Vegas" if region.startswith("V") or region == "FREEWAYS" else "LA"
    scene_dir = ROOT / "Assets/_Project/City" / city_folder / folder
    scene_dir.mkdir(parents=True, exist_ok=True)
    scene_path = scene_dir / f"LA_{region}_DoorAnchors.unity"

    lines = [
        "%YAML 1.1",
        "%TAG !u! tag:unity3d.com,2011:",
    ]
    # Root
    root_go, root_tr = 100000, 100001
    lines += [
        f"--- !u!1 &{root_go}",
        "GameObject:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        "  serializedVersion: 6",
        "  m_Component:",
        f"  - component: {{fileID: {root_tr}}}",
        "  m_Layer: 0",
        f"  m_Name: LA_{region}_DoorAnchors",
        "  m_TagString: Untagged",
        "  m_Icon: {fileID: 0}",
        "  m_NavMeshLayer: 0",
        "  m_StaticEditorFlags: 0",
        "  m_IsActive: 1",
        f"--- !u!4 &{root_tr}",
        "Transform:",
        "  m_ObjectHideFlags: 0",
        "  m_CorrespondingSourceObject: {fileID: 0}",
        "  m_PrefabInstance: {fileID: 0}",
        "  m_PrefabAsset: {fileID: 0}",
        f"  m_GameObject: {{fileID: {root_go}}}",
        "  serializedVersion: 2",
        "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}",
        "  m_LocalPosition: {x: 0, y: 0, z: 0}",
        "  m_LocalScale: {x: 1, y: 1, z: 1}",
        "  m_ConstrainProportionsScale: 0",
        "  m_Children:",
    ]
    child_header = len(lines) - 1
    child_ids = []
    blocks = []
    for i, slot in enumerate(slots):
        go = 200000 + i * 3
        tr = go + 1
        mb = go + 2
        child_ids.append(tr)
        anchor = slot["doorAnchor"]
        qx, qy, qz, qw = yaw_quat(anchor["yawDeg"])
        fp = slot["availableFootprint"]
        name = "Door_" + slot["stableId"].replace(".", "_")
        blocks += [
            f"--- !u!1 &{go}",
            "GameObject:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            "  serializedVersion: 6",
            "  m_Component:",
            f"  - component: {{fileID: {tr}}}",
            f"  - component: {{fileID: {mb}}}",
            "  m_Layer: 0",
            f"  m_Name: {name}",
            "  m_TagString: Untagged",
            "  m_Icon: {fileID: 0}",
            "  m_NavMeshLayer: 0",
            "  m_StaticEditorFlags: 0",
            "  m_IsActive: 1",
            f"--- !u!4 &{tr}",
            "Transform:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {go}}}",
            "  serializedVersion: 2",
            f"  m_LocalRotation: {{x: {qx:.6f}, y: {qy:.6f}, z: {qz:.6f}, w: {qw:.6f}}}",
            f"  m_LocalPosition: {{x: {anchor['x']}, y: {anchor['y']}, z: {anchor['z']}}}",
            "  m_LocalScale: {x: 1, y: 1, z: 1}",
            "  m_ConstrainProportionsScale: 0",
            "  m_Children: []",
            f"  m_Father: {{fileID: {root_tr}}}",
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}",
            f"--- !u!114 &{mb}",
            "MonoBehaviour:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {go}}}",
            "  m_Enabled: 1",
            "  m_EditorHideFlags: 0",
            f"  m_Script: {{fileID: 11500000, guid: {SLOT_SCRIPT_GUID}, type: 3}}",
            "  m_Name: ",
            "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAStorefrontInteriorSlot",
            f"  category: {slot['categoryIndex'] if slot['categoryIndex'] is not None else 5}",
            f"  availableFootprint: {{x: {fp['x']}, y: {fp['y']}, z: {fp['z']}}}",
            f"  seed: {slot['seed']}",
            f"  registry: {{fileID: 11400000, guid: {REGISTRY_GUID}, type: 2}}",
            "  interiorParent: {fileID: 0}",
            "  snapOnLoad: 1",
        ]
    if child_ids:
        lines += [f"  - {{fileID: {cid}}}" for cid in child_ids]
    else:
        lines[child_header] = "  m_Children: []"
    lines += [
        f"  m_Father: {{fileID: 0}}",
        "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}",
    ]
    lines += blocks
    lines += [
        "--- !u!1660057539 &9223372036854775807",
        "SceneRoots:",
        "  m_ObjectHideFlags: 0",
        "  m_Roots:",
        f"  - {{fileID: {root_tr}}}",
        "",
    ]
    scene_path.write_text("\n".join(lines))
    write_meta(scene_path, guid_for(f"la-door-anchors:{region}"))
    return scene_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="vegas")
    parser.add_argument("--region", required=True)
    args = parser.parse_args()

    cfg = load_city(args.city)
    feat = region_feature(cfg, args.region)
    data = ROOT / feat["properties"]["dataRoot"]
    layout = json.loads((data / "layout.json").read_text())

    registry_path = ROOT / f"Assets/_Project/City/Data/{args.city}/{args.city}_business_registry.json"
    if registry_path.exists():
        registry = json.loads(registry_path.read_text())
    else:
        registry = {"nextIndex": INDEX_BASE, "byId": {}}

    businesses = []
    slots = []
    for b in layout["buildings"]:
        stable = b["id"]
        if stable not in registry["byId"]:
            idx = registry["nextIndex"]
            if idx > 1023:
                raise SystemExit("businessIndex exceeded 1023; Kota must widen RivalDirector.PackAsking")
            registry["byId"][stable] = idx
            registry["nextIndex"] = idx + 1
        businesses.append(
            {
                "stableId": stable,
                "businessIndex": registry["byId"][stable],
                "businessName": stable,
                "purchasePrice": 2500,
                "incomePerTick": 250,
                "component": "BusinessProperty",
                "networkObject": True,
                "ownerBeacon": "OwnerBeacon",
                "home": not b.get("storefront"),
            }
        )
        if b.get("storefront"):
            slots.append(slot_record(b))

    registry_path.write_text(json.dumps(registry, indent=2) + "\n")
    (data / "businesses.json").write_text(json.dumps({"region": args.region, "businesses": businesses}, indent=2) + "\n")
    (data / "interior_slots.json").write_text(
        json.dumps(
            {
                "region": args.region,
                "component": "Gabagool.Interiors.LA.LAStorefrontInteriorSlot",
                "registry": "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset",
                "slots": slots,
            },
            indent=2,
        )
        + "\n"
    )
    scene = emit_door_scene(args.region, feat["properties"]["folder"], slots)
    print(f"{args.region}: businesses {len(businesses)} slots {len(slots)} scene {scene}")


if __name__ == "__main__":
    main()
