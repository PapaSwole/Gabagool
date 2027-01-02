# LA interiors — snap contract

Fabio-LA-int-1 Core. City bots (Ricky-bot-3..12) emit storefronts; this folder supplies enterable kits that snap into those doorways.

## What city bots drop

On each storefront **door anchor**:

1. Add `Gabagool.Interiors.LA.LAStorefrontInteriorSlot`.
2. Set `category` (`Bank`, `SyndicateBackroom`, `Nightclub`, `Bar`, `Restaurant`, `Retail`, `Office`, `Warehouse`, `SupplyHub`).
3. Set `availableFootprint` to the interior box the shell can hold, in metres: `x` = width, `y` = height, `z` = depth.
4. Set `seed` from the building id so the same storefront always picks the same variant.

At `Start`, the slot calls `LAInteriorRegistry.Pick` then `LAInteriorSnapper.Snap`, then `LAInteriorLookRandomizer.Apply(seed)` so each storefront gets one of three look sets plus seeded clutter. Kits are plain instantiated prefabs. There is no Addressables load and no additive scene streaming. The full map is already in memory behind the loading screen.

Assign `slot.registry` to `Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset` when you can. If the field is empty, the slot uses `LAInteriorRegistry.Active`, then `Resources.Load("LAInteriorRegistry")` (copy under `Core/Resources/`).

## Door anchor contract

| Item | Value |
| --- | --- |
| Clear opening | **2.4 m wide × 2.8 m tall** |
| Anchor position | Floor-center of that opening |
| Anchor `+Z` / `forward` | Points **into** the building |
| Kit main socket | Child named `DoorSocket`, same opening, `isMainEntrance = true`, local `+Z` into the interior |

`LAInteriorSnapper.Snap` instantiates the kit, then moves/rotates it so the main `DoorSocket` shares the anchor position and the socket `+Z` matches the anchor forward.

Secondary doors (vault, hidden back door, alley) use extra sockets named `DoorSocket_*` with `isMainEntrance = false`. They are **not** snapped to the storefront; they exist so later connectors and NPCs can find the opening.

## Clearance (every door)

- 1.5 m deep × 2.4 m wide clear zone inside the opening: no blocking colliders, no props.
- Walk path at least **1.2 m** wide from the main door to `CounterAnchor` and to every other door socket.
- Interior ceiling **3.6 m**. Size L may loft to double height.

## Footprints

| Size | Width × depth |
| --- | --- |
| S | 6 × 8 m |
| M | 10 × 14 m |
| L | 16 × 24 m |

`Pick(category, availableFootprint, seed)` keeps kits whose footprint fits (aligned or swapped X/Z), chooses the **largest** size that fits, then picks a variant by `variantId` order and `seed`.

## Ownership

Every kit root has `LAInteriorOwnershipHook` with category, default lease/day, purchase price, `leasable` and `purchasable`. Economy wiring is in `KOTA_DIFFS.md`. Interact key is **E**. Do not bind F7 or F9.

## Registry for other interior squads

Append your `LAInteriorKit` assets to `Core/LAInteriorRegistry.asset` **and** `Core/Resources/LAInteriorRegistry.asset` (same kit list). Do not duplicate Core types.

## Quality pass

Bank and Syndicate kits use CC0 photoscan PBR (`Gabagool/Weathered PBR`, `_Cc0Blend = 1`), practical emissive fixtures, a reflection probe, and a light-probe group. The front 3–4 m is dressed for the street view: window signage faces out, and syndicate back-of-house sits behind the partition. Each kit carries `LookSet_0..2` and a `WindowCard` with `Gabagool/LA Window Card` parallax for distant LODs. City bloom already lives on the Vegas volumes, so emissive signs pick it up without a Scripts change.

Preview renders: `Docs/Renders/bank_interior_m.jpg`, `bank_street_glass.jpg`, `syndicate_interior_m.jpg`, `syndicate_street_glass.jpg`.

## Editor

- `Tools > Gabagool > LA Interiors > Build Bank Kits`
- `Tools > Gabagool > LA Interiors > Build Syndicate Kits`
- `Tools > Gabagool > LA Interiors > Build Bank + Syndicate`
- `Tools > Gabagool > LA Interiors > Validate All`

Without a Unity license, regenerate YAML with:

```bash
python3 Assets/_Project/Interiors/LA/Tools/generate_la_interiors.py
python3 Assets/_Project/Interiors/LA/Tools/validate_la_interiors.py
```
