using System;
using System.Collections.Generic;
using Unity.Netcode;
using Unity.Netcode.Components;
using Unity.Netcode.Transports.UTP;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Networking
{
    public class GabagoolNetworkController : MonoBehaviour
    {
        public static GabagoolNetworkController Instance { get; private set; }

        [Header("Connection Settings")]
        public string defaultAddress = GameConfig.DefaultAddress;
        public ushort port = GameConfig.DefaultPort;
        public bool useSteam = true;

        public string StatusMessage { get; private set; } = "Ready";
        public int ConnectedPlayerCount { get; private set; }
        public TransportMode ActiveTransportMode { get; private set; } = TransportMode.UnityTransport;

        private readonly Dictionary<ulong, int> _clientSlotMap = new Dictionary<ulong, int>();
        private SpawnPoint[] _spawnPoints = Array.Empty<SpawnPoint>();

        public bool IsSteamAvailable => SteamBootstrap.Instance != null && SteamBootstrap.Instance.IsInitialized;

        public bool IsSessionActive =>
            NetworkManager.Singleton != null &&
            (NetworkManager.Singleton.IsListening || NetworkManager.Singleton.IsClient || NetworkManager.Singleton.IsServer);

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        private void Start()
        {
            CacheSpawnPoints();
            HookNetworkManager();
            SceneManager.sceneLoaded += OnSceneLoaded;
            ProcessCommandLineAndInitSteam();
        }

        private void OnDestroy()
        {
            // Duplicate NetworkManagers from Block01_Play must not unhook the surviving singleton.
            if (Instance != this)
                return;

            SceneManager.sceneLoaded -= OnSceneLoaded;
            UnhookNetworkManager();
            if (SteamBootstrap.Instance != null)
            {
                SteamBootstrap.Instance.OnClientReadyToConnectHostSteamId -= HandleSteamLobbyClientConnect;
            }
            Instance = null;
        }

        public void CacheSpawnPoints()
        {
            SpawnPoint[] found = FindObjectsByType<SpawnPoint>(FindObjectsSortMode.None);
            var selected = new List<SpawnPoint>();
            bool preferCity = CityPlayFlow.ShouldLoadCity();
            bool citySlotsPresent = false;

            if (preferCity)
            {
                for (int i = 0; i < found.Length; i++)
                {
                    SpawnPoint point = found[i];
                    if (point != null && point.gameObject.scene.name == CityPlayFlow.DistrictSceneName)
                    {
                        selected.Add(point);
                        citySlotsPresent = true;
                    }
                }
            }

            if (!citySlotsPresent)
            {
                for (int i = 0; i < found.Length; i++)
                {
                    SpawnPoint point = found[i];
                    if (point == null)
                        continue;
                    if (point.gameObject.scene.name == CityPlayFlow.DistrictSceneName)
                        continue;
                    selected.Add(point);
                }
            }

            _spawnPoints = selected.ToArray();
            Array.Sort(_spawnPoints, (a, b) => a.slotIndex.CompareTo(b.slotIndex));
        }

        private void HookNetworkManager()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
            {
                Debug.LogError("[Gabagool] NetworkManager.Singleton is null!");
                return;
            }

            nm.NetworkConfig.ConnectionApproval = true;
            nm.ConnectionApprovalCallback = ApprovalCheck;
            nm.OnClientConnectedCallback += OnClientConnected;
            nm.OnClientDisconnectCallback += OnClientDisconnected;
            nm.OnServerStarted += OnServerStarted;
        }

        private void UnhookNetworkManager()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            nm.ConnectionApprovalCallback = null;
            nm.OnClientConnectedCallback -= OnClientConnected;
            nm.OnClientDisconnectCallback -= OnClientDisconnected;
            nm.OnServerStarted -= OnServerStarted;
        }

        private void ProcessCommandLineAndInitSteam()
        {
            string[] args = Environment.GetCommandLineArgs();
            bool autoHost = false;
            bool autoClient = false;
            bool forceDirect = false;
            string clientIp = defaultAddress;

            for (int i = 0; i < args.Length; i++)
            {
                string arg = args[i];
                if (string.Equals(arg, "-direct", StringComparison.OrdinalIgnoreCase))
                {
                    forceDirect = true;
                }
                else if (string.Equals(arg, "-host", StringComparison.OrdinalIgnoreCase))
                {
                    autoHost = true;
                }
                else if (string.Equals(arg, "-client", StringComparison.OrdinalIgnoreCase))
                {
                    autoClient = true;
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("-"))
                    {
                        clientIp = args[i + 1];
                        i++;
                    }
                }
                else if (string.Equals(arg, "-port", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    if (ushort.TryParse(args[i + 1], out ushort parsedPort))
                    {
                        port = parsedPort;
                        i++;
                    }
                }
            }

            // Always try to initialize Steam unless -direct is explicitly requested
            if (forceDirect)
            {
                useSteam = false;
                Debug.Log("[Gabagool] -direct flag detected; using Unity Transport (Direct IP).");
            }
            else if (SteamBootstrap.Instance != null)
            {
                bool steamOk = SteamBootstrap.Instance.TryInitialize();
                if (steamOk)
                {
                    SteamBootstrap.Instance.OnClientReadyToConnectHostSteamId += HandleSteamLobbyClientConnect;
                    useSteam = true;
                }
                else
                {
                    useSteam = false;
                }
            }
            else
            {
                useSteam = false;
            }

            // MainMenu owns CLI host/join so the session starts, then Block01_Play loads.
            if (GameFlow.IsMainMenuScene(SceneManager.GetActiveScene()))
            {
                Debug.Log("[Gabagool] MainMenu active; command-line host/join is handled by the menu.");
                return;
            }

            if (autoHost)
            {
                // CLI -host defaults to direct IP unless Steam is active and -direct wasn't passed
                if (forceDirect || !IsSteamAvailable)
                {
                    useSteam = false;
                    Debug.Log($"[Gabagool] Auto-starting HOST (Direct IP) from command line on port {port}");
                    StartHostSession();
                }
                else
                {
                    Debug.Log("[Gabagool] Auto-starting HOST (Steam) from command line");
                    StartSteamHostSession();
                }
            }
            else if (autoClient)
            {
                useSteam = false;
                Debug.Log($"[Gabagool] Auto-starting CLIENT (Direct IP) from command line connecting to {clientIp}:{port}");
                StartClientSession(clientIp);
            }
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            CacheSpawnPoints();
            if (GameFlow.IsPlayScene(scene) && NetworkManager.Singleton != null && NetworkManager.Singleton.IsServer)
                StartCoroutine(PlacePlayersAfterSceneLoad());
        }

        private System.Collections.IEnumerator PlacePlayersAfterSceneLoad()
        {
            yield return null;
            CacheSpawnPoints();
            if (CityPlayFlow.ShouldLoadCity() && !CityPlayFlow.CityReady)
                yield break;
            PlaceConnectedPlayersAtSpawns();
        }

        public void PlaceConnectedPlayersAtSpawns()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;

            foreach (ulong clientId in nm.ConnectedClientsIds)
                PlaceClientAtSpawn(clientId);
        }

        public void PlaceClientAtSpawn(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;
            if (!nm.ConnectedClients.TryGetValue(clientId, out NetworkClient client) || client.PlayerObject == null)
                return;

            int slot = GetAssignedSlot(clientId);
            Vector3 spawnPos = new Vector3(-6f + slot * 4f, 0.2f, -10f);
            Quaternion spawnRot = Quaternion.identity;
            if (_spawnPoints.Length > 0)
            {
                SpawnPoint sp = _spawnPoints[slot % _spawnPoints.Length];
                if (sp != null)
                {
                    spawnPos = sp.transform.position;
                    spawnRot = sp.transform.rotation;
                }
            }

            Transform playerTransform = client.PlayerObject.transform;
            var cc = client.PlayerObject.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            playerTransform.SetPositionAndRotation(spawnPos, spawnRot);
            if (cc != null && !CityPlayFlow.HoldPlayers) cc.enabled = true;

            var netTransform = client.PlayerObject.GetComponent<NetworkTransform>();
            if (netTransform != null)
                netTransform.Teleport(spawnPos, spawnRot, playerTransform.localScale);

            Debug.Log($"[Gabagool] Placed clientId={clientId} slot={slot} at {spawnPos}");
        }

        public bool StartHostSession()
        {
            if (useSteam && IsSteamAvailable)
                return StartSteamHostSession();

            var nm = NetworkManager.Singleton;
            if (nm == null)
            {
                StatusMessage = "No NetworkManager found";
                return false;
            }

            ActiveTransportMode = TransportMode.UnityTransport;
            ConfigureUnityTransport("127.0.0.1", port, "0.0.0.0");
            _clientSlotMap.Clear();

            CacheSpawnPoints(); // host-spawn-fix
            bool started = nm.StartHost();
            StatusMessage = started ? $"Hosting Direct IP on port {port}" : "Failed to start host";
            Debug.Log($"[Gabagool] StartHost (Direct IP) result={started} port={port} maxPlayers={GameConfig.MaxPlayers}");
            return started;
        }

        public bool StartSteamHostSession()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !IsSteamAvailable)
            {
                StatusMessage = "Steam unavailable — switch off Use Steam for Direct IP";
                return false;
            }

            var steamTransport = nm.GetComponent<SteamNetworkingSocketsTransport>();
            if (steamTransport == null)
            {
                StatusMessage = "SteamNetworkingSocketsTransport missing";
                Debug.LogError("[Gabagool] SteamNetworkingSocketsTransport component missing on NetworkManager!");
                return false;
            }

            ActiveTransportMode = TransportMode.Steam;
            nm.NetworkConfig.NetworkTransport = steamTransport;
            _clientSlotMap.Clear();

            CacheSpawnPoints(); // host-spawn-fix
            bool started = nm.StartHost();
            if (started)
            {
                SteamBootstrap.Instance.CreateFriendsLobby(GameConfig.MaxPlayers);
                StatusMessage = "Hosting Steam Friends Lobby...";
            }
            else
            {
                StatusMessage = "Failed to start Steam host";
            }

            Debug.Log($"[Gabagool] StartHost (Steam) result={started} maxPlayers={GameConfig.MaxPlayers}");
            return started;
        }

        public bool StartClientSession(string ipAddress)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
            {
                StatusMessage = "No NetworkManager found";
                return false;
            }

            ActiveTransportMode = TransportMode.UnityTransport;
            string targetIp = string.IsNullOrWhiteSpace(ipAddress) ? defaultAddress : ipAddress.Trim();
            ConfigureUnityTransport(targetIp, port, null);

            bool started = nm.StartClient();
            StatusMessage = started ? $"Connecting to {targetIp}:{port}..." : "Failed to start client";
            Debug.Log($"[Gabagool] StartClient (Direct IP) result={started} target={targetIp}:{port}");
            return started;
        }

        public void JoinSteamLobby(string lobbyIdText)
        {
            if (!IsSteamAvailable)
            {
                StatusMessage = "Steam not running";
                return;
            }

            if (ulong.TryParse(lobbyIdText?.Trim(), out ulong lobbyId) && lobbyId != 0)
            {
                StatusMessage = $"Joining Steam Lobby {lobbyId}...";
                SteamBootstrap.Instance.JoinLobbyById(lobbyId);
            }
            else
            {
                StatusMessage = "Invalid Steam Lobby ID";
            }
        }

        private void HandleSteamLobbyClientConnect(ulong hostSteamId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            var steamTransport = nm.GetComponent<SteamNetworkingSocketsTransport>();
            if (steamTransport == null)
            {
                Debug.LogError("[Gabagool] SteamNetworkingSocketsTransport missing on NetworkManager!");
                return;
            }

            ActiveTransportMode = TransportMode.Steam;
            steamTransport.targetHostSteamId = hostSteamId;
            nm.NetworkConfig.NetworkTransport = steamTransport;

            bool started = nm.StartClient();
            StatusMessage = started ? $"Connecting to Steam Host {hostSteamId}..." : "Failed to start Steam client";
            Debug.Log($"[Gabagool] StartClient (Steam) result={started} hostSteamId={hostSteamId}");
        }

        public void DisconnectSession()
        {
            var nm = NetworkManager.Singleton;
            if (nm != null) nm.Shutdown();

            if (SteamBootstrap.Instance != null)
                SteamBootstrap.Instance.LeaveLobby();

            _clientSlotMap.Clear();
            ConnectedPlayerCount = 0;
            StatusMessage = "Disconnected";
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            Debug.Log("[Gabagool] Session disconnected");
        }

        private void ConfigureUnityTransport(string address, ushort targetPort, string listenAddress)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            var utp = nm.GetComponent<UnityTransport>();
            if (utp == null)
            {
                Debug.LogError("[Gabagool] UnityTransport component missing on NetworkManager!");
                return;
            }

            nm.NetworkConfig.NetworkTransport = utp;
            if (string.IsNullOrEmpty(listenAddress))
                utp.SetConnectionData(address, targetPort);
            else
                utp.SetConnectionData(address, targetPort, listenAddress);
        }

        private void ApprovalCheck(NetworkManager.ConnectionApprovalRequest request, NetworkManager.ConnectionApprovalResponse response)
        {
            var nm = NetworkManager.Singleton;
            int currentCount = nm != null ? nm.ConnectedClientsIds.Count : 0;

            if (currentCount >= GameConfig.MaxPlayers)
            {
                response.Approved = false;
                response.Reason = $"Server full (max {GameConfig.MaxPlayers} players)";
                Debug.LogWarning($"[Gabagool] Rejected clientId={request.ClientNetworkId}: server full ({currentCount}/{GameConfig.MaxPlayers})");
                return;
            }

            CacheSpawnPoints();
            int slot = AllocateSlot(request.ClientNetworkId);
            Vector3 spawnPos = new Vector3(-6f + slot * 4f, 0.2f, -10f);
            Quaternion spawnRot = Quaternion.identity;

            if (_spawnPoints.Length > 0)
            {
                SpawnPoint sp = _spawnPoints[slot % _spawnPoints.Length];
                if (sp != null)
                {
                    spawnPos = sp.transform.position;
                    spawnRot = sp.transform.rotation;
                }
            }

            response.Approved = true;
            response.CreatePlayerObject = true;
            response.Position = spawnPos;
            response.Rotation = spawnRot;
            response.Pending = false;

            Debug.Log($"[Gabagool] Approved clientId={request.ClientNetworkId} slot={slot} spawnPos={spawnPos}");
        }

        public int GetAssignedSlot(ulong clientId)
        {
            if (_clientSlotMap.TryGetValue(clientId, out int slot))
                return slot;
            return (int)(clientId % (ulong)GameConfig.MaxPlayers);
        }

        private int AllocateSlot(ulong clientId)
        {
            if (_clientSlotMap.TryGetValue(clientId, out int existing))
                return existing;

            for (int i = 0; i < GameConfig.MaxPlayers; i++)
            {
                if (!_clientSlotMap.ContainsValue(i))
                {
                    _clientSlotMap[clientId] = i;
                    return i;
                }
            }

            int fallback = (int)(clientId % (ulong)GameConfig.MaxPlayers);
            _clientSlotMap[clientId] = fallback;
            return fallback;
        }

        private void OnServerStarted()
        {
            ConnectedPlayerCount = NetworkManager.Singleton != null ? NetworkManager.Singleton.ConnectedClientsIds.Count : 1;
            StatusMessage = $"Hosting ({ConnectedPlayerCount}/{GameConfig.MaxPlayers})";
            Debug.Log($"[Gabagool] ServerStarted transport={ActiveTransportMode} connectedPlayers={ConnectedPlayerCount}");
        }

        private void OnClientConnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            if (nm.IsServer)
            {
                ConnectedPlayerCount = nm.ConnectedClientsIds.Count;
                StatusMessage = $"Hosting ({ConnectedPlayerCount}/{GameConfig.MaxPlayers})";
                Debug.Log($"[Gabagool] Host saw ClientConnected clientId={clientId} playerCount={ConnectedPlayerCount}");
                CacheSpawnPoints();
                if (!CityPlayFlow.ShouldLoadCity() || CityPlayFlow.CityReady)
                    PlaceClientAtSpawn(clientId);
            }
            else if (clientId == nm.LocalClientId)
            {
                ConnectedPlayerCount = Mathf.Max(ConnectedPlayerCount, 1);
                StatusMessage = $"Connected (Client {clientId})";
                Debug.Log($"[Gabagool] LocalClientConnected clientId={clientId}");
            }
        }

        private void OnClientDisconnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            _clientSlotMap.Remove(clientId);

            if (nm != null && nm.IsServer)
            {
                ConnectedPlayerCount = nm.ConnectedClientsIds.Count;
                StatusMessage = $"Hosting ({ConnectedPlayerCount}/{GameConfig.MaxPlayers})";
                Debug.Log($"[Gabagool] Host saw ClientDisconnected clientId={clientId} playerCount={ConnectedPlayerCount}");
            }
            else if (nm != null && clientId == nm.LocalClientId)
            {
                ConnectedPlayerCount = 0;
                StatusMessage = "Disconnected from host";
                Debug.Log($"[Gabagool] LocalClientDisconnected clientId={clientId}");
            }
        }
    }
}
