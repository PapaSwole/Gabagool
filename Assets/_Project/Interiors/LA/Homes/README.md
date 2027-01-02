# Vegas valley home interiors

The map folder stays `Interiors/LA` and the snap contract stays Core.

Already covered elsewhere, and not rebuilt here:

- `Homes/LA` Set A: Spanish Colonial, Craftsman, mid-century
- `Homes/Vegas/SetA`: Summerlin stucco tract, Henderson Mediterranean, mid-century ranch

This folder adds the styles those libraries do not ship:

| Style | S 6x8 | M 10x14 | L 16x24 |
| --- | --- | --- | --- |
| Strip high-rise condo | A/B | A/B | A/B |
| Desert modern custom | A/B | A/B | A/B, lofted |
| Spanish Trail estate | A/B | A/B | A/B, lofted + pool deck |

Each kit has living, kitchen, bedroom, and bath markers, a 2.4 x 2.8 m `DoorSocket`, `CounterAnchor`, PBR 2K maps, reflection probes, light probes, and `LAInteriorOwnershipHook` with rent and buy enabled. Map marker `H`.

The front 3-4 m is a dressed entry: console, plant, art, rug, shelf, and warm/cool practicals, with sidelight glass so the street sees the living vignette. `LAHomeLookRandomizer` picks one of three clutter looks from `LAStorefrontInteriorSlot.seed`. `LAHomeWindowCard` shows a cheap interior card past 28 m.

`LAHomeSetAOwnershipBridge` copies buy/rent from `LaHomeInstance` and `VegasHomeInstance` onto `LAInteriorOwnershipHook` at load. Homes folders are not edited.

```bash
python3 Assets/_Project/Interiors/LA/Homes/Editor/build_la_homes.py
python3 Assets/_Project/Interiors/LA/Homes/validate_la_homes.py
```
