using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    public static class LaSetBBuilder
    {
        public const string ManifestPath = LaSetBAssets.Root + "/la_landmarks_setB.json";

        [MenuItem("Tools/Gabagool/Landmarks/Build LA Set B")]
        public static void BuildFromMenu()
        {
            BuildAll();
            EditorUtility.DisplayDialog("LA Landmarks Set B", "Built Set B prefabs, kit, and manifest.", "OK");
        }

        [MenuItem("Tools/Gabagool/Landmarks/Validate LA Set B")]
        public static void ValidateFromMenu()
        {
            string report = LaSetBValidator.Validate();
            Debug.Log(report);
            EditorUtility.DisplayDialog("LA Landmarks Set B", report, "OK");
        }

        public static void BuildAndValidate()
        {
            BuildAll();
            string report = LaSetBValidator.Validate();
            Debug.Log(report);
            if (report.IndexOf("FAIL:", System.StringComparison.Ordinal) >= 0)
            {
                if (Application.isBatchMode)
                {
                    EditorApplication.Exit(1);
                }

                throw new System.InvalidOperationException(report);
            }

            if (Application.isBatchMode)
            {
                EditorApplication.Exit(0);
            }
        }

        public static void BuildAll()
        {
            LaSetBAssets.EnsureFolders();
            Material[] shared = LaSetBAssets.BuildMaterials();
            Material atlas = shared[0];
            Material glass = shared[1];
            Material neon = shared[2];

            BuildKit(atlas, glass, neon);

            var reports = new List<string>();
            reports.Add(SaveLandmark(
                "LM_SantaMonicaPier",
                "santa_monica_pier",
                "Santa Monica Pier",
                34.009134, -118.497351, 240.52f,
                new Vector2(90f, 500f), 40.0f,
                RectPoly(45f, 250f),
                lod => LaSetBLandmarks.BuildPier(lod),
                root =>
                {
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 0.15f, 0f), new Vector3(42f, 0.4f, 500f));
                    LaSetBAssets.AddBoxCollider(root, new Vector3(22f, 0.12f, -40f), new Vector3(48f, 0.3f, 220f));
                    AddSlot(root, "pier_carousel", "Pier Carousel House", "santa_monica_pier", new Vector3(-8f, 0f, -150f));
                    AddSlot(root, "pier_park_shop", "Pacific Park Shop", "santa_monica_pier", new Vector3(10f, 0f, -40f));
                    AddSlot(root, "pier_bait", "Pier Concession", "santa_monica_pier", new Vector3(-12f, 0f, -20f));
                },
                atlas, glass, neon));

            reports.Add(SaveLandmark(
                "LM_LAXThemeBuilding",
                "lax_theme_building",
                "LAX Theme Building",
                33.944136, -118.402475, 352.97f,
                new Vector2(104f, 104f), 41.15f,
                RectPoly(52f, 52f),
                lod => LaSetBLandmarks.BuildThemeBuilding(lod),
                root =>
                {
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 3.2f, 0f), new Vector3(56f, 6.5f, 56f));
                    var core = root.AddComponent<CapsuleCollider>();
                    core.center = new Vector3(0f, 13f, 0f);
                    core.radius = 4.6f;
                    core.height = 26f;
                    AddSlot(root, "lax_theme_uso", "Theme Building USO", "lax_theme_building", new Vector3(16f, 0f, 0f));
                },
                atlas, glass, neon));

            reports.Add(SaveLandmark(
                "LM_DodgerStadium",
                "dodger_stadium",
                "Dodger Stadium",
                34.073332, -118.240324, 26.0f,
                new Vector2(270f, 255f), 38.0f,
                RectPoly(135f, 128f),
                lod => LaSetBLandmarks.BuildDodgerStadium(lod),
                root =>
                {
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 0.1f, 10f), new Vector3(160f, 0.3f, 180f));
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 14f, -70f), new Vector3(180f, 28f, 50f));
                    AddSlot(root, "dodger_concession", "Dodger Stadium Concession", "dodger_stadium", new Vector3(0f, 0f, -92f));
                },
                atlas, glass, neon));

            reports.Add(SaveLandmark(
                "LM_MemorialColiseum",
                "los_angeles_memorial_coliseum",
                "LA Memorial Coliseum",
                34.013938, -118.288133, 5.86f,
                new Vector2(316f, 225f), 37.6f,
                EllipsePoly(158f, 112f, 16),
                lod => LaSetBLandmarks.BuildColiseum(lod),
                root =>
                {
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, -9.5f, 0f), new Vector3(110f, 0.4f, 55f));
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 6f, 0f), new Vector3(250f, 20f, 170f));
                    AddSlot(root, "coliseum_concession", "Coliseum Concession", "los_angeles_memorial_coliseum", new Vector3(0f, 0f, -78f));
                },
                atlas, glass, neon));

            reports.Add(SaveLandmark(
                "LM_VeniceBoardwalk",
                "venice_boardwalk",
                "Venice Beach Boardwalk",
                33.985671, -118.472617, 323.94f,
                new Vector2(40f, 960f), 18.0f,
                RectPoly(8f, 480f),
                lod => LaSetBLandmarks.BuildVenice(lod),
                root =>
                {
                    LaSetBAssets.AddBoxCollider(root, new Vector3(0f, 0.08f, 0f), new Vector3(15.2f, 0.2f, 960f));
                    for (int i = 0; i < 16; i++)
                    {
                        float z = -360f + i * 48f;
                        AddSlot(root, "venice_stall_" + i.ToString("00"), "Venice Boardwalk Stall " + (i + 1), "venice_boardwalk", new Vector3(9.4f, 0f, z));
                    }
                },
                atlas, glass, neon));

            reports.Add(SaveLandmark(
                "LM_RodeoDrive",
                "rodeo_drive",
                "Rodeo Drive",
                34.068891, -118.402916, 324.82f,
                new Vector2(70f, 465f), 14.0f,
                RodeoClearPoly(),
                lod => LaSetBLandmarks.BuildRodeoStrip(lod),
                root =>
                {
                    // Sidewalk / facade colliders only. The 12.2 m roadway stays clear.
                    LaSetBAssets.AddBoxCollider(root, new Vector3(-9.0f, 0.1f, 0f), new Vector3(5.6f, 0.2f, 465f));
                    LaSetBAssets.AddBoxCollider(root, new Vector3(9.0f, 0.1f, 0f), new Vector3(5.6f, 0.2f, 465f));
                    for (int i = 0; i < 12; i++)
                    {
                        float z = -465f * 0.5f + 28f + i * 36f;
                        AddSlot(root, "rodeo_west_" + i.ToString("00"), "Rodeo West " + (i + 1), "rodeo_drive", new Vector3(-16.4f, 0f, z));
                        AddSlot(root, "rodeo_east_" + i.ToString("00"), "Rodeo East " + (i + 1), "rodeo_drive", new Vector3(16.4f, 0f, z));
                        LaSetBAssets.AddBoxCollider(root, new Vector3(-22.4f, 6f, z), new Vector3(12f, 12f, 14f));
                        LaSetBAssets.AddBoxCollider(root, new Vector3(22.4f, 6f, z), new Vector3(12f, 12f, 14f));
                    }
                },
                atlas, glass, neon));

            WriteManifest(reports);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LaSetB] Build complete.");
        }

        static void BuildKit(Material atlas, Material glass, Material neon)
        {
            SaveKit("Kit_Rodeo_Storefront_A", lod => LaSetBLandmarks.BuildStorefront(0, lod), atlas, glass, neon, new Vector3(0f, 6f, 0f), new Vector3(12f, 12f, 14f), true);
            SaveKit("Kit_Rodeo_Storefront_B", lod => LaSetBLandmarks.BuildStorefront(1, lod), atlas, glass, neon, new Vector3(0f, 6f, 0f), new Vector3(12f, 12f, 14f), true);
            SaveKit("Kit_Rodeo_Storefront_C", lod => LaSetBLandmarks.BuildStorefront(2, lod), atlas, glass, neon, new Vector3(0f, 6.5f, 0f), new Vector3(12f, 13f, 14f), true);
            SaveKit("Kit_Palm_King", lod => LaSetBLandmarks.BuildPalm(lod), atlas, glass, neon, new Vector3(0f, 6f, 0f), new Vector3(0.7f, 12f, 0.7f), false);
            SaveKit("Kit_Planter", lod => LaSetBLandmarks.BuildPlanter(lod), atlas, glass, neon, new Vector3(0f, 0.4f, 0f), new Vector3(1.6f, 0.8f, 1.6f), false);
            SaveKit("Kit_Bench", lod => LaSetBLandmarks.BuildBench(), atlas, glass, neon, new Vector3(0f, 0.45f, 0f), new Vector3(1.8f, 0.9f, 0.55f), false);
            SaveKit("Kit_Lamp", lod => LaSetBLandmarks.BuildLamp(), atlas, glass, neon, new Vector3(0f, 2.4f, 0f), new Vector3(0.3f, 4.8f, 0.3f), false);
        }

        static string SaveLandmark(
            string prefabName,
            string id,
            string displayName,
            double lat,
            double lon,
            float heading,
            Vector2 footprint,
            float height,
            Vector2[] polygon,
            System.Func<int, LaSetBMesh> build,
            System.Action<GameObject> decorate,
            Material atlas,
            Material glass,
            Material neon)
        {
            var root = new GameObject(prefabName);
            var identity = root.AddComponent<LaLandmarkIdentity>();
            identity.landmarkId = id;
            identity.displayName = displayName;
            identity.latitude = lat;
            identity.longitude = lon;
            identity.headingDeg = heading;
            identity.footprintMeters = footprint;
            identity.heightMeters = height;

            var clear = root.AddComponent<LaClearFootprint>();
            clear.localPolygonXZ = polygon;

            var lodRenderers = new Renderer[3][];
            var tri = new int[3];
            for (int lod = 0; lod < 3; lod++)
            {
                LaSetBMesh builder = build(lod);
                Mesh mesh = LaSetBAssets.SaveMesh(builder, prefabName + "_LOD" + lod);
                Material[] mats = LaSetBAssets.MaterialsFor(builder, atlas, glass, neon);
                GameObject child = LaSetBAssets.CreateLodChild(root.transform, "LOD" + lod, mesh, mats);
                lodRenderers[lod] = child.GetComponents<Renderer>();
                tri[lod] = builder.TriangleCount;
            }

            LaSetBAssets.AddLodGroup(root, lodRenderers[0], lodRenderers[1], lodRenderers[2]);
            decorate?.Invoke(root);
            GameObjectUtility.SetStaticEditorFlags(root, LaSetBAssets.LandmarkStaticFlags);

            string path = LaSetBAssets.PrefabsFolder + "/" + prefabName + ".prefab";
            PrefabUtility.SaveAsPrefabAsset(root, path);
            Object.DestroyImmediate(root);
            return id + "|" + path + "|" + tri[0] + "|" + tri[1] + "|" + tri[2];
        }

        static void SaveKit(
            string name,
            System.Func<int, LaSetBMesh> build,
            Material atlas,
            Material glass,
            Material neon,
            Vector3 colCenter,
            Vector3 colSize,
            bool businessSlot)
        {
            var root = new GameObject(name);
            var lodRenderers = new Renderer[3][];
            for (int lod = 0; lod < 3; lod++)
            {
                LaSetBMesh builder = build(lod);
                Mesh mesh = LaSetBAssets.SaveMesh(builder, name + "_LOD" + lod);
                Material[] mats = LaSetBAssets.MaterialsFor(builder, atlas, glass, neon);
                GameObject child = LaSetBAssets.CreateLodChild(root.transform, "LOD" + lod, mesh, mats);
                lodRenderers[lod] = child.GetComponents<Renderer>();
            }

            LaSetBAssets.AddLodGroup(root, lodRenderers[0], lodRenderers[1], lodRenderers[2]);
            LaSetBAssets.AddBoxCollider(root, colCenter, colSize);
            if (businessSlot)
            {
                AddSlot(root, name.ToLowerInvariant(), name, "rodeo_drive_kit", new Vector3(0f, 0f, 0f));
            }

            GameObjectUtility.SetStaticEditorFlags(root, LaSetBAssets.LandmarkStaticFlags);
            PrefabUtility.SaveAsPrefabAsset(root, LaSetBAssets.KitFolder + "/" + name + ".prefab");
            Object.DestroyImmediate(root);
        }

        static void AddSlot(GameObject root, string slotId, string displayName, string landmarkId, Vector3 localPos)
        {
            var slot = new GameObject("BusinessSlot_" + slotId);
            slot.transform.SetParent(root.transform, false);
            slot.transform.localPosition = localPos;
            var marker = slot.AddComponent<LaBusinessSlotMarker>();
            marker.slotId = slotId;
            marker.displayName = displayName;
            marker.landmarkId = landmarkId;
            marker.leasable = true;
            marker.purchasable = true;

            var doorway = new GameObject("Doorway");
            doorway.transform.SetParent(slot.transform, false);
            doorway.transform.localPosition = new Vector3(0f, 0f, 0f);
            marker.doorway = doorway.transform;

            var register = new GameObject("RegisterPoint");
            register.transform.SetParent(slot.transform, false);
            register.transform.localPosition = new Vector3(0f, 0f, 1.5f);
            marker.registerPoint = register.transform;
        }

        static Vector2[] RectPoly(float hx, float hz)
        {
            return new[]
            {
                new Vector2(-hx, -hz),
                new Vector2(hx, -hz),
                new Vector2(hx, hz),
                new Vector2(-hx, hz)
            };
        }

        static Vector2[] EllipsePoly(float rx, float rz, int sides)
        {
            var pts = new Vector2[sides];
            for (int i = 0; i < sides; i++)
            {
                float a = i / (float)sides * Mathf.PI * 2f;
                pts[i] = new Vector2(Mathf.Cos(a) * rx, Mathf.Sin(a) * rz);
            }

            return pts;
        }

        static Vector2[] RodeoClearPoly()
        {
            // Facades and sidewalks only. Road corridor |x| < 6.1 stays open.
            return new[]
            {
                new Vector2(-35f, -232.5f),
                new Vector2(-6.1f, -232.5f),
                new Vector2(-6.1f, 232.5f),
                new Vector2(-35f, 232.5f),
                new Vector2(35f, 232.5f),
                new Vector2(6.1f, 232.5f),
                new Vector2(6.1f, -232.5f),
                new Vector2(35f, -232.5f)
            };
        }

        static void WriteManifest(List<string> reports)
        {
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("{");
            sb.AppendLine("  \"schema\": \"gabagool.la_landmarks.v1\",");
            sb.AppendLine("  \"set\": \"B\",");
            sb.AppendLine("  \"units\": \"meters\",");
            sb.AppendLine("  \"pivot\": \"ground_center\",");
            sb.AppendLine("  \"heading_convention\": \"compass_degrees_clockwise_from_north_of_local_+Z\",");
            sb.AppendLine("  \"georeference\": {");
            sb.AppendLine("    \"anchor_name\": \"Downtown LA\",");
            sb.AppendLine("    \"anchor_lat\": 34.0483,");
            sb.AppendLine("    \"anchor_lon\": -118.2517,");
            sb.AppendLine("    \"axis\": \"+X east, +Y up, +Z north\",");
            sb.AppendLine("    \"meters_per_unit\": 1,");
            sb.AppendLine("    \"projection\": \"equirectangular_local_tangent\",");
            sb.AppendLine("    \"coordinator_branch\": \"cursor/la-city-pipeline\",");
            sb.AppendLine("    \"coordinator_status\": \"not_present_at_authoring; manifest is self-describing\"");
            sb.AppendLine("  },");
            sb.AppendLine("  \"landmarks\": [");

            var entries = new[]
            {
                Entry("santa_monica_pier", "Santa Monica Pier", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_SantaMonicaPier.prefab", 34.009134, -118.497351, 240.52f, 90f, 500f, 40.0f, reports, RectPoly(45f, 250f)),
                Entry("lax_theme_building", "LAX Theme Building", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_LAXThemeBuilding.prefab", 33.944136, -118.402475, 352.97f, 104f, 104f, 41.15f, reports, RectPoly(52f, 52f)),
                Entry("dodger_stadium", "Dodger Stadium", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_DodgerStadium.prefab", 34.073332, -118.240324, 26.0f, 270f, 255f, 38.0f, reports, RectPoly(135f, 128f)),
                Entry("los_angeles_memorial_coliseum", "LA Memorial Coliseum", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_MemorialColiseum.prefab", 34.013938, -118.288133, 5.86f, 316f, 225f, 37.6f, reports, EllipsePoly(158f, 112f, 16)),
                Entry("venice_boardwalk", "Venice Beach Boardwalk", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_VeniceBoardwalk.prefab", 33.985671, -118.472617, 323.94f, 40f, 960f, 18.0f, reports, RectPoly(8f, 480f)),
                Entry("rodeo_drive", "Rodeo Drive", "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_RodeoDrive.prefab", 34.068891, -118.402916, 324.82f, 70f, 465f, 14.0f, reports, RodeoClearPoly())
            };

            for (int i = 0; i < entries.Length; i++)
            {
                sb.Append(entries[i]);
                sb.AppendLine(i + 1 < entries.Length ? "," : "");
            }

            sb.AppendLine("  ],");
            sb.AppendLine("  \"kit\": [");
            sb.AppendLine("    {\"id\": \"rodeo_storefront_a\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Rodeo_Storefront_A.prefab\", \"business_slot\": true},");
            sb.AppendLine("    {\"id\": \"rodeo_storefront_b\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Rodeo_Storefront_B.prefab\", \"business_slot\": true},");
            sb.AppendLine("    {\"id\": \"rodeo_storefront_c\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Rodeo_Storefront_C.prefab\", \"business_slot\": true},");
            sb.AppendLine("    {\"id\": \"palm_king\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Palm_King.prefab\", \"business_slot\": false},");
            sb.AppendLine("    {\"id\": \"planter\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Planter.prefab\", \"business_slot\": false},");
            sb.AppendLine("    {\"id\": \"bench\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Bench.prefab\", \"business_slot\": false},");
            sb.AppendLine("    {\"id\": \"lamp\", \"prefab\": \"Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Lamp.prefab\", \"business_slot\": false}");
            sb.AppendLine("  ]");
            sb.AppendLine("}");
            File.WriteAllText(ManifestPath, sb.ToString());
            AssetDatabase.ImportAsset(ManifestPath);
        }

        static string Entry(
            string id,
            string name,
            string prefab,
            double lat,
            double lon,
            float heading,
            float fx,
            float fz,
            float height,
            List<string> reports,
            Vector2[] poly)
        {
            int t0 = 0, t1 = 0, t2 = 0;
            foreach (string r in reports)
            {
                string[] p = r.Split('|');
                if (p[0] == id)
                {
                    t0 = int.Parse(p[2]);
                    t1 = int.Parse(p[3]);
                    t2 = int.Parse(p[4]);
                }
            }

            var sb = new System.Text.StringBuilder();
            sb.AppendLine("    {");
            sb.AppendLine("      \"id\": \"" + id + "\",");
            sb.AppendLine("      \"name\": \"" + name + "\",");
            sb.AppendLine("      \"prefab\": \"" + prefab + "\",");
            sb.AppendLine("      \"lat\": " + lat.ToString("0.######") + ",");
            sb.AppendLine("      \"lon\": " + lon.ToString("0.######") + ",");
            sb.AppendLine("      \"heading\": " + heading.ToString("0.##") + ",");
            sb.AppendLine("      \"heading_deg\": " + heading.ToString("0.##") + ",");
            sb.AppendLine("      \"footprint_m\": {\"x\": " + fx.ToString("0.##") + ", \"z\": " + fz.ToString("0.##") + "},");
            sb.AppendLine("      \"footprintMeters\": {\"width\": " + fx.ToString("0.##") + ", \"depth\": " + fz.ToString("0.##") + "},");
            sb.AppendLine("      \"height_m\": " + height.ToString("0.##") + ",");
            sb.AppendLine("      \"heightMeters\": " + height.ToString("0.##") + ",");
            sb.AppendLine("      \"lod_tris\": {\"lod0\": " + t0 + ", \"lod1\": " + t1 + ", \"lod2\": " + t2 + "},");
            sb.Append("      \"clear_footprint_xz\": [");
            for (int i = 0; i < poly.Length; i++)
            {
                if (i > 0) sb.Append(", ");
                sb.Append("[" + poly[i].x.ToString("0.##") + ", " + poly[i].y.ToString("0.##") + "]");
            }

            sb.AppendLine("]");
            sb.Append("    }");
            return sb.ToString();
        }
    }
}
