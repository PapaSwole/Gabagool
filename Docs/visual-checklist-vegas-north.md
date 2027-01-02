# Visual checklist — Vegas North (Ricky-bot-11)

Cloud VMs cannot render Unity. After opening the project, verify the following in the Editor.

## Region and alignment

- Open `Assets/_Project/City/Vegas/North/Cells` and confirm cells sit north of Ring 1 (`z >= 1792`) on the existing Vegas origin `36.17005, -115.14155`.
- Confirm Ring 0–2 scenes are unchanged.
- Confirm no North cell overlaps a `Vegas_R00`, `Vegas_R01`, or `Vegas_R02` cell.
- Confirm Nellis AFB interior has no district buildings. Perimeter roads outside the fence may remain.

## Buildings

- LOD0 facades show recessed windows, frames, sills, and mullions, not flat textured boxes.
- Neighboring houses do not share the same window rhythm; seeds vary the facade.
- Stucco, curtain glass, aluminum, and weathered roof materials show albedo, normal, and mask maps.
- Casino / resort masses at Texas Station and Cannery read as larger podium buildings with signage slots.
- Rooftop mechanical boxes, parapets, and stair bulkheads are visible on LOD0.
- LOD1 drops fine frames; LOD2 is a simple shell. Check a LODGroup or the three mesh children `Buildings_LOD0/1/2`.

## Streets and doors

- No building sits in a travel lane or on the sidewalk walk path.
- Storefront door anchors are 2.4 x 2.8 m clear, with `LAStorefrontInteriorSlot` facing into the building.
- Door categories match the catalog: Retail, Restaurant, Office, Nightclub, Bar, Bank, SyndicateBackroom, Warehouse, SupplyHub.
- Palms and street dressing, once the shared prop stage is applied, stay off lanes and door aprons.

## Lighting

- Day: ACES, soft cascaded shadows, SSAO, glass reflection probes.
- Night: neon/sign emission reads on casino frontage; no blown bloom.
- Desert haze volume does not hide street-level facades.

## Data

- `Assets/_Project/City/Data/vegas/north/north_catalog.json` lists stable ids `vegas.north.*`.
- Indexed properties use `businessIndex` 400–599 only.
- Every catalog home is buy-or-rent; every storefront is lease-or-buy.
