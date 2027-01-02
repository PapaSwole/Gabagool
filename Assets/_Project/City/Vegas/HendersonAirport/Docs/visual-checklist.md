# V10 Henderson visual checklist

Cloud VMs cannot render Unity. Verify these in the editor after the cell scenes and ownable runtime are loaded.

## Region

- [ ] V10 loads inside the coordinator polygon: Russell Road south edge, lat 36.0 south, lon -115.38 west, lon -115.02 east.
- [ ] Rings 0-2 cells are unchanged.
- [ ] No building sits in a lane or on a sidewalk walk path.
- [ ] Harry Reid Terminal 1 and Terminal 3 footprints are present and readable from the Reid approach.

## Ownables

- [ ] `VegasOwnableRuntime` spawns 224 V10 businesses and 1600 V10 homes from `vegas_ownable_registry.json`.
- [ ] The original four V10 business indices stay 7267-7270.
- [ ] Every spawned record has `BusinessProperty` and `NetworkObject`.
- [ ] Homes are buyable and rentable. Businesses are purchasable.
- [ ] Home picks use Henderson / Green Valley / Enterprise / Spring Valley neighborhoods, price tier, and seed once Set A prefabs are in the project.

## Hyper-real look

- [ ] Stucco, travertine-like marble trim, brushed concrete, worn asphalt, and gold glass use the 2K CC0 maps in `Art/CC0`, with normals and packed masks.
- [ ] LOD0 facades show recessed windows, frames, sills, parapets, and rooftop plant. No untextured boxes.
- [ ] Resort and airport hero frontage has a canopy or porte-cochere and a sign bracket clear of the 2.4 x 2.8 m door.
- [ ] Day uses the Poly Haven sunset sky. Night uses the Clarens night HDRI, with warm entrance light and neon bloom.
- [ ] Reflection probes cover glass frontage. SSAO and ACES are on.

## Previews

- `Docs/Previews/henderson_stucco_day.png`
- `Docs/Previews/resort_gold_glass_night.png`

## Quality placement

- [ ] 220 V10 businesses use LOD0 shells with a lit ground-floor room behind transparent glass.
- [ ] Upper-floor glass uses `HendersonInteriorGlass` so panes are not black voids.
- [ ] Each business door has `LAStorefrontInteriorSlot` facing into the building.
- [ ] 1600 homes are `Home_Henderson_*` / `Home_Summerlin_*` prefab instances with enterable interiors.
- [ ] Non-ownable filler buildings are not placed as plain boxes.
