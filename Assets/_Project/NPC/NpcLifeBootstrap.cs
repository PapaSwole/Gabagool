using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Self-installs NPC identity, dialogue, routines, and relationships.
    /// Does not edit Block01_Play or player appearance.
    /// </summary>
    public static class NpcLifeBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Ensure();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            Ensure();
        }

        public static void Ensure()
        {
            NpcPersonaCatalog.EnsureLoaded();
            NpcDialogueCatalog.EnsureLoaded();

            if (Object.FindAnyObjectByType<NpcLifeRuntime>() != null)
                return;

            var go = new GameObject("GabagoolNpcLife");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<NpcLifeRuntime>();
            Debug.Log("[Gabagool NPC] Life systems installed.");
        }
    }
}
