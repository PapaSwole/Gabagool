# Vegas terrain and backdrop

Cross-cutting valley terrain for the 1:1 Las Vegas map.

- Georeference: Fremont origin `36.17005, -115.14155`, `+X` east, `+Z` north, 1 unit = 1 m.
- Height source: USGS 3DEP 1 arc-second, offset so the origin is Y = 0.
- Rings 0-2 stay gentle. Existing content is not re-leveled.
- Height API: `Gabagool.City.Vegas.Terrain.VegasTerrainHeightSampler.SampleHeight(x, z)`.
- Python API: `python3 Assets/_Project/City/Vegas/Terrain/Pipeline/height_sampler.py --x 0 --z 0`.

Rebuild (needs the cached DEM / CC0 downloads used at authoring time):

```bash
python3 Assets/_Project/City/Vegas/Terrain/Pipeline/build_terrain.py
python3 Assets/_Project/City/Vegas/Terrain/Pipeline/validate_terrain.py
```

Scene: `Scenes/Vegas_Terrain.unity`. Coordinator should additive-load it with the valley and add it to Build Settings.

See `CREDITS.md` and `Docs/visual-checklist.md`.
