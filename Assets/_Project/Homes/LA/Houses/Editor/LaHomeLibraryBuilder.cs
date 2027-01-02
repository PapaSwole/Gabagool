#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Homes.LA.Editor
{
    public static class LaHomeLibraryBuilder
    {
        public const string CatalogPath = "Assets/_Project/Homes/LA/la_homes_catalog.json";

        struct Spec
        {
            public string id;
            public string displayName;
            public LaHomeStyle style;
            public int variant;
            public int beds;
            public int baths;
            public int stories;
            public float sqm;
            public int buy;
            public int rent;
            public string[] neighborhoods;
        }

        [MenuItem("Tools/Gabagool/LA Homes/Build House Library")]
        public static void BuildMenu()
        {
            Build();
        }

        public static void Build()
        {
            LaHomePrefabFactory.EnsureFolder(LaHomePrefabFactory.DefFolder);
            Material[] mats = LaHomePrefabFactory.LoadOrCreateMaterials();
            Spec[] specs = Specs();
            var reports = new List<string>();

            for (int i = 0; i < specs.Length; i++)
            {
                Spec spec = specs[i];
                LaHomeMeshBuilder.BuiltMeshes built = LaHomeMeshBuilder.Build(spec.style, spec.variant);
                LaHomeDefinition def = LoadOrCreateDefinition(spec, built);
                LaHomePrefabFactory.BuildPrefab(spec.id, built, mats, def);
                def.lod0Triangles = built.lod0Tris;
                def.lod1Triangles = built.lod1Tris;
                def.lod2Triangles = built.lod2Tris;
                def.interiorTriangles = built.interiorTris;
                def.lotFootprint.widthMeters = built.lotSize.x;
                def.lotFootprint.depthMeters = built.lotSize.y;
                EditorUtility.SetDirty(def);
                reports.Add(spec.id + " LOD0/1/2/int " + built.lod0Tris + "/" + built.lod1Tris + "/" + built.lod2Tris + "/" + built.interiorTris);
            }

            WriteCatalog(specs);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LaHomeLibraryBuilder] Built " + specs.Length + " house prefabs.\n" + string.Join("\n", reports));
        }

        static Spec[] Specs()
        {
            return new[]
            {
                S("Home_Spanish_A", "Casa Adobe", LaHomeStyle.SpanishColonialRevival, 0, 2, 1, 1, 112f, 24000, 420,
                    "boyle_heights", "view_park_baldwin", "studio_city_valley", "eagle_rock_atwater", "mar_vista_palms"),
                S("Home_Spanish_B", "Casa Patio", LaHomeStyle.SpanishColonialRevival, 1, 3, 2, 2, 168f, 36000, 580,
                    "boyle_heights", "view_park_baldwin", "studio_city_valley", "eagle_rock_atwater", "bel_air_estates"),
                S("Home_Craftsman_A", "Echo Court Bungalow", LaHomeStyle.CraftsmanBungalow, 0, 2, 1, 1, 96f, 22000, 390,
                    "echo_park", "eagle_rock_atwater", "mar_vista_palms", "mid_city", "inglewood_south_bay"),
                S("Home_Craftsman_B", "Highland Craftsman", LaHomeStyle.CraftsmanBungalow, 1, 3, 2, 1, 128f, 31000, 510,
                    "echo_park", "eagle_rock_atwater", "mar_vista_palms", "mid_city", "inglewood_south_bay"),
                S("Home_MidCentury_A", "Canyon Post-and-Beam", LaHomeStyle.MidCenturyModern, 0, 2, 2, 1, 122f, 42000, 640,
                    "hollywood_hills", "pacific_palisades", "studio_city_valley", "santa_monica_homes", "view_park_baldwin"),
                S("Home_MidCentury_B", "Palms L-Plan", LaHomeStyle.MidCenturyModern, 1, 3, 2, 1, 168f, 54000, 780,
                    "hollywood_hills", "pacific_palisades", "studio_city_valley", "santa_monica_homes", "mar_vista_palms")
            };
        }

        static Spec S(string id, string name, LaHomeStyle style, int variant, int beds, int baths, int stories,
            float sqm, int buy, int rent, params string[] neighborhoods)
        {
            return new Spec
            {
                id = id,
                displayName = name,
                style = style,
                variant = variant,
                beds = beds,
                baths = baths,
                stories = stories,
                sqm = sqm,
                buy = buy,
                rent = rent,
                neighborhoods = neighborhoods
            };
        }

        static LaHomeDefinition LoadOrCreateDefinition(Spec spec, LaHomeMeshBuilder.BuiltMeshes built)
        {
            string path = LaHomePrefabFactory.DefFolder + "/" + spec.id + ".asset";
            LaHomeDefinition def = AssetDatabase.LoadAssetAtPath<LaHomeDefinition>(path);
            if (def == null)
            {
                def = ScriptableObject.CreateInstance<LaHomeDefinition>();
                AssetDatabase.CreateAsset(def, path);
            }

            def.homeId = spec.id;
            def.displayName = spec.displayName;
            def.style = spec.style;
            def.kind = LaHomeKind.SingleFamily;
            def.variantIndex = spec.variant;
            def.bedrooms = spec.beds;
            def.bathrooms = spec.baths;
            def.stories = spec.stories;
            def.unitCount = 1;
            def.squareMeters = spec.sqm;
            def.ceilingHeightMeters = LaHomeIds.TypicalCeilingMeters;
            def.doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
            def.suggestedBuyPrice = spec.buy;
            def.suggestedMonthlyRent = spec.rent;
            def.neighborhoods = spec.neighborhoods;
            def.canBuy = true;
            def.canRent = true;
            def.lotFootprint = new LaHomeLotFootprint
            {
                widthMeters = built.lotSize.x,
                depthMeters = built.lotSize.y
            };
            def.rentTiers = BuildTiers(spec);
            def.lod0Triangles = built.lod0Tris;
            def.lod1Triangles = built.lod1Tris;
            def.lod2Triangles = built.lod2Tris;
            def.interiorTriangles = built.interiorTris;
            EditorUtility.SetDirty(def);
            return def;
        }

        static LaHomeRentTier[] BuildTiers(Spec spec)
        {
            var tiers = new LaHomeRentTier[spec.neighborhoods.Length];
            for (int i = 0; i < spec.neighborhoods.Length; i++)
            {
                string id = spec.neighborhoods[i];
                float mul = NeighborhoodMultiplier(id);
                tiers[i] = new LaHomeRentTier
                {
                    neighborhoodId = id,
                    displayName = NeighborhoodName(id),
                    monthlyRent = Mathf.RoundToInt(spec.rent * mul),
                    suggestedBuyPrice = Mathf.RoundToInt(spec.buy * mul)
                };
            }

            return tiers;
        }

        static float NeighborhoodMultiplier(string id)
        {
            switch (id)
            {
                case "bel_air_estates": return 2.4f;
                case "pacific_palisades": return 2.1f;
                case "hollywood_hills": return 1.9f;
                case "santa_monica_homes": return 1.7f;
                case "studio_city_valley": return 1.15f;
                case "echo_park": return 1.2f;
                case "mar_vista_palms": return 1.25f;
                case "mid_city": return 1.05f;
                case "view_park_baldwin": return 1.1f;
                case "eagle_rock_atwater": return 1.0f;
                case "inglewood_south_bay": return 0.9f;
                case "boyle_heights": return 0.85f;
                default: return 1f;
            }
        }

        static string NeighborhoodName(string id)
        {
            switch (id)
            {
                case "bel_air_estates": return "Bel Air Estates";
                case "pacific_palisades": return "Pacific Palisades";
                case "hollywood_hills": return "Hollywood Hills";
                case "santa_monica_homes": return "Santa Monica Homes";
                case "studio_city_valley": return "Studio City / Valley";
                case "echo_park": return "Echo Park";
                case "mar_vista_palms": return "Mar Vista / Palms";
                case "mid_city": return "Mid-City";
                case "view_park_baldwin": return "View Park / Baldwin";
                case "eagle_rock_atwater": return "Eagle Rock / Atwater";
                case "inglewood_south_bay": return "Inglewood / South Bay";
                case "boyle_heights": return "Boyle Heights";
                default: return id;
            }
        }

        static void WriteCatalog(Spec[] specs)
        {
            var sb = new StringBuilder();
            sb.AppendLine("{");
            sb.AppendLine("  \"id\": \"la_homes_set_a\",");
            sb.AppendLine("  \"displayName\": \"Los Angeles Tycoon Homes — Set A houses\",");
            sb.AppendLine("  \"owner\": \"MeatYourMaker\",");
            sb.AppendLine("  \"units\": \"meters\",");
            sb.AppendLine("  \"axes\": \"+X east, +Y up, +Z north\",");
            sb.AppendLine("  \"pivot\": \"lot center at ground Y=0; front door on local -Z\",");
            sb.AppendLine("  \"georeferenceHint\": {");
            sb.AppendLine("    \"anchorName\": \"Downtown LA\",");
            sb.AppendLine("    \"lat\": 34.0483,");
            sb.AppendLine("    \"lon\": -118.2517,");
            sb.AppendLine("    \"note\": \"Match coordinator la.json when cursor/la-city-pipeline lands. This catalog is self-describing until then.\"");
            sb.AppendLine("  },");
            sb.AppendLine("  \"placement\": {");
            sb.AppendLine("    \"prefabRoot\": \"Assets/_Project/Homes/LA/Houses/Prefabs\",");
            sb.AppendLine("    \"definitionRoot\": \"Assets/_Project/Homes/LA/Houses/Definitions\",");
            sb.AppendLine("    \"entryMarker\": \"Entry_FrontDoor / LaHomeEntryMarker, outward = local +Z of marker (house local -Z)\",");
            sb.AppendLine("    \"lotFootprint\": \"LotFootprint / LaHomeLotMarker widthMeters x depthMeters\",");
            sb.AppendLine("    \"dataComponent\": \"LaHomeInstance\",");
            sb.AppendLine("    \"interiorCulling\": \"LaHomeInteriorCuller + LaHomeInteriorCullDirector; interiors start disabled\"");
            sb.AppendLine("  },");
            sb.AppendLine("  \"setB\": {");
            sb.AppendLine("    \"ownerFolder\": \"Assets/_Project/Homes/LA/SetB\",");
            sb.AppendLine("    \"styles\": [\"hollywood_hills_estate\", \"westside_condo\", \"koreatown_apartment\"],");
            sb.AppendLine("    \"note\": \"Set B is owned by another helper. This catalog covers set A houses only.\"");
            sb.AppendLine("  },");
            sb.AppendLine("  \"styles\": {");
            sb.AppendLine("    \"spanish_colonial_revival\": { \"displayName\": \"Spanish Colonial Revival\", \"kind\": \"single_family\", \"prefabs\": [\"Home_Spanish_A\", \"Home_Spanish_B\"] },");
            sb.AppendLine("    \"craftsman_bungalow\": { \"displayName\": \"Craftsman bungalow\", \"kind\": \"single_family\", \"prefabs\": [\"Home_Craftsman_A\", \"Home_Craftsman_B\"] },");
            sb.AppendLine("    \"mid_century_modern\": { \"displayName\": \"Mid-century modern\", \"kind\": \"single_family\", \"prefabs\": [\"Home_MidCentury_A\", \"Home_MidCentury_B\"] }");
            sb.AppendLine("  },");
            sb.AppendLine("  \"neighborhoods\": {");
            WriteNeighborhood(sb, "hollywood_hills", "Hollywood Hills", "Buy/Rent Hillside Homes", new[] { "mid_century_modern" }, true);
            WriteNeighborhood(sb, "bel_air_estates", "Bel Air Estates", "Buy/Rent Luxury Mansions", new[] { "spanish_colonial_revival" }, true);
            WriteNeighborhood(sb, "studio_city_valley", "Studio City / Valley", "Buy/Rent Suburban Homes", new[] { "spanish_colonial_revival", "mid_century_modern" }, true);
            WriteNeighborhood(sb, "eagle_rock_atwater", "Eagle Rock / Atwater", "Buy/Rent Neighborhood Homes", new[] { "craftsman_bungalow", "spanish_colonial_revival" }, true);
            WriteNeighborhood(sb, "echo_park", "Echo Park", "Buy/Rent Craftsman Homes", new[] { "craftsman_bungalow" }, true);
            WriteNeighborhood(sb, "pacific_palisades", "Pacific Palisades", "Buy/Rent Coastal Villas", new[] { "mid_century_modern" }, true);
            WriteNeighborhood(sb, "santa_monica_homes", "Santa Monica Homes", "Buy/Rent Beach Houses & Condos", new[] { "mid_century_modern" }, true);
            WriteNeighborhood(sb, "mar_vista_palms", "Mar Vista / Palms", "Buy/Rent Houses & Duplexes", new[] { "craftsman_bungalow", "spanish_colonial_revival", "mid_century_modern" }, true);
            WriteNeighborhood(sb, "mid_city", "Mid-City", "Buy/Rent Apartments & Bungalows", new[] { "craftsman_bungalow" }, true);
            WriteNeighborhood(sb, "boyle_heights", "Boyle Heights", "Buy/Rent Family Homes", new[] { "spanish_colonial_revival" }, true);
            WriteNeighborhood(sb, "view_park_baldwin", "View Park / Baldwin", "Buy/Rent Suburban Homes", new[] { "spanish_colonial_revival", "mid_century_modern" }, true);
            WriteNeighborhood(sb, "inglewood_south_bay", "Inglewood / South Bay", "Buy/Rent Homes & Townhomes", new[] { "craftsman_bungalow" }, false);
            sb.AppendLine("  },");
            sb.AppendLine("  \"mapPins\": [");
            sb.AppendLine("    { \"id\": \"hollywood_hills\", \"key\": \"H\", \"label\": \"HOLLYWOOD HILLS\", \"approxPx\": [2480, 980] },");
            sb.AppendLine("    { \"id\": \"bel_air_estates\", \"key\": \"H\", \"label\": \"BEL AIR ESTATES\", \"approxPx\": [1180, 980] },");
            sb.AppendLine("    { \"id\": \"studio_city_valley\", \"key\": \"H\", \"label\": \"STUDIO CITY / VALLEY\", \"approxPx\": [2140, 430] },");
            sb.AppendLine("    { \"id\": \"eagle_rock_atwater\", \"key\": \"H\", \"label\": \"EAGLE ROCK / ATWATER\", \"approxPx\": [3920, 980] },");
            sb.AppendLine("    { \"id\": \"echo_park\", \"key\": \"H\", \"label\": \"ECHO PARK\", \"approxPx\": [3280, 1360] },");
            sb.AppendLine("    { \"id\": \"pacific_palisades\", \"key\": \"H\", \"label\": \"PACIFIC PALISADES\", \"approxPx\": [620, 1480] },");
            sb.AppendLine("    { \"id\": \"santa_monica_homes\", \"key\": \"H\", \"label\": \"SANTA MONICA HOMES\", \"approxPx\": [980, 1680] },");
            sb.AppendLine("    { \"id\": \"mar_vista_palms\", \"key\": \"H\", \"label\": \"MAR VISTA / PALMS\", \"approxPx\": [1280, 1980] },");
            sb.AppendLine("    { \"id\": \"mid_city\", \"key\": \"H\", \"label\": \"MID-CITY\", \"approxPx\": [2140, 1760] },");
            sb.AppendLine("    { \"id\": \"boyle_heights\", \"key\": \"H\", \"label\": \"BOYLE HEIGHTS\", \"approxPx\": [3920, 1760] },");
            sb.AppendLine("    { \"id\": \"view_park_baldwin\", \"key\": \"H\", \"label\": \"VIEW PARK / BALDWIN\", \"approxPx\": [2140, 2360] },");
            sb.AppendLine("    { \"id\": \"inglewood_south_bay\", \"key\": \"H\", \"label\": \"INGLEWOOD / SOUTH BAY\", \"approxPx\": [2280, 2680] }");
            sb.AppendLine("  ],");
            sb.AppendLine("  \"prefabs\": [");
            for (int i = 0; i < specs.Length; i++)
            {
                Spec spec = specs[i];
                string defPath = LaHomePrefabFactory.DefFolder + "/" + spec.id + ".asset";
                LaHomeDefinition def = AssetDatabase.LoadAssetAtPath<LaHomeDefinition>(defPath);
                int l0 = def != null ? def.lod0Triangles : 0;
                int l1 = def != null ? def.lod1Triangles : 0;
                int l2 = def != null ? def.lod2Triangles : 0;
                int interior = def != null ? def.interiorTriangles : 0;
                sb.Append("    {");
                sb.Append(" \"id\": \"" + spec.id + "\",");
                sb.Append(" \"displayName\": \"" + spec.displayName + "\",");
                sb.Append(" \"style\": \"" + StyleId(spec.style) + "\",");
                sb.Append(" \"variant\": " + spec.variant + ",");
                sb.Append(" \"prefab\": \"Assets/_Project/Homes/LA/Houses/Prefabs/" + spec.id + ".prefab\",");
                sb.Append(" \"definition\": \"" + defPath + "\",");
                sb.Append(" \"bedrooms\": " + spec.beds + ",");
                sb.Append(" \"bathrooms\": " + spec.baths + ",");
                sb.Append(" \"stories\": " + spec.stories + ",");
                sb.Append(" \"sqm\": " + spec.sqm.ToString("0") + ",");
                sb.Append(" \"suggestedBuyPrice\": " + spec.buy + ",");
                sb.Append(" \"suggestedMonthlyRent\": " + spec.rent + ",");
                sb.Append(" \"canBuy\": true, \"canRent\": true,");
                sb.Append(" \"lodTriangles\": { \"lod0\": " + l0 + ", \"lod1\": " + l1 + ", \"lod2\": " + l2 + ", \"interior\": " + interior + " },");
                sb.Append(" \"neighborhoods\": [");
                for (int n = 0; n < spec.neighborhoods.Length; n++)
                {
                    if (n > 0) sb.Append(", ");
                    sb.Append("\"" + spec.neighborhoods[n] + "\"");
                }
                sb.Append("] }");
                sb.AppendLine(i + 1 < specs.Length ? "," : "");
            }

            sb.AppendLine("  ]");
            sb.AppendLine("}");
            File.WriteAllText(CatalogPath, sb.ToString());
        }

        static void WriteNeighborhood(StringBuilder sb, string id, string name, string pin, string[] styles, bool comma)
        {
            sb.Append("    \"" + id + "\": { \"displayName\": \"" + name + "\", \"mapPin\": \"" + pin + "\", \"setAStyles\": [");
            for (int i = 0; i < styles.Length; i++)
            {
                if (i > 0) sb.Append(", ");
                sb.Append("\"" + styles[i] + "\"");
            }

            sb.Append("] }");
            sb.AppendLine(comma ? "," : "");
        }

        static string StyleId(LaHomeStyle style)
        {
            switch (style)
            {
                case LaHomeStyle.SpanishColonialRevival: return "spanish_colonial_revival";
                case LaHomeStyle.CraftsmanBungalow: return "craftsman_bungalow";
                default: return "mid_century_modern";
            }
        }
    }
}
#endif
