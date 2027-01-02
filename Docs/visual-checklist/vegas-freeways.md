# Visual checklist: Vegas freeway network

Cloud VMs cannot render Unity. Open the project in Unity 6000.7.1f1 and verify the items below. Offline Blender previews are in `Assets/_Project/City/Vegas/Freeways/Previews/`.

## Load

- [ ] Full map loads up front. No runtime cell streaming is enabled for freeway cells.
- [ ] `Vegas_FW_Cell_*` scenes are in Build Settings and open additively with Ring 0-2.
- [ ] Freeway cells line up with existing Vegas content at the Fremont origin (`36.17005, -115.14155`).

## Geometry

- [ ] I-15, US-95 / Purple Heart Highway, I-11 (current OSM tag for the former I-515), and CC-215 / Bruce Woodbury Beltway are continuous with no missing spans.
- [ ] Spaghetti Bowl (I-15 / US-95) shows stacked decks with vertical clearance, not coplanar roads.
- [ ] I-15 / I-215 interchanges are grade-separated.
- [ ] Tropicana and Flamingo ramps meet surface streets. Ramp ends sit at street height.
- [ ] Strip pedestrian bridges (Flamingo, CityCenter, and the other OSM footbridges) clear the boulevard and have end stairs.
- [ ] Airport Connector drops into the tunnel and returns to grade at the portals.
- [ ] Jersey barriers have a battered concrete profile, not a flat card.
- [ ] Bridge decks have thickness, soffits, and piers. Nothing floats.
- [ ] Lane paint is dashed and sits just above the deck.
- [ ] No freeway mesh blocks a surface lane, sidewalk, or building door. Existing Ring 0-2 flat motorway cubes are still present until the road stage replaces them.

## Materials and light

- [ ] Decks use `M_Pbr_Asphalt_Aged` (Poly Haven worn asphalt, albedo/normal/mask).
- [ ] Barriers and piers use `M_Pbr_Concrete_Board` (Poly Haven brushed concrete).
- [ ] Rails and posts use `M_Pbr_Aluminum_Brushed`.
- [ ] Lane paint uses `M_FW_LanePaint` with albedo, normal, and mask. No untextured white strips.
- [ ] Shields use `M_FW_Shield` and the I-15 / US-95 / I-11 / CC-215 atlas.
- [ ] Desert sun shows asphalt grain, concrete pores, and metal roughness. Night lighting still reads the barriers and paint.
- [ ] LOD0 is the detailed deck. LOD1 drops markings and piers. LOD2 is the deck ribbon. Confirm LODGroup cross-fade.

## Gameplay adjacency

- [ ] Freeway helper did not place storefronts. Region helpers own doors and `LAStorefrontInteriorSlot`.
- [ ] Ramp terminal ids in `freeways_layout.json` are stable (`vegas.freeways.ramp.*`).
