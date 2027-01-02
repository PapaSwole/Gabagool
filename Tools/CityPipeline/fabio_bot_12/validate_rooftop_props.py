#!/usr/bin/env python3
"""Validate Fabio-bot-12 rooftop prop API, shared meshes, and runtime scripts."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(HERE.parent))

from fabio_bot_12.rooftop_props import (  # noqa: E402
    emit_shared_meshes,
    plan_rooftop_props,
    roof_footprint_from_building,
)
from geom import MeshBuf  # noqa: E402
from fabio_bot_12.rooftop_props import apply_rooftop_props_to_mesh  # noqa: E402

GUIDS = {
    "Assets/_Project/City/Runtime/RooftopProps": "c8d114aca2e906d852724e37a1db8c45",
    "Assets/_Project/City/Runtime/RooftopProps/RooftopPropMeshes.cs": "0a2cea68e004912bbb8c0526799f058e",
    "Assets/_Project/City/Runtime/RooftopProps/RooftopPropPlacer.cs": "170c97d89fc790398949d06fc97af971",
    "Assets/_Project/City/Runtime/RooftopProps/RooftopPropDresser.cs": "cc06383e1fe5d333a0f0d1c0983e6135",
    "Assets/_Project/City/Meshes/RooftopProps": "a74e417d939e45ab858239a7da11932b",
}


def _guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-city:{rel}".encode()).hexdigest()


def main() -> int:
    fails = 0
    passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fails, passed
        print(("PASS: " if ok else "FAIL: ") + label)
        if ok:
            passed += 1
        else:
            fails += 1

    samples = [
        {"width": 8.0, "depth": 7.0, "height": 6.5, "archetype": "residential", "seed": 11, "enterable": False},
        {"width": 18.0, "depth": 12.0, "height": 9.0, "archetype": "commercial", "seed": 22, "enterable": True},
        {"width": 28.0, "depth": 22.0, "height": 48.0, "archetype": "tower", "seed": 33, "enterable": True},
        {"width": 36.0, "depth": 30.0, "height": 24.0, "archetype": "resort", "seed": 44, "enterable": True},
        {"width": 14.0, "depth": 11.0, "height": 8.0, "archetype": "solid", "seed": 55, "enterable": False},
    ]

    kinds_seen = set()
    for sample in samples:
        plan_a = plan_rooftop_props(sample, 0)
        plan_b = plan_rooftop_props(sample, 0)
        check(plan_a == plan_b, f"seeded plan is stable for {sample['archetype']} {sample['seed']}")
        kinds = {p["kind"] for p in plan_a}
        kinds_seen |= kinds
        check("parapet" in kinds, f"{sample['archetype']} roof gets parapet walls")
        check("hvac" in kinds or "vent" in kinds, f"{sample['archetype']} roof gets mechanical props")
        half_w, half_d = sample["width"] * 0.5, sample["depth"] * 0.5
        inside = True
        for p in plan_a:
            if p["kind"] == "parapet":
                continue
            if abs(p["x"]) > half_w - 0.2 or abs(p["z"]) > half_d - 0.2:
                inside = False
        check(inside, f"{sample['archetype']} props stay inside the roof footprint")

    tower_plan = plan_rooftop_props(samples[2], 0)
    check(any(p["kind"] == "water_tower" for p in tower_plan), "tower roof gets a water tower")
    check(any(p["kind"] == "hvac" for p in tower_plan), "tower roof gets HVAC units")
    check(any(p["kind"] == "vent" for p in tower_plan), "tower roof gets exhaust vents")
    check("parapet" in kinds_seen and "hvac" in kinds_seen and "vent" in kinds_seen, "all mechanical families appear across samples")

    other = dict(samples[1])
    other["seed"] = 99
    check(plan_rooftop_props(samples[1], 0) != plan_rooftop_props(other, 0), "different seeds vary the roof layout")

    building = {
        "width": 16.0,
        "depth": 12.0,
        "height": 11.0,
        "archetype": "commercial",
        "seed": 77,
        "enterable": True,
    }
    fp = roof_footprint_from_building(building, 11.0)
    check(fp["width"] == 16.0 and fp["reserveFacadeClutter"] is True, "footprint helper copies building size and seed")

    mesh = MeshBuf()
    plan = apply_rooftop_props_to_mesh(mesh, building, 11.0, 0)
    check(mesh.tri_count() > 80, f"LOD0 stamp writes a complex roof mesh ({mesh.tri_count()} tris)")
    mesh2 = MeshBuf()
    apply_rooftop_props_to_mesh(mesh2, building, 11.0, 2)
    check(mesh2.tri_count() < mesh.tri_count(), f"LOD2 stamp is cheaper ({mesh2.tri_count()} < {mesh.tri_count()})")
    check(len(plan) >= 5, f"commercial plan has parapets plus equipment ({len(plan)})")

    emitted = emit_shared_meshes()
    for name in ("Hvac", "Vent", "WaterTower", "Parapet"):
        for lod in (0, 1, 2):
            info = emitted[name][lod]
            path = ROOT / info["rel"]
            check(path.exists() and path.stat().st_size > 40, f"{name} LOD{lod} mesh exists")
            meta = Path(str(path) + ".meta")
            check(meta.exists() and info["guid"] in meta.read_text(), f"{name} LOD{lod} meta guid matches")
        check(emitted[name][2]["tris"] <= emitted[name][0]["tris"], f"{name} LOD2 is not heavier than LOD0")

    facade = (PIPELINE / "facade_gen.py").read_text()
    check("apply_rooftop_props_to_mesh" in facade, "facade generator calls the rooftop API")

    runtime = ROOT / "Assets/_Project/City/Runtime/RooftopProps"
    for rel, guid in GUIDS.items():
        path = ROOT / rel
        meta = Path(str(path) + ".meta") if path.suffix else Path(str(path) + ".meta")
        if path.suffix == "":
            check(path.is_dir(), f"folder {rel}")
            meta = Path(str(path) + ".meta")
        else:
            check(path.exists(), f"file {rel}")
        check(meta.exists() and f"guid: {guid}" in meta.read_text(), f"meta guid for {rel}")
        check(_guid_for(rel) == guid, f"guid helper matches {rel}")

    meshes_cs = (runtime / "RooftopPropMeshes.cs").read_text()
    placer_cs = (runtime / "RooftopPropPlacer.cs").read_text()
    dresser_cs = (runtime / "RooftopPropDresser.cs").read_text()
    check("enableInstancing = true" in meshes_cs, "runtime materials enable GPU instancing")
    check("LODGroup" in placer_cs, "placer builds LOD groups")
    check("PlaceOnRoof" in placer_cs and "RoofFootprint" in placer_cs, "placer exposes the roof footprint API")
    check("Vegas_R" in dresser_cs and "sceneLoaded" in dresser_cs, "dresser hooks streamed Vegas cells")
    check("sharedMesh" in placer_cs, "placer instances shared meshes")

    print("All checks passed (" + str(passed) + ")." if fails == 0 else f"{fails} check(s) failed, {passed} passed.")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
