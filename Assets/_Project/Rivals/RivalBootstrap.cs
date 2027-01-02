using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Economy;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Self-installs rival tycoons without editing Block01_Play or player prefabs.
    /// Runtime NetworkObjects are registered as prefabs before listen, matching
    /// the TimeOfDay installer pattern.
    /// </summary>
    public sealed class RivalBootstrap : MonoBehaviour
    {
        private static RivalBootstrap _instance;
        private static GameObject _directorPrefab;
        private static GameObject _agentPrefab;

        private bool _prefabsRegistered;
        private bool _hooksBound;
        private float _nextAttempt;
        private GameObject _directorInstance;
        private readonly GameObject[] _agentInstances = new GameObject[RivalIds.Count];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            RivalSettings.EnsureLoaded();
            GameConfig.ExtraCompanyNameLookup = RivalCatalog.NameForCompany;
            GameConfig.ExtraCompanyColorLookup = RivalCatalog.ColorForCompany;

            if (_instance != null)
                return;

            var go = new GameObject("RivalBootstrap");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<RivalBootstrap>();
            go.AddComponent<RivalSettingsInjector>();
            go.AddComponent<RivalHud>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            TryRegisterPrefabs();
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
            TryRegisterPrefabs();
            TrySpawnSession();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
            {
                _directorInstance = null;
                for (int i = 0; i < _agentInstances.Length; i++)
                    _agentInstances[i] = null;
            }
        }

        public static void SyncAgentsWithSession(bool enabled)
        {
            if (_instance == null)
                return;
            if (enabled)
                _instance.TrySpawnAgents();
            else
                _instance.DespawnAgents();
        }

        private void TryRegisterPrefabs()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null)
                return;

            BindNetworkHooks(nm);
            if (_prefabsRegistered)
                return;
            if (nm.IsListening)
                return;

            EnsurePrefabs();
            try
            {
                nm.AddNetworkPrefab(_directorPrefab);
                nm.AddNetworkPrefab(_agentPrefab);
                _prefabsRegistered = true;
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool][Rivals] Prefab registration skipped: " + ex.Message);
                _prefabsRegistered = true;
            }
        }

        private void TrySpawnSession()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsListening || !nm.IsServer)
                return;
            if (!LooksLikePlayableScene())
                return;
            if (CompanyEconomyManager.Instance == null || !CompanyEconomyManager.Instance.IsSpawned)
                return;

            EnsurePrefabs();
            TrySpawnDirector();
            RivalSettings.EnsureLoaded();
            bool enabled = RivalDirector.Instance != null
                ? RivalDirector.Instance.SessionEnabled.Value
                : RivalSettings.Enabled;
            if (enabled)
                TrySpawnAgents();
        }

        private void TrySpawnDirector()
        {
            if (RivalDirector.Instance != null && RivalDirector.Instance.IsSpawned)
                return;

            if (_directorInstance == null)
            {
                _directorInstance = Instantiate(_directorPrefab);
                _directorInstance.name = "RivalDirector";
                _directorInstance.SetActive(true);
                SceneManager.MoveGameObjectToScene(_directorInstance, SceneManager.GetActiveScene());
            }

            NetworkObject netObj = _directorInstance.GetComponent<NetworkObject>();
            if (netObj == null || netObj.IsSpawned)
                return;

            try
            {
                netObj.Spawn(true);
                Debug.Log("[Gabagool][Rivals] Director NetworkObject spawned.");
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool][Rivals] Director spawn deferred: " + ex.Message);
            }
        }

        private void TrySpawnAgents()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;
            if (RivalDirector.Instance == null || !RivalDirector.Instance.IsSpawned)
                return;

            EnsurePrefabs();
            Vector3 origin = PickSpawnOrigin();
            for (int i = 0; i < RivalIds.Count; i++)
            {
                if (_agentInstances[i] == null)
                {
                    Vector3 pos = origin + new Vector3((i - 1.5f) * 1.8f, 0f, 2.4f);
                    _agentInstances[i] = Instantiate(_agentPrefab, pos, Quaternion.identity);
                    _agentInstances[i].name = "RivalAgent_" + i;
                    _agentInstances[i].SetActive(true);
                    SceneManager.MoveGameObjectToScene(_agentInstances[i], SceneManager.GetActiveScene());
                }

                RivalAgent agent = _agentInstances[i].GetComponent<RivalAgent>();
                NetworkObject netObj = _agentInstances[i].GetComponent<NetworkObject>();
                if (netObj != null && !netObj.IsSpawned)
                {
                    try
                    {
                        netObj.Spawn(true);
                    }
                    catch (System.Exception ex)
                    {
                        Debug.LogWarning("[Gabagool][Rivals] Agent spawn deferred: " + ex.Message);
                        continue;
                    }
                }

                if (agent != null && agent.IsSpawned)
                    agent.SetRivalIndexServer(i);
            }
        }

        private void DespawnAgents()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;

            for (int i = 0; i < _agentInstances.Length; i++)
            {
                if (_agentInstances[i] == null)
                    continue;
                NetworkObject netObj = _agentInstances[i].GetComponent<NetworkObject>();
                if (netObj != null && netObj.IsSpawned)
                    netObj.Despawn(true);
                else
                    Destroy(_agentInstances[i]);
                _agentInstances[i] = null;
            }
        }

        private static Vector3 PickSpawnOrigin()
        {
            var businesses = BusinessProperty.All;
            if (businesses.Count > 0 && businesses[0] != null)
                return businesses[0].transform.position + new Vector3(0f, 0f, 3f);

            GameObject sidewalk = GameObject.Find("Sidewalk_South");
            if (sidewalk != null)
                return sidewalk.transform.position + Vector3.up * 0.1f;

            return new Vector3(0f, 0f, 4f);
        }

        private static bool LooksLikePlayableScene()
        {
            Scene active = SceneManager.GetActiveScene();
            if (GameFlow.IsMainMenuScene(active))
                return false;
            if (GameFlow.IsPlayScene(active))
                return true;
            return BusinessProperty.All.Count > 0;
        }

        private void BindNetworkHooks(NetworkManager nm)
        {
            if (_hooksBound)
                return;
            nm.OnServerStarted += OnServerStarted;
            _hooksBound = true;
        }

        private void UnhookNetwork()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm != null && _hooksBound)
                nm.OnServerStarted -= OnServerStarted;
            _hooksBound = false;
        }

        private void OnServerStarted()
        {
            TrySpawnSession();
        }

        private static void EnsurePrefabs()
        {
            if (_directorPrefab == null)
            {
                _directorPrefab = new GameObject("RivalDirectorPrefab");
                _directorPrefab.AddComponent<NetworkObject>();
                Gabagool.Networking.RuntimeNetworkPrefabHash.Assign(_directorPrefab, Gabagool.Networking.RuntimeNetworkPrefabHash.RivalDirector);
                _directorPrefab.AddComponent<RivalDirector>();
                _directorPrefab.SetActive(false);
                DontDestroyOnLoad(_directorPrefab);
            }

            if (_agentPrefab == null)
            {
                _agentPrefab = new GameObject("RivalAgentPrefab");
                _agentPrefab.AddComponent<NetworkObject>();
                Gabagool.Networking.RuntimeNetworkPrefabHash.Assign(_agentPrefab, Gabagool.Networking.RuntimeNetworkPrefabHash.RivalAgent);
                var nt = _agentPrefab.AddComponent<NetworkTransform>();
                nt.Interpolate = true;
                _agentPrefab.AddComponent<RivalAgent>();
                _agentPrefab.SetActive(false);
                DontDestroyOnLoad(_agentPrefab);
            }
        }
    }
}
