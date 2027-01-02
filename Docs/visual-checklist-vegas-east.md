# Visual checklist — Vegas V8 Eastside

Cloud VMs cannot render Unity. Verify these in the editor after import. Offline previews:
- `Assets/_Project/City/Vegas/Eastside/Previews/home_ranch_exterior.png`
- `Assets/_Project/City/Vegas/Eastside/Previews/home_ranch_interior.png`
- `Assets/_Project/City/Vegas/Eastside/Previews/storefront_exterior.png`
- `Assets/_Project/City/Vegas/Eastside/Previews/storefront_lobby.png`

## Frame and coverage

- World origin is Fremont Street, `36.17005, -115.14155`. Eastside cells use the same 128 m grid as Ring 0-2.
- Open `Assets/_Project/City/Vegas/Eastside/Cells/` and confirm cells stay east of Paradise Road, between Russell Road and Lake Mead Boulevard.
- Cells already built in Ring 0-2 are absent. No duplicated downtown blocks.
- UNLV, Maryland Parkway, Boulder Highway, Sunrise Manor, Sam's Town, Boulder Station, and the Hard Rock / Virgin site are inside the region.

## Buildings

- LOD0 shows recessed windows, frames, sills, cornices, parapets, and rooftop HVAC. No flat untextured boxes.
- Neighboring houses and strip malls differ by seed: stucco tint, window rhythm, awning.
- Hero resorts (Hard Fret Hotel, Sam's Gulch, Boulder Depot) have distinct massing, porte-cochere or canopy, and signage. Names are parody names.
- Real footprint size and height. Towers and resorts are playable only at the ground floor and lobby.
- Doors are 2.4 x 2.8 m. `LAStorefrontInteriorSlot` sits on the door anchor with forward pointing into the building.
- Ground-floor glass shows the lobby mesh. Upper-floor glass uses `Gabagool/Eastside Interior Window` so rooms are visible instead of black voids.
- Homes are MeatYourMaker Set A prefabs. Neighboring lots do not repeat the same prefab.

## Roads and dressing

- Surface streets meet at junctions with no overlapping slabs and no gaps at cell edges.
- Freeway decks are absent here. Ramp stubs meet the freeway helper.
- No building, palm, or parked prop sits in a lane, on the sidewalk walk path, or in front of a door.
- Palms line Maryland Parkway, Boulder Highway, and other arterials.

## Materials and light

- Walls use CC0 stucco / plaster PBR (albedo, normal, mask). Glass is reflective. Asphalt and sidewalks are textured.
- Desert sun bleaching and dust read on horizontal surfaces.
- Day: HDRI sky, soft shadows. Night: neon and window emission, bloom, no crushed blacks.
- Reflection probes on glass frontages.

## Gameplay data

- Every storefront and home has a stable `vegas.v8.*` id and a unique `businessIndex` starting at 10.
- Map keys: B, N, W, $, !, H, P.
- Resort is one property with ownable slots.

## Load

- Full Eastside loads up front behind the loading screen. Runtime cell streaming stays off.
