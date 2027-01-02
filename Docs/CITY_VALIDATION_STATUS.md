# City validation status

Checked on pristine `origin/main` at `31dacde2db668a7a72d4cf8be2afe6a79fe28122`
(`Merge pull request #63 from PapaSwole/cursor/character-voice-footsteps-ac6d`).
This SHA is later than `4d8c50a2` and includes #46, #55, #56, #57, #60, #61, and #63.

Commands were run from a clean worktree of that commit, before the seamless-road changes.

## Results

| Check | Result |
| --- | --- |
| `audit_overlap.py` | exit 0. duplicate building ids 0, intersecting building pairs 0, buildings intersecting roads 0, buildings intersecting sidewalks 0, overlapping scenes 0. Ring 0/1/2 fragment pairs and road/sidewalk hits all 0. Business hall `relation_18772105` present. Dressing in building/lane/off-sidewalk 0/0/0 for Ring 0 and Ring 1. |
| `validate_road_buildings.py` | exit 0. layout intersections 0, scene intersections 0. `PASS: no road passes through a building` |
| `validate_spawn.py` | exit 0. `All checks passed (52).` |
| `validate_ring.py --ring ring00` | exit 0. `All checks passed (857).` |
| `validate_ring.py --ring ring01` | exit 0. `All checks passed (3938).` |
| `validate_ring.py --ring ring02` | exit 0. `All checks passed (7426).` |
| Ring 1 fragments s01–s10 | each exit 0 |
| Ring 2 fragments gap, north, south, southeast, west | each exit 0 |

Fragment pass counts: s01 376, s02 524, s03 321, s04 536, s05 394, s06 392, s07 526, s08 322, s09 520, s10 382, gap 2768, north 1112, south 2332, southeast 898, west 471.

## What the overlap reports were about

`audit_overlap.py` on this SHA does **not** show reintroduced building overlaps. The current layout files were last rewritten by `025fd579` (`Clear overlapping buildings and roads on the latest city layouts`), which landed in #60 (`e2a2dfa8`).

Merges after #46 that were named in the report:

- #55 `c6b5503e` facade geometry: no layout or Vegas cell diff against its first parent
- #56 `c27378c5` sidewalks, curbs, palms, poles, alleys: no layout or Vegas cell diff against its first parent
- #57 `955d2e1f` residential archetypes: no layout or Vegas cell diff against its first parent
- #60 `e2a2dfa8` city clearance: rewrote layouts and 1873 Vegas files, and is the commit that current building-clearance checks pass on

So the building-overlap validators currently agree with #60. They do **not** measure road-against-road overlap. A separate road audit on the pre-rebuild scenes found stacked road boxes, cell-edge spill, and intersection quads. That is the seamless-road defect, and it is still present on this SHA.

Informational, not a failing check: `audit_overlap.py` still reports `fremont vs ring0 pairs: 210` because held Fremont shares the downtown origin. Fremont scenes are disabled in Build Settings (`Fremont scenes enabled: 0`).

## PR #62

#62 (`cursor/fix-city-building-overlaps-c57d`, head `9b41036d`) is based on `b12da061`, conflicts with current main, and deletes large portions of the Ring 1 layouts. Its yaw fix is already on main via `fit_obb_to_facing` in `build_ring.py`. This road PR does not take #62's layout rewrite. Building clearance stays on the existing `clearance.py` path from #46/#60.
