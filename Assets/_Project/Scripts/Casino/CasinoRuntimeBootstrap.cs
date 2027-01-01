using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Casino
{
    /// <summary>
    /// Ensures the slot HUD exists and, on the server, fills Sandbox_Core with 3 machines
    /// when the scene was not rebuilt after this feature landed. Does not touch
    /// Block01_Play or the partner Environment scene.
    /// </summary>
    public class CasinoRuntimeBootstrap : MonoBehaviour
    {
        public const string SandboxSceneName = "Sandbox_Core";
        public const int SandboxMachineCount = 3;

        private static readonly Vector3[] SandboxPositions =
        {
            new Vector3(-18.1f, 0f, 16.2f),
            new Vector3(-16.0f, 0f, 16.2f),
            new Vector3(-13.9f, 0f, 16.2f)
        };

        private static readonly Quaternion SandboxRotation = Quaternion.Euler(0f, 180f, 0f);

        private bool _spawnedThisSession;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void EnsureBootstrap()
        {
            if (FindFirstObjectByType<CasinoRuntimeBootstrap>() != null)
                return;

            var go = new GameObject("CasinoRuntimeBootstrap");
            DontDestroyOnLoad(go);
            go.AddComponent<CasinoRuntimeBootstrap>();
            go.AddComponent<SlotMachineHud>();
            CasinoWallet.EnsureStub();
        }

        private void Update()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsListening) 
            {
                _spawnedThisSession = false;
                return;
            }

            if (!nm.IsServer || _spawnedThisSession)
                return;

            if (!IsSandboxLoaded())
                return;

            TrySpawnSandboxMachines(nm);
        }

        private void TrySpawnSandboxMachines(NetworkManager nm)
        {
            SlotMachine[] existing = FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            if (existing.Length >= SandboxMachineCount)
            {
                _spawnedThisSession = true;
                return;
            }

            GameObject prefab = FindSlotMachinePrefab(nm);
            if (prefab == null)
            {
                Debug.LogWarning("[Gabagool] SlotMachine prefab is not registered. In the Editor run Gabagool > Create Slot Machine Prefab.");
                _spawnedThisSession = true;
                return;
            }

            int needed = SandboxMachineCount - existing.Length;
            int placed = 0;
            for (int i = 0; i < SandboxPositions.Length && placed < needed; i++)
            {
                if (HasMachineNear(existing, SandboxPositions[i]))
                    continue;

                GameObject instance = Instantiate(prefab, SandboxPositions[i], SandboxRotation);
                instance.name = "SlotMachine_" + i;
                NetworkObject netObj = instance.GetComponent<NetworkObject>();
                if (netObj == null)
                {
                    Debug.LogError("[Gabagool] SlotMachine prefab is missing NetworkObject.");
                    Destroy(instance);
                    continue;
                }

                netObj.Spawn(true);
                placed++;
            }

            _spawnedThisSession = true;
            Debug.Log($"[Gabagool] Sandbox slot machines spawned count={placed} existing={existing.Length}");
        }

        private static bool HasMachineNear(SlotMachine[] existing, Vector3 position)
        {
            for (int i = 0; i < existing.Length; i++)
            {
                if (existing[i] != null && Vector3.Distance(existing[i].transform.position, position) < 0.6f)
                    return true;
            }
            return false;
        }

        private static bool IsSandboxLoaded()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.isLoaded && scene.name == SandboxSceneName)
                    return true;
            }
            return false;
        }

        public static GameObject FindSlotMachinePrefab(NetworkManager nm)
        {
            if (nm == null || nm.NetworkConfig == null || nm.NetworkConfig.Prefabs == null)
                return null;

            var prefabs = nm.NetworkConfig.Prefabs.Prefabs;
            if (prefabs == null) return null;

            for (int i = 0; i < prefabs.Count; i++)
            {
                GameObject prefab = prefabs[i].Prefab;
                if (prefab != null && prefab.GetComponent<SlotMachine>() != null)
                    return prefab;
            }

            return null;
        }
    }
}
