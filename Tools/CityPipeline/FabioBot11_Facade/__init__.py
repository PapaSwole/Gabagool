"""Reusable procedural facade modules (Fabio-bot-11).

Archetype bots:

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path("Tools/CityPipeline/FabioBot11_Facade")))
    from FabioBot11_Facade import params_for, build_facade_lods, roof_anchor

    params = params_for("downtown_deco", recess_depth=0.24)
    lods = build_facade_lods(building, params)
    anchor = roof_anchor(building)  # rooftop props bot attaches here
"""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PIPELINE = _HERE.parent
if str(_PIPELINE) not in sys.path:
    sys.path.insert(0, str(_PIPELINE))
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from build import build_facade_lods, build_facade_mesh, emit_building_facade_meshes, wall_height
from modules import roof_anchor
from params import FacadeParams, infer_archetype, known_archetypes, params_for

__all__ = [
    "FacadeParams",
    "build_facade_lods",
    "build_facade_mesh",
    "emit_building_facade_meshes",
    "infer_archetype",
    "known_archetypes",
    "params_for",
    "roof_anchor",
    "wall_height",
]
