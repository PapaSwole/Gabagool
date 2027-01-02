# Fabio-bot-11 facade geometry

Reusable multi-layer facade modules for the 1:1 Vegas buildings. This replaces the flat box look with:

- recessed window frames with real depth
- protruding concrete floor ledges
- cornices at the roofline
- recessed ground-floor storefront bays
- LOD0 / LOD1 / LOD2 meshes
- a `RoofAnchor` that calls `RooftopPropPlacer.PlaceOnRoof` from PR #49 when rooftop props are not already present

Downtown Art Deco / glass towers from Fabio-bot-15 stay in charge of those Ring 0 buildings. Commercial strip malls from Fabio-bot-16 stay in charge of tagged arterial buildings. Parapets, HVAC, vents, and water towers stay with `fabio_bot_12`. Facade meshes reuse the weathered PBR library from Fabio-bot-13 when that resource is present. LOD renderer names stay `LOD0`/`LOD1`/`LOD2` so the merged AO/grime weathering pass can wrap them.

## Call from an archetype bot

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path("Tools/CityPipeline/FabioBot11_Facade")))
from FabioBot11_Facade import params_for, build_facade_lods, roof_anchor

params = params_for("strip_mall", storefront_recess=0.6)
lods = build_facade_lods(building, params)
anchor = roof_anchor(building)
```

Named presets: `commercial`, `tower`, `resort`, `residential`, `solid`, `downtown_deco`, `downtown_glass_tower`, `strip_mall`, `spanish_colonial`, `midcentury`.

Runtime (Play mode) installs the same modules from `Assets/_Project/City/Runtime/FabioBot11_Facade/`. Collision boxes, 2.4 x 2.8 m doorways, business interiors, neon signs, the Fremont canopy, cars, and street props stay in place.

Validate:

```bash
python3 Tools/CityPipeline/FabioBot11_Facade/validate_facade.py
```
