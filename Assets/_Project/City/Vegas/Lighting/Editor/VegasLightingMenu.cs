#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    public static class VegasLightingMenu
    {
        [MenuItem("Tools/Gabagool/Lighting/Apply Vegas Day")]
        public static void ApplyDay()
        {
            ApplyHour(13f, "day");
        }

        [MenuItem("Tools/Gabagool/Lighting/Apply Vegas Night")]
        public static void ApplyNight()
        {
            ApplyHour(22f, "night");
        }

        [MenuItem("Tools/Gabagool/Lighting/Bake Vegas Reflection Probes")]
        public static void BakeProbes()
        {
            int baked = 0;
            ReflectionProbe[] probes = Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None);
            foreach (ReflectionProbe probe in probes)
            {
                if (probe == null || !probe.name.StartsWith("VegasReflection_"))
                    continue;
                if (probe.mode == ReflectionProbeMode.Baked)
                {
                    Lightmapping.BakeReflectionProbe(probe, "Assets/_Project/City/Vegas/Lighting/Generated/" + probe.name + ".exr");
                    baked++;
                }
            }

            EditorUtility.DisplayDialog("Vegas lighting", "Baked " + baked + " reflection probes.", "OK");
        }

        [MenuItem("Tools/Gabagool/Performance/Load Vegas Valley Up Front")]
        public static void LoadValley()
        {
            VegasLightingBootstrap.TryInstall();
            EditorUtility.DisplayDialog(
                "Vegas valley load",
                "Streaming is disabled and the up-front loader is installed. Enter Play to additive-load every Vegas cell in Build Settings.",
                "OK");
        }

        private static void ApplyHour(float hour, string label)
        {
            VegasLightingBootstrap.TryInstall();
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            Debug.Log("Vegas lighting preset " + label + " at hour " + hour + " in " + SceneManager.GetActiveScene().name);
        }
    }
}
#endif
