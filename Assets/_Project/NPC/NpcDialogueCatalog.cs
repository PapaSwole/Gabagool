using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Loads writer-facing dialogue JSON from Resources, with an Editor file fallback.
    /// </summary>
    public static class NpcDialogueCatalog
    {
        public const string DialogueResourcesPath = "GabagoolNpc/npc_dialogue";
        public const string RoutineResourcesPath = "GabagoolNpc/npc_routines";
        public const string DialogueAssetPath = "Assets/_Project/NPC/Data/npc_dialogue.json";
        public const string RoutineAssetPath = "Assets/_Project/NPC/Data/npc_routines.json";

        private static NpcDialogueFile _dialogue;
        private static NpcRoutineFile _routines;
        private static Dictionary<string, NpcArchetypeDialogue> _byArchetype;
        private static Dictionary<string, NpcCategoryDialogue> _byCategory;
        private static Dictionary<string, NpcQuestDefinition> _quests;

        public static NpcDialogueFile Dialogue
        {
            get
            {
                EnsureLoaded();
                return _dialogue;
            }
        }

        public static NpcRoutineFile Routines
        {
            get
            {
                EnsureLoaded();
                return _routines;
            }
        }

        public static void EnsureLoaded()
        {
            if (_dialogue != null && _routines != null)
                return;

            _dialogue = ParseDialogue(LoadText(DialogueResourcesPath, DialogueAssetPath));
            _routines = ParseRoutines(LoadText(RoutineResourcesPath, RoutineAssetPath));
            Index();
        }

        public static NpcCategoryDialogue Category(string category)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(category) || _byCategory == null)
                return null;
            _byCategory.TryGetValue(category, out NpcCategoryDialogue bank);
            return bank;
        }

        public static NpcArchetypeDialogue Archetype(string archetypeId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(archetypeId) || _byArchetype == null)
                return null;
            _byArchetype.TryGetValue(archetypeId, out NpcArchetypeDialogue bank);
            return bank;
        }

        public static NpcQuestDefinition Quest(string questId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(questId) || _quests == null)
                return null;
            _quests.TryGetValue(questId, out NpcQuestDefinition quest);
            return quest;
        }

        public static NpcQuestDefinition[] AllQuests
        {
            get
            {
                EnsureLoaded();
                return _dialogue != null && _dialogue.quests != null
                    ? _dialogue.quests
                    : System.Array.Empty<NpcQuestDefinition>();
            }
        }

        public static string PickLine(NpcPersona persona, string kind, int salt, bool highAffinity)
        {
            EnsureLoaded();
            string[] lines = LinesFor(persona, kind, highAffinity);
            if (lines == null || lines.Length == 0)
                return FallbackLine(kind);
            int index = Mathf.Abs(salt) % lines.Length;
            return lines[index];
        }

        public static NpcRoutineSlot SlotFor(string category, float hours)
        {
            EnsureLoaded();
            NpcRoutineCategory match = null;
            if (_routines != null && _routines.categories != null)
            {
                for (int i = 0; i < _routines.categories.Length; i++)
                {
                    if (_routines.categories[i] != null &&
                        string.Equals(_routines.categories[i].id, category, System.StringComparison.OrdinalIgnoreCase))
                    {
                        match = _routines.categories[i];
                        break;
                    }
                }
            }

            if (match == null || match.slots == null || match.slots.Length == 0)
                return DefaultSlot(hours);

            float h = hours;
            while (h < 0f) h += 24f;
            while (h >= 24f) h -= 24f;

            for (int i = 0; i < match.slots.Length; i++)
            {
                NpcRoutineSlot slot = match.slots[i];
                if (slot == null)
                    continue;
                if (ContainsHour(slot.startHour, slot.endHour, h))
                    return slot;
            }

            return match.slots[0];
        }

        public static string BuildingIdForHint(string hint)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(hint) || _routines == null || _routines.buildingHints == null)
                return null;
            for (int i = 0; i < _routines.buildingHints.Length; i++)
            {
                NpcBuildingHint row = _routines.buildingHints[i];
                if (row != null && string.Equals(row.hint, hint, System.StringComparison.OrdinalIgnoreCase))
                    return row.buildingId;
            }
            return null;
        }

        private static string[] LinesFor(NpcPersona persona, string kind, bool highAffinity)
        {
            if (highAffinity && kind == "greetings")
            {
                string[] high = Collect(persona, "highAffinity");
                if (high != null && high.Length > 0)
                    return high;
            }

            return Collect(persona, kind);
        }

        private static string[] Collect(NpcPersona persona, string kind)
        {
            if (persona != null)
            {
                NpcArchetypeDialogue arch = Archetype(persona.ArchetypeId);
                string[] fromArch = Field(arch, kind);
                if (fromArch != null && fromArch.Length > 0)
                    return fromArch;

                NpcCategoryDialogue cat = Category(persona.Category);
                string[] fromCat = Field(cat, kind);
                if (fromCat != null && fromCat.Length > 0)
                    return fromCat;
            }

            return Field(_dialogue != null ? _dialogue.fallback : null, kind);
        }

        private static string[] Field(NpcLineBank bank, string kind)
        {
            if (bank == null)
                return null;
            return Field(bank.greetings, bank.gossip, bank.tips, bank.requests, bank.farewells, bank.highAffinity, kind);
        }

        private static string[] Field(NpcCategoryDialogue bank, string kind)
        {
            if (bank == null)
                return null;
            return Field(bank.greetings, bank.gossip, bank.tips, bank.requests, bank.farewells, bank.highAffinity, kind);
        }

        private static string[] Field(NpcArchetypeDialogue bank, string kind)
        {
            if (bank == null)
                return null;
            return Field(bank.greetings, bank.gossip, bank.tips, bank.requests, bank.farewells, bank.highAffinity, kind);
        }

        private static string[] Field(string[] greetings, string[] gossip, string[] tips, string[] requests, string[] farewells, string[] highAffinity, string kind)
        {
            switch (kind)
            {
                case "gossip": return gossip;
                case "tips": return tips;
                case "requests": return requests;
                case "farewells": return farewells;
                case "highAffinity": return highAffinity;
                default: return greetings;
            }
        }

        private static string FallbackLine(string kind)
        {
            if (kind == "gossip")
                return "This block talks louder than the signs.";
            if (kind == "tips")
                return "Eat first. The slots can wait.";
            if (kind == "requests")
                return "If you're walking anyway, check the diner for me.";
            if (kind == "farewells")
                return "See you under a better sign.";
            return "Hey. You look like you have a minute.";
        }

        private static bool ContainsHour(float start, float end, float hours)
        {
            if (Mathf.Approximately(start, end))
                return true;
            if (start < end)
                return hours >= start && hours < end;
            return hours >= start || hours < end;
        }

        private static NpcRoutineSlot DefaultSlot(float hours)
        {
            if (hours >= 11f && hours < 15f)
                return new NpcRoutineSlot { startHour = 11, endHour = 15, activity = "eat", buildingHint = "diner" };
            if (hours >= 19f || hours < 6f)
                return new NpcRoutineSlot { startHour = 19, endHour = 6, activity = "gamble", buildingHint = "club" };
            return new NpcRoutineSlot { startHour = 6, endHour = 11, activity = "commute", buildingHint = "" };
        }

        private static void Index()
        {
            _byArchetype = new Dictionary<string, NpcArchetypeDialogue>();
            _byCategory = new Dictionary<string, NpcCategoryDialogue>();
            _quests = new Dictionary<string, NpcQuestDefinition>();
            if (_dialogue == null)
                return;

            if (_dialogue.archetypes != null)
            {
                for (int i = 0; i < _dialogue.archetypes.Length; i++)
                {
                    NpcArchetypeDialogue row = _dialogue.archetypes[i];
                    if (row != null && !string.IsNullOrEmpty(row.id))
                        _byArchetype[row.id] = row;
                }
            }

            if (_dialogue.categories != null)
            {
                for (int i = 0; i < _dialogue.categories.Length; i++)
                {
                    NpcCategoryDialogue row = _dialogue.categories[i];
                    if (row != null && !string.IsNullOrEmpty(row.id))
                        _byCategory[row.id] = row;
                }
            }

            if (_dialogue.quests != null)
            {
                for (int i = 0; i < _dialogue.quests.Length; i++)
                {
                    NpcQuestDefinition row = _dialogue.quests[i];
                    if (row != null && !string.IsNullOrEmpty(row.id))
                        _quests[row.id] = row;
                }
            }
        }

        private static NpcDialogueFile ParseDialogue(string json)
        {
            if (string.IsNullOrEmpty(json))
            {
                Debug.LogWarning("[Gabagool NPC] Dialogue JSON missing; using fallbacks.");
                return new NpcDialogueFile
                {
                    fallback = new NpcLineBank(),
                    categories = System.Array.Empty<NpcCategoryDialogue>(),
                    archetypes = System.Array.Empty<NpcArchetypeDialogue>(),
                    quests = System.Array.Empty<NpcQuestDefinition>()
                };
            }

            NpcDialogueFile file = JsonUtility.FromJson<NpcDialogueFile>(json);
            return file ?? new NpcDialogueFile();
        }

        private static NpcRoutineFile ParseRoutines(string json)
        {
            if (string.IsNullOrEmpty(json))
                return new NpcRoutineFile { tickSeconds = 1.6f, categories = System.Array.Empty<NpcRoutineCategory>() };

            NpcRoutineFile file = JsonUtility.FromJson<NpcRoutineFile>(json);
            return file ?? new NpcRoutineFile { tickSeconds = 1.6f };
        }

        private static string LoadText(string resourcesPath, string assetPath)
        {
            TextAsset asset = Resources.Load<TextAsset>(resourcesPath);
            if (asset != null)
                return asset.text;

#if UNITY_EDITOR
            if (System.IO.File.Exists(assetPath))
                return System.IO.File.ReadAllText(assetPath);
#endif
            return null;
        }
    }
}
