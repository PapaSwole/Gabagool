using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Installs streaming and render-budget systems when a city preview or cell
    /// scene is present. Does not edit Block01_Play or gameplay scripts.
    /// </summary>
    public static class CityPerformanceBootstrap
    {
        private static bool _hooked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            if (!_hooked)
            {
                SceneManager.sceneLoaded += OnSceneLoaded;
                _hooked = true;
            }

            TryInstall();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            TryInstall();
        }

        public static void TryInstall()
        {
            if (!CityContentPresent())
                return;

            if (Object.FindAnyObjectByType<CityCellStreamer>() == null)
            {
                var go = new GameObject("CityPerformance");
                Object.DontDestroyOnLoad(go);
                CityCellStreamer streamer = go.AddComponent<CityCellStreamer>();
                streamer.includeFremont = false;
                streamer.includeVegas = true;
                go.AddComponent<CityRenderBudget>();
                go.AddComponent<CityCellViewCuller>();
                go.AddComponent<CitySpawnLoadGate>();
                go.AddComponent<CityCellDressingCoordinator>();
                go.AddComponent<CityBuildingLodBudget>();
                go.AddComponent<CityLightNeonBudget>();
                if (CityStreamingFlags.NoStreaming)
                    streamer.SetStreamingEnabled(false);
            }

            CityQualityPresets.ApplySaved();
        }

        public static bool CityContentPresent()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                string name = scene.name;
                if (name == "City_Bootstrap" ||
                    name == "Block01_Play" ||
                    name.StartsWith("Vegas_R") ||
                    name.StartsWith("Fremont_"))
                    return true;
            }

            return false;
        }
    }
}
