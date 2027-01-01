# Vegas 1:1 rings

The city is true-scale Las Vegas. World origin is the geographic anchor at Fremont Street / Downtown (`36.17005, -115.14155`). Local meters: `+X` east, `+Z` north. Fremont hold files under `Assets/_Project/City/Fremont/` stay unchanged until that district is regenerated onto this grid.

## Build order

Start at the base and work outward. Finish a ring before opening the next one.

| Ring | Id | What it covers | Status |
| --- | --- | --- | --- |
| 0 | `ring00` | Downtown / Fremont core, radius 768 m around the origin | Generated |
| 1 | `ring01` | Surrounding Downtown, Arts District, Medical District | Planned |
| 2 | `ring02` | North Strip and Strat / Sky-needle area | Planned |
| 3 | `ring03` | Central Strip | Planned |
| 4 | `ring04` | South Strip | Planned |
| 5 | `ring05` | Near valley: west Downtown, east Las Vegas, airport edge | Planned |
| 6 | `ring06` | City of Las Vegas limits remainder | Planned |
| 7 | `ring07` | North Las Vegas, Henderson, valley edges | Planned |

Exact bounds, cell lists, spawn, and taxi/transit markers live in `Assets/_Project/City/Data/vegas_manifest.json`.

Default spawn until a player owns a home is `downtown_plaza` on the Fremont Street Experience, about 38 m southwest of the world origin. The plaza has 8 slots. Rebuild it with:

```bash
python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring00 --plaza-only
python3 Tools/CityPipeline/vegas/validate_spawn.py
```

## Cell grid

Cells are 128 m. Cell `(x, z)` covers:

- `minX = x * 128`, `maxX = (x + 1) * 128`
- `minZ = z * 128`, `maxZ = (z + 1) * 128`

Ring 0 scenes:

- Shell: `Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity`
- Cells: `Assets/_Project/City/Vegas/Vegas_R00/Cells/Vegas_R00_Cell_{x}_{z}.unity`

Later rings use the same pattern: `Vegas_R{nn}_District` and `Vegas_R{nn}_Cell_{x}_{z}`.

## How helpers split work

Pick **one ring**, **one named street**, or **one 128 m cell**. Do not edit another helper's cell scene.

```bash
python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring00 --skip-fetch
python3 Tools/CityPipeline/vegas/validate_ring.py
```

The same pipeline writes buildings, streets, sidewalks, and street dressing from OSM. Do not place signs, lamps, or props by hand.

Suggested Ring 1 split after Ring 0 is signed off:

- Charleston Boulevard cells
- Arts District blocks south of Charleston
- Medical District blocks
- One helper per remaining named street

## Rules that stay in force

- Houses and residential towers that are not businesses stay solid facades.
- Only businesses are enterable: hollow ground floor, counter + `RegisterPoint`, doorway 2.4 × 2.8 m.
- Resorts expose `BusinessSlot_*` children.
- Streamed scenes are additive and contain no camera, global lights/volumes, EventSystem, or NetworkManager.
- Do not edit `Assets/_Project/Scripts/` or `Block01_Play.unity`.

## Street dressing

Every ring gets dressing from the shared pipeline:

- Street name signs at intersections, labeled with real OSM street names
- Traffic signals, stop signs, and crosswalks from OSM nodes
- Lane markings, curbs, and sidewalks sized from OSM width/lanes
- Street lights along roads
- Hydrants, benches, trash cans, bus stops, downtown parking meters, palms, newspaper boxes

Dressing wrappers live in `Assets/_Project/City/Prefabs/VegasDressing/` with a `Visual` child and `ArtSwapPoint`. CC0 `Art_*` street pieces can replace `Visual` later.

Shared city materials now enable GPU instancing. Small dressing and street lights use layer cull distances from `CityRenderBudget` instead of per-prefab LODGroups. Regenerated dressing/buildings emit Batching Static (`OBSTACLE_BATCHED`). Runtime streaming and profiling: `Assets/_Project/PERFORMANCE.md`.
