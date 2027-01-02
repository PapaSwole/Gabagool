# Visual checklist: Vegas South Strip

Cloud VMs cannot open the Unity Editor. After import, verify the following in Unity 6000.7.1f1.

## Scene load

- Open `Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip.unity` additively with existing `Vegas_R02` cells.
- Also load every scene listed in `Assets/_Project/City/Data/vegas/south_strip/load_catalog.json`, including gap cells `Vegas_SouthStrip_Cell_-22_-77` and `Vegas_SouthStrip_Cell_-31_-68` through `-31_-70`.
- When the landmark scene is loaded, hide the older Ring 2 masses named in `hideExistingWhenLandmarksLoad` so the detailed hero mesh is the only visible resort.
- Confirm the full South Strip loads up front. No runtime cell streaming.
- Confirm no Main Camera, Directional Light, Global Volume, EventSystem, or NetworkManager in South Strip cell scenes.

## Heroes

Inspect `Assets/_Project/City/Vegas/SouthStrip/Previews/*.png` and the hero meshes:

- Luxor: black-glass pyramid, bronze mullion grid, sphinx with head/paws/plinth, sky beam, porte-cochere.
- Mandalay Bay: gold curtain-wall towers on a travertine podium, bronze mullions, columned canopy.
- Excalibur: stucco keep, battlements, colored turret roofs, gate and drawbridge.
- New York-New York: clustered tower skyline, street podium, coaster ribbon.
- MGM Grand: green glass towers, travertine podium, bronze porte-cochere, lion massing.
- Tropicana: stucco hotel slab, neon canopy, columns.
- Welcome sign: twin poles, neon face, concrete base, south of Russell on Las Vegas Blvd.
- Allegiant Stadium: bowl, roof ring, plaza west of I-15.
- T-Mobile Arena and Toshiba Plaza: arena drum, plaza deck, marquee.

## Facades, glass, and interiors

- LOD0 shows open window reveals, frames, sills, cornices, parapets, and rooftop HVAC. Glass sits behind the wall, not on top of a solid face.
- Neighboring buildings do not share the same window rhythm.
- Ground-floor glass shows a lit room: floor, ceiling, and back wall. No black void behind storefront glass.
- Upper-floor glass uses the interior cards, or `SouthStripInteriorWindow` so rooms shift with view angle.
- Every enterable storefront door has `LAStorefrontInteriorSlot`. Big Ole Robot's LA kits snap at load.
- Homes wait on MeatYourMaker `Homes/Vegas` prefabs. Do not substitute plain boxes for those interiors.
- Surfaces use CC0 PBR maps (albedo, normal, roughness/mask). No untextured gray boxes.
- Gold glass, travertine, stucco, bronze, and desert asphalt read correctly in sun and shade.
- Reflection probes pick up glass. SSAO and soft cascaded shadows are on.
- Day uses the Poly Haven HDRI sky. Night keeps neon/bloom without blowing out.

## Streets and clearance

- Existing Ring 2 roads and buildings remain. South Strip only extends gaps.
- No building, palm, sign, or landmark sits in a lane, on a sidewalk walk path, or in front of a 2.4 x 2.8 m door.
- I-15 decks stay with the freeway helper. Surface streets stitch at Tropicana, Russell, and Koval.

## Gameplay hooks

- Every storefront door has `LAStorefrontInteriorSlot` with `+Z` into the building.
- Categories used: Nightclub, Bar, Restaurant, Retail, Office, Bank, SyndicateBackroom, Warehouse, SupplyHub.
- Resort properties expose ownable slots. Only ground floor and lobby are playable.
- Stable ids stay `vegas.south_strip.*`.

## Offline previews

Hero and kit previews live in `Assets/_Project/City/Vegas/SouthStrip/Previews/`.
Representative building previews: `building_exterior.png` and `building_interior.png`.
