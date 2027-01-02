# Fabio-LA-int-4 — LA office + warehouse / supply interiors

Modular enterable kits that snap into city storefronts through the LA interior Core API.

## Kits

| Category | Sizes | Variants | Markers |
| --- | --- | --- | --- |
| Office | S 6x8, M 10x14, L 16x24 | A corporate, B creative | B |
| Warehouse | S 6x8, M 10x14, L 16x24 | A concrete, B brick | W |
| SupplyHub | S 6x8, M 10x14, L 16x24 | A concrete, B brick | W |

Office L has a loft reached by stairs with a clear path. Warehouse and supply L have a mezzanine. Warehouse ceilings are 4.8 m (L 6.2 m) so the 4 x 4.5 m roll-up dock fits. Office ceilings stay 3.6 m, with double-height lobby on L.

## Build

Unity Editor:

- **Tools > Gabagool > LA Interiors > Build Office**
- **Tools > Gabagool > LA Interiors > Build Warehouse**
- **Tools > Gabagool > LA Interiors > Validate All** (Core)

No-license / CI:

```bash
python3 Assets/_Project/Interiors/LA/Tools/generate_office_warehouse.py
python3 Assets/_Project/Interiors/LA/Tools/validate_office_warehouse.py
```

## Test in the Editor

1. Wait until `Assets/_Project/Interiors/LA/Core` is on the branch.
2. Run **Build Office** and **Build Warehouse**.
3. Open a prefab, confirm `DoorSocket` sits at the floor-center of the 2.4 x 2.8 m opening with +Z into the room.
4. Confirm the 1.5 x 2.4 m clear zone inside every door is empty of colliders.
5. Walk the 1.2 m path from the main door to reception / the back door / the dock.
6. In warehouse kits, confirm the painted 3 m forklift lane is empty and the dock socket is 4 x 4.5 m.
7. Confirm the kit root has `LAInteriorOwnershipHook` and the kit asset is listed on `LAInteriorRegistry`.
