# Vegas parking visual checklist

Cloud VMs cannot render Unity. After the Editor imports this folder, verify:

## Import

1. Open `Assets/_Project/City/Vegas/Parking/Scenes/Vegas_Parking.unity` additively from `City_Bootstrap`.
2. Confirm OBJ meshes import at 1 unit = 1 m, Y-up, with LOD0/1/2 on garage and kit prefabs.
3. Confirm materials use `Gabagool/Weathered PBR`, GPU instancing on, and CC0 albedo/normal/mask maps. No untextured gray surfaces.
4. Confirm reflection probes pick up garage metal rails and canopy bronze.

## Placement

5. Lots sit on OSM parking polygons. No lot asphalt covers a public lane or sidewalk crossing.
6. Garage shells match OSM `building=parking` / `parking=multi-storey` footprints. Ground floor is open and walkable. Upper floors are not walkable.
7. Porte-cocheres sit on resort/hotel arrival edges, inside the lot, with columns, canopy thickness, and lit coffers.
8. Taxi lanes read yellow; rideshare lanes read blue. Neither lane crosses a travel lane or a doorway.
9. Stall stripes, wheel-stop scale, and aisle gaps look like a real Vegas lot, including faded desert paint.

## Look

10. Day: asphalt reads worn desert pavement, concrete shows formwork, stucco parapets pick up sun bleach.
11. Night: canopy lamps and garage soffits read as lit; neon from nearby resorts reflects on metal.
12. LOD0 holds up at street level. LOD1/LOD2 and impostors take over with distance. No popping that hides a blocked lane.

## Clearance

13. Walk a 1×2×1 m capsule through a garage ground floor and a porte-cochere. Nothing blocks the drive aisle or pedestrian path.
14. Run `Tools > Gabagool > Vegas > Parking > Validate Clearance`.
15. Run the city overlap validator (`Tools/CityPipeline/vegas/validate_overlaps.py`) and road-building validator.

## Offline previews

Compare `Previews/parking_kits_day.png` and `Previews/parking_kits_night.png` with the Editor view of the same kits.
