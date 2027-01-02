# Vegas lighting visual checklist

Cloud VMs cannot render Unity. After opening the project in Unity 6000.7.1f1, verify:

## Import

1. Let Unity import `Assets/_Project/City/Vegas/Lighting/Hdri/*.hdr` as cubemap HDRIs.
2. Confirm `Resources/VegasLighting` HDRIs resolve.
3. Confirm no missing scripts on the lighting runtime files.

## Day

1. Open `City_Bootstrap` and enter Play at 1 PM, or run **Tools > Gabagool > Lighting > Apply Vegas Day**.
2. Sky is a clear desert HDRI, not a flat color.
3. Sun is high and slightly warm. Soft shadows use 4 cascades.
4. SSAO is visible in window recesses and under porte-cocheres.
5. Glass on Strip towers reflects the sky and nearby facades.
6. Desert haze softens far valley ridges without washing out near facades.
7. ACES tonemap is on. Bloom is mild. No crushed blacks.

## Golden hour

1. At 6 PM the sunset HDRI takes over.
2. Warm key, cool fill, longer shadows.
3. Glass picks up the orange sky.

## Night

1. Run **Tools > Gabagool > Lighting > Apply Vegas Night** or set the clock to 10 PM.
2. Night HDRI is dark with a readable horizon.
3. Neon, gold glass, and lamp heads bloom. Bloom threshold is low enough for signs and high enough to spare stucco.
4. Streets stay readable from emissive lamps. Extra realtime point lights stay capped.
5. Reflection probes show neon and gold glass, not a black mirror.

## Performance

1. Enter Play with city content. Console should show the valley loader starting.
2. `CityCellStreamer.StreamingEnabled` is false.
3. After the loading pass, every committed `Vegas_R*` cell in Build Settings is loaded.
4. Walk from Fremont to the Strip. Near buildings keep hero LOD0. Far towers drop to LOD2 or impostors.
5. Frame Debugger: SRP Batcher / GPU instancing on shared city materials.
6. Compare Profiler triangles, batches, and memory to `Assets/_Project/City/Data/vegas/lighting/performance_budget_report.md`.

## Clearance

1. Lighting objects have no colliders.
2. Probes sit above the roadway.
3. Re-run `python3 Tools/CityPipeline/vegas/validate_overlaps.py` and `validate_road_buildings.py`.

## Previews

Offline Blender stills:

- `Previews/vegas_lighting_day.png`
- `Previews/vegas_lighting_golden.png`
- `Previews/vegas_lighting_night.png`
