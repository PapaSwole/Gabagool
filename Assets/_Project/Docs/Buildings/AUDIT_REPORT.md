# Building content audit

Generated: 2027-01-02T04:18:59Z
Repo HEAD: `ad8881a1afd482508cc2a07eb37ea68927533c84`

This report is produced by `python3 tools/validate_buildings.py`. It does not open Unity.

## Inventory counts

Catalogued assets: **8439**

### By type

| Type | Count |
| --- | ---: |
| `building-catalog-data` | 11 |
| `building-material` | 227 |
| `building-mesh` | 445 |
| `building-related-prefab` | 1 |
| `building-wrapper` | 5 |
| `casino-data` | 1 |
| `casino-prop` | 1 |
| `city-bootstrap-scene` | 1 |
| `city-building-prefab` | 5237 |
| `city-cell` | 2087 |
| `city-district-scene` | 4 |
| `city-layout-data` | 31 |
| `facade-material-source` | 42 |
| `home-definition` | 13 |
| `home-prefab` | 13 |
| `interior-kit-asset` | 99 |
| `interior-kit-prefab` | 108 |
| `interior-registry` | 2 |
| `landmark-mesh-asset` | 18 |
| `landmark-prefab` | 12 |
| `legacy-block01-building` | 4 |
| `legacy-scene` | 2 |
| `rooftop-mesh` | 12 |
| `storefront-facade` | 9 |
| `storefront-part` | 10 |
| `thirdparty-building-mesh` | 44 |

### By district

| District | Count |
| --- | ---: |
| Arts District | 3283 |
| Block01-legacy | 18 |
| Downtown/Fremont | 969 |
| LA-legacy | 99 |
| Strip | 2785 |
| citywide | 1226 |
| suburbs | 59 |

### By city tag

| City | Count |
| --- | ---: |
| LA-legacy | 113 |
| Vegas | 8326 |

## Top findings

- 1296 prefab filenames exist in more than one folder (Fremont vs Vegas downtown copies are the largest set).
- 2359 building prefabs/kits have no GUID or path references.
- No broken project GUID references found in scanned YAML assets.
- 19 Unity package shader/script GUIDs are referenced (URP Lit, Volume components, and similar). Those packages are not vendored under Assets/, so they are listed separately from broken project refs.
- 3 .meta files have no matching asset or folder.
- No duplicate .meta GUIDs.
- 12 LA-legacy home/landmark prefabs are catalogued and are not placed on the Vegas map.
- The two LAInteriorRegistry.asset copies currently match.
- 205 Vegas interior assets still live under Interiors/LA or use the LA_ prefix.
- Interior kit prefixes are mixed: 126 LA_* kits and 72 LV_Sig_* kits.
- Downtown buildings exist in both City/Prefabs/Fremont (113) and City/Prefabs/Vegas (3624).
- Ring 1 sector folders are inconsistent: s01/Buildings, s02, s03, s04/Prefabs, s05/Buildings, s06, s07, s08, s09, s10

## Duplicate and near-duplicate prefabs

Same-filename prefab groups: **1296**

- `Bld_city_102762.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_102762.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_102762.prefab`
  - same filename, different content
- `Bld_city_104486.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_104486.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_104486.prefab`
  - same filename, different content
- `Bld_city_121122.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_121122.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_121122.prefab`
  - same filename, different content
- `Bld_city_121123.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_121123.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_121123.prefab`
  - same filename, different content
- `Bld_city_125299.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_125299.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_125299.prefab`
  - same filename, different content
- `Bld_city_125842.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_125842.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_125842.prefab`
  - same filename, different content
- `Bld_city_126251.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_126251.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_126251.prefab`
  - same filename, different content
- `Bld_city_135421.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_135421.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_135421.prefab`
  - same filename, different content
- `Bld_city_135925.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_135925.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_135925.prefab`
  - same filename, different content
- `Bld_city_136436.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_136436.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_136436.prefab`
  - same filename, different content
- `Bld_city_137554.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_137554.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_137554.prefab`
  - same filename, different content
- `Bld_city_156196.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_156196.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_156196.prefab`
  - same filename, different content
- `Bld_city_212957.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_212957.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s03/Bld_city_212957.prefab`
  - same filename, different content
- `Bld_city_216727.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_216727.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_216727.prefab`
  - same filename, different content
- `Bld_city_217710.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_217710.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_217710.prefab`
  - same filename, different content
- `Bld_city_26553.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_26553.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s06/Bld_city_26553.prefab`
  - same filename, different content
- `Bld_city_26669.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_26669.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_26669.prefab`
  - same filename, different content
- `Bld_city_56148.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_56148.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_56148.prefab`
  - same filename, different content
- `Bld_city_56158.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_56158.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_56158.prefab`
  - same filename, different content
- `Bld_city_60486.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_60486.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Bld_city_60486.prefab`
  - same filename, different content
- `Bld_city_61260.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_61260.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_61260.prefab`
  - same filename, different content
- `Bld_city_63197.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_63197.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_63197.prefab`
  - same filename, different content
- `Bld_city_63205.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_63205.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_63205.prefab`
  - same filename, different content
- `Bld_city_68498.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_68498.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_68498.prefab`
  - same filename, different content
- `Bld_city_68567.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_68567.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_68567.prefab`
  - same filename, different content
- `Bld_city_68786.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_68786.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_68786.prefab`
  - same filename, different content
- `Bld_city_69234.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_69234.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_69234.prefab`
  - same filename, different content
- `Bld_city_69401.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_69401.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_69401.prefab`
  - same filename, different content
- `Bld_city_71518.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_71518.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_71518.prefab`
  - same filename, different content
- `Bld_city_71606.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_71606.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_71606.prefab`
  - same filename, different content
- `Bld_city_71725.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_71725.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_71725.prefab`
  - same filename, different content
- `Bld_city_88512.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_88512.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_88512.prefab`
  - same filename, different content
- `Bld_city_88594.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_88594.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s02/Bld_city_88594.prefab`
  - same filename, different content
- `Bld_city_90313.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_90313.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_90313.prefab`
  - same filename, different content
- `Bld_city_90405.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_90405.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_90405.prefab`
  - same filename, different content
- `Bld_city_91538.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_91538.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s03/Bld_city_91538.prefab`
  - same filename, different content
- `Bld_city_92723.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_92723.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_92723.prefab`
  - same filename, different content
- `Bld_city_92769.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_92769.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_92769.prefab`
  - same filename, different content
- `Bld_city_92801.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_92801.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_92801.prefab`
  - same filename, different content
- `Bld_city_92900.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_92900.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_92900.prefab`
  - same filename, different content
- `Bld_city_93007.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93007.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_93007.prefab`
  - same filename, different content
- `Bld_city_93024.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93024.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_93024.prefab`
  - same filename, different content
- `Bld_city_93107.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93107.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s03/Bld_city_93107.prefab`
  - same filename, different content
- `Bld_city_93152.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93152.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_93152.prefab`
  - same filename, different content
- `Bld_city_93864.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93864.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_93864.prefab`
  - same filename, different content
- `Bld_city_93876.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_93876.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_93876.prefab`
  - same filename, different content
- `Bld_city_94096.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_94096.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_94096.prefab`
  - same filename, different content
- `Bld_city_94966.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_94966.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Bld_city_94966.prefab`
  - same filename, different content
- `Bld_city_94968.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_94968.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_94968.prefab`
  - same filename, different content
- `Bld_city_94972.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_94972.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_94972.prefab`
  - same filename, different content
- `Bld_city_94992.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_94992.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Bld_city_94992.prefab`
  - same filename, different content
- `Bld_city_95004.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95004.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Bld_city_95004.prefab`
  - same filename, different content
- `Bld_city_95196.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95196.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s02/Bld_city_95196.prefab`
  - same filename, different content
- `Bld_city_95295.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95295.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_95295.prefab`
  - same filename, different content
- `Bld_city_95421.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95421.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s04/Prefabs/Bld_city_95421.prefab`
  - same filename, different content
- `Bld_city_95775.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95775.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s03/Bld_city_95775.prefab`
  - same filename, different content
- `Bld_city_95801.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_95801.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s02/Bld_city_95801.prefab`
  - same filename, different content
- `Bld_city_96094.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_96094.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96094.prefab`
  - same filename, different content
- `Bld_city_96509.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_96509.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96509.prefab`
  - same filename, different content
- `Bld_city_96644.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96644.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_96644.prefab`
  - same filename, different content
- `Bld_city_96805.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96805.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_96805.prefab`
  - same filename, different content
- `Bld_city_96811.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96811.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_96811.prefab`
  - same filename, different content
- `Bld_city_96930.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_96930.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_96930.prefab`
  - same filename, different content
- `Bld_city_97051.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97051.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_97051.prefab`
  - same filename, different content
- `Bld_city_97073.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97073.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_97073.prefab`
  - same filename, different content
- `Bld_city_97084.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97084.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s10/Bld_city_97084.prefab`
  - same filename, different content
- `Bld_city_97170.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97170.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_city_97170.prefab`
  - same filename, different content
- `Bld_city_97340.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97340.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97340.prefab`
  - same filename, different content
- `Bld_city_97349.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97349.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97349.prefab`
  - same filename, different content
- `Bld_city_97438.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97438.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97438.prefab`
  - same filename, different content
- `Bld_city_97465.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97465.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97465.prefab`
  - same filename, different content
- `Bld_city_97599.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97599.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_97599.prefab`
  - same filename, different content
- `Bld_city_97646.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97646.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_97646.prefab`
  - same filename, different content
- `Bld_city_97681.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97681.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97681.prefab`
  - same filename, different content
- `Bld_city_97696.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97696.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97696.prefab`
  - same filename, different content
- `Bld_city_97767.prefab`
  - `Assets/_Project/City/Prefabs/Fremont/Bld_city_97767.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97767.prefab`
  - same filename, different content
- `Bld_city_97827.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_97827.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_97827.prefab`
  - same filename, different content
- `Bld_city_98666.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_98666.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s07/Bld_city_98666.prefab`
  - same filename, different content
- `Bld_city_98789.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_98789.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s09/Bld_city_98789.prefab`
  - same filename, different content
- `Bld_city_98866.prefab`
  - `Assets/_Project/City/Prefabs/Vegas/Bld_city_98866.prefab`
  - `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s06/Bld_city_98866.prefab`
  - same filename, different content
- … 1216 more groups listed in the JSON catalog audit payload

## Orphaned building prefabs

Prefabs/kits with no GUID or path references: **2359**

- `building-wrapper`: 5
- `city-building-prefab`: 2326
- `interior-kit-prefab`: 9
- `storefront-facade`: 9
- `storefront-part`: 10

- `Assets/_Project/Art/Prefabs/Storefront/Art_Floor_Downtown.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Floor_Shop.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Building_Small.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_DoorFrame_Metal.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_DoorFrame_Trim.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_DoorFrame_Wood.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Door_Double.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Door_Downtown.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Door_Interior.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Entrance_Concrete.prefab` (storefront-part, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_Brick.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_BrickWindow.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_BrickWindowSquare.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_KenneyCorner.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_KenneyDoor.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_KenneyWall.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_KenneyWindow.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Facade_MetalWindow.prefab` (storefront-facade, Vegas)
- `Assets/_Project/Art/Prefabs/Storefront/Art_Storefront_Window_Interior.prefab` (storefront-part, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102061.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102071.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102083.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102088.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102093.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102435.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102443.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102482.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102486.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102495.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102503.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102512.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102518.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102528.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102733.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102911.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102918.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_102932.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_103025.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_103032.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_103142.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_103152.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_104486.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_121122.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_121123.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125299.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125303.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125321.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125501.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125846.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125849.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_125863.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_126243.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_134446.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_135134.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_135493.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_135503.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_135871.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_14459.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_156196.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_156203.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_193446.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_193594.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_202983.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_203651.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_203658.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_204886.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_211493.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_211517.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_216768.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_217708.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_217710.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_26663.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_26665.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_26669.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_56148.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_56158.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_66282.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_67595.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68495.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68498.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68516.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68522.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68564.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_68567.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_71477.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_88631.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_90176.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_90299.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_90313.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_90405.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_90410.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_91805.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92182.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92199.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92237.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92723.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92769.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_92801.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93017.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93048.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93071.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93079.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93087.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93099.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93110.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93117.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93124.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93534.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93564.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93567.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93868.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93870.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_93876.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94045.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94055.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94059.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94096.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94103.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94162.prefab` (city-building-prefab, Vegas)
- `Assets/_Project/City/Prefabs/Vegas/Bld_city_94169.prefab` (city-building-prefab, Vegas)
- … 2239 more

## Broken GUID references

Project YAML refs whose GUID has no Assets .meta: **0**

- None. Building prefabs, kits, homes, landmarks, and city cells resolve against project .meta GUIDs.

Unity package shader/script GUIDs with no Assets .meta: **19** unique, **304** files/lines. These are URP/Cinemachine/package assets, not missing project files.
- `0b2db86121404754db890f4c8dfe81b2` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `172515602e62fb746b5d573b38a5fe58` e.g. `Assets/_Project/Environment/Block01_Environment.unity`
- `221518ef91623a7438a71fef23660601` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `31321ba15b8f8eb4c954353edc038b1d` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `474bcb49853aa07438625e644c072ee6` e.g. `Assets/_Project/Environment/Block01_Environment.unity`
- `5182da28fcdc1ac41a47126f0d404cf8` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `593a2fe42fa9d37498c96f9a383b6521` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `66f335fb1ffd8684294ad653bf1c7564` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `6960e84d07fb87f47956e7a81d71c4e6` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `70afe9e12c7a7ed47911bb608a23a8ff` e.g. `Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset`
- `72ece51f2901e7445ab60da3685d6b5f` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `7a5ac11cc976e418e8d13136b07e1f52` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `899c54efeace73346a0a16faa3afe726` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `933532a4fcc9baf4fa0491de14d08ed7` e.g. `Assets/_Project/Landmarks/LA/SetA/Materials/M_LA_SetA_Copper.mat`
- `97c23e3b12dc18c42a140437e53d3951` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`
- `a79441f348de89743a2939f4d699eac1` e.g. `Assets/_Project/Environment/Block01_Environment.unity`
- `d0353a89b1f911e48b9e16bdc9f2e058` e.g. `Assets/_Project/Interiors/Materials/M_Pawn_Item.mat`
- `d5a57f767e5e46a458fc5d3c628d0cbb` e.g. `Assets/_Project/Scenes/Block01_Play.unity`
- `d7fd9488000d3734a9e00ee676215985` e.g. `Assets/_Project/City/Lighting/City_DayProfile.asset`

## Missing and duplicate .meta GUIDs

Missing .meta files: **0**

Orphan .meta files (target missing): **3**
- `Assets/_Project/City/Resources/GabagoolCity.meta`
- `Assets/_Project/Interiors/LA/Core/Kits.meta`
- `Assets/_Project/Interiors/LA/Core/Materials.meta`

Duplicate GUIDs: **0**

## Naming inconsistencies

- 205 Vegas interior assets still live under Interiors/LA or use the LA_ prefix.
- Interior kit prefixes are mixed: 126 LA_* kits and 72 LV_Sig_* kits.
- Downtown buildings exist in both City/Prefabs/Fremont (113) and City/Prefabs/Vegas (3624).
- Ring 1 sector folders are inconsistent: s01/Buildings, s02, s03, s04/Prefabs, s05/Buildings, s06, s07, s08, s09, s10

## LA-legacy content not used by the Vegas map

LA-legacy catalogued assets: **113**. With no Vegas scene/home use: **107**.

- `Assets/_Project/Environment/Block01_Environment.unity` used_by=1 vegas_refs=0
- `Assets/_Project/Environment/Prefabs/Building_01.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Environment/Prefabs/Building_02.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Environment/Prefabs/Building_03.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Environment/Prefabs/Building_04.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_Craftsman_A.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_Craftsman_B.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_MidCentury_A.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_MidCentury_B.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_Spanish_A.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Homes/LA/Houses/Prefabs/Home_Spanish_B.prefab` used_by=2 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_CapitolRecords.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_CryptoComArena.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_GriffithObservatory.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_HollywoodSign.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_USBankTower.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Landmarks/LA/SetA/Prefabs/LA_WaltDisneyConcertHall.prefab` used_by=1 vegas_refs=0
- `Assets/_Project/Scenes/Block01_Play.unity` used_by=12 vegas_refs=0

## Shared registry conflicts

Registry copies identical: **True**
- `Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset` exists=True guid_refs=100 missing=0
- `Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset` exists=True guid_refs=100 missing=0
Unregistered interior kit assets: **0**

LAInteriorCategory values:
- Bank = 0
- SyndicateBackroom = 1
- Nightclub = 2
- Bar = 3
- Restaurant = 4
- Retail = 5
- Office = 6
- Warehouse = 7
- SupplyHub = 8
- Casino = 9
- Showroom = 10
- Buffet = 11
- WeddingChapel = 12
- PawnShop = 13
Vegas signature enum members present: **True**

Homes catalogs:
- `Assets/_Project/Homes/LA/la_homes_catalog.json` exists=True missing_prefabs=0
  - Catalog points at missing folder Assets/_Project/Homes/LA/SetB
- `Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json` exists=True missing_prefabs=0

## Scripts notes (read-only)

Assets/_Project/Scripts/ is owned by Kota. This audit only records mentions.

- Kota-owned Scripts still mention Block01 buildings, city boot, or LA interior names. This PR does not edit Assets/_Project/Scripts/. Diffs belong in a Kota change.
- Assets/_Project/Scripts/Networking/GabagoolNetworkController.cs: Block01_Play
- Assets/_Project/Scripts/Networking/Block01PlayMonitor.cs: Building_01, Building_02, Building_03, Building_04
- Assets/_Project/Scripts/UI/Menu/MainMenuController.cs: Block01_Play
- Assets/_Project/Scripts/Economy/CompanyEconomyManager.cs: Building_01, Building_04
- Assets/_Project/Scripts/World/VegasNightVolume.cs: Block01_Play
- Assets/_Project/Scripts/World/TimmyBillboard.cs: Building_04
- Assets/_Project/Scripts/World/TimeOfDayRuntimeInstaller.cs: Block01_Play
- Assets/_Project/Scripts/NPC/PedestrianBootstrap.cs: Block01_Play
- Assets/_Project/Scripts/NPC/CustomerVisitEvents.cs: Building_01, Building_04
- Assets/_Project/Scripts/Core/GameSettingsBootstrap.cs: Block01_Play
- Assets/_Project/Scripts/Core/CityPlayFlow.cs: Block01_Play, Vegas_R00
- Assets/_Project/Scripts/Core/GameFlow.cs: Block01_Play, Vegas_R00
- Assets/_Project/Scripts/PelicanMeals/PelicanMealsInstaller.cs: Block01_Play
- Assets/_Project/Scripts/Casino/CasinoRuntimeBootstrap.cs: Block01_Play
- Assets/_Project/Scripts/Editor/GabagoolInteriorBuilder.cs: Building_01, Building_02, Building_03, Building_04, Block01_Play
- Assets/_Project/Scripts/Editor/GabagoolPedestrianBuilder.cs: Block01_Play
- Assets/_Project/Scripts/Editor/GabagoolSceneBuilder.cs: Building_01, Building_02, Building_03, Building_04
- Assets/_Project/Scripts/Editor/GabagoolSceneBuilder.Block01.cs: Building_01, Building_02, Building_03, Building_04, Block01_Play
- Assets/_Project/Scripts/Editor/TimeOfDaySceneBuilder.cs: Block01_Play
- Assets/_Project/Scripts/Editor/RealisticFacadePreview.cs: Vegas_R00

## Open PRs that still touch building folders

- PR #81 LA landmarks Set B was closed without merge. Vegas Set B landed in PR #89 under Landmarks/Vegas/SetB.
- PR #82 interior lighting/QA is still open and writes Interiors/LA.
- PR #91 Vegas freeway network is open; keep freeway work out of a building-folder move.

## Safe fixes applied in this PR

- Added missing `.meta` for `Assets/_Project/Art/FabioPbrWeathered/library_manifest.json` (new GUID, file was untracked by Unity).
- Added missing `.meta` for `Assets/_Project/City/Materials/material_guids.json` (new GUID, file was untracked by Unity).
- Added folder/file `.meta` files for the new `Assets/_Project/Docs/Buildings/` catalog docs.
- No broken project GUID refs had a single unambiguous fix. `Block01_Play.unity` was not edited. The URP default-material GUID there is a package asset.
- Orphan `.meta` files for missing folders (`Core/Kits`, `Core/Materials`, `City/Resources/GabagoolCity`) were left in place.
