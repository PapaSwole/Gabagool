# Vegas validation status

Updated: 2027-01-02 04:05 UTC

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
| doors | PASS | 5124 doorways keep a 1.5 m x 2.4 m clear zone |
| doors | WARN | no LAStorefrontInteriorSlot components found; interiors cannot snap yet |
| business | PASS | 14 unique stable business ids |
| navmesh | PASS | 80/80 sampled cells contain sidewalks |
| navmesh | WARN | no NavMeshSurface or baked NavMesh assets in sampled Vegas cells; bake is an in-editor step |
| navmesh | INFO | colliders in sample: box 12079, mesh 0 |
| quality | WARN | 120/120 sampled building prefabs are still cube-shell YAML; FacadeMeshBuilder adds recessed windows at runtime |
| quality | FAIL | sampled building prefabs have no LODGroup / LOD0-2 / impostor; full-valley up-front load needs them |
| quality | FAIL | 1 sampled materials have no albedo map |
| quality | INFO | 1113 material slots on sampled prefabs use instancing-enabled materials |
| quality | PASS | Fabio weathered PBR library is present |
| quality | PASS | CC0 pack from #61 is present |
| perf | INFO | cells 2044, prefabs 5788, sampled renderers 7195, unique materials in sample 8, city disk 1437.7 MiB |
| perf | INFO | sample cube meshes 7186 (~86232 tris at 12 tris/cube); runtime facades add recessed window tris on top of this shell |
| perf | WARN | CityCellStreamer still ships; swarm budget wants the full valley loaded up front |

## Performance snapshot

- Cell scenes: 2044
- Prefabs scanned: 5788
- Sampled renderers: 7195
- Unique materials in sample: 8
- Estimated sample cube tris: 86232
- Estimated draw-call heuristic: 128682
- City disk: 1437.7 MiB

These are offline YAML heuristics, not a Unity Profiler capture.

## Branch sweep

| Branch | SHA | Status | Fail | Warn | Pass | Notes |
| --- | --- | --- | ---: | ---: | ---: | --- |
| _(sweep not run yet)_ |  |  |  |  |  |  |

## Known coordinator gaps

- `vegas.json` lives on `cursor/la-city-pipeline` until that branch merges.
- World origin stays Fremont `36.17005, -115.14155`. The Strip point is a fallback only.
- Existing Ring 0 still has one known building overlap: `way_864027291` x `ms_ms_023013100.csv_127`.

## In-editor checks

See `Assets/_Project/City/Vegas/QA/Docs/VISUAL_CHECKLIST.md`.

