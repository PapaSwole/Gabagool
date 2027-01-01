using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.UI;

namespace Gabagool.Core
{
    /// <summary>
    /// Applies saved settings before the first scene and keeps network singletons unique
    /// when MainMenu and Block01_Play both contain a NetworkManager.
    /// </summary>
    public class GameSettingsBootstrap : MonoBehaviour
    {
        private static GameSettingsBootstrap _instance;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Boot()
        {
            GameSettings.Load();
            GameSettings.ApplyDisplayAndAudio();

            if (_instance != null)
                return;

            var go = new GameObject("GameSettingsBootstrap");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<GameSettingsBootstrap>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            DestroyDuplicateNetworkManagers();
            GameSettings.ApplyAudio();

            if (GameFlow.IsPlayScene(scene) && FindFirstObjectByType<PlayerListHud>() == null)
            {
                var hud = new GameObject("PlayerListHud");
                hud.AddComponent<PlayerListHud>();
            }
        }

        private static void DestroyDuplicateNetworkManagers()
        {
            NetworkManager singleton = NetworkManager.Singleton;
            if (singleton == null)
                return;

            NetworkManager[] managers = FindObjectsByType<NetworkManager>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < managers.Length; i++)
            {
                NetworkManager candidate = managers[i];
                if (candidate != null && candidate != singleton)
                {
                    Debug.Log("[Gabagool] Destroying duplicate NetworkManager from scene load.");
                    Destroy(candidate.gameObject);
                }
            }
        }
    }
}
