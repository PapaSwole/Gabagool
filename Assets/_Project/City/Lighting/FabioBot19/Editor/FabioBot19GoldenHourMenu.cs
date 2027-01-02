#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Applies the Fabio-bot-19 golden-hour sun, ambient, fog, and volume to the open scene.
    /// </summary>
    public static class FabioBot19GoldenHourMenu
    {
        [MenuItem("Tools/Gabagool/Lighting/Apply Fabio-bot-19 Golden Hour")]
        public static void ApplyMenu()
        {
            ApplyToOpenScene();
            EditorUtility.DisplayDialog(
                "Fabio-bot-19 Golden Hour",
                "Applied golden-hour sun, cool sky fill, desert haze, and the golden-hour Volume profile to " +
                SceneManager.GetActiveScene().name + ".",
                "OK");
        }

        public static void ApplyToOpenScene()
        {
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = new Color(0.72f, 0.64f, 0.54f);
            RenderSettings.fogDensity = 0.0024f;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.38f, 0.52f, 0.78f);
            RenderSettings.ambientEquatorColor = new Color(0.55f, 0.48f, 0.42f);
            RenderSettings.ambientGroundColor = new Color(0.22f, 0.16f, 0.12f);
            RenderSettings.ambientIntensity = 1.05f;

            Light sun = FindSun();
            if (sun != null)
            {
                sun.transform.rotation = Quaternion.Euler(14f, -32f, 0f);
                sun.useColorTemperature = true;
                sun.colorTemperature = 3400f;
                sun.color = new Color(1f, 0.78f, 0.52f);
                sun.intensity = 2.05f;
                sun.shadows = LightShadows.Soft;
                sun.shadowStrength = 0.92f;
                sun.shadowBias = 0.04f;
                sun.shadowNormalBias = 0.32f;
                RenderSettings.sun = sun;
            }

            VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(
                FabioBot19GoldenHourLighting.ProfileAssetPath);
            Volume volume = FindGlobalVolume();
            if (volume == null)
            {
                var go = new GameObject("Global Volume");
                volume = go.AddComponent<Volume>();
                volume.isGlobal = true;
            }

            if (profile != null)
                volume.sharedProfile = profile;

            if (Object.FindAnyObjectByType<FabioBot19GoldenHourLighting>() == null)
            {
                var rig = new GameObject(FabioBot19GoldenHourBootstrap.RigName);
                rig.AddComponent<FabioBot19GoldenHourLighting>();
            }

            EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
        }

        private static Light FindSun()
        {
            Light[] lights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None);
            for (int i = 0; i < lights.Length; i++)
            {
                if (lights[i] != null && lights[i].type == LightType.Directional)
                    return lights[i];
            }

            return null;
        }

        private static Volume FindGlobalVolume()
        {
            Volume[] volumes = Object.FindObjectsByType<Volume>(FindObjectsSortMode.None);
            for (int i = 0; i < volumes.Length; i++)
            {
                if (volumes[i] != null && volumes[i].isGlobal)
                    return volumes[i];
            }

            return null;
        }
    }
}
#endif
