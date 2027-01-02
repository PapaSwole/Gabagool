# Vegas landmarks Set B

Real-scale hero prefabs for the Las Vegas valley map.

## Rebuild

```bash
python3 Assets/_Project/Landmarks/Vegas/SetB/Editor/build_vegas_setb.py
python3 Assets/_Project/Landmarks/Vegas/SetB/Editor/validate_vegas_setb.py
```

## Placement

`heading_deg` is the compass bearing of local `+Z`. The placement utility reads `Tools/CityPipeline/city/vegas.json` when present. World origin is Fremont Street at `36.17005, -115.14155`, `+X` east, `+Z` north, 1 unit = 1 m. If `vegas.json` is absent, that same Fremont origin is used. The old Strip point `36.1147, -115.1728` projects to about world `(-2811.556, -6141.754)` and is not the origin.

Casino and hotel hooks are `VegasBusinessSlotMarker` objects named `BusinessSlot_*`.
