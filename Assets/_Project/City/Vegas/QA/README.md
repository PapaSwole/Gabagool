# Vegas QA

Ricky-bot-19 cross-cutting validation for the 1:1 Las Vegas valley.

This folder does not rebuild districts. It reads committed city content, coordinator georeference, and every `cursor/vegas-*` branch.

## Run

```bash
python3 -m pip install shapely
python3 Assets/_Project/City/Vegas/QA/Tools/selftest.py
python3 Assets/_Project/City/Vegas/QA/Tools/validate_vegas.py --json-out Assets/_Project/City/Data/vegas/qa/last_run.json
python3 Assets/_Project/City/Vegas/QA/Tools/sweep_branches.py --include-head
python3 Assets/_Project/City/Vegas/QA/Tools/write_status.py
```

Coordinator hook:

```bash
python3 Assets/_Project/City/Vegas/QA/pipeline_hook.py --stage validate
```

Editor: **Tools > Gabagool > Vegas QA > Validate Current Checkout**.

## Checks

- `#62` overlap validator (`Tools/CityPipeline/vegas/validate_overlaps.py`)
- Road blockage validator (`validate_road_buildings.py` plus new vegas layouts)
- Region boundary overlap against `vegas_regions.geojson` and helper claims
- POI / landmark coverage against `vegas_poi_manifest.json`
- Door clear zones (1.5 m x 2.4 m) and `LAStorefrontInteriorSlot`
- Duplicate `businessIndex` / stable ids for rivals and saves
- NavMesh readiness heuristics
- Quality bar: PBR maps, cube-shell vs facade depth, LOD0-2
- Performance heuristics: tris, draw calls, disk, streaming vs up-front load
- Shared `LAInteriorRegistry` copies and `LAInteriorCategory` values 0-13
- Fabio `tools/validate_buildings.py` (#92): duplicate prefab names, orphans, broken GUIDs

Georeference is read from `config/cities/vegas.json` or `Tools/CityPipeline/city/vegas.json` when those files exist. If they are missing, the validator can read them from `origin/cursor/la-city-pipeline`. The Strip point `36.1147, -115.1728` is the last-resort fallback.

Status: `Docs/VEGAS_VALIDATION_STATUS.md`.
