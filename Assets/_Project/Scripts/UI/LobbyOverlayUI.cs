using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;

namespace Gabagool.UI
{
    public class LobbyOverlayUI : MonoBehaviour
    {
        private string _ipInput = GameConfig.DefaultAddress;
        private string _lobbyIdInput = string.Empty;
        private GUIStyle _boxStyle;
        private GUIStyle _headerStyle;
        private GUIStyle _labelStyle;
        private bool _visible;

        private void EnsureStyles()
        {
            if (_boxStyle != null) return;

            _boxStyle = new GUIStyle(GUI.skin.box)
            {
                padding = new RectOffset(12, 12, 10, 10)
            };
            _headerStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 15,
                fontStyle = FontStyle.Bold,
                normal = { textColor = Color.white }
            };
            _labelStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 13,
                normal = { textColor = Color.white }
            };
        }

        private void Awake()
        {
            // Product menu flow keeps this overlay as a debug HUD. Direct play of a gameplay scene still shows it.
            _visible = !GameFlow.ProductFlowActive && !GameFlow.IsMainMenuScene(SceneManager.GetActiveScene());
        }

        private void Update()
        {
            var kb = Keyboard.current;
            if (kb != null && kb.f1Key.wasPressedThisFrame)
                _visible = !_visible;
        }

        private void OnGUI()
        {
            if (!_visible) return;

            var net = GabagoolNetworkController.Instance;
            if (net == null) return;

            EnsureStyles();

            if (!net.IsSessionActive)
            {
                DrawLobbyPanel(net);
            }
            else
            {
                DrawInGameHud(net);
            }
        }

        private void DrawLobbyPanel(GabagoolNetworkController net)
        {
            bool steamReady = net.IsSteamAvailable;
            string steamInfo = SteamBootstrap.Instance != null
                ? SteamBootstrap.Instance.LastSteamStatus
                : "Steam component not found";

            GUILayout.BeginArea(new Rect(16, 16, 360, 295), _boxStyle);
            GUILayout.Label("GABAGOOL — Core Prototype", _headerStyle);
            GUILayout.Space(4);

            GUI.enabled = steamReady;
            net.useSteam = GUILayout.Toggle(net.useSteam && steamReady, $" Use Steam (App ID {GameConfig.SteamAppId}, Friends Lobby)");
            GUI.enabled = true;

            GUILayout.Label($"Steam: {steamInfo}", _labelStyle);
            GUILayout.Space(6);

            if (net.useSteam && steamReady)
            {
                if (GUILayout.Button("Host Steam Lobby (Friends-Only, Max 4)", GUILayout.Height(34)))
                {
                    net.StartSteamHostSession();
                }

                GUILayout.Space(8);
                GUILayout.BeginHorizontal();
                GUILayout.Label("Lobby ID:", _labelStyle, GUILayout.Width(68));
                _lobbyIdInput = GUILayout.TextField(_lobbyIdInput, GUILayout.Height(24));
                GUILayout.EndHorizontal();

                if (GUILayout.Button("Join Steam Lobby by ID", GUILayout.Height(30)))
                {
                    net.JoinSteamLobby(_lobbyIdInput);
                }

                GUILayout.Label("Tip: Friends can also join via Steam Overlay invite.", _labelStyle);
            }
            else
            {
                if (GUILayout.Button("Host Game — Direct IP (Max 4 Players)", GUILayout.Height(34)))
                {
                    net.StartHostSession();
                }

                GUILayout.Space(8);
                GUILayout.BeginHorizontal();
                GUILayout.Label("Host IP:", _labelStyle, GUILayout.Width(60));
                _ipInput = GUILayout.TextField(_ipInput, GUILayout.Height(24));
                GUILayout.EndHorizontal();

                if (GUILayout.Button("Join Game — Direct IP", GUILayout.Height(32)))
                {
                    net.StartClientSession(_ipInput);
                }
            }

            GUILayout.Space(6);
            GUILayout.Label($"Status: {net.StatusMessage}", _labelStyle);
            GUILayout.EndArea();
        }

        private void DrawInGameHud(GabagoolNetworkController net)
        {
            var nm = NetworkManager.Singleton;
            string role = nm != null && nm.IsHost ? "HOST" : "CLIENT";
            int playerCount = nm != null && nm.IsServer
                ? nm.ConnectedClientsIds.Count
                : Mathf.Max(1, FindObjectsByType<PlayerController>(FindObjectsSortMode.None).Length);

            string companyText = PlayerController.LocalPlayer != null
                ? GameConfig.GetCompanyName(PlayerController.LocalPlayer.CompanyId.Value)
                : "Spawning...";

            string camMode = PlayerCameraController.LocalInstance != null
                ? PlayerCameraController.LocalInstance.CurrentModeLabel
                : "Third-Person";

            bool isSteamSession = net.ActiveTransportMode == TransportMode.Steam && SteamBootstrap.Instance != null && SteamBootstrap.Instance.CurrentLobbyId != 0;
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            float height = (isSteamSession ? 235f : 185f) + 22f * Mathf.Max(1, players.Length) + 28f;

            GUILayout.BeginArea(new Rect(16, 16, 380, height), _boxStyle);
            GUILayout.Label($"GABAGOOL [{role}]  |  Players: {playerCount} / {GameConfig.MaxPlayers}", _headerStyle);
            GUILayout.Label($"Transport: {net.ActiveTransportMode}  |  Company: {companyText}", _labelStyle);
            GUILayout.Label($"Camera: {camMode}  (Press V to toggle)", _labelStyle);
            GUILayout.Label("Move: WASD | Sprint: Shift | Jump: Space", _labelStyle);
            GUILayout.Label("Look: Hold Right-Click / Esc unlocks cursor  |  F1 hides HUD", _labelStyle);
            DrawPlayerList(players);

            if (isSteamSession)
            {
                GUILayout.Space(4);
                GUILayout.Label($"Steam Lobby ID: {SteamBootstrap.Instance.CurrentLobbyId}", _labelStyle);
                if (GUILayout.Button("Invite Friends (Steam Overlay)", GUILayout.Height(26)))
                {
                    SteamBootstrap.Instance.OpenInviteOverlay();
                }
            }

            GUILayout.Space(4);
            if (GUILayout.Button("Disconnect", GUILayout.Height(26)))
            {
                net.DisconnectSession();
                if (GameFlow.ProductFlowActive)
                    GameFlow.ReturnToMainMenu();
            }

            GUILayout.EndArea();
        }

        private void DrawPlayerList(PlayerController[] players)
        {
            GUILayout.Space(4);
            GUILayout.Label("Player list:", _labelStyle);
            if (players == null || players.Length == 0)
            {
                GUILayout.Label("  (spawning...)", _labelStyle);
                return;
            }

            System.Array.Sort(players, (a, b) => a.OwnerClientId.CompareTo(b.OwnerClientId));
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                string marker = player.IsOwner ? ">" : " ";
                GUILayout.Label($" {marker} {player.GetDisplayName()}  [{GameConfig.GetCompanyName(player.CompanyId.Value)}]", _labelStyle);
            }
        }
    }
}
