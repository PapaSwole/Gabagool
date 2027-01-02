using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Self-installs the Uncle Sal tutorial without editing Block01_Play.
    /// </summary>
    public static class IntroTutorialBootstrap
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

            Ensure();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            Ensure();
        }

        public static void Ensure()
        {
            if (ShouldDeferForMenu())
                return;

            if (Object.FindAnyObjectByType<IntroTutorialDirector>() != null)
                return;

            var go = new GameObject("GabagoolIntroTutorial");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<IntroProgressSaveable>();
            go.AddComponent<IntroTutorialDirector>();
        }

        private static bool ShouldDeferForMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!scene.IsValid() || !GameFlow.IsMainMenuScene(scene))
                return false;

            var network = Unity.Netcode.NetworkManager.Singleton;
            return network == null || !network.IsListening;
        }
    }
}
