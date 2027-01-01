# City data attribution

Fremont / Downtown gray-block geometry is derived from:

- **OpenStreetMap** building footprints, roads, and tags. © OpenStreetMap contributors. Data is available under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
- **City of Las Vegas Building Footprints Landuse** (`BuildingFoot_Landuse` FeatureServer), used to enrich land-use codes when a footprint contains a building centroid.

If you redistribute a database that includes this OSM-derived layout (`Assets/_Project/City/Data/fremont_layout.json`), keep the ODbL attribution and share-alike terms for that database.

Vegas 1:1 Ring 0 (`Assets/_Project/City/Data/ring00_layout.json`) also uses:

- **OpenStreetMap** buildings, roads, sidewalks, crossings, signals, stops, and bus stops via Overpass. © OpenStreetMap contributors, ODbL.
- **City of Las Vegas Building Footprints Landuse** and **Downtown Building Heights** (`STORIES` / `HEIGHT` in feet).
- **Microsoft Global ML Building Footprints** as a gap filler. Current Microsoft releases are CDLA Permissive 2.0; earlier OSM wiki catalogs listed ODbL. Keep this notice with the derived layout.

Named landmarks in the layout use parody names only. Real casino names and logos are not used. Street name signs keep real OSM street names.
