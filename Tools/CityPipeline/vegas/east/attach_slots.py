#!/usr/bin/env python3
"""Attach LAStorefrontInteriorSlot to every Eastside storefront door anchor."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LAYOUT = ROOT / "Assets/_Project/City/Data/vegas/eastside/eastside_quality_layout.json"
CELLS = ROOT / "Assets/_Project/City/Vegas/Eastside/Cells"
SLOT = "032cbc88d48f3b644762706ee6f93fc4"
REGISTRY = "3b2fa8e7aaa14c85cd77da39f098a1bf"
CAT = {
    "Bank": 0, "SyndicateBackroom": 1, "Nightclub": 2, "Bar": 3, "Restaurant": 4,
    "Retail": 5, "Office": 6, "Warehouse": 7, "SupplyHub": 8,
}


def main() -> None:
    layout = json.loads(LAYOUT.read_text())
    by_id = {b["id"]: b for b in layout["buildings"] if b.get("doorAnchor")}
    attached = 0
    for scene in sorted(CELLS.glob("Vegas_East_Cell_*.unity")):
        text = scene.read_text()
        if "LAStorefrontInteriorSlot" in text or "032cbc88d48f3b644762706ee6f93fc4" in text:
            continue
        lines = text.splitlines(keepends=True)
        out = []
        i = 0
        next_id = 900000
        while i < len(lines):
            line = lines[i]
            out.append(line)
            if line.startswith("  m_Name: Door_"):
                bid = line.split("Door_", 1)[1].strip()
                building = by_id.get(bid)
                # Walk back to the GameObject header and add a component.
                # The component list is a few lines above m_Name.
                go_id = None
                for back in range(len(out) - 1, max(-1, len(out) - 16), -1):
                    if out[back].startswith("--- !u!1 &"):
                        go_id = out[back].split("&", 1)[1].strip()
                        break
                if building and go_id:
                    next_id += 1
                    # Insert component reference just before m_Layer, after the last component line.
                    insert_at = len(out) - 1
                    while insert_at > 0 and not out[insert_at].startswith("  - component:"):
                        insert_at -= 1
                    out.insert(insert_at + 1, f"  - component: {{fileID: {next_id}}}\n")
                    cat = CAT.get(building.get("interiorCategory") or "Retail", 5)
                    fp = building.get("availableFootprint") or {"x": 10, "y": 3.6, "z": 14}
                    block = (
                        f"--- !u!114 &{next_id}\nMonoBehaviour:\n"
                        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
                        "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
                        f"  m_GameObject: {{fileID: {go_id}}}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
                        f"  m_Script: {{fileID: 11500000, guid: {SLOT}, type: 3}}\n"
                        "  m_Name: \n  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAStorefrontInteriorSlot\n"
                        f"  category: {cat}\n"
                        f"  availableFootprint: {{x: {fp['x']}, y: {fp['y']}, z: {fp['z']}}}\n"
                        f"  seed: {int(building.get('interiorSeed') or 1)}\n"
                        f"  registry: {{fileID: 11400000, guid: {REGISTRY}, type: 2}}\n"
                        "  interiorParent: {fileID: 0}\n  snapOnLoad: 1\n"
                    )
                    # Defer append until end of this object: stash on a side list via marker.
                    building["_slotYaml"] = block
                    attached += 1
            i += 1
        extra = "".join(b["_slotYaml"] for b in by_id.values() if b.get("_slotYaml") and f"Door_{b['id']}" in text)
        for b in by_id.values():
            b.pop("_slotYaml", None)
        scene.write_text("".join(out) + extra)
    print(f"attached {attached}")


if __name__ == "__main__":
    main()
