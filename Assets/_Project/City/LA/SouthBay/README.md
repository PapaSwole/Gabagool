# R7 South Bay

Region builder for Culver City, Marina del Rey, Playa Vista, Inglewood, LAX, and El Segundo.

Shared pipeline, `la.json`, and `la_regions.geojson` belong to the LA coordinator. This folder only holds R7 fetch, extract, layout, and validation hooks.

Cache (gitignored): `Tools/CityPipeline/.cache/la/r7_southbay/`.

Freeway decks and ramps belong to the freeways helper. This region builds surface streets and meets those ramps.
