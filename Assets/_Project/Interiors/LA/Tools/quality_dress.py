"""Quality-pass dressing: street view, three look sets, probes, window card."""

from __future__ import annotations


def apply_quality(p, category: str, size: str, variant: str, w: float, d: float, h: float, mats: dict) -> None:
    hw = w * 0.5
    street = p.empty("StreetView", p.root)
    looks = []
    clutter = []

    # Hero window dressing sits beside the aisle, past the 1.5 m clear zone,
    # and faces the street so the first 3-4 m read from the sidewalk.
    if category == "Bank":
        p.prim("WindowRateBoard", street, (-hw + 0.55, 1.7, 2.15), (0.08, 1.1, 0.9), mats["gold"], collider=False)
        p.prim("WindowBrochure", street, (hw - 0.55, 0.7, 2.2), (0.28, 1.4, 0.7), mats["wood"], collider=True)
        p.prim("WindowPlant_L", street, (-hw + 0.5, 0.45, 2.6), (0.38, 0.9, 0.38), mats["felt"], mesh="cylinder", collider=True)
        p.prim("WindowPlant_R", street, (hw - 0.5, 0.45, 2.6), (0.38, 0.9, 0.38), mats["felt"], mesh="cylinder", collider=True)
        p.prim("LobbyClock", street, (0.0, 2.7, 3.4), (0.42, 0.42, 0.06), mats["gold"], collider=False)
        p.prim("SecurityCam", street, (hw - 0.35, 3.1, 1.8), (0.16, 0.12, 0.22), mats["metal"], collider=False)
        p.prim("DepositSlipStand", street, (-hw + 0.7, 0.55, 3.3), (0.4, 1.1, 0.35), mats["wood"], collider=True)
        names = ("FIRST LA BANK", "FIRST LA  DOWNTOWN", "FIRST LA  WILSHIRE")
        gold = mats["gold_emit"]
    else:
        deli = variant == "B"
        p.prim("WindowMenu", street, (-hw + 0.5, 1.85, 2.05), (0.08, 0.9, 1.1), mats["neon"], collider=False)
        p.prim("Window special", street, (hw - 0.55, 1.6, 2.1), (0.1, 0.7, 0.8), mats["warm"], collider=False)
        if deli:
            p.prim("WindowBreadRack", street, (-hw + 0.55, 0.7, 2.7), (0.4, 1.4, 0.8), mats["wood"], collider=True)
            p.prim("WindowPickleJar", street, (hw - 0.5, 0.85, 2.55), (0.28, 0.5, 0.28), mats["glass"], mesh="cylinder", collider=False)
        else:
            p.prim("WindowSoapDisplay", street, (-hw + 0.55, 0.8, 2.65), (0.4, 1.6, 0.7), mats["metal"], collider=True)
            p.prim("WindowChangeMachine", street, (hw - 0.55, 0.7, 2.5), (0.4, 1.4, 0.35), mats["metal"], collider=True)
        p.prim("OpenSign", street, (0.0, 2.55, 0.35), (1.4, 0.28, 0.06), mats["neon"], collider=False)
        names = ("SUNSET WASH", "SUNSET WASH  24HR", "SUNSET DELI") if not deli else ("VINNY'S DELI", "VINNY'S  LATE", "VINNY'S DELI")
        gold = mats["neon"]

    for i, label in enumerate(names):
        look = p.empty(f"LookSet_{i}", p.root)
        look["active"] = 1 if i == 0 else 0
        looks.append(look)
        # Sign facing the street (local -Z / yaw 180) so it reads through the glass.
        p.prim(f"StreetSign_{i}", look, (0.0, 2.95, 0.22), (min(2.2, w - 1.2), 0.32, 0.05), gold, collider=False)
        p.prim(f"StreetSignGlow_{i}", look, (0.0, 2.95, 0.18), (min(2.0, w - 1.4), 0.18, 0.03), mats["screen"], collider=False)
        if category == "Bank":
            p.prim(f"LookPlant_{i}", look, ((-1) ** i * (hw - 0.85), 0.4, 3.5 + i * 0.15), (0.34, 0.8, 0.34), mats["felt"], mesh="cylinder", collider=True)
            p.prim(f"LookBanner_{i}", look, (0.0, 2.4, 3.8), (1.6 + i * 0.15, 0.4, 0.04), mats["gold"], collider=False)
        else:
            p.prim(f"LookPoster_{i}", look, ((-1) ** i * (hw - 0.2), 1.8, 2.9), (0.05, 0.8, 0.6), mats["warm"], collider=False)
            p.prim(f"LookCrate_{i}", look, ((-1) ** (i + 1) * (hw - 0.7), 0.3, 3.2), (0.45, 0.6, 0.4), mats["wood"], collider=True)

    clutter_parent = p.empty("Clutter", p.root)
    spots = [
        ("ClutterCup", (-hw + 0.9, 0.95, 3.6), (0.08, 0.12, 0.08)),
        ("ClutterPaper", (hw - 0.95, 0.92, 3.55), (0.18, 0.02, 0.24)),
        ("ClutterBox", (-hw + 0.75, 0.2, 3.9), (0.28, 0.4, 0.22)),
        ("ClutterTray", (hw - 0.8, 0.9, 3.85), (0.3, 0.04, 0.22)),
    ]
    for name, pos, scale in spots:
        node = p.prim(name, clutter_parent, pos, scale, mats["wood"], collider=False)
        clutter.append(node)

    # Practical warm key + cool fill already exist; add a street-facing emissive header.
    p.prim("HeaderGlow", street, (0.0, 3.15, 0.28), (2.3, 0.08, 0.06), mats["screen"], collider=False)

    probes = p.empty("Probes", p.root)
    probe = p.empty("ReflectionProbe", probes)
    probe["pos"] = (0.0, min(h, 3.6) * 0.5, d * 0.45)
    probe["probe"] = {"id": p._id(), "size": (w - 0.4, min(h, 3.6), d - 0.4)}
    light_probes = p.empty("LightProbeGroup", probes)
    light_probes["lightprobes"] = {
        "id": p._id(),
        "points": [
            (0.0, 1.2, 1.4),
            (0.0, 1.2, d * 0.5),
            (0.0, 1.2, d - 1.2),
            (-hw + 0.8, 1.5, d * 0.5),
            (hw - 0.8, 1.5, d * 0.5),
        ],
    }

    card = p.empty("WindowCard", p.root)
    card["pos"] = (0.0, 1.5, 0.12)
    card_mesh = p.prim("WindowCardQuad", card, (0.0, 0.0, 0.0), (2.3, 2.6, 0.04), mats["window"], collider=False)
    # Distant LOD shows the cheap parallax card; close LOD keeps the dressed room.
    p.root["lod"] = {
        "id": p._id(),
        "r0": card_mesh["mesh"]["mr"],
        "r1": card_mesh["mesh"]["mr"],
        "size": max(w, d),
        "quality": True,
    }

    p.root["look"] = {
        "id": p._id(),
        "looks": [n["go"] for n in looks],
        "clutter": [n["go"] for n in clutter],
    }
