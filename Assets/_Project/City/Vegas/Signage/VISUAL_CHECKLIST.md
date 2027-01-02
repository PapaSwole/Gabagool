# Vegas signage visual checklist

Cloud VMs cannot open the Unity Editor. After import, verify:

## Import

1. Let Unity import `Meshes/*.asset`, `Textures/*`, and `Prefabs/*.prefab`.
2. Confirm each prefab has LOD0, LOD1, LOD2, Impostor, and a LODGroup.
3. Confirm materials show albedo, normal, and mask maps. No untextured gray housings.
4. Confirm neon and LED materials have emission enabled and GPU instancing on.

## Placement

1. Run **Tools > Gabagool > Vegas > Build Signage Scene** or place into the open city scene.
2. Welcome gateway sits at the south Strip reservation, off the roadway.
3. Fremont blades and Downtown vintage cabinets sit above sidewalks, not in the Fremont Experience lanes.
4. Strip pylons / marquees / LED boards sit on resort frontage, not in Las Vegas Boulevard lanes.
5. Storefront fascia sits above the 2.4 × 2.8 m door. Walk a 1×2×1 m scale through a doorway.
6. Street-name blades sit on sidewalks at named-road ends. Existing Ring 0-2 dressing signs remain.

## Day / night

1. Day: painted metal, steel, bronze, concrete, and dusty stucco read as desert-weathered PBR.
2. Night: neon tubes and LED boards bloom; faces stay readable; no realtime point lights on the kit.
3. LOD swap: close = tubes, brackets, bolts; mid = cabinet; far = impostor card.

## Data

1. `vegas_sign_slots.json` has one slot per ownable enterable business.
2. `ownerName` is empty on every slot.
3. Changing a slot `ownerName` in data is enough for a later fascia label pass.
