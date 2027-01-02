using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Ambience.Editor
{
    /// <summary>
    /// Auto-places staff points, emitters, and animated props on any LAInteriorKit
    /// prefab. Category squads keep ownership of their kits; this tool writes
    /// only when an artist runs it.
    /// </summary>
    public static class LAInteriorAmbienceAutoPlacer
    {
        private const string KitsRoot = "Assets/_Project/Interiors/LA";

        [MenuItem("Tools/Gabagool/LA Interiors/Auto-Place Staff Points")]
        public static void PlaceOnSelection()
        {
            GameObject[] selected = Selection.gameObjects;
            int placed = 0;
            if (selected != null && selected.Length > 0)
            {
                for (int i = 0; i < selected.Length; i++)
                    placed += PlaceOnGameObject(selected[i], true);
            }
            else
            {
                placed = PlaceOnOpenPrefabStage();
            }

            Debug.Log("[LA Ambience] Auto-placed staff on " + placed + " kit(s).");
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Auto-Place Staff Points On All Kits")]
        public static void PlaceOnAllKits()
        {
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { KitsRoot });
            int kits = 0;
            int points = 0;
            for (int i = 0; i < guids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                if (path.IndexOf("/Ambience/", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    continue;
                if (path.IndexOf("/Core/", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    continue;

                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null || !LooksLikeKitPrefab(prefab))
                    continue;

                string category = LAInteriorCoreBridge.ResolveCategoryName(prefab);
                LAInteriorAmbienceConfig config = LAInteriorAmbienceConfig.Load(category);
                if (config == null)
                    config = LAInteriorAmbienceDefaults.CreateRuntime(category);

                GameObject contents = PrefabUtility.LoadPrefabContents(path);
                try
                {
                    points += LAInteriorStaffPlacer.PlaceOnKit(contents, config, true);
                    PrefabUtility.SaveAsPrefabAsset(contents, path);
                    kits++;
                }
                finally
                {
                    PrefabUtility.UnloadPrefabContents(contents);
                }
            }

            AssetDatabase.SaveAssets();
            Debug.Log("[LA Ambience] Auto-placed " + points + " staff points across " + kits + " kit prefabs.");
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Auto-Place Staff Points By Category")]
        public static void PlaceByCategoryMenu()
        {
            var menu = new GenericMenu();
            for (int i = 0; i < LAInteriorCoreBridge.CategoryNames.Length; i++)
            {
                string category = LAInteriorCoreBridge.CategoryNames[i];
                menu.AddItem(new GUIContent(category), false, () => PlaceCategory(category));
            }
            menu.ShowAsContext();
        }

        public static void PlaceCategory(string category)
        {
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { KitsRoot });
            int kits = 0;
            for (int i = 0; i < guids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                if (path.IndexOf("/Ambience/", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    continue;
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null || !LooksLikeKitPrefab(prefab))
                    continue;
                if (!string.Equals(LAInteriorCoreBridge.ResolveCategoryName(prefab), category, System.StringComparison.OrdinalIgnoreCase))
                    continue;

                LAInteriorAmbienceConfig config = LAInteriorAmbienceConfig.Load(category) ??
                                                 LAInteriorAmbienceDefaults.CreateRuntime(category);
                GameObject contents = PrefabUtility.LoadPrefabContents(path);
                try
                {
                    LAInteriorStaffPlacer.PlaceOnKit(contents, config, true);
                    PrefabUtility.SaveAsPrefabAsset(contents, path);
                    kits++;
                }
                finally
                {
                    PrefabUtility.UnloadPrefabContents(contents);
                }
            }

            Debug.Log("[LA Ambience] Auto-placed category " + category + " on " + kits + " kit(s).");
        }

        public static int PlaceOnGameObject(GameObject go, bool replaceExisting)
        {
            if (go == null)
                return 0;
            GameObject root = PrefabUtility.GetNearestPrefabInstanceRoot(go) ?? go;
            string category = LAInteriorCoreBridge.ResolveCategoryName(root);
            LAInteriorAmbienceConfig config = LAInteriorAmbienceConfig.Load(category) ??
                                             LAInteriorAmbienceDefaults.CreateRuntime(category);
            Undo.RegisterFullObjectHierarchyUndo(root, "Auto-Place LA Interior Staff");
            return LAInteriorStaffPlacer.PlaceOnKit(root, config, replaceExisting) > 0 ? 1 : 0;
        }

        public static bool LooksLikeKitPrefab(GameObject prefab)
        {
            if (prefab == null)
                return false;
            if (prefab.GetComponent<LAInteriorAmbienceTag>() != null)
                return true;
            if (prefab.GetComponentInChildren<LAInteriorStaffPoint>(true) != null)
                return true;
            if (LAInteriorCoreBridge.LooksLikeInteriorRoot(prefab))
                return true;
            Transform[] children = prefab.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < children.Length; i++)
            {
                if (children[i] != null && children[i].name == "DoorSocket")
                    return true;
            }
            return false;
        }

        private static int PlaceOnOpenPrefabStage()
        {
            var stage = UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage();
            if (stage == null || stage.prefabContentsRoot == null)
                return 0;
            return PlaceOnGameObject(stage.prefabContentsRoot, true);
        }
    }

    public class LAInteriorAmbienceAutoPlacerWindow : EditorWindow
    {
        private string _category = "Retail";
        private Vector2 _scroll;

        [MenuItem("Tools/Gabagool/LA Interiors/Staff Auto-Place Window")]
        public static void Open()
        {
            GetWindow<LAInteriorAmbienceAutoPlacerWindow>("LA Staff Auto-Place");
        }

        private void OnGUI()
        {
            EditorGUILayout.LabelField("LA interior staff auto-place", EditorStyles.boldLabel);
            EditorGUILayout.HelpBox(
                "Places LAInteriorStaffPoint markers from the category config. Points are nudged out of the 1.5 x 2.4 m door clear zone and the 1.2 m walk path. Kit prefabs are only written when you press a place button.",
                MessageType.Info);

            int index = Mathf.Max(0, System.Array.IndexOf(LAInteriorCoreBridge.CategoryNames, _category));
            index = EditorGUILayout.Popup("Category", index, LAInteriorCoreBridge.CategoryNames);
            _category = LAInteriorCoreBridge.CategoryNames[index];

            if (GUILayout.Button("Place on selection / open prefab"))
                LAInteriorAmbienceAutoPlacer.PlaceOnSelection();
            if (GUILayout.Button("Place on all " + _category + " kits"))
                LAInteriorAmbienceAutoPlacer.PlaceCategory(_category);
            if (GUILayout.Button("Place on every LA kit prefab"))
                LAInteriorAmbienceAutoPlacer.PlaceOnAllKits();

            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            LAInteriorAmbienceConfig config = LAInteriorAmbienceConfig.Load(_category);
            if (config != null)
            {
                EditorGUILayout.ObjectField("Config", config, typeof(LAInteriorAmbienceConfig), false);
                DrawSlots("S", config.slotsS);
                DrawSlots("M", config.slotsM);
                DrawSlots("L", config.slotsL);
            }
            EditorGUILayout.EndScrollView();
        }

        private static void DrawSlots(string size, LAInteriorStaffSlot[] slots)
        {
            EditorGUILayout.LabelField(size + " slots", EditorStyles.miniBoldLabel);
            if (slots == null)
                return;
            for (int i = 0; i < slots.Length; i++)
            {
                if (slots[i] == null)
                    continue;
                EditorGUILayout.LabelField("  " + slots[i].role + "  uv " + slots[i].uv);
            }
        }
    }
}
