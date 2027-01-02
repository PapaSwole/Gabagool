using System;
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Loads the wardrobe pack. Character creator code can call
    /// <see cref="Load"/> directly, or find this type by reflection:
    /// Gabagool.Characters.Wardrobe.WardrobeRegistry.Load()
    /// Resources path: GabagoolWardrobe/wardrobe_registry
    /// </summary>
    [CreateAssetMenu(menuName = "Gabagool/Wardrobe Registry", fileName = "WardrobeRegistry")]
    public class WardrobeRegistry : ScriptableObject
    {
        public const string ResourcesRegistryPath = "GabagoolWardrobe/wardrobe_registry";
        public const string ResourcesAssetPath = "GabagoolWardrobe/WardrobeRegistry";
        public const int SchemaVersion = 1;

        public int schemaVersion = SchemaVersion;
        public WardrobeItem[] itemAssets;
        public TextAsset registryJson;

        private static WardrobeRegistry _cached;
        private static WardrobeItemRecord[] _records;
        private static Dictionary<string, WardrobeItemRecord> _byId;
        private static Dictionary<string, WardrobeItemRecord> _byAlias;

        public static WardrobeRegistry Load()
        {
            if (_cached != null)
                return _cached;

            _cached = Resources.Load<WardrobeRegistry>(ResourcesAssetPath);
            if (_cached == null)
            {
                _cached = CreateInstance<WardrobeRegistry>();
                _cached.name = "WardrobeRegistryRuntime";
                _cached.hideFlags = HideFlags.HideAndDontSave;
            }

            EnsureIndex();
            return _cached;
        }

        public static WardrobeItemRecord[] AllItems()
        {
            EnsureIndex();
            return _records ?? Array.Empty<WardrobeItemRecord>();
        }

        public static WardrobeItemRecord Find(string idOrAlias)
        {
            if (string.IsNullOrEmpty(idOrAlias))
                return null;
            EnsureIndex();
            WardrobeItemRecord found;
            if (_byId != null && _byId.TryGetValue(idOrAlias, out found))
                return found;
            if (_byAlias != null && _byAlias.TryGetValue(Normalize(idOrAlias), out found))
                return found;
            return null;
        }

        public static WardrobeItemRecord[] InSlot(WardrobeSlot slot)
        {
            WardrobeItemRecord[] all = AllItems();
            var list = new List<WardrobeItemRecord>();
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] != null && all[i].SlotEnum == slot)
                    list.Add(all[i]);
            }
            return list.ToArray();
        }

        public static int CountWearables()
        {
            int count = 0;
            WardrobeItemRecord[] all = AllItems();
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] != null && all[i].SlotEnum != WardrobeSlot.Hair)
                    count++;
            }
            return count;
        }

        public static int CountHair()
        {
            return InSlot(WardrobeSlot.Hair).Length;
        }

        /// <summary>
        /// Optional lookup used by systems that should not take a hard dependency.
        /// Returns false when the pack is missing.
        /// </summary>
        public static bool TryFind(string idOrAlias, out WardrobeItemRecord item)
        {
            item = Find(idOrAlias);
            return item != null;
        }

        private static void EnsureIndex()
        {
            if (_records != null)
                return;

            var records = new List<WardrobeItemRecord>();
            TextAsset json = null;
            if (_cached != null)
                json = _cached.registryJson;
            if (json == null)
                json = Resources.Load<TextAsset>(ResourcesRegistryPath);

            if (json != null && !string.IsNullOrEmpty(json.text))
            {
                WardrobeRegistryFile file = JsonUtility.FromJson<WardrobeRegistryFile>(json.text);
                if (file != null && file.items != null)
                {
                    for (int i = 0; i < file.items.Length; i++)
                    {
                        if (file.items[i] != null && !string.IsNullOrEmpty(file.items[i].id))
                            records.Add(file.items[i]);
                    }
                }
            }

            if (_cached != null && _cached.itemAssets != null)
            {
                for (int i = 0; i < _cached.itemAssets.Length; i++)
                {
                    WardrobeItem asset = _cached.itemAssets[i];
                    if (asset == null || string.IsNullOrEmpty(asset.id))
                        continue;
                    if (IndexOf(records, asset.id) < 0)
                        records.Add(asset.ToRecord());
                }
            }

            _records = records.ToArray();
            _byId = new Dictionary<string, WardrobeItemRecord>(StringComparer.OrdinalIgnoreCase);
            _byAlias = new Dictionary<string, WardrobeItemRecord>(StringComparer.OrdinalIgnoreCase);
            for (int i = 0; i < _records.Length; i++)
            {
                WardrobeItemRecord record = _records[i];
                _byId[record.id] = record;
                _byAlias[Normalize(record.id)] = record;
                if (!string.IsNullOrEmpty(record.displayName))
                    _byAlias[Normalize(record.displayName)] = record;
                if (record.rosterAliases == null)
                    continue;
                for (int a = 0; a < record.rosterAliases.Length; a++)
                {
                    if (!string.IsNullOrEmpty(record.rosterAliases[a]))
                        _byAlias[Normalize(record.rosterAliases[a])] = record;
                }
            }
        }

        private static int IndexOf(List<WardrobeItemRecord> records, string id)
        {
            for (int i = 0; i < records.Count; i++)
            {
                if (records[i] != null && string.Equals(records[i].id, id, StringComparison.OrdinalIgnoreCase))
                    return i;
            }
            return -1;
        }

        private static string Normalize(string value)
        {
            return (value ?? string.Empty).Trim().ToLowerInvariant();
        }
    }
}
