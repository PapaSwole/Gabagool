# LA Landmarks Set B

Hero landmarks for the Los Angeles map, authored at 1 unit = 1 m.

## Contents

- `Prefabs/LM_*.prefab` — placeable landmarks with LOD0/1/2, simple colliders, ground-center pivot
- `Prefabs/Kit/` — reusable Rodeo Drive kit (storefronts, palm, planter, bench, lamp)
- `la_landmarks_setB.json` — placement manifest
- `Editor/` — builder, validator, lat/lon placement utility
- `Runtime/` — identity, clear-footprint, and business-slot markers (no gameplay)

## Rebuild

Offline (no Unity license required):

```bash
python3 Assets/_Project/Landmarks/LA/SetB/Editor/build_setb.py
python3 Assets/_Project/Landmarks/LA/SetB/Editor/validate_setb.py
```

Licensed Editor:

```bash
scripts/unity-batch.sh Gabagool.Landmarks.LA.SetB.Editor.LaSetBBuilder.BuildAndValidate
```

Menus: **Tools > Gabagool > Landmarks > Build LA Set B** and **Validate LA Set B**.

## Placement

`heading` / `heading_deg` is the compass bearing of the prefab local `+Z` axis, clockwise from north. Apply `Quaternion.Euler(0, heading_deg, 0)` after converting lat/lon with `Tools/CityPipeline/city/la.json` (`originLat` 34.0483, `originLon` -118.2517), `+X` east, `+Z` north. The coordinator glob is `Assets/_Project/Landmarks/LA/SetB/**/*.json`.

Local axes:

| Landmark | Local +Z |
| --- | --- |
| Santa Monica Pier | oceanward along the pier |
| LAX Theme Building | north; primary entrance / east axis is local +X |
| Dodger Stadium | center field, 26° |
| LA Memorial Coliseum | north; peristyle / east axis is local +X |
| Venice Boardwalk | north along Ocean Front Walk |
| Rodeo Drive | north along the street; roadway stays clear |

Business slots are `LaBusinessSlotMarker` objects named `BusinessSlot_*` with `Doorway` and `RegisterPoint` children. Kota can attach `BusinessProperty` to those objects.

## Performance

Shared atlas material with GPU instancing, LOD groups with cross-fade and cull, static batching flags, box/capsule colliders only.
