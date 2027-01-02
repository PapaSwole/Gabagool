# Fabio-bot-19 golden hour lighting

URP golden-hour look for the 1:1 Las Vegas city.

- Low warm directional sun (~14°) with soft-edged shadows
- Cool blue sky/trilight fill so shadows stay blue while the key stays warm
- ACES tonemapping, HDR color grading, inverse-square light falloff
- Subtle exponential-squared desert dust haze so towers read at city scale
- Bloom tuned for sunlit glass and neon

## Assets

- Volume: `FabioBot19_GoldenHourProfile.asset`
- Runtime: `FabioBot19GoldenHourLighting` installs from `FabioBot19GoldenHourBootstrap`
- Editor: **Tools > Gabagool > Lighting > Apply Fabio-bot-19 Golden Hour**

City preview (`City_Bootstrap`) uses this look as the default. Play scenes keep the existing day/night clock: golden hour is the 6 PM session start, and night lighting / `VegasNightVolume` take over after 7 PM.

Validate:

```bash
python3 Tools/CityPipeline/fabio_bot19_validate_golden_hour.py
```
