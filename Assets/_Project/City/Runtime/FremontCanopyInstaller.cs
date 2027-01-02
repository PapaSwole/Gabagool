using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Spawns the Fremont Street canopy when Ring 0 Downtown is loaded.
    /// The canopy stays off streamed cell scenes so it remains visible while
    /// nearby 128 m cells load and unload around the mall.
    /// </summary>
    public sealed class FremontCanopyInstaller : MonoBehaviour
    {
        private static bool _hooked;
        private static FremontCanopyInstaller _instance;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (!_hooked)
            {
                SceneManager.sceneLoaded += OnSceneLoaded;
                SceneManager.sceneUnloaded += OnSceneUnloaded;
                _hooked = true;
            }

            Ensure();
            Sync();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            Ensure();
            Sync();
        }

        private static void OnSceneUnloaded(Scene scene)
        {
            Sync();
        }

        private static void Ensure()
        {
            if (_instance != null)
                return;

            var go = new GameObject("FremontCanopyInstaller");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<FremontCanopyInstaller>();
        }

        private static void Sync()
        {
            bool downtown = Ring0Present();
            FremontStreetCanopy canopy = FindAnyObjectByType<FremontStreetCanopy>();
            if (downtown && canopy == null)
            {
                FremontStreetCanopy.Spawn();
                Debug.Log("[Gabagool] Fremont Street canopy spawned over Main Street to 4th Street.");
            }
            else if (!downtown && canopy != null)
            {
                Destroy(canopy.gameObject);
            }
        }

        private static bool Ring0Present()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                if (scene.name == "Vegas_R00_District" || scene.name.StartsWith("Vegas_R00_Cell_"))
                    return true;
            }

            return false;
        }
    }
}
