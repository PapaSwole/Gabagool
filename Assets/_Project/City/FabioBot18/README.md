# Fabio-bot-18 street level

Runtime dressing for Vegas cells:

- concrete sidewalks with expansion joints
- raised curbs with a street-side gutter
- existing palm trees upgraded to instanced meshes that cast sharp shadows
- utility poles with sagging wires
- alleyways behind blocks with dumpsters

Existing Ring 1 street props from PR #34 and parked cars from PR #38 stay in place. This slice does not rewrite cell scenes, so road/building overlap work can land independently.

```bash
python3 Tools/CityPipeline/fabio_bot_18/build.py
python3 Tools/CityPipeline/fabio_bot_18/validate.py
```

Runtime scripts live in `Assets/_Project/City/Runtime/FabioBot18/`. Shared PBR materials live in `Assets/_Project/City/FabioBot18/Resources/FabioBot18Street/`.
