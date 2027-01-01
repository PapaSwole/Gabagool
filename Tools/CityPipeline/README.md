# City pipeline

Fetches Fremont / Downtown buildings and roads from OpenStreetMap Overpass, optionally enriches land use from City of Las Vegas building footprints, writes `Assets/_Project/City/Data/fremont_layout.json`, and emits Unity YAML for the district scene and wrapper prefabs.

```bash
python3 Tools/CityPipeline/pack_city_assets.py
python3 Tools/CityPipeline/rebuild_district.py --district fremont
python3 Tools/CityPipeline/validate_district.py
```

`--skip-fetch` reuses `Tools/CityPipeline/.cache/`. `--from-layout` rebuilds meshes, prefabs, streets, and lighting from the committed layout JSON without GIS.

See `Assets/_Project/City/README.md` for widening bounds, adding a district, and Editor verification.

After a Vegas ring rebuild, refresh the runtime streaming catalog:

```bash
python3 Tools/CityPipeline/build_streaming_catalog.py
```

`vegas/rebuild_vegas.py` also runs that step. Regenerated obstacles and dressing emit Batching Static so later rebuilds keep the performance flags.
