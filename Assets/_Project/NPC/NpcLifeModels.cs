using System;

namespace Gabagool.NpcLife
{
    [Serializable]
    public class NpcLineBank
    {
        public string[] greetings;
        public string[] gossip;
        public string[] tips;
        public string[] requests;
        public string[] farewells;
        public string[] highAffinity;
    }

    [Serializable]
    public class NpcCategoryDialogue
    {
        public string id;
        public string[] traits;
        public string job;
        public string[] greetings;
        public string[] gossip;
        public string[] tips;
        public string[] requests;
        public string[] farewells;
        public string[] highAffinity;
    }

    [Serializable]
    public class NpcArchetypeDialogue
    {
        public string id;
        public string[] greetings;
        public string[] gossip;
        public string[] tips;
        public string[] requests;
        public string[] farewells;
        public string[] highAffinity;
    }

    [Serializable]
    public class NpcQuestDefinition
    {
        public string id;
        public string kind;
        public string target;
        public string targetB;
        public string title;
        public string body;
        public int cash;
        public int affinity;
    }

    [Serializable]
    public class NpcDialogueFile
    {
        public NpcLineBank fallback;
        public NpcCategoryDialogue[] categories;
        public NpcArchetypeDialogue[] archetypes;
        public NpcQuestDefinition[] quests;
    }

    [Serializable]
    public class NpcRoutineSlot
    {
        public float startHour;
        public float endHour;
        public string activity;
        public string buildingHint;
    }

    [Serializable]
    public class NpcRoutineCategory
    {
        public string id;
        public NpcRoutineSlot[] slots;
    }

    [Serializable]
    public class NpcBuildingHint
    {
        public string hint;
        public string buildingId;
        public string nameContains;
    }

    [Serializable]
    public class NpcRoutineFile
    {
        public float tickSeconds = 1.6f;
        public NpcRoutineCategory[] categories;
        public NpcBuildingHint[] buildingHints;
    }

    [Serializable]
    public class NpcAffinityEntry
    {
        public string npcId;
        public int value;
    }

    [Serializable]
    public class NpcQuestProgress
    {
        public string questId;
        public string npcId;
        public string npcName;
        public string kind;
        public string target;
        public string targetB;
        public string title;
        public string body;
        public int cash;
        public int affinity;
        public int state;
        public int step;
    }

    [Serializable]
    public class NpcPlayerSave
    {
        public int companyId;
        public NpcAffinityEntry[] affinities;
        public NpcQuestProgress[] quests;
    }

    [Serializable]
    public class NpcLifeSaveDto
    {
        public NpcPlayerSave[] players;
    }

    public static class NpcQuestState
    {
        public const int Offered = 0;
        public const int Active = 1;
        public const int Complete = 2;
    }

    /// <summary>
    /// Stable identity for one spawned pedestrian. Built from the design roster.
    /// </summary>
    public sealed class NpcPersona
    {
        public string NpcId;
        public string DisplayName;
        public string ShortTag;
        public string ArchetypeId;
        public string ArchetypeName;
        public string Category;
        public string Job;
        public string HomeDistrict;
        public string Tagline;
        public string[] Traits;
        public string[] Catchphrases;
        public int Seed;
    }
}
