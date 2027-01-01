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
            ApplyUrp(shadowDistance: 90f, cascades: 4, additionalLights: 2);
        }

        private static void ApplyUrp(float shadowDistance, int cascades, int additionalLights)
        {
            UniversalRenderPipelineAsset urp = EnsureRuntimePipelineCopy();
            if (urp == null)
                return;

            urp.maxAdditionalLightsCount = additionalLights;
            urp.shadowDistance = shadowDistance;
            urp.shadowCascadeCount = cascades;
        }

        private static RenderPipelineAsset _originalPipeline;
        private static UniversalRenderPipelineAsset _runtimePipeline;
        private static bool _restoreHooked;

        private static UniversalRenderPipelineAsset EnsureRuntimePipelineCopy()
        {
            if (_runtimePipeline != null)
                return _runtimePipeline;

            var current = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (current == null)
                current = QualitySettings.renderPipeline as UniversalRenderPipelineAsset;
            if (current == null)
                return null;

            _originalPipeline = QualitySettings.renderPipeline != null
                ? QualitySettings.renderPipeline
                : GraphicsSettings.defaultRenderPipeline;
            _runtimePipeline = Object.Instantiate(current);
            _runtimePipeline.name = current.name + " (Runtime)";
            QualitySettings.renderPipeline = _runtimePipeline;

            if (!_restoreHooked)
            {
                Application.quitting += RestoreOriginalPipeline;
                _restoreHooked = true;
            }

            return _runtimePipeline;
        }

        private static void RestoreOriginalPipeline()
        {
            if (_originalPipeline != null)
                QualitySettings.renderPipeline = _originalPipeline;

            if (_runtimePipeline != null)
            {
                Object.Destroy(_runtimePipeline);
                _runtimePipeline = null;
            }
        }
    }
}
