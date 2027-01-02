# Vegas lighting and performance

Ricky-bot-18 cross-cutting layer for the 1:1 Las Vegas valley.

The full valley loads up front. Runtime cell streaming stays off.

## What this folder owns

- Day, golden-hour, and night URP looks with ACES, neon bloom, desert haze, and CC0 HDRI skies
- Reflection probes along the Strip and a camera-follow probe for nearby glass
- Light probe grids for the Strip, Downtown, and the valley
- A baked-versus-realtime light budget: one directional sun/moon, emissive lamps and neon, a small realtime additional-light cap
- LOD0-2 plus impostors, per-cell mesh-combine manifests, occlusion bake settings
- A measured triangle, draw-call, and memory report

## Run the stage

```bash
python3 Assets/_Project/City/Vegas/Lighting/Pipeline/run_stage.py
python3 Assets/_Project/City/Vegas/Lighting/Pipeline/validate_lighting.py
python3 Tools/CityPipeline/vegas/validate_overlaps.py
python3 Tools/CityPipeline/vegas/validate_road_buildings.py
blender -b -P Assets/_Project/City/Vegas/Lighting/Pipeline/blender_preview.py
```

Georeference reads `Tools/CityPipeline/city/vegas.json` and `Assets/_Project/City/Data/vegas/vegas_georeference.json` when those files exist. Ring 0-2 stay on the Fremont origin `36.17005, -115.14155`. The Strip fallback `36.1147, -115.1728` is world `x=-2811.556`, `z=-6141.754` in that frame.

## Runtime

`VegasLightingBootstrap` installs the rig in city and play scenes. `VegasValleyLoader` disables `CityCellStreamer` and additive-loads every `Vegas_R*` scene that is in Build Settings.

## Editor

- **Tools > Gabagool > Lighting > Apply Vegas Day**
- **Tools > Gabagool > Lighting > Apply Vegas Night**
- **Tools > Gabagool > Lighting > Bake Vegas Reflection Probes**
- **Tools > Gabagool > Performance > Load Vegas Valley Up Front**

In-editor checks: `VISUAL_CHECKLIST.md`.
