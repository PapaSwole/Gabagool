using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;

namespace Gabagool.UI
{
    public class LobbyOverlayUI : MonoBehaviour
    {
        private string _ipInput = GameConfig.DefaultAddress;
        private GUIStyle _boxStyle;
        private GUIStyle _headerStyle;
        private GUIStyle _labelStyle;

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

        private void OnGUI()
        {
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
            GUILayout.BeginArea(new Rect(16, 16, 330, 225), _boxStyle);
            GUILayout.Label("GABAGOOL — Core Prototype", _headerStyle);
            GUILayout.Space(6);

            if (GUILayout.Button("Host Game (Up to 4 Players)", GUILayout.Height(34)))
            {
                net.StartHostSession();
            }

            GUILayout.Space(8);
            GUILayout.BeginHorizontal();
            GUILayout.Label("Host IP:", _labelStyle, GUILayout.Width(60));
            _ipInput = GUILayout.TextField(_ipInput, GUILayout.Height(24));
            GUILayout.EndHorizontal();

            if (GUILayout.Button("Join Game", GUILayout.Height(32)))
            {
                net.StartClientSession(_ipInput);
            }

            GUILayout.Space(8);
            GUILayout.Label($"Status: {net.StatusMessage}", _labelStyle);
            GUILayout.Label("Transport: Unity Transport (Direct IP)", _labelStyle);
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

            GUILayout.BeginArea(new Rect(16, 16, 360, 175), _boxStyle);
            GUILayout.Label($"GABAGOOL [{role}]  |  Players: {playerCount} / {GameConfig.MaxPlayers}", _headerStyle);
            GUILayout.Label($"Company: {companyText}", _labelStyle);
            GUILayout.Label($"Camera: {camMode}  (Press V to toggle)", _labelStyle);
            GUILayout.Label("Move: WASD | Sprint: Shift | Jump: Space", _labelStyle);
            GUILayout.Label("Look: Hold Right-Click / Esc unlocks cursor", _labelStyle);
            GUILayout.Space(4);

            if (GUILayout.Button("Disconnect", GUILayout.Height(26)))
            {
                net.DisconnectSession();
            }

            GUILayout.EndArea();
        }
    }
}
