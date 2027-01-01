using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Unity.Netcode;
using UnityEngine;
#if !DISABLESTEAMWORKS
using Steamworks;
#endif

namespace Gabagool.Networking
{
    /// <summary>
    /// Lightweight Netcode for GameObjects (NGO 3.3.1) NetworkTransport using Steamworks.NET ISteamNetworkingSockets P2P.
    /// Routes over Valve's Steam Datagram Relay (SDR) so friends connect without port forwarding.
    /// </summary>
    public class SteamNetworkingSocketsTransport : NetworkTransport
    {
        public override ulong ServerClientId => 0UL;

        [Header("Steam P2P Settings")]
        public int virtualPort = 0;
        public ulong targetHostSteamId;

#if !DISABLESTEAMWORKS
        private HSteamListenSocket _listenSocket = HSteamListenSocket.Invalid;
        private HSteamNetConnection _clientConnection = HSteamNetConnection.Invalid;
        private Callback<SteamNetConnectionStatusChangedCallback_t> _statusChangedCb;

        private readonly Dictionary<ulong, HSteamNetConnection> _clientIdToConn = new Dictionary<ulong, HSteamNetConnection>();
        private readonly Dictionary<HSteamNetConnection, ulong> _connToClientId = new Dictionary<HSteamNetConnection, ulong>();
        private ulong _nextClientId = 1UL;

        private bool _isServer;
        private bool _isClient;
        private readonly IntPtr[] _messageBuffer = new IntPtr[64];
        private byte[] _recvScratch = new byte[16384];
#endif

        public override void Initialize(NetworkManager networkManager = null)
        {
#if !DISABLESTEAMWORKS
            if (SteamBootstrap.Instance != null && SteamBootstrap.Instance.IsInitialized)
            {
                SteamNetworkingUtils.InitRelayNetworkAccess();
            }
#endif
        }

        public override bool StartServer()
        {
#if !DISABLESTEAMWORKS
            if (SteamBootstrap.Instance == null || !SteamBootstrap.Instance.IsInitialized)
            {
                Debug.LogError("[Gabagool][SteamTransport] Cannot StartServer: Steam is not initialized.");
                return false;
            }

            EnsureStatusCallback();
            SteamNetworkingUtils.InitRelayNetworkAccess();

            _listenSocket = SteamNetworkingSockets.CreateListenSocketP2P(virtualPort, 0, null);
            if (_listenSocket == HSteamListenSocket.Invalid)
            {
                Debug.LogError("[Gabagool][SteamTransport] CreateListenSocketP2P failed.");
                return false;
            }

            _isServer = true;
            _isClient = false;
            _nextClientId = 1UL;
            _clientIdToConn.Clear();
            _connToClientId.Clear();

            Debug.Log($"[Gabagool][SteamTransport] ListenSocketP2P started on virtualPort={virtualPort}");
            return true;
#else
            return false;
#endif
        }

        public override bool StartClient()
        {
#if !DISABLESTEAMWORKS
            if (SteamBootstrap.Instance == null || !SteamBootstrap.Instance.IsInitialized)
            {
                Debug.LogError("[Gabagool][SteamTransport] Cannot StartClient: Steam is not initialized.");
                return false;
            }

            if (targetHostSteamId == 0UL)
            {
                Debug.LogError("[Gabagool][SteamTransport] Cannot StartClient: targetHostSteamId is 0.");
                return false;
            }

            EnsureStatusCallback();
            SteamNetworkingUtils.InitRelayNetworkAccess();

            var identity = new SteamNetworkingIdentity();
            identity.SetSteamID64(targetHostSteamId);

            _clientConnection = SteamNetworkingSockets.ConnectP2P(ref identity, virtualPort, 0, null);
            if (_clientConnection == HSteamNetConnection.Invalid)
            {
                Debug.LogError($"[Gabagool][SteamTransport] ConnectP2P failed for SteamId={targetHostSteamId}");
                return false;
            }

            _isClient = true;
            _isServer = false;
            Debug.Log($"[Gabagool][SteamTransport] Connecting P2P to HostSteamId={targetHostSteamId} virtualPort={virtualPort}");
            return true;
#else
            return false;
#endif
        }

        public override void Send(ulong clientId, ArraySegment<byte> payload, NetworkDelivery networkDelivery)
        {
#if !DISABLESTEAMWORKS
            HSteamNetConnection conn = HSteamNetConnection.Invalid;

            if (_isServer)
            {
                if (!_clientIdToConn.TryGetValue(clientId, out conn))
                    return;
            }
            else if (_isClient)
            {
                conn = _clientConnection;
            }

            if (conn == HSteamNetConnection.Invalid || payload.Array == null || payload.Count <= 0)
                return;

            int sendFlags = MapDeliveryFlags(networkDelivery);
            GCHandle pinned = GCHandle.Alloc(payload.Array, GCHandleType.Pinned);
            try
            {
                IntPtr ptr = Marshal.UnsafeAddrOfPinnedArrayElement(payload.Array, payload.Offset);
                SteamNetworkingSockets.SendMessageToConnection(conn, ptr, (uint)payload.Count, sendFlags, out _);
            }
            finally
            {
                pinned.Free();
            }
#endif
        }

        public override NetworkEvent PollEvent(out ulong clientId, out ArraySegment<byte> payload, out float receiveTime)
        {
            clientId = 0UL;
            payload = default;
            receiveTime = Time.realtimeSinceStartup;
            return NetworkEvent.Nothing;
        }

        public override void DisconnectRemoteClient(ulong clientId)
        {
#if !DISABLESTEAMWORKS
            if (_clientIdToConn.TryGetValue(clientId, out HSteamNetConnection conn))
            {
                SteamNetworkingSockets.CloseConnection(conn, 0, "Disconnected by host", false);
                _clientIdToConn.Remove(clientId);
                _connToClientId.Remove(conn);
            }
#endif
        }

        public override void DisconnectLocalClient()
        {
#if !DISABLESTEAMWORKS
            if (_clientConnection != HSteamNetConnection.Invalid)
            {
                SteamNetworkingSockets.CloseConnection(_clientConnection, 0, "Client disconnected", false);
                _clientConnection = HSteamNetConnection.Invalid;
            }
            _isClient = false;
#endif
        }

        /// <summary>
        /// Host-side lookup used by save/load to bind a reconnecting friend to the same company.
        /// Returns false when Steam is inactive or the client has no known Steam identity.
        /// </summary>
        public bool TryGetClientSteamId(ulong clientId, out ulong steamId)
        {
            steamId = 0UL;
#if !DISABLESTEAMWORKS
            if (clientId == ServerClientId)
            {
                if (SteamBootstrap.Instance != null && SteamBootstrap.Instance.IsInitialized)
                {
                    steamId = SteamBootstrap.Instance.LocalSteamId;
                    return steamId != 0UL;
                }

                return false;
            }

            if (!_isServer)
                return false;

            if (!_clientIdToConn.TryGetValue(clientId, out HSteamNetConnection conn))
                return false;

            SteamNetConnectionInfo_t info = default;
            if (!SteamNetworkingSockets.GetConnectionInfo(conn, out info))
                return false;

            steamId = info.m_identityRemote.GetSteamID64();
            return steamId != 0UL;
#else
            return false;
#endif
        }

        public override ulong GetCurrentRtt(ulong clientId)
        {
#if !DISABLESTEAMWORKS
            HSteamNetConnection conn = _isServer
                ? (_clientIdToConn.TryGetValue(clientId, out var c) ? c : HSteamNetConnection.Invalid)
                : _clientConnection;

            if (conn != HSteamNetConnection.Invalid)
            {
                SteamNetConnectionRealTimeStatus_t status = default;
                SteamNetConnectionRealTimeLaneStatus_t lane = default;
                if (SteamNetworkingSockets.GetConnectionRealTimeStatus(conn, ref status, 0, ref lane) == EResult.k_EResultOK)
                {
                    return (ulong)Mathf.Max(0, status.m_nPing);
                }
            }
#endif
            return 0UL;
        }

        public override void Shutdown()
        {
#if !DISABLESTEAMWORKS
            foreach (var kvp in _clientIdToConn)
            {
                SteamNetworkingSockets.CloseConnection(kvp.Value, 0, "Server shutdown", false);
            }
            _clientIdToConn.Clear();
            _connToClientId.Clear();

            if (_clientConnection != HSteamNetConnection.Invalid)
            {
                SteamNetworkingSockets.CloseConnection(_clientConnection, 0, "Client shutdown", false);
                _clientConnection = HSteamNetConnection.Invalid;
            }

            if (_listenSocket != HSteamListenSocket.Invalid)
            {
                SteamNetworkingSockets.CloseListenSocket(_listenSocket);
                _listenSocket = HSteamListenSocket.Invalid;
            }

            _isServer = false;
            _isClient = false;
#endif
        }

        private void Update()
        {
#if !DISABLESTEAMWORKS
            if (!_isServer && !_isClient) return;

            if (_isServer)
            {
                var conns = new List<KeyValuePair<ulong, HSteamNetConnection>>(_clientIdToConn);
                foreach (var kvp in conns)
                {
                    ReceiveFromConnection(kvp.Key, kvp.Value);
                }
            }
            else if (_isClient && _clientConnection != HSteamNetConnection.Invalid)
            {
                ReceiveFromConnection(ServerClientId, _clientConnection);
            }
#endif
        }

#if !DISABLESTEAMWORKS
        private void EnsureStatusCallback()
        {
            if (_statusChangedCb == null)
                _statusChangedCb = Callback<SteamNetConnectionStatusChangedCallback_t>.Create(OnConnectionStatusChanged);
        }

        private void ReceiveFromConnection(ulong senderClientId, HSteamNetConnection conn)
        {
            int count = SteamNetworkingSockets.ReceiveMessagesOnConnection(conn, _messageBuffer, _messageBuffer.Length);
            for (int i = 0; i < count; i++)
            {
                IntPtr msgPtr = _messageBuffer[i];
                if (msgPtr == IntPtr.Zero) continue;

                try
                {
                    var msg = Marshal.PtrToStructure<SteamNetworkingMessage_t>(msgPtr);
                    int size = msg.m_cbSize;
                    if (size > 0 && msg.m_pData != IntPtr.Zero)
                    {
                        if (_recvScratch.Length < size)
                            _recvScratch = new byte[Mathf.NextPowerOfTwo(size)];

                        Marshal.Copy(msg.m_pData, _recvScratch, 0, size);
                        InvokeOnTransportEvent(
                            NetworkEvent.Data,
                            senderClientId,
                            new ArraySegment<byte>(_recvScratch, 0, size),
                            Time.realtimeSinceStartup
                        );
                    }
                }
                finally
                {
                    SteamNetworkingMessage_t.Release(msgPtr);
                }
            }
        }

        private void OnConnectionStatusChanged(SteamNetConnectionStatusChangedCallback_t data)
        {
            var conn = data.m_hConn;
            var state = data.m_info.m_eState;

            if (_isServer && data.m_info.m_hListenSocket == _listenSocket)
            {
                if (state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_Connecting)
                {
                    EResult res = SteamNetworkingSockets.AcceptConnection(conn);
                    if (res != EResult.k_EResultOK)
                    {
                        SteamNetworkingSockets.CloseConnection(conn, 0, "Accept failed", false);
                        Debug.LogWarning($"[Gabagool][SteamTransport] Failed to accept connection: {res}");
                    }
                }
                else if (state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_Connected)
                {
                    ulong newClientId = _nextClientId++;
                    _clientIdToConn[newClientId] = conn;
                    _connToClientId[conn] = newClientId;
                    Debug.Log($"[Gabagool][SteamTransport] Remote client connected clientId={newClientId}");
                    InvokeOnTransportEvent(NetworkEvent.Connect, newClientId, default, Time.realtimeSinceStartup);
                }
                else if (state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_ClosedByPeer ||
                         state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_ProblemDetectedLocally)
                {
                    if (_connToClientId.TryGetValue(conn, out ulong cid))
                    {
                        _connToClientId.Remove(conn);
                        _clientIdToConn.Remove(cid);
                        InvokeOnTransportEvent(NetworkEvent.Disconnect, cid, default, Time.realtimeSinceStartup);
                    }
                    SteamNetworkingSockets.CloseConnection(conn, 0, null, false);
                }
            }
            else if (_isClient && conn == _clientConnection)
            {
                if (state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_Connected)
                {
                    Debug.Log("[Gabagool][SteamTransport] Connected to Steam host!");
                    InvokeOnTransportEvent(NetworkEvent.Connect, ServerClientId, default, Time.realtimeSinceStartup);
                }
                else if (state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_ClosedByPeer ||
                         state == ESteamNetworkingConnectionState.k_ESteamNetworkingConnectionState_ProblemDetectedLocally)
                {
                    Debug.LogWarning($"[Gabagool][SteamTransport] Disconnected from Steam host ({state})");
                    SteamNetworkingSockets.CloseConnection(conn, 0, null, false);
                    _clientConnection = HSteamNetConnection.Invalid;
                    _isClient = false;
                    InvokeOnTransportEvent(NetworkEvent.Disconnect, ServerClientId, default, Time.realtimeSinceStartup);
                }
            }
        }

        private static int MapDeliveryFlags(NetworkDelivery delivery)
        {
            switch (delivery)
            {
                case NetworkDelivery.Unreliable:
                case NetworkDelivery.UnreliableSequenced:
                    return Constants.k_nSteamNetworkingSend_Unreliable;
                default:
                    return Constants.k_nSteamNetworkingSend_Reliable;
            }
        }
#endif
    }
}
