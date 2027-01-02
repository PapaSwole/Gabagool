using UnityEngine;

namespace Gabagool.Interiors.LA
{
    [System.Serializable]
    public class LAInteriorStaffSlot
    {
        public LAInteriorStaffRole role = LAInteriorStaffRole.Clerk;
        [Tooltip("Normalized floor UV. X is left-right, Y is door-to-back.")]
        public Vector2 uv = new Vector2(0.5f, 0.72f);
        public float yawOffset;
        public int seedSalt;
    }

    /// <summary>
    /// Default staff, patron, audio, and prop layout for one business category.
    /// Auto-place reads this; kit prefabs stay owned by the category squads.
    /// </summary>
    [CreateAssetMenu(menuName = "Gabagool/LA Interiors/Ambience Config", fileName = "LAInteriorAmbienceConfig")]
    public class LAInteriorAmbienceConfig : ScriptableObject
    {
        public string categoryName = "Retail";
        public LAInteriorStaffSlot[] slotsS;
        public LAInteriorStaffSlot[] slotsM;
        public LAInteriorStaffSlot[] slotsL;
        public string ambienceResource;
        public string accentResource;
        public string oneShotResource;
        public string[] floorOneShots;
        public float ambienceVolume = 0.22f;
        public float accentVolume = 0.12f;
        public bool casinoFloor;
        public bool spawnCeilingFan = true;
        public bool spawnNeon = true;
        public bool spawnRegister = true;
        public Color neonColor = new Color(1f, 0.25f, 0.55f);
        public int maxBodiesS = 4;
        public int maxBodiesM = 8;
        public int maxBodiesL = 14;

        public LAInteriorStaffSlot[] SlotsForSize(string sizeName)
        {
            if (string.Equals(sizeName, "S", System.StringComparison.OrdinalIgnoreCase))
                return slotsS ?? System.Array.Empty<LAInteriorStaffSlot>();
            if (string.Equals(sizeName, "L", System.StringComparison.OrdinalIgnoreCase))
                return slotsL ?? System.Array.Empty<LAInteriorStaffSlot>();
            return slotsM ?? System.Array.Empty<LAInteriorStaffSlot>();
        }

        public int MaxBodies(string sizeName)
        {
            if (string.Equals(sizeName, "S", System.StringComparison.OrdinalIgnoreCase))
                return Mathf.Max(1, maxBodiesS);
            if (string.Equals(sizeName, "L", System.StringComparison.OrdinalIgnoreCase))
                return Mathf.Max(1, maxBodiesL);
            return Mathf.Max(1, maxBodiesM);
        }

        public static LAInteriorAmbienceConfig Load(string categoryName)
        {
            if (string.IsNullOrEmpty(categoryName))
                categoryName = "Retail";
            LAInteriorAmbienceConfig config = Resources.Load<LAInteriorAmbienceConfig>("LAInteriorAmbience/" + categoryName);
            if (config != null)
                return config;
            return null;
        }
    }
}
