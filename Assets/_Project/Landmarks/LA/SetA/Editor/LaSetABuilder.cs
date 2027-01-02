#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    public static class LaSetABuilder
    {
        public const string Root = "Assets/_Project/Landmarks/LA/SetA";
        const string MatFolder = Root + "/Materials";
        const string MeshFolder = Root + "/Meshes";
        const string PrefabFolder = Root + "/Prefabs";

        static readonly StaticEditorFlags LandmarkStatic =
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.BatchingStatic |
            StaticEditorFlags.OccludeeStatic |
            StaticEditorFlags.ReflectionProbeStatic;

        [MenuItem("Tools/Gabagool/Landmarks/LA/Set A/Build Prefabs")]
        public static void BuildFromMenu()
        {
            BuildAll();
            EditorUtility.DisplayDialog("LA Landmarks Set A", "Rebuilt Set A landmark prefabs.", "OK");
        }

        public static void BuildAll()
        {
            EnsureFolders();
            Material[] mats = EnsureMaterials();
            LaSetAManifest manifest = LaSetAManifestIO.Load();

            foreach (LaSetALandmarkRecord rec in manifest.landmarks)
            {
                LaSetALodMeshes lods = LaSetALandmarkMeshes.Build(rec.id);
                string mesh0 = SaveMesh(lods.Lod0, rec.id + "_LOD0");
                string mesh1 = SaveMesh(lods.Lod1, rec.id + "_LOD1");
                string mesh2 = SaveMesh(lods.Lod2, rec.id + "_LOD2");
                rec.lod0_tris = lods.Tris0;
                rec.lod1_tris = lods.Tris1;
                rec.lod2_tris = lods.Tris2;
                rec.prefab = PrefabFolder + "/" + PrefabName(rec.id) + ".prefab";
                BuildPrefab(rec, mats, mesh0, mesh1, mesh2);
            }

            LaSetAManifestIO.Save(manifest);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LA SetA] Built " + manifest.landmarks.Length + " landmark prefabs.");
        }

        public static void BuildBatch()
        {
            BuildAll();
            string report = LaSetAValidator.Validate();
            Debug.Log(report);
            if (report.IndexOf("FAIL", System.StringComparison.Ordinal) >= 0)
                EditorApplication.Exit(1);
        }

        static void EnsureFolders()
        {
            Directory.CreateDirectory(MatFolder);
            Directory.CreateDirectory(MeshFolder);
            Directory.CreateDirectory(PrefabFolder);
            AssetDatabase.Refresh();
        }

        static Material[] EnsureMaterials()
        {
            return new[]
            {
                MakeMat("M_LA_SetA_White", new Color(0.93f, 0.93f, 0.90f), 0.05f, 0.35f),
                MakeMat("M_LA_SetA_Steel", new Color(0.45f, 0.47f, 0.50f), 0.75f, 0.45f),
                MakeMat("M_LA_SetA_Concrete", new Color(0.62f, 0.61f, 0.58f), 0.04f, 0.28f),
                MakeMat("M_LA_SetA_Copper", new Color(0.28f, 0.48f, 0.40f), 0.65f, 0.42f),
                MakeMat("M_LA_SetA_Glass", new Color(0.18f, 0.28f, 0.34f), 0.12f, 0.88f),
                MakeMat("M_LA_SetA_Silver", new Color(0.78f, 0.80f, 0.82f), 0.85f, 0.72f),
                MakeMat("M_LA_SetA_Limestone", new Color(0.78f, 0.74f, 0.66f), 0.02f, 0.30f),
                MakeMat("M_LA_SetA_Dark", new Color(0.12f, 0.13f, 0.14f), 0.20f, 0.40f),
                MakeMat("M_LA_SetA_Accent", new Color(0.55f, 0.42f, 0.28f), 0.15f, 0.38f)
            };
        }

        static Material MakeMat(string name, Color color, float metallic, float smoothness)
        {
            string path = MatFolder + "/" + name + ".mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            if (mat == null)
            {
                mat = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(mat, path);
            }
            else
            {
                mat.shader = shader;
            }

            mat.enableInstancing = true;
            mat.SetColor("_BaseColor", color);
            mat.SetColor("_Color", color);
            mat.SetFloat("_Metallic", metallic);
            mat.SetFloat("_Smoothness", smoothness);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static string SaveMesh(Mesh mesh, string name)
        {
            string path = MeshFolder + "/" + name + ".asset";
            Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing != null)
            {
                existing.Clear();
                EditorUtility.CopySerialized(mesh, existing);
                existing.name = name;
                EditorUtility.SetDirty(existing);
                Object.DestroyImmediate(mesh);
                return path;
            }

            AssetDatabase.CreateAsset(mesh, path);
            return path;
        }

        static void BuildPrefab(LaSetALandmarkRecord rec, Material[] mats, string mesh0, string mesh1, string mesh2)
        {
            var root = new GameObject(PrefabName(rec.id));
            root.isStatic = true;
            GameObjectUtility.SetStaticEditorFlags(root, LandmarkStatic);

            var marker = root.AddComponent<LaLandmarkMarker>();
            marker.id = rec.id;
            marker.displayName = rec.name;
            marker.lat = rec.lat;
            marker.lon = rec.lon;
            marker.headingDeg = rec.heading_deg;
            marker.heightM = rec.height_m;
            marker.footprintM = rec.footprint_m != null && rec.footprint_m.Length >= 2
                ? new Vector2(rec.footprint_m[0], rec.footprint_m[1])
                : Vector2.zero;

            var visual = new GameObject("Visual");
            visual.transform.SetParent(root.transform, false);
            GameObjectUtility.SetStaticEditorFlags(visual, LandmarkStatic);

            MeshRenderer r0 = AddLodChild(visual.transform, "LOD0", mesh0, mats);
            MeshRenderer r1 = AddLodChild(visual.transform, "LOD1", mesh1, mats);
            MeshRenderer r2 = AddLodChild(visual.transform, "LOD2", mesh2, mats);

            var lodGroup = visual.AddComponent<LODGroup>();
            lodGroup.fadeMode = LODFadeMode.CrossFade;
            lodGroup.animateCrossFading = true;
            float size = Mathf.Max(rec.height_m, rec.footprint_m != null && rec.footprint_m.Length > 0 ? rec.footprint_m[0] : 20f);
            lodGroup.size = size;
            lodGroup.SetLODs(new[]
            {
                new LOD(0.28f, new Renderer[] { r0 }),
                new LOD(0.10f, new Renderer[] { r1 }),
                new LOD(0.02f, new Renderer[] { r2 })
            });
            lodGroup.RecalculateBounds();

            AddColliders(root, rec);

            PrefabUtility.SaveAsPrefabAsset(root, rec.prefab);
            Object.DestroyImmediate(root);
        }

        static MeshRenderer AddLodChild(Transform parent, string name, string meshPath, Material[] mats)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            GameObjectUtility.SetStaticEditorFlags(go, LandmarkStatic);
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
            var renderer = go.AddComponent<MeshRenderer>();
            Mesh mesh = filter.sharedMesh;
            int sub = mesh != null ? mesh.subMeshCount : 1;
            var assigned = new Material[sub];
            for (int i = 0; i < sub; i++)
                assigned[i] = mats[Mathf.Min(i, mats.Length - 1)];
            renderer.sharedMaterials = assigned;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
            return renderer;
        }

        static void AddColliders(GameObject root, LaSetALandmarkRecord rec)
        {
            var colRoot = new GameObject("Collision");
            colRoot.transform.SetParent(root.transform, false);
            GameObjectUtility.SetStaticEditorFlags(colRoot, LandmarkStatic);

            float w = rec.footprint_m != null && rec.footprint_m.Length > 0 ? rec.footprint_m[0] : 20f;
            float d = rec.footprint_m != null && rec.footprint_m.Length > 1 ? rec.footprint_m[1] : 20f;
            float h = rec.height_m;

            switch (rec.id)
            {
                case "hollywood_sign":
                    AddBox(colRoot, new Vector3(0f, 7.0f, 0f), new Vector3(w, 13.7f, 2.4f));
                    break;
                case "griffith_observatory":
                    AddBox(colRoot, new Vector3(0f, 6.2f, 0f), new Vector3(68f, 12.4f, 28f));
                    AddBox(colRoot, new Vector3(-28.5f, 8f, 0f), new Vector3(15f, 16f, 15f));
                    AddBox(colRoot, new Vector3(28.5f, 8f, 0f), new Vector3(15f, 16f, 15f));
                    AddBox(colRoot, new Vector3(0f, 18f, 2f), new Vector3(22f, 10f, 22f));
                    break;
                case "capitol_records":
                    AddBox(colRoot, new Vector3(0f, 3.2f, 0f), new Vector3(34.5f, 6.4f, 52.5f));
                    AddBox(colRoot, new Vector3(0f, 28f, 2.2f), new Vector3(28f, 42f, 28f));
                    break;
                case "walt_disney_concert_hall":
                    AddBox(colRoot, new Vector3(-6f, 10f, -8f), new Vector3(70f, 20f, 52f));
                    AddBox(colRoot, new Vector3(12f, 14f, 10f), new Vector3(40f, 28f, 32f));
                    break;
                case "us_bank_tower":
                    AddBox(colRoot, new Vector3(0f, h * 0.5f, 0f), new Vector3(54f, h, 54f));
                    break;
                case "crypto_com_arena":
                    AddBox(colRoot, new Vector3(0f, 18f, -4f), new Vector3(120f, 36f, 116f));
                    AddBox(colRoot, new Vector3(8f, 12f, 50f), new Vector3(56f, 24f, 20f));
                    break;
                default:
                    AddBox(colRoot, new Vector3(0f, h * 0.5f, 0f), new Vector3(w, h, d));
                    break;
            }
        }

        static void AddBox(GameObject parent, Vector3 center, Vector3 size)
        {
            var go = new GameObject("Box");
            go.transform.SetParent(parent.transform, false);
            GameObjectUtility.SetStaticEditorFlags(go, LandmarkStatic);
            var box = go.AddComponent<BoxCollider>();
            box.center = center;
            box.size = size;
        }

        static string PrefabName(string id)
        {
            switch (id)
            {
                case "hollywood_sign": return "LA_HollywoodSign";
                case "griffith_observatory": return "LA_GriffithObservatory";
                case "capitol_records": return "LA_CapitolRecords";
                case "walt_disney_concert_hall": return "LA_WaltDisneyConcertHall";
                case "us_bank_tower": return "LA_USBankTower";
                case "crypto_com_arena": return "LA_CryptoComArena";
                default: return "LA_" + id;
            }
        }
    }
}
#endif
