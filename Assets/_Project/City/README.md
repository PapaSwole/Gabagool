# Gabagool city districts

Each district is its own additive scene. Players can split across districts, so the host may keep several district scenes loaded at once. The first real district is Fremont Street / Downtown Las Vegas.

- Layout: `Assets/_Project/City/Data/fremont_layout.json`
- Manifest (scene names, offsets, cell bounds): `Assets/_Project/City/Data/city_manifest.json`
- District shell: `Assets/_Project/City/Fremont/Fremont_District.unity`
- Additive cells: `Assets/_Project/City/Fremont/Cells/Fremont_Cell_x_z.unity`
- Shared preview lighting: `Assets/_Project/City/City_Bootstrap.unity`
- Wrapper prefabs: `Assets/_Project/City/Prefabs/Wrappers/`
- Per-building prefabs: `Assets/_Project/City/Prefabs/Fremont/`
- Loading contract for gameplay: `Assets/_Project/City/LOADING.md`

Scale is 1 Unity unit = 1 meter. Doorways are 2.4 m wide × 2.8 m tall with no collider in the opening.

District and cell scenes contain no Main Camera, global lights, volumes, EventSystem, or NetworkManager. Fremont sits at world offset `(0, 0, 0)`. Later districts use the reserved 4000 m offsets in `Tools/CityPipeline/districts/offsets.json`.

## Rebuild

Unity Editor may be unavailable, so the committed scenes and prefabs are generated as YAML:

```bash
python3 Tools/CityPipeline/rebuild_district.py --district fremont
```

Reuse the last GIS download:

```bash
python3 Tools/CityPipeline/rebuild_district.py --district fremont --skip-fetch
python3 Tools/CityPipeline/rebuild_district.py --district fremont --from-layout
```

In the Editor:

- `Tools > Gabagool > Build District > Fremont`
- `Tools > Gabagool > Validate District > Fremont`

The Editor menus read the committed JSON. They do not fetch GIS.

## Widen Fremont / Downtown

Edit the WGS84 bounds in `Tools/CityPipeline/districts/fremont.json` (`south`, `west`, `north`, `east`), then re-run the Python rebuild. Keep the first playable core on the Fremont Street corridor until streaming and interiors are proven. If a district grows past about 1800 m from its local origin, increase `spacingMeters` in `offsets.json`.

## Add the next district

1. Copy `Tools/CityPipeline/districts/fremont.json` to `Tools/CityPipeline/districts/<id>.json` and set bounds, origin, and output paths.
2. Add a unique `worldOffset` in `Tools/CityPipeline/districts/offsets.json`.
3. Run `python3 Tools/CityPipeline/rebuild_district.py --district <id>`.
4. Add matching `Tools > Gabagool > Build District > <Name>` menu items that call `CityDistrictBuilder.BuildDistrict("<id>")`.
5. Keep the new district in its own additive scene under `Assets/_Project/City/<Name>/`, with cell scenes beside it.

## Art swap

Buildings and the taxi marker are wrapper prefabs. Gameplay markers (`Doorway`, `RegisterPoint`, `BusinessSlot_*`, `FastTravelPoint`) live on the wrapper root. Detailed facade LODs live under `Visual` (`LOD0` / `LOD1` / `LOD2`). Collision boxes stay on the wrapper so doorways remain 2.4 × 2.8 m and unobstructed. A later pass can still replace `Visual` with an `Art_*` prefab from `Assets/_Project/Art/` without moving scene instances. This pipeline does not write under `Assets/_Project/Art/`.

PBR materials and CC0 textures live in `Assets/_Project/City/Materials` and `Assets/_Project/City/Textures`. Shared lighting, reflection probes, and day/night volumes live in `City_Bootstrap` and `Assets/_Project/City/Lighting`. See `PERFORMANCE.md` and `ATTRIBUTION.md`.

## Streaming

Cells are 128 m. Each occupied cell is its own additive scene. The district shell stays loaded while any cell of that district is loaded.

Runtime streaming lives in `Assets/_Project/City/Runtime/CityCellStreamer.cs`. Rebuild the catalog with `python3 Tools/CityPipeline/build_streaming_catalog.py` or **Tools > Gabagool > Performance > Rebuild Streaming Catalog**. See `Assets/_Project/PERFORMANCE.md`.

## Verify in the Editor

1. Open `City_Bootstrap.unity` and press Play. `CityStartLoader` loads the Ring 0 shell, `CityCellStreamer` brings in nearby Ring 0 cells, and held Fremont cells stay unloaded.
2. Confirm commercial / tower / resort ground floors are hollow, residential and parking are solid, and resort slots each have a `RegisterPoint`.
3. Walk a 1×2×1 m scale through a doorway. Confirm facade trim does not block the opening.
4. Check LOD0 windows, storefronts, awnings, parapets, and rooftop clutter; walk far enough to see LOD1/LOD2.
5. Bake reflection probes, optional lightmaps, NavMesh, and occlusion as listed in `PERFORMANCE.md`.
6. Confirm district/cell scenes have no camera or global light, and that `Assets/_Project/Scripts/` and `Block01_Play.unity` were not changed.
