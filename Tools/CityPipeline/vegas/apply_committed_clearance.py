#!/usr/bin/env python3
"""Clear committed Vegas layouts and cell buildings without rewriting roads.

Applies the shared overlap/clearance pass to Ring 0, Ring 1, and Ring 2
fragment layouts, then patches building instances in the existing cell scenes.
Road meshes, rooftop dressers, lighting, and facade materials stay untouched.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
ROOT = VEGAS.parents[2]
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))

from clearance import apply_clearance  # noqa: E402
from overlap import (  # noqa: E402
    assemble_ring01_layout,
    building_road_hits,
    intersecting_building_pairs,
    parse_scene_buildings,
    road_polygons,
)
from repair_road_buildings import (  # noqa: E402
    find_prefab,
    patch_prefab_instance,
    patch_solid_building,
    regenerate_prefab,
)

DATA = ROOT / "Assets/_Project/City/Data"


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def dump(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, separators=(",", ":")) + "\n")


def clear_until_stable(layout: dict, extra: list[dict] | None = None, passes: int = 3) -> dict:
    current = layout
    for _ in range(passes):
        current = apply_clearance(current, extra_obstacles=extra)
        roads, walks = road_polygons(current)
        hits = building_road_hits(current.get("buildings") or [], roads, walks)
        pairs = intersecting_building_pairs(current.get("buildings") or [])
        if not pairs and not hits["roadBuildings"] and not hits["walkBuildings"]:
            break
    return current


def scene_buildings_for_cells(cell_folder: Path, cells: set[tuple[int, int]]) -> list[dict]:
    buildings = []
    seen = set()
    for cx, cz in sorted(cells):
        path = cell_folder / f"{cell_folder.parent.name}_Cell_{cx}_{cz}.unity"
        if not path.exists():
            # Folder name is Cells; scene names use the ring prefix.
            matches = list(cell_folder.glob(f"*_Cell_{cx}_{cz}.unity"))
            if not matches:
                continue
            path = matches[0]
        for building in parse_scene_buildings(path.read_text()):
            if building["id"] in seen:
                continue
            seen.add(building["id"])
            buildings.append(building)
    return buildings


def split_ring01(layout: dict) -> None:
    folder = DATA / "ring01"
    for sector in range(1, 11):
        path = folder / f"s{sector:02d}_layout.json"
        frag = load(path)
        cells = {(int(c["x"]), int(c["z"])) for c in frag.get("cells") or []}
        frag["buildings"] = [
            b for b in layout.get("buildings") or [] if (int(b["cellX"]), int(b["cellZ"])) in cells
        ]
        if frag.get("dressing") is not None or layout.get("dressing"):
            frag["dressing"] = [
                d for d in layout.get("dressing") or [] if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in cells
            ]
        frag["buildingCount"] = len(frag["buildings"])
        frag["buildingCounts"] = {}
        for building in frag["buildings"]:
            key = building.get("archetype") or "solid"
            frag["buildingCounts"][key] = frag["buildingCounts"].get(key, 0) + 1
        frag["enterableCount"] = sum(1 for b in frag["buildings"] if b.get("enterable"))
        if "dressingCount" in frag or frag.get("dressing"):
            frag["dressingCount"] = len(frag.get("dressing") or [])
        dump(path, frag)


def remove_missing_buildings(scene_text: str, keep_ids: set[str]) -> str:
    parts = re.split(r"(?=--- !u!)", scene_text)
    drop_ids: set[str] = set()
    prefab_ids: set[str] = set()
    for part in parts:
        name = re.search(r"  m_Name: Bld_([^\n]+)", part)
        if name and name.group(1) not in keep_ids and part.startswith("--- !u!1 "):
            header = re.match(r"--- !u!1 &(\d+)", part)
            if header:
                drop_ids.add(header.group(1))
            drop_ids.update(re.findall(r"component: \{fileID: (\d+)\}", part))
        if part.startswith("--- !u!1001 "):
            name_match = re.search(r"propertyPath: m_Name\n\s+value: Bld_([^\n]+)", part)
            inst = re.match(r"--- !u!1001 &(\d+)", part)
            if name_match and inst and name_match.group(1) not in keep_ids:
                prefab_ids.add(inst.group(1))
                drop_ids.add(inst.group(1))
    kept = []
    for part in parts:
        header = re.match(r"--- !u!\d+ &(\d+)", part)
        if header and header.group(1) in drop_ids:
            continue
        inst = re.search(r"m_PrefabInstance: \{fileID: (\d+)\}", part)
        if part.startswith("--- !u!4 ") and "stripped" in part.split("\n", 1)[0] and inst and inst.group(1) in prefab_ids:
            if header:
                drop_ids.add(header.group(1))
            continue
        kept.append(part)
    live = set()
    for part in kept:
        header = re.match(r"--- !u!4 &(\d+)", part)
        if header:
            live.add(header.group(1))
    out = []
    for part in kept:
        if "  m_Children:\n" not in part:
            out.append(part)
            continue
        lines = part.splitlines(keepends=True)
        pruned = []
        in_children = False
        for line in lines:
            if line.startswith("  m_Children:"):
                in_children = True
                pruned.append(line)
                continue
            if in_children:
                child = re.search(r"fileID: (\d+)", line)
                if child and line.strip().startswith("-") and child.group(1) not in live:
                    continue
                if not line.strip().startswith("-"):
                    in_children = False
            pruned.append(line)
        out.append("".join(pruned))
    return "".join(out)


def patch_ring_scenes(cap: str, buildings: list[dict], ring: str) -> int:
    folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    by_cell: dict[tuple[int, int], list[dict]] = {}
    by_id = {b["id"]: b for b in buildings}
    for building in buildings:
        by_cell.setdefault((int(building["cellX"]), int(building["cellZ"])), []).append(building)
    changed = 0
    for path in sorted(folder.glob(f"{cap}_Cell_*.unity")):
        text = path.read_text()
        original = text
        present = parse_scene_buildings(text)
        keep = set()
        parts = path.stem.split("_")
        cell = (int(parts[-2]), int(parts[-1]))
        # Keep a building if the cleared layout still places it in this cell,
        # or if it remains in the layout at all and this scene currently holds it
        # after a small center shift that stayed in-cell.
        for rec in present:
            building = by_id.get(rec["id"])
            if building and (int(building["cellX"]), int(building["cellZ"])) == cell:
                keep.add(rec["id"])
        text = remove_missing_buildings(text, keep)
        for bid in keep:
            building = by_id[bid]
            text = patch_solid_building(text, building)
            text = patch_prefab_instance(text, building)
            if building.get("enterable"):
                building.setdefault("archetype", "commercial")
                building.setdefault("height", 8.0)
                building.setdefault("stories", 2)
                building.setdefault("seed", 1)
                regenerate_prefab(building, ring)
        if text != original:
            path.write_text(text)
            changed += 1
    return changed


def main() -> int:
    scenes_only = "--scenes-only" in sys.argv
    if scenes_only:
        ring00 = load(DATA / "ring00_layout.json")
        ring01_buildings = []
        for path in sorted((DATA / "ring01").glob("s*_layout.json")):
            ring01_buildings.extend(load(path).get("buildings") or [])
        ring02_buildings = []
        for path in sorted((DATA / "ring02").glob("*_layout.json")):
            ring02_buildings.extend(load(path).get("buildings") or [])
        sys.modules.pop("geom", None)
        if str(PIPELINE) in sys.path:
            sys.path.remove(str(PIPELINE))
        sys.path.insert(0, str(PIPELINE))
        patched = 0
        patched += patch_ring_scenes("Vegas_R00", ring00.get("buildings") or [], "ring00")
        patched += patch_ring_scenes("Vegas_R01", ring01_buildings, "ring01")
        patched += patch_ring_scenes("Vegas_R02", ring02_buildings, "ring02")
        print(f"patched cell scenes: {patched}", flush=True)
        return 0

    ring00 = clear_until_stable(load(DATA / "ring00_layout.json"))
    dump(DATA / "ring00_layout.json", ring00)
    print("ring00", ring00.get("clearanceStats"), flush=True)

    ring01 = assemble_ring01_layout()
    s01 = load(DATA / "ring01" / "s01_layout.json")
    if not s01.get("buildings"):
        cells = {(int(c["x"]), int(c["z"])) for c in s01.get("cells") or []}
        scene_buildings = scene_buildings_for_cells(
            ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells", cells
        )
        ring01 = dict(ring01)
        ring01["buildings"] = list(ring01.get("buildings") or []) + scene_buildings
        print(f"ring01 added {len(scene_buildings)} sector 01 scene buildings", flush=True)
    ring01 = clear_until_stable(ring01, extra=ring00.get("buildings") or [])
    split_ring01(ring01)
    print("ring01", ring01.get("clearanceStats"), "buildings", len(ring01.get("buildings") or []), flush=True)

    ring02_buildings = []
    for path in sorted((DATA / "ring02").glob("*_layout.json")):
        layout = clear_until_stable(
            load(path),
            extra=(ring00.get("buildings") or []) + (ring01.get("buildings") or []) + ring02_buildings,
        )
        dump(path, layout)
        ring02_buildings.extend(layout.get("buildings") or [])
        print(path.name, layout.get("clearanceStats"), flush=True)

    # Prefab regeneration imports pipeline geom; do it after layout clearance.
    sys.modules.pop("geom", None)
    if str(PIPELINE) in sys.path:
        sys.path.remove(str(PIPELINE))
    sys.path.insert(0, str(PIPELINE))

    patched = 0
    patched += patch_ring_scenes("Vegas_R00", ring00.get("buildings") or [], "ring00")
    patched += patch_ring_scenes("Vegas_R01", ring01.get("buildings") or [], "ring01")
    patched += patch_ring_scenes("Vegas_R02", ring02_buildings, "ring02")
    print(f"patched cell scenes: {patched}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
