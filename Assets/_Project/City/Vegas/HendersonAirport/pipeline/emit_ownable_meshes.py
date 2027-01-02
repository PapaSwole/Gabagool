#!/usr/bin/env python3
"""Bake LOD0-2 facade meshes for V10 ownable buildings."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))

from facade_emit import emit_building  # noqa: E402
from geom import MeshBuf, guid_for, write_model_meta  # noqa: E402

LAYOUT = ROOT / "Assets/_Project/City/Data/vegas/henderson/layout.json"
REGISTRY = ROOT / "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json"
MESH_DIR = ROOT / "Assets/_Project/City/Vegas/HendersonAirport/Meshes/Ownables"
SLOTS = ["stucco", "concrete", "glass", "glass_upper", "metal", "roof", "trim", "sign", "neon", "interior", "asphalt", "sidewalk"]


def main() -> None:
    layout = json.loads(LAYOUT.read_text())
    registry = json.loads(REGISTRY.read_text())
    by_id = {b["id"]: b for b in layout["buildings"]}
    owned = [r for r in registry["records"] if r["region"] == "V10" and r["kind"] == "business"]
    MESH_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    tris = {0: 0, 1: 0, 2: 0}
    missing = 0
    for i, rec in enumerate(owned):
        building = by_id.get(rec["buildingId"])
        if building is None:
            missing += 1
            continue
        entry = {"stableId": rec["stableId"], "buildingId": building["id"], "lods": {}}
        for lod in (0, 1, 2):
            mesh = MeshBuf()
            emit_building(mesh, building, lod, building["centerX"], building["centerZ"])
            for slot in SLOTS:
                if slot not in mesh.groups or not mesh.groups[slot]["f"]:
                    mesh.add_tri(slot, (0, -2, 0), (0.01, -2, 0), (0, -2, 0.01), (0, -1, 0), (0, 0), (1, 0), (0, 1))
            rel = f"Assets/_Project/City/Vegas/HendersonAirport/Meshes/Ownables/{building['id'].replace('.', '_')}_LOD{lod}.obj"
            mesh.write_obj(rel, SLOTS)
            write_model_meta(rel)
            count = mesh.tri_count()
            tris[lod] += count
            entry["lods"][str(lod)] = {"path": rel, "guid": guid_for(rel), "tris": count}
        manifest.append(entry)
        if i % 200 == 0:
            print(f"meshed {i+1}/{len(owned)}", flush=True)
    out = ROOT / "Assets/_Project/City/Data/vegas/henderson/ownable_meshes.json"
    out.write_text(json.dumps({"count": len(manifest), "missing": missing, "tris": tris, "meshes": manifest}) + "\n")
    print(json.dumps({"count": len(manifest), "missing": missing, "tris": tris}))


if __name__ == "__main__":
    main()
