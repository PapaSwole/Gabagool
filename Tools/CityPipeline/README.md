# City pipeline

Fetches Fremont / Downtown buildings and roads from OpenStreetMap Overpass, optionally enriches land use from City of Las Vegas building footprints, writes `Assets/_Project/City/Data/fremont_layout.json`, and emits Unity YAML for the district scene and wrapper prefabs.

```bash
python3 Tools/CityPipeline/pack_city_assets.py
python3 Tools/CityPipeline/rebuild_district.py --district fremont
python3 Tools/CityPipeline/validate_district.py
```

`--skip-fetch` reuses `Tools/CityPipeline/.cache/`. `--from-layout` rebuilds meshes, prefabs, streets, and lighting from the committed layout JSON without GIS.

See `Assets/_Project/City/README.md` for widening bounds, adding a district, and Editor verification.
