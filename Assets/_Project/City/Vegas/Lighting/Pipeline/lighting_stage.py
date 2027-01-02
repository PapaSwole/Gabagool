#!/usr/bin/env python3
"""Place Strip reflection probes, valley light probes, and the light budget."""

from __future__ import annotations

import json
import math
from pathlib import Path

from georef import ROOT, active_projection

DATA = ROOT / "Assets/_Project/City/Data/vegas/lighting"
RES = ROOT / "Assets/_Project/City/Vegas/Lighting/Resources/VegasLighting"

# Real Strip / downtown anchors. Names are geographic, not branding on meshes.
STRIP_PROBES = [
    ("strat", 36.1475, -115.1556, 42.0, 90.0),
    ("sahara", 36.1440, -115.1565, 28.0, 80.0),
    ("wynn_gold_glass", 36.1267, -115.1656, 48.0, 110.0),
    ("fashion_show", 36.1272, -115.1715, 22.0, 80.0),
    ("venetian", 36.1212, -115.1697, 36.0, 100.0),
    ("sphere_east", 36.1208, -115.1616, 40.0, 120.0),
    ("high_roller", 36.1176, -115.1682, 32.0, 90.0),
    ("caesars", 36.1162, -115.1745, 28.0, 100.0),
    ("bellagio_glass", 36.1129, -115.1765, 38.0, 110.0),
    ("paris", 36.1125, -115.1723, 30.0, 90.0),
    ("nyny", 36.1023, -115.1745, 32.0, 90.0),
    ("mgm", 36.1024, -115.1696, 36.0, 100.0),
    ("luxor", 36.0955, -115.1761, 40.0, 120.0),
    ("mandalay_gold_glass", 36.0906, -115.1764, 44.0, 110.0),
    ("welcome_sign", 36.0820, -115.1728, 12.0, 50.0),
    ("allegiant", 36.0908, -115.1833, 28.0, 140.0),
    ("fremont_canopy", 36.1706, -115.1435, 18.0, 80.0),
    ("downtown_plaza", 36.1702, -115.1424, 10.0, 60.0),
    ("airport_edge", 36.0840, -115.1537, 16.0, 120.0),
]


def _grid(proj, lat0, lon0, lat1, lon1, spacing, y, prefix):
    probes = []
    x0, z0 = proj.to_local(lat0, lon0)
    x1, z1 = proj.to_local(lat1, lon1)
    min_x, max_x = min(x0, x1), max(x0, x1)
    min_z, max_z = min(z0, z1), max(z0, z1)
    ix = 0
    x = min_x
    while x <= max_x + 0.01:
        z = min_z
        iz = 0
        while z <= max_z + 0.01:
            probes.append(
                {
                    "id": f"{prefix}_{ix}_{iz}",
                    "x": round(x, 3),
                    "y": y,
                    "z": round(z, 3),
                }
            )
            z += spacing
            iz += 1
        x += spacing
        ix += 1
    return probes


def build() -> dict:
    proj, meta = active_projection()
    reflection = []
    for name, lat, lon, height, size in STRIP_PROBES:
        x, z = proj.to_local(lat, lon)
        reflection.append(
            {
                "id": name,
                "lat": lat,
                "lon": lon,
                "x": round(x, 3),
                "y": height,
                "z": round(z, 3),
                "boxSize": size,
                "resolution": 256,
                "mode": "baked",
                "hdr": True,
                "boxProjection": True,
                "importance": 2 if "glass" in name or name in {"bellagio_glass", "wynn_gold_glass", "mandalay_gold_glass"} else 1,
            }
        )

    strip_lights = _grid(proj, 36.082, -115.180, 36.150, -115.152, 64.0, 4.5, "strip")
    downtown_lights = _grid(proj, 36.160, -115.155, 36.180, -115.130, 48.0, 4.0, "downtown")
    valley_lights = _grid(proj, 36.02, -115.34, 36.32, -115.04, 512.0, 6.0, "valley")

    light_budget = {
        "realtimeDirectional": 1,
        "realtimeAdditionalMaxHigh": 8,
        "realtimeAdditionalMaxMedium": 4,
        "realtimeAdditionalMaxLow": 2,
        "realtimeAdditionalShadows": False,
        "streetLamps": "emissive meshes, no realtime Light components",
        "neonSigns": "emissive materials plus bloom",
        "casinoInteriors": "baked plus at most 2 realtime hero lights near the camera",
        "reflectionProbesBaked": len(reflection),
        "reflectionProbeRealtimeFollow": 1,
        "lightProbeCount": len(strip_lights) + len(downtown_lights) + len(valley_lights),
        "shadowDistanceMeters": 90,
        "shadowCascades": 4,
        "shadowMap": 4096,
        "softShadows": True,
        "ssao": True,
        "screenSpaceShadows": "requested on PC renderer; coordinator owns Assets/Settings",
        "notes": "Night look is emissive neon and gold glass, not a city of realtime point lights.",
    }

    presets = {
        "day": {
            "hour": 13.0,
            "hdri": "syferfontein_1d_clear_puresky_2k",
            "sunIntensity": 1.85,
            "sunTemperature": 5600,
            "sunPitch": 62.0,
            "fogDensity": 0.00115,
            "fogColor": [0.76, 0.70, 0.60],
            "bloomIntensity": 0.16,
            "bloomThreshold": 1.05,
            "exposure": 0.12,
        },
        "golden": {
            "hour": 18.0,
            "hdri": "qwantani_sunset_puresky_2k",
            "sunIntensity": 2.05,
            "sunTemperature": 3400,
            "sunPitch": 14.0,
            "fogDensity": 0.0024,
            "fogColor": [0.72, 0.64, 0.54],
            "bloomIntensity": 0.28,
            "bloomThreshold": 0.95,
            "exposure": 0.08,
        },
        "night": {
            "hour": 22.0,
            "hdri": "qwantani_night_puresky_2k",
            "sunIntensity": 0.16,
            "sunTemperature": 7200,
            "sunPitch": -18.0,
            "fogDensity": 0.0018,
            "fogColor": [0.08, 0.09, 0.14],
            "bloomIntensity": 0.95,
            "bloomThreshold": 0.62,
            "exposure": -0.18,
        },
    }

    payload = {
        "georeference": meta,
        "reflectionProbes": reflection,
        "lightProbes": {
            "strip": strip_lights,
            "downtown": downtown_lights,
            "valley": valley_lights,
        },
        "lightBudget": light_budget,
        "presets": presets,
        "noColliders": True,
        "blocksRoads": False,
    }
    DATA.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)
    (DATA / "probe_layout.json").write_text(text)
    (DATA / "light_budget.json").write_text(json.dumps(light_budget, indent=2))
    (DATA / "day_night_presets.json").write_text(json.dumps(presets, indent=2))
    runtime = {
        "reflectionProbes": reflection,
        "lightProbeCounts": {
            "strip": len(strip_lights),
            "downtown": len(downtown_lights),
            "valley": len(valley_lights),
        },
        "lightBudget": light_budget,
        "presets": presets,
    }
    (RES / "probe_layout.json").write_text(json.dumps(runtime, indent=2))
    (RES / "day_night_presets.json").write_text(json.dumps(presets, indent=2))
    print(
        f"lighting stage: reflection={len(reflection)} "
        f"lightProbes={light_budget['lightProbeCount']}"
    )
    return payload


if __name__ == "__main__":
    build()
