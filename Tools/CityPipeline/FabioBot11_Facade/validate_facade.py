#!/usr/bin/env python3
"""Validate Fabio-bot-11 facade modules: recesses, ledges, cornices, storefronts, LODs."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(HERE))

from build import SLOTS, build_facade_lods, wall_height  # noqa: E402
from modules import DOOR_H, DOOR_W, roof_anchor  # noqa: E402
from params import known_archetypes, params_for  # noqa: E402

RUNTIME = ROOT / "Assets/_Project/City/Runtime/FabioBot11_Facade"
REQUIRED_CS = (
    "FacadeArchetypeParams.cs",
    "FacadeMeshBuilder.cs",
    "FacadeModuleSystem.cs",
    "FacadeGeometryInstaller.cs",
    "FacadeMeshOwner.cs",
    "RoofAnchor.cs",
)


def _verts(mesh):
    pts = []
    for group in mesh.groups.values():
        pts.extend(group["v"])
    return pts


def _slot_verts(mesh, slot):
    group = mesh.groups.get(slot)
    return list(group["v"]) if group else []


def _extent(pts, axis):
    vals = [p[axis] for p in pts]
    return min(vals), max(vals)


def _sample_buildings():
    return [
        {
            "id": "sample_commercial",
            "width": 14.0,
            "depth": 11.0,
            "height": 8.0,
            "stories": 2,
            "archetype": "commercial",
            "enterable": True,
        },
        {
            "id": "sample_tower",
            "width": 22.0,
            "depth": 18.0,
            "height": 48.0,
            "stories": 13,
            "archetype": "tower",
            "enterable": True,
        },
        {
            "id": "sample_resort",
            "width": 36.0,
            "depth": 28.0,
            "height": 24.0,
            "stories": 6,
            "archetype": "resort",
            "enterable": True,
        },
        {
            "id": "sample_residential",
            "width": 12.0,
            "depth": 10.0,
            "height": 6.4,
            "stories": 2,
            "archetype": "residential",
            "enterable": False,
        },
        {
            "id": "sample_solid",
            "width": 16.0,
            "depth": 12.0,
            "height": 12.0,
            "stories": 3,
            "archetype": "solid",
            "enterable": False,
        },
    ]


def main() -> int:
    lines = ["Fabio-bot-11 facade validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    check(HERE.joinpath("params.py").exists(), "params module exists")
    check(HERE.joinpath("modules.py").exists(), "geometry modules exist")
    check(HERE.joinpath("build.py").exists(), "facade builder exists")
    check(RUNTIME.is_dir(), "runtime facade folder exists")
    for name in REQUIRED_CS:
        path = RUNTIME / name
        meta = RUNTIME / (name + ".meta")
        check(path.exists(), f"runtime script {name}")
        check(meta.exists() and "guid:" in meta.read_text(), f"meta for {name}")
        if path.exists():
            text = path.read_text()
            check("namespace Gabagool.City" in text, f"{name} stays in Gabagool.City")

    installer = (RUNTIME / "FacadeGeometryInstaller.cs").read_text() if (RUNTIME / "FacadeGeometryInstaller.cs").exists() else ""
    roof = (RUNTIME / "RoofAnchor.cs").read_text() if (RUNTIME / "RoofAnchor.cs").exists() else ""
    system = (RUNTIME / "FacadeModuleSystem.cs").read_text() if (RUNTIME / "FacadeModuleSystem.cs").exists() else ""
    builder = (RUNTIME / "FacadeMeshBuilder.cs").read_text() if (RUNTIME / "FacadeMeshBuilder.cs").exists() else ""
    params_cs = (RUNTIME / "FacadeArchetypeParams.cs").read_text() if (RUNTIME / "FacadeArchetypeParams.cs").exists() else ""
    check("RoofAnchor" in system and "RoofAnchor" in roof, "runtime leaves a RoofAnchor hook")
    check("PlaceOnRoof" in system, "roof anchor hooks RooftopPropPlacer.PlaceOnRoof")
    check("FabioBot15Downtown" in system, "downtown Art Deco / glass towers stay with Fabio-bot-15")
    check("FabioBot16_CommercialStrip" in system, "commercial strip malls stay with Fabio-bot-16")
    check("FabioPbrWeatheredLibrary" in system, "facade materials reuse the merged weathered PBR library")
    check('new GameObject("LOD" + lod)' in system, "LOD nodes use names the weathering pass already recognizes")
    check("InteriorLining" in system, "interior lining stays off the weathered wall LOD mesh")
    check("LODGroup" in system, "runtime builds LODGroups")
    check("DoorWidth = 2.4f" in builder and "DoorHeight = 2.8f" in builder, "runtime keeps the 2.4 x 2.8 m doorway")
    check("HVAC" not in installer and "water tower" not in installer.lower(), "runtime leaves rooftop props to the other bot")
    check("emit_parapet" not in (HERE / "build.py").read_text(), "facade builder leaves parapets to rooftop props")
    check("downtown_deco" in params_cs and "strip_mall" in params_cs, "C# presets include archetype-bot style hooks")
    check("FacadeModuleSystem.Apply" in installer, "installer calls the reusable module system")

    presets = known_archetypes()
    check("downtown_deco" in presets and "strip_mall" in presets, "style hooks exist for archetype bots")
    check(params_for("commercial").has_storefront, "commercial preset has storefront bays")
    check(not params_for("residential").has_storefront, "residential preset has no storefront")
    check(params_for("tower").recess_depth > 0.05, "tower windows recess")
    check(params_for("downtown_deco", recess_depth=0.3).recess_depth == 0.3, "archetype bots can override parameters")

    for building in _sample_buildings():
        params = params_for(building["archetype"])
        lods = build_facade_lods(building, params)
        wall_h = wall_height(building)
        t0, t1, t2 = lods[0].tri_count(), lods[1].tri_count(), lods[2].tri_count()
        check(t0 > t1 > t2 > 0, f"{building['id']} LOD triangle counts drop ({t0}/{t1}/{t2})")
        check(t0 < 50000, f"{building['id']} LOD0 stays under 50k tris ({t0})")

        pts0 = _verts(lods[0])
        glass = _slot_verts(lods[0], "glass")
        trim = _slot_verts(lods[0], "trim")
        check(len(glass) > 0, f"{building['id']} has glass")
        check(len(trim) > 0, f"{building['id']} has trim ledges/cornice/frames")

        # Recess: glass sits inward of the outer wall skin on the front face (-Z).
        hd = building["depth"] * 0.5
        if glass:
            glass_front = min(p[2] for p in glass)
            check(glass_front > -hd + 0.04, f"{building['id']} front glass is recessed ({glass_front:.3f} vs wall {-hd:.3f})")

        # Ledges / cornice protrude past the wall plane.
        if trim:
            trim_front = min(p[2] for p in trim)
            check(trim_front < -hd - 0.04, f"{building['id']} trim protrudes past the wall ({trim_front:.3f})")
            max_y = max(p[1] for p in trim)
            check(max_y >= wall_h - 0.05, f"{building['id']} cornice reaches the roofline ({max_y:.2f} vs {wall_h:.2f})")

        if building["enterable"]:
            # Door opening stays clear of facade verts in the 2.4 x 2.8 volume.
            blocked = [
                p
                for p in pts0
                if abs(p[0]) < DOOR_W * 0.5 - 0.05
                and 0.15 < p[1] < DOOR_H - 0.1
                and -hd - 0.02 < p[2] < -hd + 0.12
            ]
            check(len(blocked) == 0, f"{building['id']} doorway 2.4 x 2.8 stays clear ({len(blocked)} verts)")
            if params.has_storefront:
                store_glass = [p for p in glass if p[1] < 3.2 and p[2] < 0]
                check(len(store_glass) > 0, f"{building['id']} has ground-floor storefront glass")
                if store_glass:
                    check(
                        min(p[2] for p in store_glass) > -hd + 0.15,
                        f"{building['id']} storefront bay is recessed",
                    )

        # Cornice may sit just above the wall. Rooftop props are not in this mesh.
        high = [p for p in pts0 if p[1] > wall_h + params.cornice_height + 0.35]
        check(len(high) == 0, f"{building['id']} has no rooftop props ({len(high)} high verts)")

        anchor = roof_anchor(building)
        check(anchor["name"] == "RoofAnchor", f"{building['id']} roof anchor hook")
        check(abs(anchor["position"][1] - max(3.2, building["height"])) < 1e-4, f"{building['id']} roof anchor sits on the roof")

        used = [s for s in SLOTS if s in lods[0].groups]
        check("wall" in used and "roof" in used, f"{building['id']} uses shared wall/roof slots")

    # Existing city validators still import.
    check((ROOT / "Tools/CityPipeline/vegas/validate_ring.py").exists(), "ring validator still present")
    check((ROOT / "Tools/CityPipeline/validate_district.py").exists(), "district validator still present")
    check((ROOT / "Assets/_Project/City/Prefabs/Vegas").exists(), "Vegas building prefabs untouched on disk")

    print("\n".join(lines))
    print(f"{passed} passed, {fail} failed")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
