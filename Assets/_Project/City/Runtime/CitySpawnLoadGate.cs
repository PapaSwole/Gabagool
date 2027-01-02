using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Holds local players at Downtown Plaza until the plaza cell and its ground
    /// are loaded. Spawn cells stay pinned in the streamer until the gate opens.
    /// </summary>
    [DefaultExecutionOrder(-190)]
    public class CitySpawnLoadGate : MonoBehaviour
    {
        public static CitySpawnLoadGate Instance { get; private set; }
        public static bool GateOpen { get; private set; }
        public static readonly Vector3 DowntownPlaza = new Vector3(-61.299f, 0.2f, -15.005f);

        public float timeoutSeconds = 20f;

        readonly HashSet<Transform> _held = new HashSet<Transform>();
        float _deadline;
        bool _holding = true;
        string _status = "Loading Downtown Plaza";

        void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(this);
                return;
            }

            Instance = this;
            GateOpen = false;
            _deadline = Time.realtimeSinceStartup + Mathf.Max(4f, timeoutSeconds);
        }

        void OnDestroy()
        {
            if (Instance == this)
            {
                Instance = null;
                GateOpen = false;
            }
            ReleaseHeld();
        }

        void Update()
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
            {
                streamer.SetSpawnHold(!GateOpen);
                streamer.RegisterAnchor(FindPlazaAnchor());
            }

            if (GateOpen)
                return;

            HoldPlayers();
            bool ready = IsSpawnReady();
            if (ready || Time.realtimeSinceStartup >= _deadline)
            {
                if (!ready)
                    Debug.LogWarning("[Gabagool.City] Spawn gate timed out. Releasing players after plaza wait.");
                OpenGate();
            }
        }

        void OnGUI()
        {
            if (GateOpen || !_holding)
                return;

            const float width = 360f;
            const float height = 64f;
            Rect rect = new Rect((Screen.width - width) * 0.5f, Screen.height * 0.18f, width, height);
            GUI.Box(rect, _status);
        }

        public static bool IsSpawnReady()
        {
            if (!HasGround(DowntownPlaza))
                return false;

            string cellName = CellSceneNameAt(DowntownPlaza);
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null && streamer.IsCellLoaded(cellName))
                return true;
            return IsSceneLoaded(cellName);
        }

        public static string CellSceneNameAt(Vector3 world)
        {
            int x = Mathf.FloorToInt(world.x / 128f);
            int z = Mathf.FloorToInt(world.z / 128f);
            if (IsSceneLoaded("Vegas_R00_Cell_" + x + "_" + z) || CatalogHas("Vegas_R00_Cell_" + x + "_" + z))
                return "Vegas_R00_Cell_" + x + "_" + z;
            if (CatalogHas("Vegas_R01_Cell_" + x + "_" + z))
                return "Vegas_R01_Cell_" + x + "_" + z;
            if (CatalogHas("Vegas_R02_Cell_" + x + "_" + z))
                return "Vegas_R02_Cell_" + x + "_" + z;
            return "Vegas_R00_Cell_" + x + "_" + z;
        }

        static bool CatalogHas(string sceneName)
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            return streamer != null && streamer.HasCatalogCell(sceneName);
        }

        static bool HasGround(Vector3 position)
        {
            return Physics.Raycast(position + Vector3.up * 1.5f, Vector3.down, 8f);
        }

        static bool IsSceneLoaded(string sceneName)
        {
            Scene scene = SceneManager.GetSceneByName(sceneName);
            return scene.IsValid() && scene.isLoaded;
        }

        Transform FindPlazaAnchor()
        {
            GameObject plaza = GameObject.Find("SpawnPlaza");
            if (plaza != null)
                return plaza.transform;
            return transform;
        }

        void HoldPlayers()
        {
            _holding = true;
            _status = IsSpawnReady() ? "Downtown Plaza ready" : "Loading Downtown Plaza";
            var players = FindObjectsByType<Gabagool.Player.PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] == null)
                    continue;
                CharacterController cc = players[i].GetComponent<CharacterController>();
                if (cc != null && cc.enabled)
                    cc.enabled = false;
                _held.Add(players[i].transform);
            }
        }

        void OpenGate()
        {
            GateOpen = true;
            _holding = false;
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
                streamer.SetSpawnHold(false);
            ReleaseHeld();
            Debug.Log("[Gabagool.City] Spawn gate opened. Plaza cell is loaded.");
        }

        void ReleaseHeld()
        {
            foreach (Transform held in _held)
            {
                if (held == null)
                    continue;
                CharacterController cc = held.GetComponent<CharacterController>();
                if (cc != null)
                    cc.enabled = true;
            }
            _held.Clear();
        }
    }
}
