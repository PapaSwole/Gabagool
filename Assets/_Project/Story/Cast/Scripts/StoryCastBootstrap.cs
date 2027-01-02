using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Installs the story cast without editing Block01_Play.
    /// </summary>
    public static class StoryCastBootstrap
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
            Scene scene = SceneManager.GetActiveScene();
            if (GameFlow.IsMainMenuScene(scene))
                return;

            if (Object.FindAnyObjectByType<StoryCastRuntime>() != null)
                return;

            var go = new GameObject("GabagoolStoryCast");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<StoryCastQuestDirector>();
            go.AddComponent<StoryCastRuntime>();
        }
    }
}
