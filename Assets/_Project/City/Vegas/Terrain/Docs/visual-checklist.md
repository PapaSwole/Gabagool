# Vegas terrain visual checklist

Cloud VMs cannot render Unity. After the Editor imports this folder, verify:

## Scene and load

1. Add `Assets/_Project/City/Vegas/Terrain/Scenes/Vegas_Terrain.unity` to Build Settings.
2. Open the scene additively with Ring 0. Confirm the valley floor sits on the existing Downtown / Strip ground with no gap and no floating roads.
3. Confirm Rings 0-2 content stays at Y = 0. The flatten AABB is `x [-4600, 2500]`, `z [-11150, 2700]`.
4. Confirm the full terrain scene loads up front. Do not enable cell streaming for this layer.

## Height and placement

5. At Fremont origin, `VegasTerrainHeightSampler.SampleHeight(0, 0)` is ~0.
6. Walk a road in Ring 0 and Ring 2. Pavement should meet terrain within a few centimeters.
7. Outside the flatten blend, the Strip and airport should follow the real valley slope.
8. Washes (Flamingo, Tropicana, Duck Creek, Las Vegas Wash) read as shallow gravel channels, not walls across lanes.

## Materials and lighting

9. Desert, gravel, lawn, wash, caliche, Red Rock, and mountain materials show albedo, normal, mask, occlusion, and height. No untextured gray.
10. Close-up ground texel density is about 1024 px/m (2K maps tiled every 2 m).
11. Day sky is the Syferfontein clear HDRI. Night sky is Dikhololo Night. Desert haze is linear fog, warm tan by day.
12. LOD0 is used near the camera, LOD1/LOD2 farther out, and mountain impostors appear at long range.
13. Red Rock reads as warm sandstone. Spring Mountains read as darker rock with a high Charleston silhouette.
14. Sunrise Mountain and Frenchman Mountain close the east horizon.

## Collision and clearance

15. Terrain MeshColliders exist on LOD0 tiles only.
16. Nothing from this layer sits in lanes, sidewalks, or 2.4 x 2.8 m doorways.
17. Backdrop meshes have no colliders.

## Offline previews

See `Assets/_Project/City/Vegas/Terrain/Previews/` for Blender stills of the valley, Red Rock, and night haze.
