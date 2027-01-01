using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Player;

namespace Gabagool.Save
{
    /// <summary>
    /// Host-only remapping of spawned players onto saved companies.
    /// Stays active for the loaded session so friends who join later still match.
    /// </summary>
    public sealed class PlayerCompanyMapper : MonoBehaviour
    {
        private readonly Dictionary<ulong, int> _joinOrderByClient = new Dictionary<ulong, int>();
        private readonly HashSet<int> _assignedCompanies = new HashSet<int>();
        private PlayerCompanyBindingDto[] _savedPlayers = System.Array.Empty<PlayerCompanyBindingDto>();
        private int _nextJoinOrder;
        private bool _mappingActive;
        private bool _hooked;

        public bool MappingActive => _mappingActive;
        public PlayerCompanyBindingDto[] SavedPlayers => _savedPlayers;

        public void BindNetworkCallbacks()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || _hooked)
                return;

            nm.OnServerStarted += HandleServerStarted;
            nm.OnClientConnectedCallback += HandleClientConnected;
            nm.OnClientDisconnectCallback += HandleClientDisconnected;
            _hooked = true;
        }

        public void UnbindNetworkCallbacks()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !_hooked)
                return;

            nm.OnServerStarted -= HandleServerStarted;
            nm.OnClientConnectedCallback -= HandleClientConnected;
            nm.OnClientDisconnectCallback -= HandleClientDisconnected;
            _hooked = false;
        }

        public void BeginFreshSession()
        {
            _mappingActive = false;
            _savedPlayers = System.Array.Empty<PlayerCompanyBindingDto>();
            _assignedCompanies.Clear();
            ResetJoinOrder();
            CaptureCurrentlyConnectedClients();
        }

        public void BeginLoadedSession(PlayerCompanyBindingDto[] savedPlayers)
        {
            _savedPlayers = savedPlayers ?? System.Array.Empty<PlayerCompanyBindingDto>();
            _mappingActive = _savedPlayers.Length > 0;
            _assignedCompanies.Clear();
            ApplyToSpawnedPlayers();
        }

        public void ResetJoinOrder()
        {
            _joinOrderByClient.Clear();
            _nextJoinOrder = 0;
        }

        public int GetJoinOrder(ulong clientId)
        {
            if (_joinOrderByClient.TryGetValue(clientId, out int order))
                return order;
            return -1;
        }

        public PlayerCompanyBindingDto[] CaptureBindings()
        {
            var nm = NetworkManager.Singleton;
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            var list = new List<PlayerCompanyBindingDto>();

            if (nm != null && nm.IsServer)
            {
                foreach (ulong clientId in nm.ConnectedClientsIds)
                    EnsureJoinOrder(clientId);
            }

            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null || !player.IsSpawned)
                    continue;

                ulong clientId = player.OwnerClientId;
                int companyId = player.CompanyId.Value;
                int slot = Gabagool.Networking.GabagoolNetworkController.Instance != null
                    ? Gabagool.Networking.GabagoolNetworkController.Instance.GetAssignedSlot(clientId)
                    : companyId;

                list.Add(new PlayerCompanyBindingDto
                {
                    companyId = companyId,
                    companyName = ResolveCompanyName(companyId),
                    steamId = SteamClientIdentity.GetSteamIdString(clientId),
                    joinOrder = EnsureJoinOrder(clientId),
                    slotIndex = slot,
                    clientId = clientId.ToString()
                });
            }

            list.Sort((a, b) => a.joinOrder.CompareTo(b.joinOrder));
            return list.ToArray();
        }

        public string[] CaptureCompanyNames(PlayerCompanyBindingDto[] bindings)
        {
            if (bindings == null || bindings.Length == 0)
                return System.Array.Empty<string>();

            var names = new List<string>();
            var seen = new HashSet<int>();
            for (int i = 0; i < bindings.Length; i++)
            {
                PlayerCompanyBindingDto binding = bindings[i];
                if (binding == null || !seen.Add(binding.companyId))
                    continue;
                names.Add(string.IsNullOrEmpty(binding.companyName)
                    ? ResolveCompanyName(binding.companyId)
                    : binding.companyName);
            }

            return names.ToArray();
        }

        private void LateUpdate()
        {
            if (!_mappingActive)
                return;

            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;

            ApplyToSpawnedPlayers();
        }

        private void HandleServerStarted()
        {
            ResetJoinOrder();
            CaptureCurrentlyConnectedClients();
        }

        private void HandleClientConnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;
            EnsureJoinOrder(clientId);
        }

        private void HandleClientDisconnected(ulong clientId)
        {
            _joinOrderByClient.Remove(clientId);
        }

        private void CaptureCurrentlyConnectedClients()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;

            foreach (ulong clientId in nm.ConnectedClientsIds)
                EnsureJoinOrder(clientId);
        }

        private int EnsureJoinOrder(ulong clientId)
        {
            if (_joinOrderByClient.TryGetValue(clientId, out int existing))
                return existing;

            int order = _nextJoinOrder++;
            _joinOrderByClient[clientId] = order;
            return order;
        }

        private void ApplyToSpawnedPlayers()
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            _assignedCompanies.Clear();

            // Steam ID matches first so a returning friend keeps their company even if join order changed.
            ApplyPass(players, steamPass: true);
            ApplyPass(players, steamPass: false);
        }

        private void ApplyPass(PlayerController[] players, bool steamPass)
        {
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null || !player.IsSpawned || !player.IsServer)
                    continue;

                ulong clientId = player.OwnerClientId;
                int joinOrder = EnsureJoinOrder(clientId);
                string steamId = SteamClientIdentity.GetSteamIdString(clientId);
                bool hasSteamMatch = PlayerCompanyResolver.FindBySteamId(_savedPlayers, steamId) >= 0;
                if (steamPass != hasSteamMatch)
                    continue;

                int resolved = PlayerCompanyResolver.ResolveCompanyId(
                    _savedPlayers,
                    steamId,
                    joinOrder,
                    _assignedCompanies,
                    player.CompanyId.Value,
                    GameConfig.MaxPlayers);

                if (player.CompanyId.Value != resolved)
                {
                    player.CompanyId.Value = resolved;
                    Debug.Log($"[Gabagool][Save] Mapped clientId={clientId} steamId={steamId} joinOrder={joinOrder} companyId={resolved}");
                }

                _assignedCompanies.Add(resolved);
            }
        }

        private static string ResolveCompanyName(int companyId)
        {
            return GameConfig.GetCompanyName(companyId);
        }
    }
}
