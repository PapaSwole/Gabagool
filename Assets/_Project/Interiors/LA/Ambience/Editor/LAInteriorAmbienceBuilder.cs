using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Ambience.Editor
{
    /// <summary>
    /// Writes default per-category configs, prop prefabs, and a placement fixture.
    /// Safe to re-run. Does not edit category kit prefabs.
    /// </summary>
    public static class LAInteriorAmbienceBuilder
    {
        public const string Root = "Assets/_Project/Interiors/LA/Ambience";
        public const string ConfigFolder = Root + "/Configs";
        public const string ResourceFolder = Root + "/Resources/LAInteriorAmbience";
        public const string PrefabFolder = Root + "/Prefabs";
        public const string FixtureFolder = Root + "/Fixtures";

        [MenuItem("Tools/Gabagool/LA Interiors/Build Ambience")]
        public static void BuildMenu()
        {
            BuildAll();
        }

        public static void BuildAll()
        {
            EnsureFolders();
            WriteConfigs();
            WritePropPrefabs();
            WriteFixture();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LA Ambience] Built configs, prop prefabs, and fixture.");
        }

        public static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Interiors", "LA");
            CreateFolder("Assets/_Project/Interiors/LA", "Ambience");
            CreateFolder(Root, "Configs");
            CreateFolder(Root, "Prefabs");
            CreateFolder(Root, "Fixtures");
            CreateFolder(Root, "Resources");
            CreateFolder(Root + "/Resources", "LAInteriorAmbience");
            CreateFolder(Root, "Runtime");
            CreateFolder(Root, "Editor");
            CreateFolder(Root, "Docs");
            CreateFolder(Root, "Tools");
        }

        public static void WriteConfigs()
        {
            for (int i = 0; i < LAInteriorCoreBridge.CategoryNames.Length; i++)
            {
                string category = LAInteriorCoreBridge.CategoryNames[i];
                WriteConfig(ConfigFolder + "/LAInteriorAmbience_" + category + ".asset", category);
                WriteConfig(ResourceFolder + "/" + category + ".asset", category);
            }
        }

        private static void WriteConfig(string path, string category)
        {
            LAInteriorAmbienceConfig config = AssetDatabase.LoadAssetAtPath<LAInteriorAmbienceConfig>(path);
            if (config == null)
            {
                config = ScriptableObject.CreateInstance<LAInteriorAmbienceConfig>();
                LAInteriorAmbienceDefaults.Apply(config, category);
                AssetDatabase.CreateAsset(config, path);
            }
            else
            {
                LAInteriorAmbienceDefaults.Apply(config, category);
                EditorUtility.SetDirty(config);
            }
        }

        private static void WritePropPrefabs()
        {
            SaveProp("LAInterior_CeilingFan", parent => LAInteriorPropFactory.BuildCeilingFan(parent));
            SaveProp("LAInterior_NeonFlicker", parent => LAInteriorPropFactory.BuildNeon(parent, new Color(1f, 0.25f, 0.55f)));
            SaveProp("LAInterior_Register", parent => LAInteriorPropFactory.BuildRegister(parent));
            SaveStaffPointPrefab();
        }

        private static void SaveProp(string name, System.Func<Transform, GameObject> build)
        {
            var holder = new GameObject(name + "_Holder");
            try
            {
                GameObject built = build(holder.transform);
                built.name = name;
                PrefabUtility.SaveAsPrefabAsset(built, PrefabFolder + "/" + name + ".prefab");
            }
            finally
            {
                Object.DestroyImmediate(holder);
            }
        }

        private static void SaveStaffPointPrefab()
        {
            var go = new GameObject("LAInterior_StaffPoint");
            go.AddComponent<LAInteriorStaffPoint>();
            PrefabUtility.SaveAsPrefabAsset(go, PrefabFolder + "/LAInterior_StaffPoint.prefab");
            Object.DestroyImmediate(go);
        }

        private static void WriteFixture()
        {
            var root = new GameObject("LAInterior_AmbienceFixture_M");
            try
            {
                var tag = root.AddComponent<LAInteriorAmbienceTag>();
                tag.categoryName = "Bar";
                tag.sizeName = "M";
                tag.footprint = new Vector3(10f, 3.6f, 14f);

                var socket = new GameObject("DoorSocket");
                socket.transform.SetParent(root.transform, false);
                socket.transform.localPosition = Vector3.zero;
                socket.transform.localRotation = Quaternion.identity;

                BuildFixtureShell(root.transform, 10f, 14f);
                LAInteriorAmbienceConfig config = LAInteriorAmbienceDefaults.CreateRuntime("Bar");
                LAInteriorStaffPlacer.PlaceOnKit(root, config, true);
                PrefabUtility.SaveAsPrefabAsset(root, FixtureFolder + "/LAInterior_AmbienceFixture_M.prefab");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        private static void BuildFixtureShell(Transform root, float width, float depth)
        {
            Material floorMat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Interiors/Materials/M_Diner_Floor.mat");
            Material wallMat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Interiors/Materials/M_Lounge_Wall.mat");
            CreateBox(root, "Floor", new Vector3(0f, -0.05f, depth * 0.5f), new Vector3(width, 0.1f, depth), floorMat, true);
            CreateBox(root, "Ceiling", new Vector3(0f, 3.6f, depth * 0.5f), new Vector3(width, 0.08f, depth), wallMat, true);
            CreateBox(root, "WallL", new Vector3(-width * 0.5f, 1.8f, depth * 0.5f), new Vector3(0.12f, 3.6f, depth), wallMat, true);
            CreateBox(root, "WallR", new Vector3(width * 0.5f, 1.8f, depth * 0.5f), new Vector3(0.12f, 3.6f, depth), wallMat, true);
            CreateBox(root, "WallBack", new Vector3(0f, 1.8f, depth), new Vector3(width, 3.6f, 0.12f), wallMat, true);
        }

        private static void CreateBox(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool keepCollider)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.isStatic = true;
            if (!keepCollider)
            {
                Collider c = go.GetComponent<Collider>();
                if (c != null)
                    Object.DestroyImmediate(c);
            }
            if (mat != null)
                go.GetComponent<MeshRenderer>().sharedMaterial = mat;
        }

        private static void CreateFolder(string parent, string child)
        {
            string path = parent + "/" + child;
            if (!AssetDatabase.IsValidFolder(path))
                AssetDatabase.CreateFolder(parent, child);
        }
    }
}
