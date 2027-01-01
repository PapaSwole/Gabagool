using UnityEngine;

namespace Gabagool.Save
{
    /// <summary>
    /// Spawns the save system without editing play scenes or the environment builder.
    /// </summary>
    public static class SaveBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (SaveManager.Instance != null)
                return;

            var go = new GameObject("GabagoolSaveSystem");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<SaveManager>();
            go.AddComponent<SaveDebugInput>();
            go.AddComponent<SaveDebugHud>();
        }
    }
}
