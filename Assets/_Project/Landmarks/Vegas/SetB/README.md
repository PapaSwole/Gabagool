# Vegas landmarks Set B

Real-scale hero prefabs for the Las Vegas valley map.

## Rebuild

```bash
python3 Assets/_Project/Landmarks/Vegas/SetB/Editor/build_vegas_setb.py
python3 Assets/_Project/Landmarks/Vegas/SetB/Editor/validate_vegas_setb.py
```

## Placement

`heading_deg` is the compass bearing of local `+Z`. The placement utility reads `Tools/CityPipeline/city/vegas.json` when present (`originLat` 36.17005, `originLon` -115.14155). If that file is absent it falls back to the Strip anchor `36.1147, -115.1728`.

Casino and hotel hooks are `VegasBusinessSlotMarker` objects named `BusinessSlot_*`.
