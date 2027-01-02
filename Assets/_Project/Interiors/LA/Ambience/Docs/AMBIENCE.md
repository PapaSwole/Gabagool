# LA interior staff and ambient life

Fabio-LA-int-7. Cosmetic interior life for every LA business kit. Category squads keep their prefabs; this folder ships the spawn points, idle bodies, audio, animated props, and the auto-place tool.

## What ships

- `LAInteriorStaffPoint` with roles Teller, Bartender, DJ, Cook, Cashier, Clerk, Guard, Worker, Patron, plus Vegas roles Dealer, PitBoss, CageCashier, Showgirl, Performer, Officiant, PawnBroker, BuffetAttendant.
- Default configs for Casino, Showroom, Buffet, WeddingChapel, and PawnShop. Those names resolve even before int-6 appends them to `LAInteriorCategory`.
- Casino floors play the existing floor loop plus slot jingles and chip clatter.
- Runtime bootstrap finds snapped kits through `LAInteriorOwnershipHook` / `LAInteriorDoorSocket` and dresses them if they have no staff points yet.
- Bodies reuse the character catalog, faces, and wardrobe. Looks stay local and seed from the kit pose. No `NetworkObject`.
- Ambient emitters reuse the #76 clips and #63/#67 `CharacterVoice` blips.
- Ceiling fans, neon flicker, and register drawers loop on nearby interiors only. Props use CC0 PBR maps, bevelled procedural depth, LOD0-2, and GPU instancing.
- Each dressed room gets a reflection probe, a light-probe group, and one capped warm practical.
- Offline Blender previews live in `Interiors/LA/Docs/Renders/ambience_<Category>.jpg`.
- Default config per category for S / M / L.
- Editor: `Tools > Gabagool > LA Interiors > Auto-Place Staff Points` and `Build Ambience`.

## Clearance

Staff points stay out of every door's 1.5 m × 2.4 m clear zone and the 1.2 m walk path to the counter and other doors. Points have no colliders.

## Test in the editor

1. Open the project in Unity 6000.7.1f1.
2. Run `Tools > Gabagool > LA Interiors > Build Ambience`.
3. Open `Fixtures/LAInterior_AmbienceFixture_M` and confirm staff gizmos sit off the door path.
4. Select a Bank or Syndicate kit prefab and run Auto-Place if you want authored points. Runtime placement already covers kits that land later.
5. Enter Play Mode near a snapped interior and confirm idle staff, neon/fan/register motion, and interior beds.
6. Run `Tools > Gabagool > LA Interiors > Validate Ambience`.

Without a Unity license:

```bash
python3 Assets/_Project/Interiors/LA/Ambience/Tools/generate_ambience.py
python3 Assets/_Project/Interiors/LA/Ambience/Tools/validate_ambience.py
```
