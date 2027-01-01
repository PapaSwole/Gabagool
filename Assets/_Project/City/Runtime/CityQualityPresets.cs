using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Gabagool.City
{
    public enum CityQualityTier
    {
        Low = 0,
        Medium = 1,
        High = 2
    }

    /// <summary>
    /// Runtime Low/Medium/High rendering and streaming budgets.
    /// The existing settings menu cannot host a quality row without editing
    /// Assets/_Project/Scripts/, so Kota can call <see cref="Apply"/> from gameplay UI.
    /// </summary>
    public static class CityQualityPresets
    {
        public const string PrefKey = "Gabagool.CityQualityTier";

        public static CityQualityTier Current { get; private set; } = CityQualityTier.High;
        public static event System.Action<CityQualityTier> Changed;

        public static CityQualityTier LoadSaved()
        {
            int stored = PlayerPrefs.GetInt(PrefKey, (int)CityQualityTier.High);
            if (stored < 0 || stored > 2)
                stored = (int)CityQualityTier.High;
            return (CityQualityTier)stored;
        }

        public static void ApplySaved()
        {
            Apply(LoadSaved(), persist: false);
        }

        public static void Apply(CityQualityTier tier, bool persist = true)
        {
            Current = tier;
            if (persist)
            {
                PlayerPrefs.SetInt(PrefKey, (int)tier);
                PlayerPrefs.Save();
            }

            switch (tier)
            {
                case CityQualityTier.Low:
                    ApplyLow();
                    break;
                case CityQualityTier.Medium:
                    ApplyMedium();
                    break;
                default:
                    ApplyHigh();
                    break;
            }

            CityRenderBudget budget = Object.FindAnyObjectByType<CityRenderBudget>();
            if (budget != null)
                budget.ApplyTier(tier);

            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
            {
                if (tier == CityQualityTier.Low)
                    streamer.SetLoadRadius(256f);
                else if (tier == CityQualityTier.Medium)
                    streamer.SetLoadRadius(320f);
                else
                    streamer.SetLoadRadius(384f);
            }

            Changed?.Invoke(tier);
        }

        private static void ApplyLow()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 256f;
            QualitySettings.lodBias = 0.7f;
            QualitySettings.globalTextureMipmapLimit = 1;
            ApplyUrp(shadowDistance: 35f, cascades: 1, additionalLights: 1);
        }

        private static void ApplyMedium()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 384f;
            QualitySettings.lodBias = 1f;
            QualitySettings.globalTextureMipmapLimit = 0;
            ApplyUrp(shadowDistance: 55f, cascades: 2, additionalLights: 2);
        }

        private static void ApplyHigh()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 512f;
            QualitySettings.lodBias = 1.4f;
            QualitySettings.globalTextureMipmapLimit = 0;
            ApplyUrp(shadowDistance: 70f, cascades: 4, additionalLights: 2);
        }

        private static void ApplyUrp(float shadowDistance, int cascades, int additionalLights)
        {
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp == null)
                return;

            urp.maxAdditionalLightsCount = additionalLights;
            ApplyShadowVolume(shadowDistance, cascades);
        }

        private static Volume _shadowVolume;

        private static void ApplyShadowVolume(float shadowDistance, int cascades)
        {
            if (_shadowVolume == null)
            {
                var go = new GameObject("CityShadowVolume");
                Object.DontDestroyOnLoad(go);
                _shadowVolume = go.AddComponent<Volume>();
                _shadowVolume.isGlobal = true;
                _shadowVolume.priority = 80f;
                _shadowVolume.profile = ScriptableObject.CreateInstance<VolumeProfile>();
                _shadowVolume.profile.Add<ShadowsVolumeOverride>(true);
            }

            if (_shadowVolume.profile != null &&
                _shadowVolume.profile.TryGet(out ShadowsVolumeOverride shadows))
            {
                shadows.maxShadowDistance.Override(shadowDistance);
                shadows.cascadeCount.Override(cascades);
            }
        }
    }
}
