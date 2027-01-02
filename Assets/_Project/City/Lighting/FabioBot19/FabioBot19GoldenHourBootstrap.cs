using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Installs the golden-hour lighting rig in city and play scenes.
    /// Does not run on MainMenu.
    /// </summary>
    public static class FabioBot19GoldenHourBootstrap
    {
        public const string RigName = "FabioBot19_GoldenHour";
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
            FabioBot19GoldenHourLighting existing = Object.FindAnyObjectByType<FabioBot19GoldenHourLighting>();
            if (!ShouldInstall())
            {
                if (existing != null)
                    Object.Destroy(existing.gameObject);
                return;
            }

            if (existing != null)
                return;

            var go = new GameObject(RigName);
            Object.DontDestroyOnLoad(go);
            go.AddComponent<FabioBot19GoldenHourLighting>();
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
