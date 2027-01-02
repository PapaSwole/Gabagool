# For coordinator

Ricky-bot-18 lighting and performance. Files live only under `Assets/_Project/City/Vegas/Lighting/` and `Assets/_Project/City/Data/vegas/lighting/`.

## Pipeline hook

```bash
python3 Assets/_Project/City/Vegas/Lighting/Pipeline/run_stage.py
```

Call this after region emit so LOD, combine, occlusion, and the memory report see the new layouts.

## Integration

1. Keep every `Vegas_R*` district and cell scene in Build Settings. All 2044 committed cells and the three district shells are already listed.
2. `CityCellStreamer` owns the up-front load. This layer calls `SetStreamingEnabled(false)` and does not start a second loader when the streamer is present. See `FOR_FABIO.md`.
3. PC renderer already has SSAO. Add the URP Screen Space Shadows renderer feature on `Assets/Settings/PC_Renderer.asset` if you want contact shadows on top of the 4-cascade sun.
4. Bake reflection probes with **Tools > Gabagool > Lighting > Bake Vegas Reflection Probes** after the Strip glass is in.
5. Bake light probes and per-cell occlusion after the full valley is loaded.
6. Bot-19 QA can read `Assets/_Project/City/Data/vegas/lighting/memory_budget_report.json`.

## For Kota

No `Assets/_Project/Scripts/` edits. Day/night still reads `TimeOfDayManager` when that singleton exists.
