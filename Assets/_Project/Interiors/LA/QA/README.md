# LA interior QA (Fabio-LA-int-8)

License-free checks for every kit under `Assets/_Project/Interiors/LA`.

## Python validator

```bash
python3 Assets/_Project/Interiors/LA/QA/validate_la_interiors.py --self-test
```

Fails on:

- doorway opening other than 2.4 m x 2.8 m
- colliders or props inside the 1.5 m x 2.4 m clear zone
- missing 1.2 m walk path from each door to the counter / main room and to every other door
- missing GUID references
- `GetInstanceID()`
- F7 / F9 bindings
- Addressables or additive `LoadSceneAsync` streaming

GitHub Actions job: `.github/workflows/la-interiors-qa.yml`. No Unity license.

## Editor

- **Tools > Gabagool > LA Interiors > Run Python QA Validator**
- **Tools > Gabagool > LA Interiors > Enforce LOD Instancing Static Flags** — static batching / GI / occlusion flags, GPU instancing, LOD groups that keep the full mesh at interior camera distances.

Core also owns **Tools > Gabagool > LA Interiors > Validate All** once `LAInteriorValidator` lands.
