# Vegas parking and arrivals

Valley-wide parking layer for the 1:1 Las Vegas map. Surface lots, resort garage shells, porte-cocheres, taxi lanes, and rideshare lanes sit on real OSM parking polygons and stay off buildings and roads.

## Folders

- Prefabs, meshes, materials, scene: `Assets/_Project/City/Vegas/Parking/`
- Layout and manifest: `Assets/_Project/City/Data/vegas/parking/`

## Rebuild

```bash
python3 Assets/_Project/City/Vegas/Parking/Pipeline/generate_all.py
python3 Assets/_Project/City/Vegas/Parking/Pipeline/generate_all.py --skip-fetch
```

Georeference: reads `Tools/CityPipeline/city/vegas.json` when present. Otherwise uses the Strip fallback in `Pipeline/georef.py`.

## Editor

- `Tools > Gabagool > Vegas > Parking > Open Parking Scene`
- `Tools > Gabagool > Vegas > Parking > Place Prefabs In Open Scene`
- `Tools > Gabagool > Vegas > Parking > Validate Clearance`

Garage ground floors are walkable. Upper decks are visual shells. Lane paint and stall stripes have no colliders.

See `Docs/visual-checklist.md` and `CREDITS.md`.
