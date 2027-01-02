#!/usr/bin/env python3
"""Emit South Strip modular facade kits with real depth, using Fabio-bot-11 modules."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
PIPELINE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "FabioBot11_Facade"))
sys.path.insert(0, str(PIPELINE / "fabio_bot_12"))

from FabioBot11_Facade import build_facade_lods, params_for  # noqa: E402
from rooftop_props import apply_rooftop_props_to_mesh  # noqa: E402

OUT = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Kits"

STYLES = {
    "strip_resort_tower": ("resort", {"floor_height": 3.7, "recess_depth": 0.22, "parapet_height": 0.85}),
    "gold_glass_tower": ("tower", {"curtain_wall": True, "window_gap": 0.18, "floor_height": 3.55}),
    "stucco_strip_mall": ("strip_mall", {"storefront_recess": 0.55, "has_storefront": True}),
    "midcentury_motor": ("midcentury", {"has_storefront": True, "floor_height": 3.2}),
    "industrial_tiltup": ("solid", {"has_storefront": False, "parapet_height": 0.9}),
}


def sample_building(style: str, seed: int) -> dict:
    width = 18 + (seed % 7)
    depth = 14 + (seed % 5)
    height = 12 + (seed % 9) * 3.4
    if "tower" in style or "resort" in style:
        height = 48 + (seed % 11) * 4
        width = 28 + (seed % 6)
        depth = 22 + (seed % 5)
    return {
        "id": f"{style}_{seed}",
        "width": float(width),
        "depth": float(depth),
        "height": float(height),
        "stories": max(2, int(height / 3.5)),
        "enterable": True,
        "archetype": "resort" if "resort" in style or "tower" in style else "commercial",
        "seed": seed,
        "yawDeg": 0.0,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = []
    for style, (preset, overrides) in STYLES.items():
        params = params_for(preset, **overrides)
        for seed in (11, 29, 47):
            building = sample_building(style, seed)
            lods = build_facade_lods(building, params)
            try:
                apply_rooftop_props_to_mesh(lods[0], building, float(building["height"]), 0)
            except Exception as exc:  # noqa: BLE001
                print("rooftop skip", style, seed, exc)
            entry = {"style": style, "seed": seed, "lods": {}}
            for lod, mesh in lods.items():
                rel = f"Assets/_Project/City/Vegas/SouthStrip/Kits/{style}_{seed}_LOD{lod}.obj"
                guid = mesh.write_obj(rel)
                entry["lods"][str(lod)] = {"rel": rel, "guid": guid, "tris": mesh.tri_count()}
            catalog.append(entry)
            print(style, seed, entry["lods"]["0"]["tris"], "tris", flush=True)
    (HERE / "facade_kit_catalog.json").write_text(json.dumps({"kits": catalog}, indent=2) + "\n")


if __name__ == "__main__":
    main()
