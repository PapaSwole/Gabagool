using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.World
{
    /// <summary>
    /// Ensures the day/night rig exists even if Block01_Play has not been rebuilt yet.
    /// In-scene rigs from the scene builder spawn through NGO scene management.
    /// Runtime-created rigs are prefab instances: the hidden prefab is registered
    /// before listen (ForceSamePrefabs is on) and the server spawns them.
    /// </summary>
    public class TimeOfDayRuntimeInstaller : MonoBehaviour
    {
        private static TimeOfDayRuntimeInstaller _instance;
        private static GameObject _prefab;
        private bool _prefabRegistered;
        private bool _hooksBound;
        private float _nextAttempt;
        private GameObject _runtimeRig;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;

            var go = new GameObject("TimeOfDayRuntimeInstaller");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<TimeOfDayRuntimeInstaller>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            EnsureRig();
            TryRegisterPrefab();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            UnhookNetwork();
        }

        private void Update()
        {
            if (Time.unscaledTime < _nextAttempt) return;
            _nextAttempt = Time.unscaledTime + 0.5f;
            EnsureRig();
            TryRegisterPrefab();
            TrySpawnRuntimeRig();
            CullUnspawnedDuplicate();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _runtimeRig = null;
            EnsureRig();
        }

        private void EnsureRig()
        {
            if (!LooksLikePlayableScene()) return;

            TimeOfDayManager existing = TimeOfDayRigFactory.FindExisting();
            if (existing != null)
            {
                EnsureCompanions(existing.gameObject);
                return;
            }

            EnsurePrefab();
            _runtimeRig = Instantiate(_prefab);
            _runtimeRig.name = TimeOfDayRigFactory.RigName;
            _runtimeRig.SetActive(true);
            SceneManager.MoveGameObjectToScene(_runtimeRig, SceneManager.GetActiveScene());
            Debug.Log("[Gabagool] TimeOfDay runtime rig created (scene had no TimeOfDay object).");
        }

        private static void EnsureCompanions(GameObject rig)
        {
            if (rig.GetComponent<NetworkObject>() == null)
                rig.AddComponent<NetworkObject>();
            if (rig.GetComponent<DayNightLightingController>() == null)
                rig.AddComponent<DayNightLightingController>();
            if (rig.GetComponent<StreetLightPlacer>() == null)
                rig.AddComponent<StreetLightPlacer>();
            if (rig.GetComponent<NeonSignDresser>() == null)
                rig.AddComponent<NeonSignDresser>();
            if (rig.GetComponent<VegasNightVolume>() == null)
                rig.AddComponent<VegasNightVolume>();
            if (rig.GetComponent<TimeOfDayHud>() == null)
                rig.AddComponent<TimeOfDayHud>();
        }

        private static bool LooksLikePlayableScene()
        {
            // The main menu owns a NetworkManager but no TimeOfDay. Creating the rig there makes a
            // runtime NetworkObject with GlobalObjectIdHash 0, which NGO rejects with an error when
            // the host starts. The play scene already contains a valid in-scene TimeOfDay.
            Scene active = SceneManager.GetActiveScene();
            if (active.IsValid() && active.name == "MainMenu") return false;

            if (GameObject.Find("NetworkManager") != null) return true;
            if (GameObject.Find("Sidewalk_North") != null) return true;
            return false;
        }

        private void TryRegisterPrefab()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            BindNetworkHooks(nm);
            if (_prefabRegistered) return;
            if (nm.IsListening) return;

            EnsurePrefab();
            try
            {
                nm.AddNetworkPrefab(_prefab);
                _prefabRegistered = true;
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool] TimeOfDay prefab registration skipped: " + ex.Message);
                _prefabRegistered = true;
            }
        }

        private void TrySpawnRuntimeRig()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || !nm.IsListening) return;
            if (_runtimeRig == null) return;

            NetworkObject netObj = _runtimeRig.GetComponent<NetworkObject>();
            if (netObj == null || netObj.IsSpawned) return;

            try
            {
                netObj.Spawn(true);
                Debug.Log("[Gabagool] TimeOfDay NetworkObject spawned by server.");
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool] TimeOfDay spawn deferred: " + ex.Message);
            }
        }

        private void CullUnspawnedDuplicate()
        {
            TimeOfDayManager[] managers = FindObjectsByType<TimeOfDayManager>(FindObjectsSortMode.None);
            if (managers.Length < 2) return;

            TimeOfDayManager spawned = null;
            for (int i = 0; i < managers.Length; i++)
            {
                if (managers[i] != null && managers[i].IsSpawned)
                {
                    spawned = managers[i];
                    break;
                }
            }

            if (spawned == null) return;

            for (int i = 0; i < managers.Length; i++)
            {
                if (managers[i] == null || managers[i] == spawned) continue;
                if (!managers[i].IsSpawned)
                    Destroy(managers[i].gameObject);
            }
        }

        private void BindNetworkHooks(NetworkManager nm)
        {
            if (_hooksBound) return;
            nm.OnServerStarted += OnServerStarted;
            _hooksBound = true;
        }

        private void UnhookNetwork()
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && _hooksBound)
                nm.OnServerStarted -= OnServerStarted;
            _hooksBound = false;
        }

        private void OnServerStarted()
        {
            TrySpawnRuntimeRig();
        }

        private static void EnsurePrefab()
        {
            if (_prefab != null) return;

            _prefab = TimeOfDayRigFactory.CreateRigGameObject();
            Gabagool.Networking.RuntimeNetworkPrefabHash.Assign(_prefab, Gabagool.Networking.RuntimeNetworkPrefabHash.TimeOfDayRig);
            _prefab.name = "TimeOfDayNetworkPrefab";
            _prefab.SetActive(false);
            DontDestroyOnLoad(_prefab);
        }
    }
}
