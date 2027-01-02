# Vegas 1:1 rings

The city is true-scale Las Vegas. World origin is the geographic anchor at Fremont Street / Downtown (`36.17005, -115.14155`). Local meters: `+X` east, `+Z` north. Fremont hold files under `Assets/_Project/City/Fremont/` stay unchanged until that district is regenerated onto this grid.

## Build order

Start at the base and work outward. Finish a ring before opening the next one.

| Ring | Id | What it covers | Status |
| --- | --- | --- | --- |
| 0 | `ring00` | Downtown / Fremont core, radius 768 m around the origin | Generated |
| 1 | `ring01` | Surrounding Downtown, Arts District, Medical District | Generated |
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

Ring 1 scenes:

- Shell: `Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity`
- Cells: `Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_{x}_{z}.unity`

Ring 1 is the cell square `x,z` in `[-14, 13]`, minus the Ring 0 cells. That is 650 cells. The shell has no spawn plaza; Downtown Plaza stays on Ring 0.

Later rings use the same pattern: `Vegas_R{nn}_District` and `Vegas_R{nn}_Cell_{x}_{z}`.

## How helpers split work

Pick **one ring**, **one named street**, or **one 128 m cell**. Do not edit another helper's cell scene.

```bash
python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring00 --skip-fetch
python3 Tools/CityPipeline/vegas/validate_ring.py --ring ring00
python3 Tools/CityPipeline/vegas/validate_ring.py --ring ring01
python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring02 --cells=-11,-20 --no-manifest --skip-shell
```

The same pipeline writes buildings, streets, sidewalks, and street dressing from OSM. Do not place signs, lamps, or props by hand. Partial runs must pass `--cells` and `--no-manifest` so shared dressing prefabs and `vegas_manifest.json` stay intact.

Ring 1 used ten 36-degree sectors by cell-center angle (`atan2(cz, cx)`, 0 = east, counter-clockwise). Helpers are now thin shims over the shared pipeline:

- `Tools/CityPipeline/vegas/helpers/ring01_s01.py` through `ring01_s10.py`

## Ring 2 helper split

Ring 2 proposed cells are `x` in `[-24, -10]`, `z` in `[-37, -15]`, excluding any cell already in rings 0-1. That is 345 cells covering the North Strip and Strat / Sky-needle area, from about Sahara south to the north Strip gateway.

The north half is generated: cells `x` in `[-24, -10]`, `z` in `[-26, -15]` (180 cells), from the Ring 1 south edge through the Strat. Rebuild with `python3 Tools/CityPipeline/vegas/helpers/ring02_north.py`.

The mid-Strip gap between Flamingo Road and that north half is `x` in `[-30, -10]`, `z` in `[-48, -27]`. It meets PR #42 at `z = -49` and the north half at `z = -26`. Rebuild with `python3 Tools/CityPipeline/vegas/helpers/ring02_gap.py`.

The south Strip half is generated south of Flamingo Road: cells `x` in `[-30, -16]`, `z` in `[-74, -49]`, through Russell Road / Mandala Bay. It meets the mid-Strip gap at `z = -48`. Rebuild with `python3 Tools/CityPipeline/vegas/helpers/ring02_south.py --skip-fetch`.

Two seam holes remained after those Strip sections landed. The west hole is `x` in `[-30, -25]`, `z` in `[-26, -15]`: the gap widened to `x = -30` while the north half stayed at `x >= -24`. Rebuild with `python3 Tools/CityPipeline/vegas/helpers/ring02_west.py`. The south-east hole is `x` in `[-15, -10]`, `z` in `[-74, -49]`: the south half stopped at `x = -16` while the gap continued to `x = -10`. Rebuild with `python3 Tools/CityPipeline/vegas/helpers/ring02_southeast.py`.

Because this ring sits south of downtown, helpers split by south-to-north cell bands instead of origin angle:

| Sector | Cells | Cell bounds |
| --- | --- | --- |
| 01 | 34 | x `[-24, -10]`, z `[-37, -35]` |
| 02 | 35 | x `[-24, -10]`, z `[-35, -33]` |
| 03 | 34 | x `[-24, -10]`, z `[-33, -31]` |
| 04 | 35 | x `[-24, -10]`, z `[-31, -28]` |
| 05 | 34 | x `[-24, -10]`, z `[-28, -26]` |
| 06 | 35 | x `[-24, -10]`, z `[-26, -24]` |
| 07 | 34 | x `[-24, -10]`, z `[-24, -21]` |
| 08 | 35 | x `[-24, -10]`, z `[-21, -19]` |
| 09 | 34 | x `[-24, -10]`, z `[-19, -17]` |
| 10 | 35 | x `[-24, -10]`, z `[-17, -15]` |

Start a Ring 2 helper with `python3 Tools/CityPipeline/vegas/helpers/ring02_s01.py --rebuild --skip-fetch` after GIS is cached, or run the shared rebuild with that sector's `--cells` list from `vegas_manifest.json`.

## Rules that stay in force

- Houses and residential towers that are not businesses stay solid facades.
- Only businesses are enterable: hollow ground floor, counter + `RegisterPoint`, doorway 2.4 × 2.8 m.
- Resorts expose `BusinessSlot_*` children.
- Streamed scenes are additive and contain no camera, global lights/volumes, EventSystem, or NetworkManager.
- Do not edit `Assets/_Project/Scripts/` or `Block01_Play.unity`.
- Roads stay clear of buildings. Validate with `python3 Tools/CityPipeline/vegas/validate_road_buildings.py` or **Tools > Gabagool > Validate Vegas 1:1 > Road Building Intersections**.

## Street dressing

Every ring gets dressing from the shared pipeline:

- Street name signs at intersections, labeled with real OSM street names
- Traffic signals, stop signs, and crosswalks from OSM nodes
- Lane markings, curbs, and sidewalks sized from OSM width/lanes
- Street lights along roads, with lamp heads on `M_City_Lamp` so they read as lit at night
- Hydrants, benches, trash cans, bus stops, downtown parking meters, palms, newspaper boxes
- Ring 1 cells that shipped without those four sidewalk props are filled at runtime by `CityStreetProps` (sidewalks only; doors, roads, and spawn stay clear)

Dressing wrappers live in `Assets/_Project/City/Prefabs/VegasDressing/` with a `Visual` child and `ArtSwapPoint`. CC0 `Art_*` street pieces can replace `Visual` later.

Shared city materials now enable GPU instancing. Small dressing and street lights use layer cull distances from `CityRenderBudget` instead of per-prefab LODGroups. Regenerated dressing/buildings emit Batching Static (`OBSTACLE_BATCHED`). Runtime streaming and profiling: `Assets/_Project/PERFORMANCE.md`.
