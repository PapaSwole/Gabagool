#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using Gabagool.Characters.Wardrobe;

namespace Gabagool.Characters.Wardrobe.Editor
{
    /// <summary>
    /// Optional bake: writes ScriptableObject items from the JSON registry.
    /// Runtime play does not need this; JSON + mesh factory are enough.
    /// </summary>
    public static class WardrobePackBuilder
    {
        private const string JsonPath = "Assets/_Project/Characters/Wardrobe/Items/Resources/GabagoolWardrobe/wardrobe_registry.json";
        private const string AssetFolder = "Assets/_Project/Characters/Wardrobe/Items/Resources/GabagoolWardrobe";

        [MenuItem("Tools/Gabagool/Wardrobe/Bake ScriptableObject Items")]
        public static void BakeMenu()
        {
            Bake();
        }

        public static void Bake()
        {
            TextAsset json = AssetDatabase.LoadAssetAtPath<TextAsset>(JsonPath);
            if (json == null)
            {
                UnityEngine.Debug.LogError("[Gabagool Wardrobe] Missing registry JSON at " + JsonPath);
                return;
            }

            WardrobeRegistryFile file = JsonUtility.FromJson<WardrobeRegistryFile>(json.text);
            if (file == null || file.items == null)
            {
                UnityEngine.Debug.LogError("[Gabagool Wardrobe] Registry JSON failed to parse.");
                return;
            }

            EnsureFolder(AssetFolder);
            var assets = new WardrobeItem[file.items.Length];
            for (int i = 0; i < file.items.Length; i++)
            {
                WardrobeItemRecord record = file.items[i];
                if (record == null)
                    continue;
                string path = AssetFolder + "/Item_" + record.id + ".asset";
                WardrobeItem item = AssetDatabase.LoadAssetAtPath<WardrobeItem>(path);
                if (item == null)
                {
                    item = ScriptableObject.CreateInstance<WardrobeItem>();
                    AssetDatabase.CreateAsset(item, path);
                }
                item.ApplyRecord(record);
                item.mesh = WardrobeMeshFactory.GetOrBuild(record.meshId);
                EditorUtility.SetDirty(item);
                assets[i] = item;
            }

            string registryPath = AssetFolder + "/WardrobeRegistry.asset";
            WardrobeRegistry registry = AssetDatabase.LoadAssetAtPath<WardrobeRegistry>(registryPath);
            if (registry == null)
            {
                registry = ScriptableObject.CreateInstance<WardrobeRegistry>();
                AssetDatabase.CreateAsset(registry, registryPath);
            }
            registry.schemaVersion = file.schemaVersion;
            registry.itemAssets = assets;
            registry.registryJson = json;
            EditorUtility.SetDirty(registry);
            AssetDatabase.SaveAssets();
            UnityEngine.Debug.Log("[Gabagool Wardrobe] Baked " + assets.Length + " items.");
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path))
                return;
            string parent = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(parent))
                parent = parent.Replace('\\', '/');
            string name = Path.GetFileName(path);
            if (!string.IsNullOrEmpty(parent) && !string.IsNullOrEmpty(name))
            {
                if (!AssetDatabase.IsValidFolder(parent))
                    EnsureFolder(parent);
                AssetDatabase.CreateFolder(parent, name);
            }
        }
    }
}
#endif
