using System;
using UnityEngine;
using Gabagool.Core;
#if !DISABLESTEAMWORKS
using Steamworks;
#endif

namespace Gabagool.Networking
{
    public class SteamBootstrap : MonoBehaviour
    {
        public static SteamBootstrap Instance { get; private set; }

        public bool IsInitialized { get; private set; }
        public string SteamPersonaName { get; private set; } = string.Empty;
        public ulong LocalSteamId { get; private set; }
        public ulong CurrentLobbyId { get; private set; }
        public string LastSteamStatus { get; private set; } = "Not initialized";

        public event Action<ulong> OnLobbyCreated;
        public event Action<ulong> OnClientReadyToConnectHostSteamId;

#if !DISABLESTEAMWORKS
        private Callback<LobbyCreated_t> _lobbyCreatedCb;
        private Callback<GameLobbyJoinRequested_t> _lobbyJoinRequestedCb;
        private Callback<LobbyEnter_t> _lobbyEnterCb;
#endif

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        public bool TryInitialize()
        {
            if (IsInitialized) return true;

#if !DISABLESTEAMWORKS
            try
            {
                if (!Packsize.Test())
                {
                    LastSteamStatus = "Steamworks Packsize test failed";
                    Debug.LogError($"[Gabagool][Steam] {LastSteamStatus}");
                    return false;
                }

                if (!DllCheck.Test())
                {
                    LastSteamStatus = "Steamworks DLL check failed";
                    Debug.LogError($"[Gabagool][Steam] {LastSteamStatus}");
                    return false;
                }

                if (!SteamAPI.Init())
                {
                    LastSteamStatus = "SteamAPI.Init() returned false (is Steam client running?)";
                    Debug.LogWarning($"[Gabagool][Steam] {LastSteamStatus}");
                    return false;
                }

                IsInitialized = true;
                LocalSteamId = SteamUser.GetSteamID().m_SteamID;
                SteamPersonaName = SteamFriends.GetPersonaName();
                uint activeAppId = SteamUtils.GetAppID().m_AppId;
                LastSteamStatus = $"Steam Ready ({SteamPersonaName}, AppID {activeAppId})";

                _lobbyCreatedCb = Callback<LobbyCreated_t>.Create(HandleLobbyCreated);
                _lobbyJoinRequestedCb = Callback<GameLobbyJoinRequested_t>.Create(HandleGameLobbyJoinRequested);
                _lobbyEnterCb = Callback<LobbyEnter_t>.Create(HandleLobbyEnter);

                Debug.Log($"[Gabagool][Steam] SteamAPI.Init succeeded! User={SteamPersonaName} SteamId={LocalSteamId} AppId={activeAppId} ConfiguredAppId={GameConfig.SteamAppId}");
                return true;
            }
            catch (Exception ex)
            {
                LastSteamStatus = $"Steam init exception: {ex.Message}";
                Debug.LogWarning($"[Gabagool][Steam] {LastSteamStatus}");
                return false;
            }
#else
            LastSteamStatus = "DISABLESTEAMWORKS is defined";
            Debug.LogWarning($"[Gabagool][Steam] {LastSteamStatus}");
            return false;
#endif
        }

        private void Update()
        {
#if !DISABLESTEAMWORKS
            if (IsInitialized)
                SteamAPI.RunCallbacks();
#endif
        }

        private void OnDestroy()
        {
            LeaveLobby();
#if !DISABLESTEAMWORKS
            if (IsInitialized)
            {
                SteamAPI.Shutdown();
                IsInitialized = false;
                Debug.Log("[Gabagool][Steam] SteamAPI.Shutdown complete");
            }
#endif
            if (Instance == this)
                Instance = null;
        }

        public void CreateFriendsLobby(int maxPlayers = GameConfig.MaxPlayers)
        {
#if !DISABLESTEAMWORKS
            if (!IsInitialized)
            {
                Debug.LogWarning("[Gabagool][Steam] Cannot create lobby: Steam not initialized.");
                return;
            }

            Debug.Log($"[Gabagool][Steam] Creating Friends-Only lobby (maxPlayers={maxPlayers})...");
            SteamMatchmaking.CreateLobby(ELobbyType.k_ELobbyTypeFriendsOnly, maxPlayers);
#endif
        }

        public void JoinLobbyById(ulong lobbyId)
        {
#if !DISABLESTEAMWORKS
            if (!IsInitialized || lobbyId == 0) return;
            Debug.Log($"[Gabagool][Steam] Joining lobby {lobbyId}...");
            SteamMatchmaking.JoinLobby(new CSteamID(lobbyId));
#endif
        }

        public void OpenInviteOverlay()
        {
#if !DISABLESTEAMWORKS
            if (!IsInitialized || CurrentLobbyId == 0) return;
            SteamFriends.ActivateGameOverlayInviteDialog(new CSteamID(CurrentLobbyId));
#endif
        }

        public void LeaveLobby()
        {
#if !DISABLESTEAMWORKS
            if (IsInitialized && CurrentLobbyId != 0)
            {
                SteamMatchmaking.LeaveLobby(new CSteamID(CurrentLobbyId));
                Debug.Log($"[Gabagool][Steam] Left lobby {CurrentLobbyId}");
                CurrentLobbyId = 0;
            }
#endif
        }

#if !DISABLESTEAMWORKS
        private void HandleLobbyCreated(LobbyCreated_t callback)
        {
            if (callback.m_eResult != EResult.k_EResultOK)
            {
                LastSteamStatus = $"Lobby creation failed: {callback.m_eResult}";
                Debug.LogError($"[Gabagool][Steam] {LastSteamStatus}");
                return;
            }

            CurrentLobbyId = callback.m_ulSteamIDLobby;
            var lobbyId = new CSteamID(CurrentLobbyId);
            SteamMatchmaking.SetLobbyData(lobbyId, "HostSteamId", LocalSteamId.ToString());
            SteamMatchmaking.SetLobbyData(lobbyId, "Game", "Gabagool");
            SteamMatchmaking.SetLobbyData(lobbyId, "Name", $"{SteamPersonaName}'s Vegas Empire");

            LastSteamStatus = $"Lobby Created ({CurrentLobbyId})";
            Debug.Log($"[Gabagool][Steam] Lobby created id={CurrentLobbyId} hostSteamId={LocalSteamId}");
            OnLobbyCreated?.Invoke(CurrentLobbyId);
        }

        private void HandleGameLobbyJoinRequested(GameLobbyJoinRequested_t callback)
        {
            Debug.Log($"[Gabagool][Steam] Overlay invite accepted for lobby {callback.m_steamIDLobby.m_SteamID}");
            SteamMatchmaking.JoinLobby(callback.m_steamIDLobby);
        }

        private void HandleLobbyEnter(LobbyEnter_t callback)
        {
            CurrentLobbyId = callback.m_ulSteamIDLobby;
            var lobbyId = new CSteamID(CurrentLobbyId);
            string hostIdStr = SteamMatchmaking.GetLobbyData(lobbyId, "HostSteamId");

            if (ulong.TryParse(hostIdStr, out ulong hostSteamId) && hostSteamId != 0 && hostSteamId != LocalSteamId)
            {
                Debug.Log($"[Gabagool][Steam] Entered lobby {CurrentLobbyId}, connecting to HostSteamId={hostSteamId}");
                OnClientReadyToConnectHostSteamId?.Invoke(hostSteamId);
            }
            else
            {
                Debug.Log($"[Gabagool][Steam] Entered own lobby {CurrentLobbyId}");
            }
        }
#endif
    }
}
