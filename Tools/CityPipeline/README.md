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
python3 Tools/CityPipeline/validate_streaming.py
python3 Tools/CityPipeline/profile_city_load.py
```

`vegas/rebuild_vegas.py` also runs that step. Regenerated obstacles and dressing emit Batching Static so later rebuilds keep the performance flags.

Vegas rings use the manifest cell grid, not the old annulus. Useful flags:

```bash
python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring01 --skip-fetch --cells=-11,-20 --no-manifest --skip-shell
python3 Tools/CityPipeline/vegas/validate_ring.py --ring ring01
python3 Tools/CityPipeline/vegas/validate_ring.py --ring ring01 --layout Assets/_Project/City/Data/ring01/s01_layout.json --fragment
python3 Tools/CityPipeline/vegas/merge_rings.py
```

`fetch_ring.py` downloads OSM plus City of Las Vegas landuse footprints, downtown heights, and Microsoft footprints, with ArcGIS pagination. `emit_ring.py` reuses shared dressing and building prefabs. Partial emits should pass `--cells` and `--no-manifest`. Microsoft CSV row ids can repeat across rings, so a later ring writes those colliding enterable prefabs under `Assets/_Project/City/Prefabs/Vegas/{ringId}/` instead of replacing the Ring 0 Floor scale.

Road / building clearance:

```bash
python3 Tools/CityPipeline/vegas/validate_road_buildings.py
python3 Tools/CityPipeline/vegas/repair_road_buildings.py
python3 Tools/CityPipeline/vegas/validate_overlaps.py
```

OSM `area=yes` highways such as Fremont Street Experience are filled as plazas instead of stroked along the building line. Building OBBs are measured in the same facing yaw used to place doorways. `validate_overlaps.py` reads the committed cell scenes and fails if a building box intersects another building or a road. Editor menu: Tools > Gabagool > Validate Vegas 1:1 > Building Overlaps.
