using UnityEngine;

namespace Gabagool.Interiors.LA.Lighting
{
    /// <summary>
    /// Registry of interior lighting presets, including Vegas categories appended
    /// to LAInteriorCategory. Lookup is by category name so this assembly never
    /// duplicates Core enum types.
    /// </summary>
    [CreateAssetMenu(
        fileName = "LAInteriorLightingCatalog",
        menuName = "Gabagool/LA Interiors/Lighting Catalog")]
    public sealed class LAInteriorLightingCatalog : ScriptableObject
    {
        public LAInteriorLightingPreset[] presets = new LAInteriorLightingPreset[0];

        public LAInteriorLightingPreset Find(string categoryName)
        {
            if (presets == null || string.IsNullOrEmpty(categoryName))
                return null;

            for (int i = 0; i < presets.Length; i++)
            {
                LAInteriorLightingPreset preset = presets[i];
                if (preset != null &&
                    string.Equals(preset.categoryName, categoryName, System.StringComparison.OrdinalIgnoreCase))
                {
                    return preset;
                }
            }

            string alias = Alias(categoryName);
            if (!string.Equals(alias, categoryName, System.StringComparison.OrdinalIgnoreCase))
                return Find(alias);

            return null;
        }

        static string Alias(string categoryName)
        {
            if (string.Equals(categoryName, "CasinoFloor", System.StringComparison.OrdinalIgnoreCase))
                return "Casino";
            if (string.Equals(categoryName, "Wedding", System.StringComparison.OrdinalIgnoreCase))
                return "WeddingChapel";
            if (string.Equals(categoryName, "Pawn", System.StringComparison.OrdinalIgnoreCase))
                return "PawnShop";
            return categoryName;
        }
    }
}
