# Kota diffs — LA interior ownership and city load

Do **not** apply these from the interiors squad. Kota owns `Assets/_Project/Scripts/`. This file is the requested hook list.

Interact key remains **E**. Do not bind F7 or F9. Do not call `GetInstanceID()`; use `GetEntityId()` or `GetHashCode()`.

## 1. City bootstrap — share the registry

`LAStorefrontInteriorSlot` loads `Resources.Load<LAInteriorRegistry>("LAInteriorRegistry")` from `Assets/_Project/Interiors/LA/Core/Resources/`. If a player build strips unused Resources, assign the Core asset once:

```csharp
// Suggested home: city play bootstrap owned by Kota / Ricky, not Scripts from this PR.
using Gabagool.Interiors.LA;

void BindLaInteriorRegistry(LAInteriorRegistry registry)
{
    LAInteriorRegistry.Active = registry;
    LAStorefrontInteriorSlot[] slots = FindObjectsByType<LAStorefrontInteriorSlot>(FindObjectsSortMode.None);
    for (int i = 0; i < slots.Length; i++)
    {
        if (slots[i].registry == null)
            slots[i].registry = registry;
    }
}
```

Keep interiors as `Object.Instantiate` prefabs. Do not add Addressables or additive interior scenes.

## 2. Lease / purchase on E

`LAInteriorOwnershipHook` is data + events only:

- `businessId`, `category`, `leasePerDay`, `purchasePrice`
- `leasable = true`, `purchasable = true`
- `NotifyLeased(tenantCompanyId, landlordCompanyId)` fires `OnLeased`
- `NotifyPurchased(ownerCompanyId)` fires `OnPurchased`

Suggested wiring next to `BusinessInteractor` (E already buys `BusinessProperty`):

```csharp
// Pseudocode for Kota. Lives under Assets/_Project/Scripts/Economy/.
LAInteriorOwnershipHook hook = focusedInteriorHook; // ray or overlap, range = GameConfig.BusinessInteractRange
if (hook != null && Keyboard.current.eKey.wasPressedThisFrame)
{
    // Show lease vs buy using hook.leasePerDay / hook.purchasePrice.
    // On lease confirm:
    hook.NotifyLeased(companyId, landlordCompanyId);
    // Debit deposit + start daily rent = hook.leasePerDay.
    // On buy confirm:
    hook.NotifyPurchased(companyId);
    // Debit hook.purchasePrice, set deed owner, rent = 0.
}
```

Map markers: Bank kits use `$`, Syndicate backrooms use `!`.

Default prices (also stored on each kit and hook):

| Kit | Lease / day | Purchase |
| --- | --- | --- |
| Bank S / M / L | 420 / 780 / 1400 | 28000 / 62000 / 125000 |
| Syndicate S / M / L | 260 / 510 / 940 | 18000 / 41000 / 88000 |

Banks should feed First LA Bank loan eligibility (3-day profit + deed collateral). Syndicate backrooms should feed hard-loan / vig flow. Neither loop is implemented in this interiors PR.

## 3. BusinessProperty bridge

If a snapped interior sits inside an existing `BusinessProperty` volume, copy `hook.purchasePrice` into `BusinessProperty.purchasePrice` and use `hook.businessId` as the stable save key. Tenant vs landlord split stays on the economy side.

## 4. NPC doors

NavMesh bake should treat kit floors as walkable and leave the 2.4 × 2.8 openings unblocked. Door sockets are the query points for enter/exit links. Hidden syndicate doors stay closed to ambient shoppers; only players / syndicate NPCs path through `DoorSocket_Hidden`.

## 5. Fabio-LA-int-3 Vegas restaurant + retail

Restaurant and retail kit roots carry `LAInteriorOwnershipHook` with `category` `Restaurant` or `Retail`, `mapMarkers = ["B"]`, and default prices:

| Kit | Lease / day | Purchase |
| --- | --- | --- |
| Restaurant S / M / L | 160 / 310 / 540 | 72000 / 155000 / 310000 |
| Retail S / M / L | 140 / 280 / 490 | 64000 / 138000 / 275000 |

Wire E-interact lease/buy through `NotifyLeased` / `NotifyPurchased` the same way as section 2. Persist `businessId` (kit prefab name, e.g. `LA_Restaurant_Diner_S_A`). Restaurant kits expose `DoorSocket_Back` as the kitchen door; retail kits expose `DoorSocket_Back` as the stockroom door. Do not bind F7 or F9.

## 6. Fabio-LA-int-6 Vegas signature kits

New categories appended to `LAInteriorCategory`: `Casino`, `Showroom`, `Buffet`, `WeddingChapel`, `PawnShop`. Fremont-style bars use existing `Bar`.

Casino resort floors carry extra `LAInteriorOwnershipHook` children (`Slot_Bar`, `Slot_Shop`, and on L/XL `Slot_Restaurant`) so Kota can lease those inner businesses separately from the casino floor hook on the kit root.

Pawn kits expose `DoorSocket_Hidden` into the syndicate backroom. Keep that door closed to ambient shoppers.

Lease / purchase stays on E. Do not bind F7 or F9.

| Kit | Category | Marker | Notes |
| --- | --- | --- | --- |
| Casino M / L / XL | Casino | B | XL footprint 36 × 48 m; kit size stays L because Core `LAInteriorSize` has no XL |
| Showroom S / M / L | Showroom | N | L is double-height |
| Buffet S / M / L | Buffet | B | |
| Wedding chapel S / M / L | WeddingChapel | B | |
| Pawn S / M / L | PawnShop | ! | Hidden backroom door |
| Fremont bar S / M / L | Bar | N | Interior canopy neon |

## 7. Fabio-LA-int-2 — Vegas nightclub + bar

Every nightlife kit root carries `LAInteriorOwnershipHook`. Map marker `N`.

| Field | Nightclub S / M / L | Bar S / M / L |
| --- | --- | --- |
| `category` | `Nightclub` | `Bar` |
| `leasePerDay` | 220 / 410 / 860 | 140 / 260 / 490 |
| `purchasePrice` | 32000 / 68000 / 145000 | 20000 / 42000 / 90000 |
| `leasable` / `purchasable` | true / true | true / true |
| `businessId` | `LA_Nightclub_{S\|M\|L}_{Strip\|Mega}` | `LA_Bar_{S\|M\|L}_{Fremont\|Lounge\|Sports}` |

Same E-key lease/purchase path as section 2. Nightlife kits do not reference `BusinessProperty`, `CompanyEconomyManager`, or NGO types. Casino floors, showrooms, chapels, and pawn shops are out of this squad's scope.

## 8. Interior ambience staff (Fabio-LA-int-7)

Cosmetic staff and patrons spawn locally from `LAInteriorStaffPoint`. They are not `NetworkObject`s. When a company hires named employees, Kota may set `spawnBody = false` on matching non-patron points so the hired NPC replaces the cosmetic body. Register sale SFX can call `LAInteriorAmbientEmitter.PlayRegister()`. Full notes: `Interiors/LA/Ambience/Docs/KOTA_DIFFS.md`.

## Vegas valley homes — lease / purchase

Home kits use `LAInteriorCategory.Home` (appended after `PawnShop`) and map marker `H`. Each root hook has `leasable = true` (rent) and `purchasable = true`.

`LAHomeSetAOwnershipBridge` attaches the same hook to `Homes/LA` Set A and `Homes/Vegas/SetA` houses at load, copying buy price and monthly rent / 30 into `leasePerDay`. Those house doors stay on the house-library contract and are not snapped with `LAInteriorSnapper`.

Wire E-key rent/buy the same way as section 2, using `hook.category == LAInteriorCategory.Home`.

## 5. Fabio-LA-int-4 office, warehouse, and supply hubs

Office, warehouse, and supply-hub kit roots carry `LAInteriorOwnershipHook` with `leasable = true` and `purchasable = true`.

1. When the local player presses **E** on a kit root, read `LAInteriorOwnershipHook`.
2. If vacant, offer **Lease** at `leasePerDay` and **Purchase** at `purchasePrice`.
3. On confirm, call company economy and then `NotifyLeased` or `NotifyPurchased`.
4. Map `businessId` (`Vegas_Office_S_A`, `Vegas_Warehouse_M_B`, `Vegas_SupplyHub_L_A`, …) onto a stable property id for save/load.
5. Do not bind F7 or F9. Interact stays on **E**.

After lease or purchase, start the matching loop:

- Office: reception / count-room work. Variant B is a casino back-office and count room.
- Warehouse: slot-machine or resort-linen storage. Keep the 3 m forklift lane clear.
- SupplyHub: resort food or mixed linen/slot/food supply, with sorting tables, conveyor, and van bay.

Kits expose `CounterAnchor`, `DoorSocket`, and secondary sockets (`DoorSocket_Back`, `DoorSocket_Dock`, `DoorSocket_VanBay`). Core validation requires every socket `openingSize` to be 2.4 × 2.8. Warehouse roll-up docks stay visually 4 × 4.5 m; the dock socket sits at the floor-center of that opening.

Default prices:

| Kit | Lease / day | Purchase |
| --- | --- | --- |
| Office S / M / L | 180 / 420 / 900 | 85000 / 220000 / 520000 |
| Warehouse S / M / L | 220 / 480 / 1100 | 110000 / 260000 / 640000 |
| SupplyHub S / M / L | 260 / 560 / 1300 | 130000 / 310000 / 780000 |

Map markers: Office `B`, Warehouse and SupplyHub `W`.
