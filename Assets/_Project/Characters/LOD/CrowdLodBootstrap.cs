using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Starts crowd LOD systems after the menu, matching CharacterRuntimeBootstrap.
    /// </summary>
    public static class CrowdLodBootstrap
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

            EnsureDirector();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            EnsureDirector();
        }

        public static void EnsureDirector()
        {
            if (ShouldDeferForMenu())
                return;

            if (Object.FindAnyObjectByType<CrowdLodDirector>() != null)
                return;

            var go = new GameObject("CrowdLodSystems");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<CrowdLodDirector>();
        }

        private static bool ShouldDeferForMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!scene.IsValid() || scene.name != "MainMenu")
                return false;

            var network = Unity.Netcode.NetworkManager.Singleton;
            return network == null || !network.IsListening;
        }
    }
}
