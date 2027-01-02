# Vegas valley home interiors

The map folder stays `Interiors/LA` and the snap contract stays Core. These kits are reflavored for the Las Vegas valley.

`Assets/_Project/Homes/LA` Set A already ships enterable Spanish Colonial, Craftsman, and mid-century houses. This folder does not rebuild those styles.

| Style | S 6x8 | M 10x14 | L 16x24 |
| --- | --- | --- | --- |
| Stucco ranch / tract | A/B | A/B | A/B |
| Summerlin / Henderson two-story | A/B | A/B | A/B, lofted |
| Strip high-rise condo | A/B | A/B | A/B |
| Desert modern custom | A/B | A/B | A/B, lofted |
| Spanish Trail estate | A/B | A/B | A/B, lofted + pool deck |

Each kit has living, kitchen, bedroom, and bath markers, a 2.4 x 2.8 m `DoorSocket`, `CounterAnchor`, and `LAInteriorOwnershipHook` with rent (`leasable`) and buy enabled. Map marker `H`.

`LAHomeSetAOwnershipBridge` copies Set A `LaHomeInstance` buy/rent onto `LAInteriorOwnershipHook` at load. Homes/LA files are not edited.

```bash
python3 Assets/_Project/Interiors/LA/Homes/Editor/build_la_homes.py
python3 Assets/_Project/Interiors/LA/Homes/validate_la_homes.py
```

Editor: **Tools > Gabagool > LA Interiors > Build Home Interiors**.
