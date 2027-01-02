# Visual checklist — Vegas Center Strip

Cloud VMs cannot render Unity. After import in Unity 6000.7.1f1, check these in the Editor and in Play Mode. Day and night both have to read as the Strip.

## Import

1. Let Unity import `Assets/_Project/City/Vegas/CenterStrip/Meshes/*.obj` and the marble textures.
2. Confirm each building prefab has `Visual/LOD0`, `LOD1`, `LOD2` and a LODGroup with cross-fade.
3. Confirm LOD0 meshes show recessed windows, frames, sills, ledges, cornices, and a parapet. A flat box is a fail.
4. Confirm marble, stucco, curtain glass, gold glass, bronze, asphalt, and sidewalk materials show albedo, normal, and mask maps. No untextured gray surfaces.

## Streets and clearance

1. Open several cells along Las Vegas Boulevard between Tropicana and Sands / Spring Mountain.
2. Walk the lane and the sidewalk. No building, palm, or prop sits in a lane, on the sidewalk walk path, or in a doorway.
3. Door openings are 2.4 m wide and 2.8 m tall, with the opening clear.
4. I-15 decks are not rebuilt here. Surface streets meet the freeway edge without a gap or a blocked ramp.
5. Cell edges along Tropicana, Spring Mountain, Sands, Koval, and Paradise stitch to the neighboring region with no crack and no double road.

## Heroes

Check these against the real silhouette, not a generic tower:

- Bellagio curved hotel and the lake in front
- Paris and the lattice tower
- Aria / CityCenter glass
- Cosmopolitan stacked towers
- Planet Hollywood
- Caesars Palace and the Forum Shops mass
- Flamingo
- LINQ and the wheel site east of the boulevard
- Harrah's
- Mirage / Hard Rock construction site
- Sphere, east of Koval
- Park MGM at the south end

Logos are intentionally absent. Shape, height, setback, and materials should still read as the real building.

## Interiors and ownership

1. Every enterable storefront door has `LAStorefrontInteriorSlot`, forward pointing into the building.
2. Resort prefabs expose `BusinessSlot_Casino` and `BusinessSlot_HotelDesk`. Only the ground floor and lobby are meant to be walked.
3. Layout records in `Assets/_Project/City/Data/vegas/center_strip/center_strip_layout.json` carry stable ids `vegas.center_strip.*` and business indices starting at 400.

## Lighting

1. PC URP: SSAO on, soft shadows, cascades.
2. Glass uses the curtain or gold-glass material and a reflection probe in the cell.
3. Day: desert sun, readable stucco and marble, no crushed blacks.
4. Night: neon and sign emission, bloom, ACES, and haze. The street should still be readable.
5. Full map loads up front. Do not enable runtime cell streaming.

## Ring 2 overlap

Ring 2 cell scenes were left in place. Loading both Ring 2 and Center Strip cells for the same ground will double buildings. Until the loader skips Ring 2 cells inside the Center Strip polygon, preview Center Strip cells on their own.
