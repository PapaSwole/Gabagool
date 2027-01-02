using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Attaches character visuals without editing gameplay scripts.
    /// </summary>
    public static class CharacterRuntimeBootstrap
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

            EnsureSystems();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            EnsureSystems();
        }

        public static void EnsureSystems()
        {
            if (ShouldDeferForMenu())
                return;

            NpcRoster.EnsureLoaded();

            if (Object.FindAnyObjectByType<PedestrianCharacterDresser>() == null)
            {
                var go = new GameObject("CharacterSystems");
                Object.DontDestroyOnLoad(go);
                go.AddComponent<PedestrianCharacterDresser>();
                go.AddComponent<PlayerCharacterBinder>();
            }

            AttachPlayers();
        }

        private static bool ShouldDeferForMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!scene.IsValid() || scene.name != "MainMenu")
                return false;

            var network = Unity.Netcode.NetworkManager.Singleton;
            return network == null || !network.IsListening;
        }

        public static void AttachPlayers()
        {
            var players = Object.FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] == null)
                    continue;
                if (players[i].GetComponent<PlayerCharacterAppearance>() == null)
                    players[i].gameObject.AddComponent<PlayerCharacterAppearance>();
                if (players[i].GetComponent<PlayerPoseDriver>() == null)
                    players[i].gameObject.AddComponent<PlayerPoseDriver>();
                if (players[i].GetComponent<PlayerEmoteInput>() == null)
                    players[i].gameObject.AddComponent<PlayerEmoteInput>();
            }
        }
    }
}
