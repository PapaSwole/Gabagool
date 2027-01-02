# Fabio-bot-13 weathered PBR library

Procedural shared textures and URP materials for sun-bleached stucco tints, board-formed concrete, brushed aluminum, aged asphalt, terracotta, blue-green curtain glass, and red clay barrel tile.

```bash
python3 Tools/CityPipeline/fabio_pbr_weathered/generate_library.py
python3 Tools/CityPipeline/fabio_pbr_weathered/validate_library.py
```

Existing city material GUIDs stay the same, so current prefabs and scenes pick up the new maps through the material assignment path. `FabioPbrWeatheredApplier` then assigns stucco tints, terracotta, curtain glass, and barrel tile at runtime. Grime and AO overlays are out of scope.
