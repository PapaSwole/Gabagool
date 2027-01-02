using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Art.CC0
{
    /// <summary>
    /// Applies the CC0 golden-hour HDRI as sky and reflection source.
    /// Night restores the existing TimeOfDay sky so VegasNightVolume stays intact.
    /// </summary>
    public static class Cc0GoldenHourHdri
    {
        const string LibraryResource = "Cc0LightingLibrary";

        static Cc0LightingLibrary _lib;
        static Material _skyInstance;
        static Material _savedSky;
        static DefaultReflectionMode _savedReflectionMode;
        static Texture _savedCustomReflection;
        static bool _applied;
        static bool _captured;

        public static void ApplyGoldenSky(float golden)
        {
            if (golden <= 0.001f)
                return;

            Cc0LightingLibrary lib = Load();
            if (lib == null || lib.skyboxMaterial == null || lib.hdri == null)
                return;

            CaptureIfNeeded();
            if (_skyInstance == null)
            {
                _skyInstance = new Material(lib.skyboxMaterial) { name = "FabioBot19_GoldenHourHdriSky" };
                if (_skyInstance.HasProperty("_Tex"))
                    _skyInstance.SetTexture("_Tex", lib.hdri);
            }

            if (_skyInstance.HasProperty("_Exposure"))
                _skyInstance.SetFloat("_Exposure", Mathf.Lerp(0.92f, 1.08f, golden));
            if (_skyInstance.HasProperty("_Tint"))
                _skyInstance.SetColor("_Tint", Color.Lerp(new Color(1f, 0.98f, 0.95f), new Color(1f, 0.90f, 0.78f), golden));

            RenderSettings.skybox = _skyInstance;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            DynamicGI.UpdateEnvironment();
            _applied = true;
        }

        public static void RestoreNightSky()
        {
            if (!_applied)
                return;

            Material nightSky = FindTimeOfDaySky();
            if (nightSky != null)
                RenderSettings.skybox = nightSky;
            else if (_savedSky != null)
                RenderSettings.skybox = _savedSky;

            RenderSettings.defaultReflectionMode = _savedReflectionMode;
            if (_savedCustomReflection != null)
                RenderSettings.customReflectionTexture = _savedCustomReflection;
            DynamicGI.UpdateEnvironment();
            _applied = false;
        }

        static void CaptureIfNeeded()
        {
            if (_captured)
                return;
            _savedSky = RenderSettings.skybox;
            _savedReflectionMode = RenderSettings.defaultReflectionMode;
            _savedCustomReflection = RenderSettings.customReflectionTexture;
            _captured = true;
        }

        static Material FindTimeOfDaySky()
        {
            Material[] mats = Resources.FindObjectsOfTypeAll<Material>();
            for (int i = 0; i < mats.Length; i++)
            {
                Material mat = mats[i];
                if (mat != null && mat.name.Contains("TimeOfDay"))
                    return mat;
            }
            return null;
        }

        static Cc0LightingLibrary Load()
        {
            if (_lib == null)
                _lib = Resources.Load<Cc0LightingLibrary>(LibraryResource);
            return _lib;
        }
    }
}
