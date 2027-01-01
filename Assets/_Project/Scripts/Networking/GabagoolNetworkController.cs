using System;
using System.Collections.Generic;
using Unity.Netcode;
using Unity.Netcode.Transports.UTP;
using UnityEngine;
using Gabagool.Core;

namespace Gabagool.Networking
{
    public class GabagoolNetworkController : MonoBehaviour
    {
        public static GabagoolNetworkController Instance { get; private set; }

        [Header("Connection Settings")]
        public string defaultAddress = GameConfig.DefaultAddress;
        public ushort port = GameConfig.DefaultPort;

        public string StatusMessage { get; private set; } = "Ready";
        public int ConnectedPlayerCount { get; private set; }

        private readonly Dictionary<ulong, int> _clientSlotMap = new Dictionary<ulong, int>();
        private SpawnPoint[] _spawnPoints = Array.Empty<SpawnPoint>();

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
            ProcessCommandLineArgs();
        }

        private void OnDestroy()
        {
            UnhookNetworkManager();
            if (Instance == this)
                Instance = null;
        }

        private void CacheSpawnPoints()
        {
            _spawnPoints = FindObjectsByType<SpawnPoint>(FindObjectsSortMode.None);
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

        private void ProcessCommandLineArgs()
        {
            string[] args = Environment.GetCommandLineArgs();
            bool autoHost = false;
            bool autoClient = false;
            string clientIp = defaultAddress;

            for (int i = 0; i < args.Length; i++)
            {
                string arg = args[i];
                if (string.Equals(arg, "-host", StringComparison.OrdinalIgnoreCase))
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

            if (autoHost)
            {
                Debug.Log($"[Gabagool] Auto-starting HOST from command line on port {port}");
                StartHostSession();
            }
            else if (autoClient)
            {
                Debug.Log($"[Gabagool] Auto-starting CLIENT from command line connecting to {clientIp}:{port}");
                StartClientSession(clientIp);
            }
        }

        public bool StartHostSession()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
            {
                StatusMessage = "No NetworkManager found";
                return false;
            }

            ConfigureUnityTransport("127.0.0.1", port, "0.0.0.0");
            _clientSlotMap.Clear();

            bool started = nm.StartHost();
            StatusMessage = started ? $"Hosting on port {port}" : "Failed to start host";
            Debug.Log($"[Gabagool] StartHost result={started} port={port} maxPlayers={GameConfig.MaxPlayers}");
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

            string targetIp = string.IsNullOrWhiteSpace(ipAddress) ? defaultAddress : ipAddress.Trim();
            ConfigureUnityTransport(targetIp, port, null);

            bool started = nm.StartClient();
            StatusMessage = started ? $"Connecting to {targetIp}:{port}..." : "Failed to start client";
            Debug.Log($"[Gabagool] StartClient result={started} target={targetIp}:{port}");
            return started;
        }

        public void DisconnectSession()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null) return;

            nm.Shutdown();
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
            Debug.Log($"[Gabagool] ServerStarted connectedPlayers={ConnectedPlayerCount}");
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
