# Vegas QA visual checklist

Cloud VMs cannot open the Unity Editor with a license. After import, verify the following in Unity 6000.7.1f1 URP.

## Placement and georeference

1. Confirm world origin is Fremont `36.17005, -115.14155`, not the Strip fallback.
2. Place a test marker at the Strip `36.1147, -115.1728` and confirm it lands near `x=-2811.6`, `z=-6141.8`.
3. Open Downtown Plaza spawn and confirm Ring 0 cells still line up with existing roads.

## Clearance

4. Run **Tools > Gabagool > Validate Vegas 1:1 > Building Overlaps**.
5. Run **Tools > Gabagool > Validate Vegas 1:1 > Road Building Intersections**.
6. Walk a Strip sidewalk and confirm no building, palm, or sign sits in a lane.
7. Enter ten storefronts. The 2.4 x 2.8 m door and the 1.5 m interior clear zone must stay empty.
8. Confirm `LAStorefrontInteriorSlot` is on each new storefront door, with `+Z` pointing inside.

## Quality bar

9. LOD0 buildings must show recessed windows, frames, sills, parapets, and rooftop kitbash, not flat cubes.
10. Neighboring buildings of the same archetype must not share the same seed silhouette.
11. Hero resorts (Bellagio, Caesars, Wynn, Luxor, STRAT, Sphere) must match reference massing.
12. Materials need albedo, normal, and mask/ORM. Stucco, travertine, curtain glass, gold glass, and bronze should read as PBR, not flat color.
13. Glass needs reflection probes. Night neon needs bloom without crushing the desert dusk.
14. Day and night both need SSAO, cascaded shadows, ACES, and desert haze.

## Performance and navigation

15. Load the valley up front. Confirm LODs swap and impostors appear at distance.
16. Frame Debugger: SRP Batcher / instancing on repeated facades and dressing.
17. Bake NavMesh on sidewalks and through doorways. Pedestrians must enter shops.
18. Stats overlay: watch tris, batches, and memory with the full map loaded.

## Business ids

19. Confirm every leasable shop has a unique `businessIndex` outside `0-3` and `<= 1023`.
20. Save, reload, and confirm rival ownership still maps to the same shops.
