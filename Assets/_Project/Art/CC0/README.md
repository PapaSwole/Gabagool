# CC0 visual asset pack

Fabio-bot-20 drop of CC0 textures, a golden-hour HDRI, and low-poly street/roof props.

- Textures feed `Gabagool/Weathered PBR` through optional `_Cc0*` maps. Procedural `_BaseMap` / `_BumpMap` / `_MaskMap` stay assigned as fallback (`_Cc0Blend = 0`).
- `qwantani_sunset_puresky` is applied by the Fabio-bot-19 golden-hour rig and restored at night.
- `Cc0PropRegistry` in Resources exposes palms, benches, dumpsters, poles, lamps, and rooftop props for other dressers.
- `Cc0PropSwapper` replaces obvious primitive placeholders after the existing dressers run.

See `LICENSES.md`. Validate with:

```bash
python3 Tools/CityPipeline/fabio_bot_20_validate_cc0.py
```
