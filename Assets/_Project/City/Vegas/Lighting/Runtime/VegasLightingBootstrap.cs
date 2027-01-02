using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Installs the Vegas night/day lighting rig and the up-front valley loader.
    /// Does not run on MainMenu. Does not bind F7 or F9.
    /// </summary>
    public static class VegasLightingBootstrap
    {
        public const string RigName = "VegasLightingRig";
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
            if (!ShouldInstall())
                return;

            VegasGeoreference.EnsureLoaded();

            if (Object.FindAnyObjectByType<VegasLightingRig>() == null)
            {
                var go = new GameObject(RigName);
                Object.DontDestroyOnLoad(go);
                go.AddComponent<VegasLightingRig>();
                go.AddComponent<VegasProbeRig>();
                go.AddComponent<VegasLodImpostorRuntime>();
            }

            if (Object.FindAnyObjectByType<VegasValleyLoader>() == null)
            {
                var loader = new GameObject("VegasValleyLoader");
                Object.DontDestroyOnLoad(loader);
                loader.AddComponent<VegasValleyLoader>();
            }
        }

        public static bool ShouldInstall()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                string name = scene.name;
                if (name == "MainMenu")
                    continue;
                if (name == "City_Bootstrap" ||
                    name == "Block01_Play" ||
                    name == "Sandbox_Core" ||
                    name.StartsWith("Vegas_R") ||
                    name.StartsWith("Fremont_"))
                    return true;
            }

            return false;
        }
    }
}
