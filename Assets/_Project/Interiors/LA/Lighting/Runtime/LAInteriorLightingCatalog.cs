using UnityEngine;

namespace Gabagool.Interiors.LA.Lighting
{
    /// <summary>
    /// Registry of the nine LA interior lighting presets. Kits look up a preset by
    /// category name so this assembly never duplicates Core enum types.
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

            return presets.Length > 0 ? presets[0] : null;
        }
    }
}
