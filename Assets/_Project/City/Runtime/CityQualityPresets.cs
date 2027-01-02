using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Gabagool.City
{
    public enum CityQualityTier
    {
        Low = 0,
        Medium = 1,
        High = 2,
        Potato = 3
    }

    /// <summary>
    /// Runtime Potato/Low/Medium/High rendering and streaming budgets.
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
            if (stored < 0 || stored > 3)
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
                case CityQualityTier.Potato:
                    ApplyPotato();
                    break;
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

            CityCellViewCuller culler = Object.FindAnyObjectByType<CityCellViewCuller>();
            if (culler != null)
                culler.ApplyTier(tier);

            CityBuildingLodBudget lod = Object.FindAnyObjectByType<CityBuildingLodBudget>();
            if (lod != null)
                lod.ApplyTier(tier);

            CityLightNeonBudget lights = Object.FindAnyObjectByType<CityLightNeonBudget>();
            if (lights != null)
                lights.ApplyTier(tier);

            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
            {
                if (tier == CityQualityTier.Potato)
                {
                    streamer.SetLoadRadius(224f);
                    streamer.ApplyViewSettings(128f, 8f, 0.6f);
                }
                else if (tier == CityQualityTier.Low)
                {
                    streamer.SetLoadRadius(256f);
                    streamer.ApplyViewSettings(144f, 12f, 1f);
                }
                else if (tier == CityQualityTier.Medium)
                {
                    streamer.SetLoadRadius(320f);
                    streamer.ApplyViewSettings(160f, 16f, 1.5f);
                }
                else
                {
                    streamer.SetLoadRadius(384f);
                    streamer.ApplyViewSettings(160f, 24f, 2f);
                }
            }

            Changed?.Invoke(tier);
        }

        private static void ApplyPotato()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 128f;
            QualitySettings.lodBias = 0.45f;
            QualitySettings.globalTextureMipmapLimit = 2;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 45;
            ApplyUrp(shadowDistance: 0f, cascades: 1, additionalLights: 0, renderScale: 0.65f, msaa: 1, postProcessing: false);
        }

        private static void ApplyLow()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 256f;
            QualitySettings.lodBias = 0.7f;
            QualitySettings.globalTextureMipmapLimit = 1;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 60;
            ApplyUrp(shadowDistance: 35f, cascades: 1, additionalLights: 1, renderScale: 0.85f, msaa: 1, postProcessing: true);
        }

        private static void ApplyMedium()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 384f;
            QualitySettings.lodBias = 1f;
            QualitySettings.globalTextureMipmapLimit = 0;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 60;
            ApplyUrp(shadowDistance: 55f, cascades: 2, additionalLights: 2, renderScale: 1f, msaa: 1, postProcessing: true);
        }

        private static void ApplyHigh()
        {
            QualitySettings.streamingMipmapsActive = true;
            QualitySettings.streamingMipmapsMemoryBudget = 512f;
            QualitySettings.lodBias = 1.4f;
            QualitySettings.globalTextureMipmapLimit = 0;
            QualitySettings.vSyncCount = 1;
            Application.targetFrameRate = -1;
            ApplyUrp(shadowDistance: 90f, cascades: 4, additionalLights: 2, renderScale: 1f, msaa: 2, postProcessing: true);
        }

        private static void ApplyUrp(float shadowDistance, int cascades, int additionalLights, float renderScale, int msaa, bool postProcessing)
        {
            UniversalRenderPipelineAsset urp = EnsureRuntimePipelineCopy();
            if (urp != null)
            {
                urp.maxAdditionalLightsCount = additionalLights;
                urp.shadowDistance = shadowDistance;
                urp.shadowCascadeCount = cascades;
                urp.renderScale = renderScale;
                urp.msaaSampleCount = msaa;
            }

            ApplyPostProcessing(postProcessing);
        }

        private static void ApplyPostProcessing(bool enabled)
        {
            Camera[] cameras = Camera.allCameras;
            for (int i = 0; i < cameras.Length; i++)
            {
                Camera camera = cameras[i];
                if (camera == null)
                    continue;
                var data = camera.GetComponent<UniversalAdditionalCameraData>();
                if (data != null)
                    data.renderPostProcessing = enabled;
            }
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
