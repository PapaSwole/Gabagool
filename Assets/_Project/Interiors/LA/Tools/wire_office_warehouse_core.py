#!/usr/bin/env python3
"""Attach Core sockets/hooks, write kit assets, and append both registries.

Core validator requires every socket openingSize to be 2.4 x 2.8. Visual
warehouse docks stay 4 x 4.5 m; the dock socket sits at that opening's floor center.
"""
from __future__ import annotations

import os
import re
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
LA = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA")
NS = uuid.UUID("c0ffee00-1a04-4b04-9e04-0ff1ce4a1a04")

HOOK_GUID = "eddd5bb06251c2e808e4df2beba47899"
SOCK_GUID = "521e7eb549e90dec1a7dd5ac7998be53"
DRESS_GUID = "03b12152698f5378b58fdcc4f38732ed"
KIT_GUID = "bc3811dab09ef7a0d7066387f3c705a2"

CAT = {"Office": 6, "Warehouse": 7, "SupplyHub": 8}
SIZE = {"S": 0, "M": 1, "L": 2}
FOOT = {
    ("Office", "S"): (6, 3.6, 8),
    ("Office", "M"): (10, 3.6, 14),
    ("Office", "L"): (16, 7.2, 24),
    ("Warehouse", "S"): (6, 4.8, 8),
    ("Warehouse", "M"): (10, 4.8, 14),
    ("Warehouse", "L"): (16, 6.2, 24),
    ("SupplyHub", "S"): (6, 4.8, 8),
    ("SupplyHub", "M"): (10, 4.8, 14),
    ("SupplyHub", "L"): (16, 6.2, 24),
}
PRICE = {
    ("Office", "S"): (180, 85000),
    ("Office", "M"): (420, 220000),
    ("Office", "L"): (900, 520000),
    ("Warehouse", "S"): (220, 110000),
    ("Warehouse", "M"): (480, 260000),
    ("Warehouse", "L"): (1100, 640000),
    ("SupplyHub", "S"): (260, 130000),
    ("SupplyHub", "M"): (560, 310000),
    ("SupplyHub", "L"): (1300, 780000),
}


def guid_for(path: str) -> str:
    return uuid.uuid5(NS, path.replace("\\", "/")).hex


def fid(seed: str) -> int:
    n = uuid.uuid5(NS, seed).int % (10**15)
    return n if n > 100000 else n + 100000


def kits():
    out = []
    for size in ("S", "M", "L"):
        for variant in ("A", "B", "C"):
            out.append(("Office", size, variant, f"LA_Office_{size}_{variant}", "Office"))
            out.append(("Warehouse", size, variant, f"LA_Warehouse_{size}_{variant}", "Warehouse"))
            out.append(("SupplyHub", size, variant, f"LA_SupplyHub_{size}_{variant}", "Warehouse"))
    return out


def patch_prefab(path: str, kind: str, size: str, variant: str, name: str) -> None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if "LAInteriorOwnershipHook" in text:
        return

    # Root GameObject is the one whose name matches the prefab and father is 0.
    root_go = None
    root_tr = None
    blocks = re.split(r"(?=^--- )", text, flags=re.M)
    go_name = {}
    tr_go = {}
    tr_father = {}
    go_comps = {}
    for block in blocks:
        m = re.match(r"--- !u!(\d+) &(\d+)", block)
        if not m:
            continue
        kind_id, id_ = int(m.group(1)), int(m.group(2))
        if kind_id == 1:
            nm = re.search(r"m_Name: (.*)", block)
            go_name[id_] = nm.group(1).strip() if nm else ""
            go_comps[id_] = [int(x) for x in re.findall(r"component: \{fileID: (\d+)\}", block)]
        elif kind_id == 4:
            go = int(re.search(r"m_GameObject: \{fileID: (\d+)\}", block).group(1))
            father = int(re.search(r"m_Father: \{fileID: (\d+)\}", block).group(1))
            tr_go[id_] = go
            tr_father[id_] = father

    for tr, go in tr_go.items():
        if tr_father.get(tr) == 0 and go_name.get(go) == name:
            root_go, root_tr = go, tr
            break
    if root_go is None:
        raise SystemExit(f"root not found in {path}")

    hook_id = fid(path + "/hook")
    lease, price = PRICE[(kind, size)]
    marker_cat = CAT[kind]

    def add_component(src: str, go: int, comp: int) -> str:
        pattern = rf"(--- !u!1 &{go}\nGameObject:\n(?:.*\n)*?  m_Component:\n(?:  - component: \{{fileID: \d+\}}\n)*)"
        m = re.search(pattern, src)
        if not m:
            raise SystemExit(f"component list missing for {go} in {path}")
        insert = m.group(1) + f"  - component: {{fileID: {comp}}}\n"
        return src[: m.start(1)] + insert + src[m.end(1) :]

    text = add_component(text, root_go, hook_id)
    dress_id = fid(path + "/dress")
    text = add_component(text, root_go, dress_id)
    hook_yaml = f"""--- !u!114 &{hook_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {HOOK_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorOwnershipHook
  businessId: Vegas_{kind}_{size}_{variant}
  category: {marker_cat}
  leasePerDay: {lease}
  purchasePrice: {price}
  leasable: 1
  purchasable: 1
"""
    dress_yaml = f"""--- !u!114 &{dress_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {DRESS_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorSeedDresser
  lookCount: 3
"""

    sock_yaml = []
    for block in list(re.split(r"(?=^--- )", text, flags=re.M)):
        m = re.match(r"--- !u!1 &(\d+)", block)
        if not m:
            continue
        go = int(m.group(1))
        nm = go_name.get(go, "")
        if nm != "DoorSocket" and not nm.startswith("DoorSocket_"):
            continue
        sock_id = fid(path + "/sock/" + nm)
        text = add_component(text, go, sock_id)
        main = 1 if nm == "DoorSocket" else 0
        sock_yaml.append(f"""--- !u!114 &{sock_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SOCK_GUID}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorDoorSocket
  openingSize: {{x: 2.4, y: 2.8}}
  isMainEntrance: {main}
""")

    text = text.rstrip() + "\n" + hook_yaml + dress_yaml + "".join(sock_yaml)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_kit(kind: str, size: str, variant: str, name: str, folder: str) -> str:
    prefab_rel = f"Assets/_Project/Interiors/LA/{folder}/Prefabs/{name}.prefab"
    kit_rel = f"Assets/_Project/Interiors/LA/{folder}/Kits/{name}.asset"
    prefab_guid = guid_for(prefab_rel)
    # Prefab meta was written by the generator with the same uuid5 scheme.
    meta = os.path.join(ROOT, prefab_rel + ".meta")
    with open(meta, encoding="utf-8") as f:
        for line in f:
            if line.startswith("guid: "):
                prefab_guid = line.split(":", 1)[1].strip()
                break
    # Root GameObject fileID
    with open(os.path.join(ROOT, prefab_rel), encoding="utf-8") as f:
        prefab_text = f.read()
    root_id = None
    for block in re.split(r"(?=^--- )", prefab_text, flags=re.M):
        if f"m_Name: {name}\n" in block and block.startswith("--- !u!1"):
            root_id = int(re.match(r"--- !u!1 &(\d+)", block).group(1))
            break
    if root_id is None:
        raise SystemExit("no root id for " + name)
    fx, fy, fz = FOOT[(kind, size)]
    lease, price = PRICE[(kind, size)]
    marker = "B" if kind == "Office" else "W"
    body = f"""%YAML 1.1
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
  m_Script: {{fileID: 11500000, guid: {KIT_GUID}, type: 3}}
  m_Name: {name}
  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAInteriorKit
  category: {CAT[kind]}
  size: {SIZE[size]}
  variantId: {variant}
  prefab: {{fileID: {root_id}, guid: {prefab_guid}, type: 3}}
  footprint: {{x: {fx}, y: {fy}, z: {fz}}}
  defaultLeasePerDay: {lease}
  defaultPurchasePrice: {price}
  mapMarkers:
  - {marker}
"""
    kit_path = os.path.join(ROOT, kit_rel)
    os.makedirs(os.path.dirname(kit_path), exist_ok=True)
    with open(kit_path, "w", encoding="utf-8") as f:
        f.write(body)
    kit_guid = guid_for(kit_rel)
    with open(kit_path + ".meta", "w", encoding="utf-8") as f:
        f.write(
            "fileFormatVersion: 2\n"
            f"guid: {kit_guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 11400000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    return kit_guid


def append_registry(path: str, kit_guids: list[str]) -> None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for g in kit_guids:
        line = f"  - {{fileID: 11400000, guid: {g}, type: 2}}\n"
        if g not in text:
            text = text.rstrip() + "\n" + line
    with open(path, "w", encoding="utf-8") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def main() -> None:
    kit_guids = []
    for kind, size, variant, name, folder in kits():
        prefab = os.path.join(LA, folder, "Prefabs", name + ".prefab")
        patch_prefab(prefab, kind, size, variant, name)
        kit_guids.append(write_kit(kind, size, variant, name, folder))
        print("wired", name)
    append_registry(os.path.join(LA, "Core", "LAInteriorRegistry.asset"), kit_guids)
    append_registry(os.path.join(LA, "Core", "Resources", "LAInteriorRegistry.asset"), kit_guids)
    print("registered", len(kit_guids), "kits")


if __name__ == "__main__":
    main()
