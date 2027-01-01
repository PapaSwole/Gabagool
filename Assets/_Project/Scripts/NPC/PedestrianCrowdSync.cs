using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

namespace Gabagool.NPC
{
    /// <summary>
    /// Cheap host-to-client crowd sync. One unreliable snapshot for the whole
    /// population at <see cref="sendHz"/> instead of a NetworkTransform per walker.
    /// </summary>
    public class PedestrianCrowdSync : MonoBehaviour
    {
        public const string SnapshotMessage = "GabagoolPedCrowd";
        public const string VisitMessage = "GabagoolPedVisit";

        [Range(4f, 12f)] public float sendHz = 8f;

        private PedestrianSpawner _spawner;
        private NetworkManager _hooked;
        private bool _handlerRegistered;
        private float _sendTimer;
        private readonly HashSet<byte> _liveIds = new HashSet<byte>();

        private void Awake()
        {
            _spawner = GetComponent<PedestrianSpawner>();
        }

        private void OnEnable()
        {
            TryHookNetwork();
        }

        private void OnDisable()
        {
            UnhookNetwork();
        }

        private void Update()
        {
            TryHookNetwork();

            var nm = NetworkManager.Singleton;
            bool pureClient = nm != null && nm.IsListening && nm.IsClient && !nm.IsServer;
            if (_spawner != null)
                _spawner.SimulationEnabled = !pureClient;

            if (pureClient)
            {
                if (_spawner != null)
                    _spawner.ClearSimulation();
                return;
            }

            if (_spawner != null)
                _spawner.ClearProxies();

            if (nm == null || !nm.IsServer || !nm.IsListening)
                return;

            _sendTimer -= Time.deltaTime;
            if (_sendTimer > 0f)
                return;
            _sendTimer = 1f / Mathf.Max(4f, sendHz);
            SendSnapshotToAll();
        }

        public void SendVisit(string buildingId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || nm.CustomMessagingManager == null)
                return;
            if (nm.ConnectedClientsIds.Count <= 1)
                return;

            var writer = new FastBufferWriter(128, Allocator.Temp);
            using (writer)
            {
                string payload = buildingId ?? string.Empty;
                writer.WriteValueSafe(payload);
                nm.CustomMessagingManager.SendNamedMessageToAll(
                    VisitMessage, writer, NetworkDelivery.ReliableSequenced);
            }
        }

        private void SendSnapshotToAll()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || nm.CustomMessagingManager == null || _spawner == null)
                return;
            if (!HasRemoteClients(nm))
                return;

            var writer = BuildSnapshotWriter();
            using (writer)
            {
                nm.CustomMessagingManager.SendNamedMessageToAll(
                    SnapshotMessage, writer, NetworkDelivery.UnreliableSequenced);
            }
        }

        private void SendSnapshotToClient(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || nm.CustomMessagingManager == null)
                return;
            if (clientId == nm.LocalClientId)
                return;

            var writer = BuildSnapshotWriter();
            using (writer)
            {
                nm.CustomMessagingManager.SendNamedMessage(
                    SnapshotMessage, clientId, writer, NetworkDelivery.ReliableSequenced);
            }
        }

        private FastBufferWriter BuildSnapshotWriter()
        {
            var walkers = _spawner.Walkers;
            int count = 0;
            for (int i = 0; i < walkers.Count; i++)
            {
                if (walkers[i] != null)
                    count++;
            }

            var writer = new FastBufferWriter(8 + count * 24, Allocator.Temp);
            byte packedCount = (byte)Mathf.Clamp(count, 0, 255);
            writer.WriteValueSafe(packedCount);
            for (int i = 0; i < walkers.Count; i++)
            {
                PedestrianWalker walker = walkers[i];
                if (walker == null)
                    continue;

                Vector3 pos = walker.transform.position;
                byte id = walker.WalkerId;
                byte colorIndex = walker.ColorIndex;
                float x = pos.x;
                float y = pos.y;
                float z = pos.z;
                float yaw = walker.transform.eulerAngles.y;
                bool moving = walker.IsMoving;
                writer.WriteValueSafe(id);
                writer.WriteValueSafe(colorIndex);
                writer.WriteValueSafe(x);
                writer.WriteValueSafe(y);
                writer.WriteValueSafe(z);
                writer.WriteValueSafe(yaw);
                writer.WriteValueSafe(moving);
            }

            return writer;
        }

        private void HandleSnapshot(ulong senderId, FastBufferReader reader)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer)
                return;
            if (_spawner == null)
                return;

            byte count;
            reader.ReadValueSafe(out count);
            _liveIds.Clear();
            for (int i = 0; i < count; i++)
            {
                byte id;
                byte colorIndex;
                float x;
                float y;
                float z;
                float yaw;
                bool moving;
                reader.ReadValueSafe(out id);
                reader.ReadValueSafe(out colorIndex);
                reader.ReadValueSafe(out x);
                reader.ReadValueSafe(out y);
                reader.ReadValueSafe(out z);
                reader.ReadValueSafe(out yaw);
                reader.ReadValueSafe(out moving);
                _liveIds.Add(id);
                _spawner.ApplyRemoteSnapshot(id, colorIndex, new Vector3(x, y, z), yaw, moving);
            }

            _spawner.PruneRemoteProxies(_liveIds);
        }

        private void HandleVisit(ulong senderId, FastBufferReader reader)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer)
                return;

            string buildingId;
            reader.ReadValueSafe(out buildingId);
            CustomerVisitEvents.Raise(buildingId);
        }

        private void TryHookNetwork()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
                return;
            if (_hooked == nm && _handlerRegistered)
                return;

            UnhookNetwork();
            _hooked = nm;
            nm.OnClientStarted += HandleClientStarted;
            nm.OnServerStarted += HandleServerStarted;
            nm.OnClientConnectedCallback += HandleClientConnected;
            nm.OnClientDisconnectCallback += HandleClientDisconnected;
            RegisterHandlers();
        }

        private void HandleServerStarted()
        {
            RegisterHandlers();
        }

        private void HandleClientStarted()
        {
            RegisterHandlers();
        }

        private void HandleClientConnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer)
                SendSnapshotToClient(clientId);
        }

        private void HandleClientDisconnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && !nm.IsListening && _spawner != null)
            {
                _spawner.ClearProxies();
                _spawner.SimulationEnabled = true;
            }
        }

        private void RegisterHandlers()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || nm.CustomMessagingManager == null || _handlerRegistered)
                return;

            nm.CustomMessagingManager.RegisterNamedMessageHandler(SnapshotMessage, HandleSnapshot);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(VisitMessage, HandleVisit);
            _handlerRegistered = true;
        }

        private void UnhookNetwork()
        {
            if (_hooked != null)
            {
                _hooked.OnClientStarted -= HandleClientStarted;
                _hooked.OnServerStarted -= HandleServerStarted;
                _hooked.OnClientConnectedCallback -= HandleClientConnected;
                _hooked.OnClientDisconnectCallback -= HandleClientDisconnected;
                if (_hooked.CustomMessagingManager != null && _handlerRegistered)
                {
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(SnapshotMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(VisitMessage);
                }
            }

            _hooked = null;
            _handlerRegistered = false;
        }

        private static bool HasRemoteClients(NetworkManager nm)
        {
            foreach (ulong id in nm.ConnectedClientsIds)
            {
                if (id != nm.LocalClientId)
                    return true;
            }
            return false;
        }
    }
}
