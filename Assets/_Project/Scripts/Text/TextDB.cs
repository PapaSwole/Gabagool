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
        [Serializable] public class NamedEntry { public string id; public string name; public int index = -1; }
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
            public Group[] groups; public Achievement[] achievements;
        }

        private static Data _data;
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
            _lastTip = -1;
        }

        public static void EnsureLoaded()
        {
            if (_data != null) return;
            _data = new Data();
            Entries.Clear();
            try
            {
                TextAsset asset = Resources.Load<TextAsset>(ResourcePath);
                if (asset == null) return;
                Data loaded = JsonUtility.FromJson<Data>(asset.text);
                if (loaded == null) return;
                _data = loaded;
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

        public static bool TryGet(string key, out string text)
        {
            EnsureLoaded();
            text = null;
            if (string.IsNullOrEmpty(key)) return false;
            if (key.StartsWith("menu.", StringComparison.Ordinal)) key = key.Substring(5);
            return Entries.TryGetValue(key, out text);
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
                if (r != null && r.situation == situation && r.speaker == speaker && !string.IsNullOrWhiteSpace(r.text)) count++;
            if (count == 0) return fallback;
            int index = Random.Next(count);
            foreach (RivalTaunt r in _data.rivals)
                if (r != null && r.situation == situation && r.speaker == speaker && !string.IsNullOrWhiteSpace(r.text))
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
                    (!string.IsNullOrEmpty(title) && string.Equals(m.name, title, StringComparison.OrdinalIgnoreCase)))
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
