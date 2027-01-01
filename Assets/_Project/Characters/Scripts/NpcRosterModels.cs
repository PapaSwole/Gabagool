using System;

namespace Gabagool.Characters
{
    [Serializable]
    public class NpcNamedVariant
    {
        public string name;
        public string tagline;
    }

    [Serializable]
    public class NpcAppearanceOptions
    {
        public string[] body_types;
        public int[] age_range;
        public string skin_tones;
        public string[] hair;
        public string[] facial_hair;
        public string[] top;
        public string[] bottom;
        public string[] shoes;
        public string[] outerwear;
        public string[] headwear;
        public string[] eyewear;
        public string[] accessories;
    }

    [Serializable]
    public class NpcPalette
    {
        public string[] primary;
        public string[] secondary;
        public string[] accent;
    }

    [Serializable]
    public class NpcArchetype
    {
        public string id;
        public string name;
        public string category;
        public string description;
        public string role;
        public string gameplay;
        public string spend_tier;
        public string[] districts;
        public string[] time_of_day;
        public int spawn_weight;
        public NpcAppearanceOptions appearance;
        public NpcPalette palette;
        public string[] animations;
        public string[] barks;
        public NpcNamedVariant[] named_variants;
    }

    [Serializable]
    public class NpcRosterFile
    {
        public NpcArchetype[] items;
    }
}
