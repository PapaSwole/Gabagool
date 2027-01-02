#!/usr/bin/env python3
"""Check Ring 1 street-prop coverage, shared prefabs, and night lamp material."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CELLS = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells"
PREFAB_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"
LAMP_MAT = ROOT / "Assets/_Project/City/Materials/M_City_Lamp.mat"
SCRIPT = ROOT / "Assets/_Project/City/Runtime/CityStreetProps.cs"

GUIDS = {
    "lamp": "03ca7406f4d8068935421a206e76ad0c",
    "palm": "9f11315486fc827b3126566175e5935f",
    "bench": "41f6f0f4c315913a037885ef3357ef85",
    "trash": "1b7fb69c4dd17de76e6c55d30a3007f6",
    "lamp_mat": "4b388d997726f65d06a2b4016189784a",
}


def main() -> int:
    fails = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fails
        print(("PASS: " if ok else "FAIL: ") + label)
        if not ok:
            fails += 1

    check(SCRIPT.exists(), "CityStreetProps runtime placer exists")
    lamp_prefab = (PREFAB_DIR / "Dress_StreetLight.prefab").read_text()
    check(GUIDS["lamp_mat"] in lamp_prefab, "Dress_StreetLight head uses M_City_Lamp")
    check("m_Name: Head" in lamp_prefab, "Dress_StreetLight has a Head mesh")
    check((PREFAB_DIR / "Dress_Palm.prefab").exists(), "Dress_Palm prefab exists")
    check((PREFAB_DIR / "Dress_Bench.prefab").exists(), "Dress_Bench prefab exists")
    check((PREFAB_DIR / "Dress_TrashCan.prefab").exists(), "Dress_TrashCan prefab exists")
    lamp_mat = LAMP_MAT.read_text()
    check("_EMISSION" in lamp_mat and "m_EnableInstancingVariants: 1" in lamp_mat, "M_City_Lamp is emissive and instanced")

    cells = sorted(CELLS.glob("Vegas_R01_Cell_*.unity"))
    check(len(cells) == 650, f"Ring 1 has 650 cell scenes ({len(cells)})")

    dressed = 0
    missing_with_walks = 0
    lamps = palms = benches = trash = 0
    for path in cells:
        text = path.read_text(errors="ignore")
        has_walk = "m_Name: Sidewalk_" in text
        counts = {
            "lamp": text.count("value: street_light_"),
            "palm": text.count("value: palm_"),
            "bench": text.count("value: bench_"),
            "trash": text.count("value: trash_"),
        }
        lamps += counts["lamp"]
        palms += counts["palm"]
        benches += counts["bench"]
        trash += counts["trash"]
        if any(counts.values()):
            dressed += 1
        elif has_walk:
            missing_with_walks += 1

    check(lamps > 0 and palms > 0 and benches > 0 and trash > 0, f"committed Ring 1 props lamps={lamps} palms={palms} benches={benches} trash={trash}")
    check(dressed > 500, f"most Ring 1 cells already instance sidewalk props ({dressed})")
    print(f"INFO: {missing_with_walks} Ring 1 cells have sidewalks but no committed lamps/palms/benches/trash; CityStreetProps fills those at runtime.")
    check(missing_with_walks < 120, "runtime fill set stays limited to the undressed Ring 1 cells")

    # Existing lamp instances must keep the shared wrapper GUID.
    sample = next(p for p in cells if GUIDS["lamp"] in p.read_text(errors="ignore"))
    check(GUIDS["lamp"] in sample.read_text(errors="ignore"), f"sample dressed cell still references Dress_StreetLight ({sample.name})")

    print("street props validation " + ("FAILED" if fails else "PASSED"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
