using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Interiors.LA.Lighting
{
    /// <summary>
    /// Per-category URP interior look: volume profile, ambient fill, probe spacing,
    /// and a hard cap on realtime lights so kits stay cheap after the full map loads.
    /// </summary>
    [CreateAssetMenu(
        fileName = "LAInteriorLightingPreset",
        menuName = "Gabagool/LA Interiors/Lighting Preset")]
    public sealed class LAInteriorLightingPreset : ScriptableObject
    {
        public string categoryName = "Retail";
        public VolumeProfile volumeProfile;
        public Color ambientSkyColor = new Color(0.42f, 0.44f, 0.48f);
        public Color ambientEquatorColor = new Color(0.36f, 0.34f, 0.32f);
        public Color ambientGroundColor = new Color(0.16f, 0.15f, 0.14f);
        public Color bakedLightColor = new Color(1f, 0.96f, 0.90f);
        public float bakedLightIntensity = 1.35f;
        public float bakedLightTemperature = 4200f;
        public int maxRealtimeLights = 2;
        public float reflectionIntensity = 1f;
        public float probeSpacing = 2f;
        public float ceilingHeight = 3.6f;
    }
}
