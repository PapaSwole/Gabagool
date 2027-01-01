using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Player;

namespace Gabagool.Audio
{
    /// <summary>
    /// Ensures the audio singleton exists and attaches footstep drivers to spawned players.
    /// </summary>
    public static class AudioBootstrap
    {
        private static bool _hooked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            AudioManager.EnsureExists();
            HookSceneLoads();
            AttachExistingPlayers();
        }

        private static void HookSceneLoads()
        {
            if (_hooked) return;
            _hooked = true;
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            AudioManager.EnsureExists();
            AttachExistingPlayers();
        }

        public static void AttachExistingPlayers()
        {
            PlayerController[] players = Object.FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
                PlayerFootsteps.Attach(players[i]);
        }
    }
}
