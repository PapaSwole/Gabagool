using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Loads the design roster and picks archetypes by weight, district, and time of day.
    /// </summary>
    public static class NpcRoster
    {
        public const string ResourcesPath = "GabagoolCharacters/npc_roster";
        public const string AssetPath = "Assets/_Project/Characters/Data/npc_roster.json";

        private static NpcArchetype[] _archetypes;
        private static Dictionary<string, NpcArchetype> _byId;

        public static IReadOnlyList<NpcArchetype> Archetypes
        {
            get
            {
                EnsureLoaded();
                return _archetypes;
            }
        }

        public static int NamedVariantCount
        {
            get
            {
                EnsureLoaded();
                int count = 0;
                for (int i = 0; i < _archetypes.Length; i++)
                {
                    if (_archetypes[i].named_variants != null)
                        count += _archetypes[i].named_variants.Length;
                }
                return count;
            }
        }

        public static void EnsureLoaded()
        {
            if (_archetypes != null)
                return;

            string json = null;
            TextAsset asset = Resources.Load<TextAsset>(ResourcesPath);
            if (asset != null)
                json = asset.text;

#if UNITY_EDITOR
            if (string.IsNullOrEmpty(json) && System.IO.File.Exists(AssetPath))
                json = System.IO.File.ReadAllText(AssetPath);
#endif

            if (string.IsNullOrEmpty(json))
            {
                Debug.LogWarning("[Gabagool Characters] NPC roster JSON was not found.");
                _archetypes = System.Array.Empty<NpcArchetype>();
                _byId = new Dictionary<string, NpcArchetype>();
                return;
            }

            _archetypes = Parse(json);
            _byId = new Dictionary<string, NpcArchetype>();
            for (int i = 0; i < _archetypes.Length; i++)
            {
                if (_archetypes[i] != null && !string.IsNullOrEmpty(_archetypes[i].id))
                    _byId[_archetypes[i].id] = _archetypes[i];
            }

            Debug.Log("[Gabagool Characters] Loaded NPC roster archetypes=" + _archetypes.Length +
                      " namedVariants=" + NamedVariantCount);
        }

        public static NpcArchetype[] Parse(string json)
        {
            if (string.IsNullOrEmpty(json))
                return System.Array.Empty<NpcArchetype>();

            string wrapped = "{\"items\":" + json + "}";
            NpcRosterFile file = JsonUtility.FromJson<NpcRosterFile>(wrapped);
            return file != null && file.items != null ? file.items : System.Array.Empty<NpcArchetype>();
        }

        public static bool TryGet(string id, out NpcArchetype archetype)
        {
            EnsureLoaded();
            return _byId.TryGetValue(id, out archetype);
        }

        public static NpcArchetype Pick(int seed, string district, string timeOfDay)
        {
            EnsureLoaded();
            if (_archetypes.Length == 0)
                return null;

            var matches = new List<NpcArchetype>();
            int totalWeight = 0;
            CollectMatches(district, timeOfDay, matches, ref totalWeight);

            if (matches.Count == 0)
                CollectMatches(null, timeOfDay, matches, ref totalWeight);
            if (matches.Count == 0)
                CollectMatches(district, null, matches, ref totalWeight);
            if (matches.Count == 0)
            {
                for (int i = 0; i < _archetypes.Length; i++)
                {
                    matches.Add(_archetypes[i]);
                    totalWeight += Mathf.Max(1, _archetypes[i].spawn_weight);
                }
            }

            if (matches.Count == 0)
                return null;

            int roll = CharacterSeed.Hash(seed, 17) % Mathf.Max(1, totalWeight);
            int cursor = 0;
            for (int i = 0; i < matches.Count; i++)
            {
                cursor += Mathf.Max(1, matches[i].spawn_weight);
                if (roll < cursor)
                    return matches[i];
            }

            return matches[matches.Count - 1];
        }

        public static string CurrentTimeOfDayBucket()
        {
            float hours = 18f;
            var clock = Gabagool.World.TimeOfDayManager.Instance;
            if (clock != null)
                hours = clock.TimeOfDayHours;

            if (hours >= 5f && hours < 12f)
                return "morning";
            if (hours >= 12f && hours < 17f)
                return "afternoon";
            if (hours >= 17f && hours < 21f)
                return "evening";
            return "night";
        }

        public static string CurrentDistrictId()
        {
            for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
            {
                var scene = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                string name = scene.name ?? string.Empty;
                if (name.IndexOf("Fremont", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "fremont";
                if (name.IndexOf("Strip", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "strip";
                if (name.IndexOf("Arts", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "arts";
                if (name.IndexOf("Paradise", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "paradise";
                if (name.IndexOf("Suburb", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "suburbs";
                if (name.IndexOf("Mojave", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return "mojave";
            }

            // Block01 and other untagged slices fall back to any archetype.
            return null;
        }

        private static void CollectMatches(string district, string timeOfDay, List<NpcArchetype> matches, ref int totalWeight)
        {
            matches.Clear();
            totalWeight = 0;
            for (int i = 0; i < _archetypes.Length; i++)
            {
                NpcArchetype archetype = _archetypes[i];
                if (archetype == null)
                    continue;
                if (!Matches(archetype.districts, district))
                    continue;
                if (!Matches(archetype.time_of_day, timeOfDay))
                    continue;
                matches.Add(archetype);
                totalWeight += Mathf.Max(1, archetype.spawn_weight);
            }
        }

        private static bool Matches(string[] values, string needed)
        {
            if (string.IsNullOrEmpty(needed))
                return true;
            if (values == null || values.Length == 0)
                return true;
            for (int i = 0; i < values.Length; i++)
            {
                if (string.Equals(values[i], needed, System.StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }
    }
}
