using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Rebuilds First LA Bank and Syndicate backroom kits as plain prefabs.
    /// Python Tools/generate_la_interiors.py writes the same YAML when Unity
    /// is unavailable. Menus live under Tools/Gabagool/LA Interiors.
    /// </summary>
    public static class LAInteriorKitBuilder
    {
        private const string Root = "Assets/_Project/Interiors/LA";

        [MenuItem("Tools/Gabagool/LA Interiors/Build Bank Kits")]
        public static void BuildBankMenu()
        {
            LAInteriorKitFactory.BuildCategory(LAInteriorCategory.Bank);
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Build Syndicate Kits")]
        public static void BuildSyndicateMenu()
        {
            LAInteriorKitFactory.BuildCategory(LAInteriorCategory.SyndicateBackroom);
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Build Bank + Syndicate")]
        public static void BuildAllMenu()
        {
            LAInteriorKitFactory.BuildCategory(LAInteriorCategory.Bank);
            LAInteriorKitFactory.BuildCategory(LAInteriorCategory.SyndicateBackroom);
            LAInteriorRegistryBuilder.RebuildRegistry();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LAInteriorKitBuilder] Bank and Syndicate kits rebuilt.");
        }

        public static void BuildAllBatch()
        {
            BuildAllMenu();
        }

        internal static void EnsureFolder(string assetPath)
        {
            if (AssetDatabase.IsValidFolder(assetPath))
                return;
            string parent = Path.GetDirectoryName(assetPath)?.Replace("\\", "/");
            string name = Path.GetFileName(assetPath);
            if (!string.IsNullOrEmpty(parent) && !AssetDatabase.IsValidFolder(parent))
                EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, name);
        }

        internal static string CategoryFolder(LAInteriorCategory category)
        {
            return category == LAInteriorCategory.Bank ? Root + "/Bank" : Root + "/Syndicate";
        }
    }

    internal static class LAInteriorRegistryBuilder
    {
        [MenuItem("Tools/Gabagool/LA Interiors/Rebuild Registry")]
        public static void RebuildRegistry()
        {
            LAInteriorKitBuilder.EnsureFolder("Assets/_Project/Interiors/LA/Core");
            string path = LAInteriorRegistry.AssetPath;
            LAInteriorRegistry registry = AssetDatabase.LoadAssetAtPath<LAInteriorRegistry>(path);
            if (registry == null)
            {
                registry = ScriptableObject.CreateInstance<LAInteriorRegistry>();
                AssetDatabase.CreateAsset(registry, path);
            }

            var kept = new System.Collections.Generic.List<LAInteriorKit>();
            if (registry.kits != null)
            {
                for (int i = 0; i < registry.kits.Count; i++)
                {
                    LAInteriorKit kit = registry.kits[i];
                    if (kit == null)
                        continue;
                    if (kit.category == LAInteriorCategory.Bank || kit.category == LAInteriorCategory.SyndicateBackroom)
                        continue;
                    kept.Add(kit);
                }
            }

            string[] guids = AssetDatabase.FindAssets("t:LAInteriorKit", new[] { "Assets/_Project/Interiors/LA" });
            for (int i = 0; i < guids.Length; i++)
            {
                string kitPath = AssetDatabase.GUIDToAssetPath(guids[i]);
                LAInteriorKit kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(kitPath);
                if (kit == null)
                    continue;
                if (kit.category == LAInteriorCategory.Bank || kit.category == LAInteriorCategory.SyndicateBackroom)
                    kept.Add(kit);
            }

            kept.Sort((a, b) =>
            {
                int c = a.category.CompareTo(b.category);
                if (c != 0) return c;
                int s = a.size.CompareTo(b.size);
                if (s != 0) return s;
                return string.CompareOrdinal(a.variantId, b.variantId);
            });

            registry.kits = kept;
            EditorUtility.SetDirty(registry);
            LAInteriorRegistry.Active = registry;
            AssetDatabase.SaveAssets();
            Debug.Log("[LAInteriorRegistryBuilder] Registry kits=" + kept.Count);
        }
    }
}
