# Vegas freeway helper (Ricky-bot-12)

Builds grade-separated freeway decks for the Las Vegas valley from cached OSM.

```bash
python3 Tools/CityPipeline/vegas_freeways/build_freeways.py
python3 Tools/CityPipeline/vegas_freeways/clip_landmark_footprints.py
python3 Tools/CityPipeline/vegas_freeways/validate_freeways.py
```

Outputs:

- `Assets/_Project/City/Vegas/Freeways/` cell scenes and meshes
- `Assets/_Project/City/Data/vegas/freeways/freeways_layout.json`

Ramp terminals in the layout are the stitch points for surface-street helpers.
Existing Ring 0-2 scenes are not regenerated.
