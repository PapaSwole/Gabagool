# Visual checklist — Vegas coordinator

Cloud VMs cannot render Unity. Verify these in the Editor. Offline kit previews are the PNGs in `Assets/_Project/City/Vegas/Coordinator/Previews/`.

## Origin and spawn

- Downtown Plaza is at about `x=-61.299`, `z=-15.005` on Fremont Street.
- Eight spawn slots, `SpawnSlot_0` through `SpawnSlot_7`, sit on walkable pavement.
- A player standing on the plaza sees Fremont frontage, not a missing cell.

## Materials

- Stucco, brick, concrete, and metal show albedo, normal, and roughness. No flat gray boxes.
- Glass reads as glass. Wynn and Mandalay Bay gold glass is reflective, not yellow paint.
- Hero surfaces hold up at about 512-1024 px/m. No stretched 256 px walls on the Strip.

## Facade kits

- Strip resort tower: curtain wall, mullions, podium, gold or bronze metal.
- Mid-century Downtown: horizontal bands, recessed windows, parapet.
- Fremont vintage: brick, canopy, sign bracket.
- Stucco strip mall: parapet, awning, recessed storefront door 2.4 x 2.8 m.
- Summerlin Mediterranean: clay tile roof, stucco, balcony.
- Industrial tilt-up: concrete panels, roof units.
- Two neighboring buildings with different seeds do not share the same window rhythm.

## Landmarks

Reserved footprints stay clear of generic buildings: STRAT, Sphere, Bellagio fountains, Paris Eiffel Tower, High Roller, Welcome sign, Luxor, NY-NY, Fremont canopy, Allegiant, Neon boneyard, Caesars frontage.

## Lighting

- Day: SSAO, soft cascaded shadows, reflection probes on glass, ACES, desert haze.
- Night: neon bloom, readable signs, no crushed blacks on the Strip.
- HDRI sky is the Poly Haven `qwantani_sunset_puresky` CC0 map or a later CC0 replacement.

## Load

- Full map loads behind the loading screen.
- No runtime cell streaming.
- LOD0 is the close hero mesh. Distant buildings use LOD1-2 or impostors.
