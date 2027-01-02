# LA R4 — Boyle Heights / East LA / Industrial Corridor / Vernon

Region builder for Ricky-bot-7. Shared LA pipeline, georeference, and region polygons are owned by the LA coordinator.

- Data: `Assets/_Project/City/Data/la/r4_eastla/`
- Scenes: `Assets/_Project/City/LA/EastLA/`
- Rebuild: `python3 Assets/_Project/City/LA/EastLA/pipeline/rebuild_r4.py`
- Validate: `python3 Assets/_Project/City/LA/EastLA/pipeline/validate_r4.py`

Anchor matches the coordinator contract: Downtown LA `34.0483, -118.2517`, +X east, +Z north, 1 unit = 1 m, 128 m cells.

Every storefront is leasable or purchasable. Every home can be bought or rented. Building categories are data only.

Freeway decks and ramps are owned by the freeway helper. This region builds surface streets and river-bridge approaches.

Full map loads up front. No runtime streaming is added here.
