# Fabio-LA-int-4 — Vegas office + warehouse / supply interiors

Modular enterable kits that snap into storefronts through the interior Core API. The folder and Core types stay under `Assets/_Project/Interiors/LA`.

## Kits

| Category | Sizes | Variants | Markers |
| --- | --- | --- | --- |
| Office | S 6x8, M 10x14, L 16x24 | A Strip corporate, B casino back-office / count room | B |
| Warehouse | S 6x8, M 10x14, L 16x24 | A slot-machine warehouse, B resort linen warehouse | W |
| SupplyHub | S 6x8, M 10x14, L 16x24 | A resort food supply, B mixed linen / slot / food | W |

Office L has a loft reached by stairs with a clear path. Warehouse and supply L have a mezzanine. Warehouse ceilings are 4.8 m (L 6.2 m) so the visual 4 x 4.5 m roll-up dock fits. Core validation requires every door socket `openingSize` to be 2.4 x 2.8; the dock socket sits at the floor-center of the larger visual opening.

## Build

Unity Editor:

- **Tools > Gabagool > LA Interiors > Build Office**
- **Tools > Gabagool > LA Interiors > Build Warehouse**
- **Tools > Gabagool > LA Interiors > Validate All**

Without a Unity license:

```bash
python3 Assets/_Project/Interiors/LA/Tools/generate_office_warehouse.py
python3 Assets/_Project/Interiors/LA/Tools/validate_office_warehouse.py
```

## Test in the Editor

1. Run **Build Office** and **Build Warehouse**, or use the committed prefabs.
2. Open a prefab and confirm `DoorSocket` sits at the floor-center of the 2.4 x 2.8 m opening with +Z into the room.
3. Confirm the 1.5 x 2.4 m clear zone inside every door is empty of blocking colliders.
4. Confirm `CounterAnchor` and every secondary socket have a clear line from the main door.
5. In warehouse kits, confirm the painted 3 m forklift lane is empty.
6. Confirm the kit root has `LAInteriorOwnershipHook` and the kit asset is listed on both registry assets.
7. Press **E** only after Kota wires the ownership hook. Do not bind F7 or F9.
