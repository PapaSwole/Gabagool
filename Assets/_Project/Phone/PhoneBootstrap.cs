using UnityEngine;

namespace Gabagool.Phone
{
    /// <summary>
    /// Self-installs the in-game phone without editing Block01_Play.
    /// </summary>
    public static class PhoneBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            PhoneHudGate.MarkInstalled();

            if (Object.FindAnyObjectByType<PhoneRuntime>() != null)
                return;

            var go = new GameObject("GabagoolPhone");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<PhoneRuntime>();
        }
    }
}
