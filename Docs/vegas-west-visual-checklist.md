# Vegas West visual checklist

Cloud VMs cannot render Unity. Verify these in the Editor after import. Offline Blender previews live in `Assets/_Project/City/Vegas/West/Previews/`.

## Materials
- [ ] Stucco, travertine, clay tile, glass, bronze/metal, asphalt, and concrete all show albedo + normal + mask. No flat untextured surfaces.
- [ ] Texel density on hero walls reads about 512-1024 px/m at street distance.
- [ ] Glass uses reflection probes. Gold/bronze glass on the Red Rock hero reads warm, not flat gray.
- [ ] Desert dust and sun bleaching are visible on south and west faces.

## Geometry
- [ ] Summerlin homes have recessed windows, sills, frames, parapets or clay-tile roofs, and rooftop plant on larger roofs.
- [ ] Neighboring houses are not identical; window skips and roof color vary by seed.
- [ ] Storefronts have recessed entries, awnings, and 2.4 x 2.8 m doors with a clear 1.5 m interior zone.
- [ ] Red Rock hero matches the public massing: low casino podium, ~60 m / 17-story tower, second ~20-story tower, porte-cochere with columns.
- [ ] Building silhouettes follow the real footprints, not a single box size.
- [ ] Palms sit on the sidewalk side of arterials, not in a travel lane.

## Lighting
- [ ] URP SSAO on, cascaded soft shadows, ACES tonemap, bloom for signage, desert haze.
- [ ] Day and night both readable. HDRI sky from the CC0 pack.
- [ ] Each west cell root has a LODGroup: LOD0, LOD1, LOD2, then the impostor. Full map loads with no streaming.
- [ ] Each cell has a `GlassProbe` reflection probe covering the 128 m cell.
- [ ] West materials in `Assets/_Project/City/Vegas/West/Materials/` show albedo, normal, and mask on stucco, plaster, travertine, tile, concrete, metal, asphalt, and sidewalk.

## Gameplay data
- [ ] Every storefront door anchor has `LAStorefrontInteriorSlot`, forward pointing into the building.
- [ ] Homes are buy or rent. Storefronts are lease or deed.
- [ ] Stable ids `vegas.west.*`. Rings 0-2 unchanged.
- [ ] No building in a lane, no blocked door, no building-building overlap.
