using System;
using System.Collections.Generic;
using UnityEngine;
using Gabagool.Economy;

namespace Gabagool.Writing
{
    /// <summary>
    /// In-game writing. Callers pass the existing text as a fallback:
    /// TextDB.Get("pause_resume", "Resume").
    /// </summary>
    public static class TextDB
    {
        public const string ResourcePath = "GabagoolText/gabagool_text";

        [Serializable] public class Entry { public string key; public string text; }
        [Serializable] public class Mentor { public string id; public string trigger; public string sender; public string text; }
        [Serializable] public class NpcLine { public string id; public string category; public string text; }
        [Serializable] public class NamedEntry { public string id; public string name; public string originalName; public int index = -1; }
        [Serializable] public class Venue
        {
            public string id;
            public string category;
            public string homeStyle;
            public string[] variants;
            public string[] aliases;
            public string[] barks;
        }
        [Serializable] public class RivalTaunt { public string id; public string situation; public string speaker; public string text; }
        [Serializable] public class IdMap { public string oldId; public string newId; public string reason; }
        [Serializable] public class Group { public string key; public string[] lines; }
        [Serializable] public class Achievement
        {
            public string id;
            public string name;
            public string description;
            public string trigger;
            public string triggerData;
            public string triggerSource;
        }
        [Serializable] public class SceneLine
        {
            public string id;
            public string speaker;
            public string text;
            public float start;
            public float duration;
        }
        [Serializable] public class StoryScene
        {
            public string id;
            public string title;
            public float duration;
            public bool skippable;
            public string skipPrompt;
            public string trigger;
            public string region;
            public string unlock;
            public int netWorth;
            public int value;
            public int businessIndex = -1;
            public string business;
            public int tier;
            public SceneLine[] lines;
        }

        [Serializable] private class Data
        {
            public Entry[] entries;
            public Mentor[] mentor;
            public NpcLine[] npc;
            public string[] tips;
            public NamedEntry[] businesses;
            public NamedEntry[] missions;
            public Venue[] venues;
            public RivalTaunt[] rivals;
            public Group[] groups; public Achievement[] achievements; public StoryScene[] scenes;
            public IdMap[] aliases;
            public IdMap[] idMap;
            public string[] needsFeature;
            public string[] disabledText;
        }

        private static Data _data;
        private static readonly Dictionary<string, string> Aliases = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly HashSet<string> DisabledText = new HashSet<string>(StringComparer.Ordinal);
        private static readonly Dictionary<string, string> Entries = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly System.Random Random = new System.Random();
        private static int _lastTip = -1;
        private static readonly Dictionary<string, string[]> Groups = new Dictionary<string, string[]>(StringComparer.Ordinal);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetState()
        {
            _data = null;
            Entries.Clear();
            Groups.Clear();
            Aliases.Clear();
            DisabledText.Clear();
            _lastTip = -1;
        }

        public static void EnsureLoaded()
        {
            if (_data != null) return;
            _data = new Data();
            Entries.Clear();
            Aliases.Clear();
            DisabledText.Clear();
            try
            {
                TextAsset asset = Resources.Load<TextAsset>(ResourcePath);
                if (asset == null) return;
                Data loaded = JsonUtility.FromJson<Data>(asset.text);
                if (loaded == null) return;
                _data = loaded;
                if (_data.aliases != null)
                    foreach (IdMap m in _data.aliases)
                        if (m != null && !string.IsNullOrEmpty(m.oldId) && !string.IsNullOrEmpty(m.newId))
                            Aliases[m.oldId] = m.newId;
                if (_data.disabledText != null)
                    foreach (string disabled in _data.disabledText)
                        if (!string.IsNullOrEmpty(disabled)) DisabledText.Add(disabled);
                if (_data.groups != null)
                    foreach (Group g in _data.groups)
                        if (g != null && !string.IsNullOrEmpty(g.key) && g.lines != null)
                            Groups[g.key] = g.lines;
                if (_data.entries != null)
                {
                    foreach (Entry e in _data.entries)
                    {
                        if (e != null && !string.IsNullOrEmpty(e.key) && !string.IsNullOrWhiteSpace(e.text))
                            Entries[e.key] = e.text;
                    }
                }
            }
            catch (Exception ex)
            {
                _data = new Data();
                Entries.Clear();
                Debug.LogWarning("[Gabagool Text] Using default text: " + ex.Message);
            }
        }

        public static StoryScene[] StoryScenes
        {
            get { EnsureLoaded(); return _data.scenes ?? Array.Empty<StoryScene>(); }
        }

        public static StoryScene FindScene(string id)
        {
            foreach (StoryScene scene in StoryScenes)
                if (scene != null && scene.id == id) return scene;
            return null;
        }

        public static IReadOnlyList<Achievement> Achievements
        {
            get { EnsureLoaded(); return _data.achievements ?? Array.Empty<Achievement>(); }
        }

        /// <summary>Formats named placeholders using alternating name/value arguments.</summary>
        public static string Format(string key, string fallback, params string[] values)
        {
            string result = Get(key, fallback);
            if (result == null || values == null) return result;
            for (int i = 0; i + 1 < values.Length; i += 2)
                result = result.Replace("{" + values[i] + "}", values[i + 1] ?? string.Empty);
            return result;
        }

        public static string ResolveKey(string key)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(key)) return key;
            if (key.StartsWith("menu.", StringComparison.Ordinal)) key = key.Substring(5);
            return Aliases.TryGetValue(key, out string canonical) ? canonical : key;
        }

        public static bool IsWired(string text)
        {
            EnsureLoaded();
            return !string.IsNullOrEmpty(text) && !DisabledText.Contains(text);
        }

        /// <summary>Returns stored text even when its gameplay feature is not available yet.</summary>
        public static bool TryGetStored(string key, out string text)
        {
            EnsureLoaded();
            text = null;
            if (string.IsNullOrEmpty(key)) return false;
            return Entries.TryGetValue(ResolveKey(key), out text);
        }

        public static string GetStored(string key, string fallback = "")
        {
            return TryGetStored(key, out string text) ? text : fallback;
        }

        public static bool TryGet(string key, out string text)
        {
            if (!TryGetStored(key, out text)) return false;
            if (DisabledText.Contains(text))
            {
                text = null;
                return false;
            }
            return true;
        }

        public static string Get(string key, string fallback = "")
        {
            return TryGet(key, out string text) ? text : fallback;
        }

        public static string Tooltip(string key, string fallback = "")
        {
            return Get(key + ".tooltip", fallback);
        }

        /// <summary>Preserves the capitalization style of the existing menu label.</summary>
        public static string Menu(string key, string fallback)
        {
            if (!TryGet(key, out string text)) return fallback;
            if (!string.IsNullOrEmpty(fallback) &&
                fallback == fallback.ToUpperInvariant() &&
                fallback != fallback.ToLowerInvariant())
                return text.ToUpperInvariant();
            return text;
        }

        public static Mentor[] Mentors { get { EnsureLoaded(); return _data.mentor ?? Array.Empty<Mentor>(); } }
        public static NpcLine[] NpcLines { get { EnsureLoaded(); return _data.npc ?? Array.Empty<NpcLine>(); } }
        public static string Hint(string key, string fallback = "") => Get(key + ".hint", fallback);

        public static string ObjectiveTitle(string id, string fallback = "") => Get("objective." + id + ".title", fallback);
        public static string ObjectiveDescription(string id, string fallback = "") => Get("objective." + id + ".description", fallback);

        public static string RivalTauntText(string situation, string speaker, string fallback = "")
        {
            EnsureLoaded();
            if (_data.rivals == null) return fallback;
            int count = 0;
            foreach (RivalTaunt r in _data.rivals)
                if (r != null && r.situation == situation && r.speaker == speaker && !string.IsNullOrWhiteSpace(r.text) && !DisabledText.Contains(r.text)) count++;
            if (count == 0) return fallback;
            int index = Random.Next(count);
            foreach (RivalTaunt r in _data.rivals)
                if (r != null && r.situation == situation && r.speaker == speaker && !string.IsNullOrWhiteSpace(r.text) && !DisabledText.Contains(r.text))
                    if (index-- == 0) return r.text;
            return fallback;
        }

        public static string RandomFrom(string group, string fallback = "")
        {
            EnsureLoaded();
            return !string.IsNullOrEmpty(group) && Groups.TryGetValue(group, out string[] lines)
                ? Pick(lines, fallback) : fallback;
        }

        public static Venue[] Venues { get { EnsureLoaded(); return _data.venues ?? Array.Empty<Venue>(); } }

        public static string RandomTip(string fallback = "")
        {
            EnsureLoaded();
            string[] tips = _data.tips;
            if (tips == null || tips.Length == 0) return fallback;
            int index;
            if (tips.Length == 1) index = 0;
            else if (_lastTip >= 0 && _lastTip < tips.Length)
            {
                index = Random.Next(tips.Length - 1);
                if (index >= _lastTip) index++;
            }
            else index = Random.Next(tips.Length);
            _lastTip = index;
            return string.IsNullOrWhiteSpace(tips[index]) ? fallback : tips[index];
        }

        public static string Pick(string[] lines, string fallback = "")
        {
            if (lines == null || lines.Length == 0) return fallback;
            EnsureLoaded();
            int count = 0;
            for (int i = 0; i < lines.Length; i++)
                if (!string.IsNullOrWhiteSpace(lines[i]) && !DisabledText.Contains(lines[i])) count++;
            if (count == 0) return fallback;
            if (count != lines.Length)
            {
                string[] available = new string[count];
                int n = 0;
                for (int i = 0; i < lines.Length; i++)
                    if (!string.IsNullOrWhiteSpace(lines[i]) && !DisabledText.Contains(lines[i]))
                        available[n++] = lines[i];
                lines = available;
            }
            string line = lines[Random.Next(lines.Length)];
            return string.IsNullOrWhiteSpace(line) ? fallback : line;
        }

        public static Venue FindVenue(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            foreach (Venue v in Venues)
                if (v != null && string.Equals(v.id, id, StringComparison.OrdinalIgnoreCase)) return v;
            return null;
        }

        // Names take precedence: optional businesses such as Pelican Meals can share
        // a scene index with one of the main catalog businesses.
        public static string BusinessId(int index, string name)
        {
            EnsureLoaded();
            if (_data.businesses == null) return null;
            foreach (NamedEntry b in _data.businesses)
                if (b != null && string.Equals(b.name, name, StringComparison.OrdinalIgnoreCase)) return b.id;
            if (string.IsNullOrEmpty(name) || name == "Business")
            {
                foreach (NamedEntry b in _data.businesses)
                    if (b != null && b.index >= 0 && b.index == index) return b.id;
            }
            else if (index >= 0)
            {
                // Unknown names retain their own identity rather than borrowing another business's text.
                return null;
            }
            return null;
        }

        public static string BusinessId(BusinessProperty business)
        {
            return business != null ? BusinessId(business.businessIndex, business.businessName) : null;
        }

        public static string BusinessDescription(BusinessProperty business, string fallback = "")
        {
            string id = BusinessId(business);
            return id != null ? Get("business." + id + ".description", fallback) : fallback;
        }

        public static string MissionId(string id, string title = null)
        {
            EnsureLoaded();
            if (_data.missions == null) return null;
            foreach (NamedEntry m in _data.missions)
            {
                if (m == null) continue;
                if ((!string.IsNullOrEmpty(id) && m.id == id) ||
                    (!string.IsNullOrEmpty(title) &&
                    (string.Equals(m.name, title, StringComparison.OrdinalIgnoreCase) ||
                     string.Equals(m.originalName, title, StringComparison.OrdinalIgnoreCase))))
                    return m.id;
            }
            return null;
        }

        public static string MissionDescription(string id, string title, string fallback)
        {
            string match = MissionId(id, title);
            return match != null ? Get("mission." + match + ".description", fallback) : fallback;
        }

        public static string Append(string original, string extra)
        {
            if (string.IsNullOrWhiteSpace(extra)) return original;
            if (string.IsNullOrWhiteSpace(original)) return extra;
            if (original.IndexOf(extra, StringComparison.Ordinal) >= 0) return original;
            return original + "\n" + extra;
        }
    }
}
