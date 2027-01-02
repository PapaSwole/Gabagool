# Vegas region boundaries

Draft for helpers blocked on `cursor/la-city-pipeline`.

World origin stays the existing Ring 0-2 anchor: Fremont Street, `36.17005, -115.14155`. The Strip fallback `36.1147, -115.1728` maps to world `x=-2811.556`, `z=-6141.754`. Do not re-origin the city.

Regions: `Assets/_Project/City/Data/vegas/vegas_regions.geojson`.
Config: `config/cities/vegas.json`.

| Id | Owner | Build inside |
| --- | --- | --- |
| V4 | bot-4 | South Strip, Russell to Tropicana, west to Valley View so Allegiant is included, plus the Welcome sign just south of Russell |
| V5 | bot-5 | Center Strip, Tropicana to Spring Mountain, I-15 to Paradise Road |
| V6 | bot-6 | North Strip, Spring Mountain to Charleston, so the STRAT stays with this region |
| V7 | bot-7 | Downtown north of Charleston to Lake Mead, I-15 to Maryland, plus Chinatown west of I-15 on Spring Mountain |
| V8 | bot-8 | East of Paradise Road, Russell to Lake Mead, including UNLV |
| V9 | bot-9 | West of I-15, Russell to Lake Mead, except the Chinatown pocket |
| V10 | bot-10 | South of Russell Road, including the airport and Henderson |
| V11 | bot-11 | North of Lake Mead Boulevard |
| FREEWAYS | bot-12 | Motorway network only. Not a land polygon. |

Extend existing Ring 0-2 cells. Do not regenerate them. Keep reserved landmark footprints clear.
