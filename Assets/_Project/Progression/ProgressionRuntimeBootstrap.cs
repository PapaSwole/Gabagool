using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Progression
{
    /// <summary>
    /// Installs progression without editing Block01_Play or Kota gameplay scripts.
    /// Registers a hidden network prefab before listen (ForceSamePrefabs is on).
    /// </summary>
    public sealed class ProgressionRuntimeBootstrap : MonoBehaviour
    {
        private static ProgressionRuntimeBootstrap _instance;
        private static GameObject _prefab;
        private bool _prefabRegistered;
        private bool _hooksBound;
        private float _nextAttempt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (_instance != null)
                return;

            var go = new GameObject("GabagoolProgression");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<ProgressionRuntimeBootstrap>();
            go.AddComponent<ProgressionXpTracker>();
            go.AddComponent<ProgressionSaveable>();
            go.AddComponent<ProgressionEffectApplier>();
            go.AddComponent<ProgressionHud>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            TryRegisterPrefab();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            UnhookNetwork();
        }

        private void Update()
        {
            if (Time.unscaledTime < _nextAttempt)
                return;
            _nextAttempt = Time.unscaledTime + 0.4f;
            TryRegisterPrefab();
            TrySpawnHub();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ProgressionRuntime.ResetToastTracking();
            TryRegisterPrefab();
        }

        private void TryRegisterPrefab()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null)
                return;

            BindNetworkHooks(nm);
            if (_prefabRegistered)
                return;
            if (nm.IsListening)
                return;

            EnsurePrefab();
            try
            {
                nm.AddNetworkPrefab(_prefab);
                _prefabRegistered = true;
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool][Progression] Prefab registration skipped: " + ex.Message);
                _prefabRegistered = true;
            }
        }

        private void TrySpawnHub()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || !nm.IsListening)
                return;
            if (!IsPlayReady())
                return;
            if (ProgressionNetworkHub.Instance != null && ProgressionNetworkHub.Instance.IsSpawned)
                return;

            EnsurePrefab();
            ProgressionNetworkHub existing = FindAnyObjectByType<ProgressionNetworkHub>();
            GameObject instance;
            if (existing != null)
            {
                instance = existing.gameObject;
            }
            else
            {
                instance = Instantiate(_prefab);
                instance.name = "ProgressionNetworkHub";
                instance.SetActive(true);
                DontDestroyOnLoad(instance);
            }

            NetworkObject netObj = instance.GetComponent<NetworkObject>();
            if (netObj == null || netObj.IsSpawned)
                return;

            try
            {
                netObj.Spawn(true);
                Debug.Log("[Gabagool][Progression] Network hub spawned by server.");
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool][Progression] Hub spawn deferred: " + ex.Message);
            }
        }

        private static bool IsPlayReady()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (GameFlow.IsPlayScene(scene))
                return true;
            if (scene.IsValid() && scene.name == GameFlow.CityDistrictSceneName)
                return true;

            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && nm.IsListening && PlayerPresent();
        }

        private static bool PlayerPresent()
        {
            return FindAnyObjectByType<Gabagool.Player.PlayerController>() != null;
        }

        private void BindNetworkHooks(NetworkManager nm)
        {
            if (_hooksBound)
                return;
            nm.OnServerStarted += HandleServerStarted;
            _hooksBound = true;
        }

        private void UnhookNetwork()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm != null && _hooksBound)
                nm.OnServerStarted -= HandleServerStarted;
            _hooksBound = false;
        }

        private void HandleServerStarted()
        {
            TrySpawnHub();
        }

        private static void EnsurePrefab()
        {
            if (_prefab != null)
                return;

            _prefab = new GameObject("ProgressionNetworkPrefab");
            _prefab.SetActive(false);
            DontDestroyOnLoad(_prefab);
            _prefab.AddComponent<NetworkObject>();
            Gabagool.Networking.RuntimeNetworkPrefabHash.Assign(_prefab, Gabagool.Networking.RuntimeNetworkPrefabHash.ProgressionHub);
            _prefab.AddComponent<ProgressionNetworkHub>();
        }
    }
}
