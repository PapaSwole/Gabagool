"""Per-archetype facade parameters for the Fabio-bot-11 module system.

Archetype bots should call ``params_for(name, **overrides)`` and pass the
result into ``build_facade_lods``. Distances are meters.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, fields, replace
from typing import Any


@dataclass(frozen=True)
class FacadeParams:
    archetype: str
    floor_height: float = 3.4
    window_width: float = 1.15
    window_height: float = 1.55
    window_sill: float = 0.9
    window_gap: float = 0.72
    recess_depth: float = 0.16
    frame_thickness: float = 0.07
    sill_depth: float = 0.12
    sill_height: float = 0.07
    ledge_depth: float = 0.14
    ledge_height: float = 0.12
    cornice_overhang: float = 0.22
    cornice_height: float = 0.2
    parapet_height: float = 0.55
    storefront_recess: float = 0.42
    storefront_height: float = 2.55
    storefront_bulkhead: float = 0.38
    max_cols_lod0: int = 12
    max_cols_lod1: int = 8
    max_cols_lod2: int = 4
    max_rows_lod0: int = 28
    has_storefront: bool = True
    punched_windows: bool = True
    curtain_wall: bool = False
    wall_slot: str = "wall"
    trim_slot: str = "trim"
    glass_slot: str = "glass"
    metal_slot: str = "metal"
    roof_slot: str = "roof"
    interior_slot: str = "interior"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Current Vegas pipeline archetypes, plus named style hooks the archetype bots
# can request without rewriting this module.
_PRESETS: dict[str, FacadeParams] = {
    "commercial": FacadeParams(
        archetype="commercial",
        floor_height=3.5,
        window_width=1.2,
        window_height=1.6,
        recess_depth=0.18,
        ledge_depth=0.16,
        cornice_overhang=0.24,
        storefront_recess=0.45,
        has_storefront=True,
    ),
    "tower": FacadeParams(
        archetype="tower",
        floor_height=3.6,
        window_width=1.55,
        window_height=2.05,
        window_sill=0.7,
        window_gap=0.28,
        recess_depth=0.1,
        frame_thickness=0.05,
        ledge_depth=0.18,
        ledge_height=0.16,
        cornice_overhang=0.16,
        cornice_height=0.18,
        parapet_height=0.7,
        storefront_recess=0.38,
        storefront_height=2.7,
        max_cols_lod0=14,
        has_storefront=True,
        curtain_wall=True,
    ),
    "resort": FacadeParams(
        archetype="resort",
        floor_height=3.7,
        window_width=1.4,
        window_height=1.8,
        recess_depth=0.2,
        ledge_depth=0.2,
        cornice_overhang=0.32,
        cornice_height=0.28,
        parapet_height=0.75,
        storefront_recess=0.5,
        storefront_height=2.8,
        max_cols_lod0=14,
        has_storefront=True,
    ),
    "residential": FacadeParams(
        archetype="residential",
        floor_height=3.15,
        window_width=1.05,
        window_height=1.35,
        window_sill=0.95,
        window_gap=0.85,
        recess_depth=0.14,
        ledge_depth=0.1,
        cornice_overhang=0.28,
        cornice_height=0.16,
        parapet_height=0.28,
        has_storefront=False,
        max_cols_lod0=8,
    ),
    "solid": FacadeParams(
        archetype="solid",
        floor_height=3.3,
        window_width=1.1,
        window_height=1.4,
        recess_depth=0.12,
        ledge_depth=0.12,
        cornice_overhang=0.18,
        has_storefront=False,
    ),
    # Style hooks for the archetype bots. Same geometry modules, different numbers.
    "downtown_deco": FacadeParams(
        archetype="downtown_deco",
        floor_height=3.55,
        window_width=1.25,
        window_height=1.85,
        window_sill=0.85,
        recess_depth=0.22,
        frame_thickness=0.09,
        ledge_depth=0.2,
        ledge_height=0.16,
        cornice_overhang=0.36,
        cornice_height=0.32,
        parapet_height=0.85,
        storefront_recess=0.48,
        has_storefront=True,
    ),
    "downtown_glass_tower": FacadeParams(
        archetype="downtown_glass_tower",
        floor_height=3.65,
        window_width=1.7,
        window_height=2.2,
        window_sill=0.55,
        window_gap=0.18,
        recess_depth=0.08,
        frame_thickness=0.045,
        ledge_depth=0.16,
        cornice_overhang=0.12,
        parapet_height=0.65,
        storefront_recess=0.35,
        curtain_wall=True,
        has_storefront=True,
        max_cols_lod0=16,
    ),
    "strip_mall": FacadeParams(
        archetype="strip_mall",
        floor_height=3.4,
        window_width=1.3,
        window_height=1.45,
        recess_depth=0.16,
        ledge_depth=0.18,
        cornice_overhang=0.2,
        storefront_recess=0.55,
        storefront_height=2.65,
        storefront_bulkhead=0.42,
        has_storefront=True,
        max_cols_lod0=10,
    ),
    "spanish_colonial": FacadeParams(
        archetype="spanish_colonial",
        floor_height=3.2,
        window_width=0.95,
        window_height=1.4,
        window_sill=1.0,
        window_gap=0.95,
        recess_depth=0.2,
        frame_thickness=0.08,
        ledge_depth=0.08,
        cornice_overhang=0.3,
        cornice_height=0.14,
        parapet_height=0.22,
        has_storefront=False,
        max_cols_lod0=7,
    ),
    "midcentury": FacadeParams(
        archetype="midcentury",
        floor_height=3.05,
        window_width=1.8,
        window_height=1.7,
        window_sill=0.75,
        window_gap=0.4,
        recess_depth=0.12,
        frame_thickness=0.04,
        ledge_depth=0.26,
        ledge_height=0.1,
        cornice_overhang=0.34,
        cornice_height=0.12,
        parapet_height=0.18,
        has_storefront=False,
        max_cols_lod0=8,
    ),
}


def known_archetypes() -> tuple[str, ...]:
    return tuple(_PRESETS.keys())


def params_for(archetype: str | None, **overrides: Any) -> FacadeParams:
    """Return facade parameters for an archetype, with optional field overrides."""
    key = (archetype or "solid").strip().lower()
    base = _PRESETS.get(key) or _PRESETS["solid"]
    if not overrides:
        return base
    allowed = {f.name for f in fields(FacadeParams)}
    clean = {k: v for k, v in overrides.items() if k in allowed and k != "archetype"}
    return replace(base, **clean)


def infer_archetype(building: dict) -> str:
    """Map a layout building dict onto a facade preset name."""
    explicit = (building.get("facadeArchetype") or building.get("style") or "").strip().lower()
    if explicit in _PRESETS:
        return explicit
    arch = (building.get("archetype") or "solid").strip().lower()
    height = float(building.get("height") or 0.0)
    if arch in _PRESETS:
        if arch == "solid" and height >= 28.0:
            return "tower"
        return arch
    if height >= 40.0:
        return "tower"
    if building.get("enterable"):
        return "commercial"
    if height >= 12.0:
        return "solid"
    return "residential"


def clone_params(params: FacadeParams) -> FacadeParams:
    return deepcopy(params)
