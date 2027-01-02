# Vegas validation status

Updated: 2027-01-02 04:31 UTC

Ricky-bot-19 aggregate QA. This file reports the real checkout state. Other bots' folders were not edited.

## How to re-run

```bash
python3 -m pip install shapely
python3 Assets/_Project/City/Vegas/QA/Tools/validate_vegas.py --json-out Assets/_Project/City/Data/vegas/qa/last_run.json
python3 Assets/_Project/City/Vegas/QA/Tools/sweep_branches.py --include-head
python3 Assets/_Project/City/Vegas/QA/Tools/write_status.py
```

The sweep checks out every `cursor/vegas-*` branch and `cursor/la-city-pipeline`.

## Current checkout

- Status: **FAIL**
- Georef: `Tools/CityPipeline/vegas/config.json` origin `36.17005, -115.14155` fallback=`False`
- Regions: `origin/cursor/la-city-pipeline:Assets/_Project/City/Data/vegas/vegas_regions.geojson`
- POIs: `origin/cursor/la-city-pipeline:Assets/_Project/City/Data/vegas/vegas_poi_manifest.json`

| Check | Severity | Message |
| --- | --- | --- |
| overlap62 | WARN | Known Ring 0 pair way_864027291 x ms_ms_023013100.csv_127 remains |
| road | PASS | layout roads do not pass through buildings |
| road | INFO | new vegas layouts have no building+road pairs yet |
| regions | INFO | loaded 8 land regions from origin/cursor/la-city-pipeline:Assets/_Project/City/Data/vegas/vegas_regions.geojson |
| regions | WARN | coordinator regions V6 and V9 overlap by 121.8 m^2 |
| regions | WARN | coordinator regions V7 and V8 overlap by 61.2 m^2 |
| regions | WARN | coordinator regions V9 and V10 overlap by 168.0 m^2 |
| poi | WARN | 18/21 POIs/landmarks have nearby placed content; missing 3 |
| doors | PASS | 5130 doorways keep a 1.5 m x 2.4 m clear zone |
| doors | WARN | no LAStorefrontInteriorSlot components found; interiors cannot snap yet |
| business | WARN | no businessIndex or stable business ids found yet; rivals/saves need unique ids |
| navmesh | PASS | 80/80 sampled cells contain sidewalks |
| navmesh | WARN | no NavMeshSurface or baked NavMesh assets in sampled Vegas cells; bake is an in-editor step |
| navmesh | INFO | colliders in sample: box 12077, mesh 0 |
| quality | WARN | 120/120 sampled building prefabs are still cube-shell YAML; FacadeMeshBuilder adds recessed windows at runtime |
| quality | FAIL | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| quality | FAIL | 1 sampled materials have no albedo map |
| quality | INFO | 1113 material slots on sampled prefabs use instancing-enabled materials |
| quality | PASS | Fabio weathered PBR library is present |
| quality | PASS | CC0 pack from #61 is present |
| perf | INFO | cells 2044, prefabs 5814, sampled renderers 7180, unique materials in sample 10, city disk 1450.5 MiB |
| perf | INFO | sample cube meshes 7170 (~86040 tris at 12 tris/cube); runtime facades add recessed window tris on top of this shell |
| perf | WARN | CityCellStreamer still ships; swarm budget wants the full valley loaded up front |
| registry | PASS | LAInteriorCategory keeps stable values 0-13 |
| registry | PASS | both registry copies list the same 99 kits |
| registry | WARN | 8 category+size+variantId keys are shared by more than one kit |
| registry | WARN | registry has no kits for: ['Office', 'Warehouse', 'SupplyHub'] |
| buildings | PASS | no broken project GUIDs or duplicate .meta GUIDs |
| buildings | WARN | 1296 duplicate prefab filename groups |
| buildings | WARN | 2359 building prefabs/kits have no GUID or path users |
| buildings | PASS | building audit agrees the two interior registries match |

## Performance snapshot

- Cell scenes: 2044
- Prefabs scanned: 5814
- Sampled renderers: 7180
- Unique materials in sample: 10
- Estimated sample cube tris: 86040
- Estimated draw-call heuristic: 128414
- City disk: 1450.5 MiB

These are offline YAML heuristics, not a Unity Profiler capture.

## Branch sweep

| Branch | SHA | Status | Fail | Warn | Pass | Dup prefab names | Orphans | Broken GUIDs | Registry | Notes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `cursor/vegas-qa` | `4859597d0c` | FAIL | 2 | 9 | 6 |  |  |  | n/a |  |
| `origin/cursor/la-city-pipeline` | `1ca055c314` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-1to1-ring1-s04-e9af` | `9b60d9d93a` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-east` | `3f10dc303f` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-homes-seta-53dd` | `913f65e71a` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-host-join-city-92cb` | `078e395a61` | FAIL | 3 | 11 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-landmarks-setb-d0b9` | `a6d6c27a69` | FAIL | 2 | 9 | 5 |  |  |  | n/a | 6/5130 enterable prefabs have props inside the 1.5 m door clear zone; sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-parking` | `353fda3098` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-qa` | `4859597d0c` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-r01-integrate-eaf9` | `30ce89759b` | FAIL | 3 | 11 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s01-21da` | `f0dce46a2d` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s03-f0d1` | `75c8a5a862` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s05-5375` | `2e499a7eff` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s06-1bcc` | `0259e84bf4` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s07-f52c` | `71b4929403` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s08-0bc7` | `9533feaa6f` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s09-d736` | `d2c273d509` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-r01-s10-331f` | `b5c3d5fd71` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-ring1-sector-02-4341` | `ed2d8fc86c` | FAIL | 3 | 10 | 2 |  |  |  | n/a | validate_overlaps.py is missing; validate_road_buildings.py is missing |
| `origin/cursor/vegas-ring2-north-strat-7b8f` | `4bbe369f67` | FAIL | 2 | 11 | 3 |  |  |  | n/a | validate_overlaps.py is missing; sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-signature-interiors-1bc2` | `2f8ac9b3c8` | FAIL | 1 | 9 | 6 |  |  |  | n/a | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| `origin/cursor/vegas-south-strip` | `d0dfb61eb7` | FAIL | 6 | 9 | 6 |  |  |  | n/a | road way/1104333931 intersects building way_27858544; road way/1104333932 intersects building way_27858544 |
| `origin/cursor/vegas-west` | `658afa8fe6` | FAIL | 2 | 10 | 6 |  |  |  | n/a | Assets/_Project/City/Data/vegas/west/region.json extends 185837261 m^2 outside V9; sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |

## Known coordinator gaps

- `vegas.json` lives on `cursor/la-city-pipeline` until that branch merges.
- World origin stays Fremont `36.17005, -115.14155`. The Strip point is a fallback only.
- Existing Ring 0 still has one known building overlap: `way_864027291` x `ms_ms_023013100.csv_127`.

## In-editor checks

See `Assets/_Project/City/Vegas/QA/Docs/VISUAL_CHECKLIST.md`.

