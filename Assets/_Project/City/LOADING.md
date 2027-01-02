# Additive district loading (for gameplay / networking)

This file is the contract for Kota's loading code. City scenes do not contain `NetworkManager`, player spawn, or load logic.

## Why additive

Players can split across districts at the same time. The listen-server **host** keeps every district that currently has a player loaded. Each **client** loads only the district that client is in.

District and cell scenes are additive. They must be able to sit in memory together without fighting over singletons.

## Scene names

| Role | Scene name | Path |
| --- | --- | --- |
| Shared preview lighting | `City_Bootstrap` | `Assets/_Project/City/City_Bootstrap.unity` |
| Fremont shell | `Fremont_District` | `Assets/_Project/City/Fremont/Fremont_District.unity` |
| Fremont cell | `Fremont_Cell_{x}_{z}` | `Assets/_Project/City/Fremont/Cells/Fremont_Cell_{x}_{z}.unity` |

`city_manifest.json` lists every district, its world offset, and every cell scene name plus world AABB.

Block01 play scenes already own camera / network for the current prototype. `City_Bootstrap` is only shared lighting, camera, and volume for editor preview. Do **not** load `City_Bootstrap` on top of a play scene that already has a Main Camera, Directional Light, or Global Volume.

## What is inside each scene

**District scene (`Fremont_District`)**
- Root `Fremont_District` placed at the district `worldOffset`
- `Ground`
- `FastTravel_Marker` with child `FastTravelPoint`
- No buildings, streets, camera, lights, volume, EventSystem, or NetworkManager

**Cell scene (`Fremont_Cell_x_z`)**
- Root at the same `worldOffset`
- Streets and sidewalks whose midpoint falls in that 128 m cell (Navigation Static)
- Building prefab instances whose centroid falls in that cell
- No camera, lights, volume, EventSystem, or NetworkManager

**Bootstrap (`City_Bootstrap`)**
- Directional Light, Main Camera, Global Volume (`City_DayProfile`)
- Reflection probes for street-level glass and metal
- Night look: assign `Assets/_Project/City/Lighting/City_NightProfile.asset` on the Global Volume
- No NetworkManager

## World offsets

Local layout meters + `worldOffset` = world position.

Reserved offsets (`Tools/CityPipeline/districts/offsets.json`, 4000 m spacing):

| District | Offset |
| --- | --- |
| fremont | `(0, 0, 0)` |
| strip | `(4000, 0, 0)` |
| arts | `(0, 0, 4000)` |
| suburban | `(4000, 0, 4000)` |

Fremont currently occupies about X `-428..489`, Z `-256..259` in local meters, so 4000 m spacing keeps districts from overlapping.

## Suggested load order (gameplay code, not in this PR)

1. Ensure a single camera / light / network rig exists (existing play scene or bootstrap, never both).
2. Host: for each district with at least one player, `LoadSceneAsync(districtScene, Additive)` then load that district's cell scenes additively.
3. Client: additive-load only the local player's district scene and its cells.
4. Host unload: when the last player leaves a district, unload that district's cells, then the district shell.
5. Client unload: when the local player leaves, unload that district's cells and shell.

Cell streaming inside a loaded district can later load only nearby `Fremont_Cell_*` scenes. The first pass can load every cell of an occupied district.

## Cell bounds

Cell `(x, z)` covers local meters:

- `minX = x * 128`, `maxX = (x + 1) * 128`
- `minZ = z * 128`, `maxZ = (z + 1) * 128`

World AABB = local AABB + `worldOffset`. Exact values are in `Assets/_Project/City/Data/city_manifest.json`.

## Gameplay bind points

- Business: `RegisterPoint` (resort slots: `BusinessSlot_Casino`, `BusinessSlot_HotelDesk`, `BusinessSlot_Restaurant`, `BusinessSlot_Shop`)
- Door: `Doorway` (2.4 × 2.8 m, no collider in the opening)
- Fast travel: `FastTravelPoint`

## Vegas 1:1 Ring 0 (additive)

The 1:1 city uses the geographic anchor `36.17005, -115.14155` as world origin. Do not load held Fremont cells together with Ring 0; they occupy the same downtown footprint on different local grids until Fremont is regenerated.

| Role | Scene name | Path |
| --- | --- | --- |
| Ring 0 shell | `Vegas_R00_District` | `Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity` |
| Ring 0 cell | `Vegas_R00_Cell_{x}_{z}` | `Assets/_Project/City/Vegas/Vegas_R00/Cells/Vegas_R00_Cell_{x}_{z}.unity` |
| Ring 1 shell | `Vegas_R01_District` | `Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity` |
| Ring 1 cell | `Vegas_R01_Cell_{x}_{z}` | `Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_{x}_{z}.unity` |

`Vegas_R00_District` contains `SpawnPlaza` (8 `SpawnSlot_*` markers and a `Downtown Plaza` sign), `SpawnPoint`, taxi `FastTravel_Marker`, and `TransitStop_Marker`. It has no camera, lights, volume, EventSystem, or NetworkManager.

`Vegas_R01_District` is a spawn-free shell. City start still loads Ring 0 only. `CityCellStreamer` then additive-loads Ring 0 and Ring 1 cells by proximity, and loads `Vegas_R01_District` when any Ring 1 cell is wanted. Do not put spawn markers on the Ring 1 shell.

Start-load contract: `Assets/_Project/City/Data/city_load_config.json`. City start loads Ring 0 only. Held Fremont cells stay unloaded because they overlap the same downtown ground. Until a player owns a home, spawn at `downtown_plaza` on the Fremont Street Experience. `vegas_manifest.json` `playerSpawns` keeps a per-player `homeSpawn` that falls back to the plaza.

Host: keep every occupied Ring 0 cell loaded. Client: load only the local player's nearby cells. Full cell AABBs and later ring plan: `Assets/_Project/City/Data/vegas_manifest.json`. Helper split rules: `Assets/_Project/City/Vegas/README.md`.

## Runtime cell streaming

`Assets/_Project/City/Runtime/CityCellStreamer.cs` is the city-owned implementation of the contract above. It reads `Assets/StreamingAssets/GabagoolCity/streaming_catalog.json` (Ring 0, Ring 1, and Ring 2 manifest cells, optional Fremont) and additive-loads / unloads cells by distance, with hysteresis, a forward bias toward the camera, and a per-frame load budget. Nearby cells from any Vegas ring load, and each ring's district shell loads while any of its cells are wanted. Launch with `-nostreaming` to load the whole catalog.

- Host / standalone: cells around every player and camera.
- Client: cells around the local player and local cameras only.
- Kota API: `CityCellStreamer.Instance.RegisterAnchor`, `SetLoadRadius`, `IsCellLoaded`.
- Drop-in: `Tools > Gabagool > Performance > Install Streamer In Open Scene`.
- Details, budgets, and profiling: `Assets/_Project/PERFORMANCE.md`.

Do not load every Vegas cell for play or preview. Open `City_Bootstrap` and let the streamer bring in the neighborhood. `CityCellStreamer.includeFremont` stays false at start so held Fremont cells do not overlap Ring 0. `CitySpawnLoadGate` holds players until the Downtown Plaza cell and ground are loaded.
