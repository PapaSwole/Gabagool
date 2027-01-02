using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Economy;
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
        private GUIStyle _promptStyle;
        private GUIStyle _smallStyle;
        private Texture2D _swatchTex;

        private void OnDestroy()
        {
            if (_swatchTex != null)
                Destroy(_swatchTex);
        }
        private bool _visible;
        private BusinessProperty _textPromptBusiness;
        private string _textPromptName;
        private int _textPromptIndex = -1;
        private string _textPromptDescription = string.Empty;
        private GUIStyle _textDescriptionStyle;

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
            _promptStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 16,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleCenter,
                normal = { textColor = Color.white }
            };
            _smallStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 12,
                normal = { textColor = new Color(0.92f, 0.92f, 0.92f) }
            };
            _textDescriptionStyle = new GUIStyle(_smallStyle)
            {
                fontSize = 16,
                wordWrap = true,
                alignment = TextAnchor.UpperCenter
            };
            _swatchTex = new Texture2D(1, 1);
            _swatchTex.SetPixel(0, 0, Color.white);
            _swatchTex.Apply();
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
            {
                var netForToggle = GabagoolNetworkController.Instance;
                if (Gabagool.Phone.PhoneHudGate.Installed && netForToggle != null && netForToggle.IsSessionActive)
                    Gabagool.Phone.PhoneHudGate.ToggleLegacyHud();
                else
                    _visible = !_visible;
            }
        }

        private void OnGUI()
        {
            var net = GabagoolNetworkController.Instance;
            if (net == null) return;

            EnsureStyles();

            if (!net.IsSessionActive)
            {
                if (_visible)
                    DrawLobbyPanel(net);
                return;
            }

            if (_visible && Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud)
            {
                DrawInGameHud(net);
                DrawBusinessesPanel();
            }

            DrawInteractionPrompt();
        }

        private void DrawLobbyPanel(GabagoolNetworkController net)
        {
            bool steamReady = net.IsSteamAvailable;
            string steamInfo = SteamBootstrap.Instance != null
                ? SteamBootstrap.Instance.LastSteamStatus
                : "Steam component not found";

            GUILayout.BeginArea(new Rect(16, 16, 360, 295), _boxStyle);
            GUILayout.Label("GABAGOOL â€” Core Prototype", _headerStyle);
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
                if (GUILayout.Button("Host Game â€” Direct IP (Max 4 Players)", GUILayout.Height(34)))
                {
                    net.StartHostSession();
                }

                GUILayout.Space(8);
                GUILayout.BeginHorizontal();
                GUILayout.Label("Host IP:", _labelStyle, GUILayout.Width(60));
                _ipInput = GUILayout.TextField(_ipInput, GUILayout.Height(24));
                GUILayout.EndHorizontal();

                if (GUILayout.Button("Join Game â€” Direct IP", GUILayout.Height(32)))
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

            int localCompanyId = PlayerController.LocalPlayer != null
                ? PlayerController.LocalPlayer.CompanyId.Value
                : -1;

            string companyText = localCompanyId >= 0
                ? GameConfig.GetCompanyName(localCompanyId)
                : "Spawning...";

            string camMode = PlayerCameraController.LocalInstance != null
                ? PlayerCameraController.LocalInstance.CurrentModeLabel
                : "Third-Person";

            var economy = CompanyEconomyManager.Instance;
            int cash = (economy != null && localCompanyId >= 0) ? economy.GetCash(localCompanyId) : 0;
            int ownedCount = (economy != null && localCompanyId >= 0) ? economy.GetOwnedBusinessCount(localCompanyId) : 0;
            int incomePerTick = (economy != null && localCompanyId >= 0) ? economy.GetTotalIncomePerTick(localCompanyId) : 0;
            bool isSteamSession = net.ActiveTransportMode == TransportMode.Steam && SteamBootstrap.Instance != null && SteamBootstrap.Instance.CurrentLobbyId != 0;
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            float height = (isSteamSession ? 290f : 240f) + 22f * Mathf.Max(1, players.Length) + 28f;


            GUILayout.BeginArea(new Rect(16, 16, 400, height), _boxStyle);
            GUILayout.Label($"GABAGOOL [{role}]  |  Players: {playerCount} / {GameConfig.MaxPlayers}", _headerStyle);
            GUILayout.Label($"Transport: {net.ActiveTransportMode}  |  Company: {companyText}", _labelStyle);
            GUILayout.Label($"Cash: ${cash:N0}  |  Businesses: {ownedCount} (+${incomePerTick:N0} / {GameConfig.IncomeTickIntervalSeconds:0}s)", _headerStyle);
            GUILayout.Label($"Camera: {camMode}  (Press V to toggle)", _labelStyle);
            GUILayout.Label("Move: WASD | Sprint: Shift | Jump: Space | Buy: E", _labelStyle);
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

        private void DrawBusinessesPanel()
        {
            var businesses = BusinessProperty.All;
            if (businesses.Count == 0) return;

            float width = 310f;
            float height = 44f + businesses.Count * 26f;
            float x = Screen.width - width - 16f;

            GUILayout.BeginArea(new Rect(x, 16, width, height), _boxStyle);
            GUILayout.Label("Block 01 Businesses", _headerStyle);

            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null) continue;

                int owner = b.OwnerCompanyId.Value;
                Color swatchColor = owner >= 0
                    ? GameConfig.GetCompanyColor(owner)
                    : new Color(0.65f, 0.65f, 0.7f);

                GUILayout.BeginHorizontal();
                Rect swatchRect = GUILayoutUtility.GetRect(14, 14, GUILayout.Width(14), GUILayout.Height(14));
                swatchRect.y += 3f;
                Color prev = GUI.color;
                GUI.color = swatchColor;
                GUI.DrawTexture(swatchRect, _swatchTex);
                GUI.color = prev;

                string ownerLabel = owner >= 0
                    ? $"Co. {owner}"
                    : $"${b.purchasePrice:N0}";
                GUILayout.Label($"{b.businessName} â€” {ownerLabel} (+${b.incomePerTick}/5s)", _smallStyle);
                GUILayout.EndHorizontal();
            }

            GUILayout.EndArea();
        }

        private void DrawInteractionPrompt()
        {
            var interactor = BusinessInteractor.LocalInstance;
            if (interactor == null) return;

            BusinessProperty focused = interactor.FocusedBusiness;
            string feedback = interactor.FeedbackMessage;
            if (focused == null && string.IsNullOrEmpty(feedback)) return;

            int localCompanyId = PlayerController.LocalPlayer != null
                ? PlayerController.LocalPlayer.CompanyId.Value
                : -1;

            string text;
            if (focused != null)
            {
                if (!focused.IsOwned)
                {
                    var economy = CompanyEconomyManager.Instance;
                    int cash = (economy != null && localCompanyId >= 0) ? economy.GetCash(localCompanyId) : 0;
                    if (cash >= focused.purchasePrice)
                    {
                        text = $"Press E to buy {focused.businessName} for ${focused.purchasePrice:N0} (+${focused.incomePerTick:N0} / {GameConfig.IncomeTickIntervalSeconds:0}s)";
                    }
                    else
                    {
                        text = $"{focused.businessName} â€” ${focused.purchasePrice:N0} (Need ${focused.purchasePrice - cash:N0} more)";
                    }
                }
                else if (focused.OwnerCompanyId.Value == localCompanyId)
                {
                    text = $"{focused.businessName} â€” Owned by You (+${focused.incomePerTick:N0} / {GameConfig.IncomeTickIntervalSeconds:0}s)";
                }
                else
                {
                    text = $"{focused.businessName} â€” Owned by {GameConfig.GetCompanyName(focused.OwnerCompanyId.Value)}";
                }
            }
            else
            {
                text = feedback;
            }

            if (focused != _textPromptBusiness ||
                (focused != null && (focused.businessName != _textPromptName || focused.businessIndex != _textPromptIndex)))
            {
                _textPromptBusiness = focused;
                _textPromptName = focused != null ? focused.businessName : null;
                _textPromptIndex = focused != null ? focused.businessIndex : -1;
                _textPromptDescription = focused != null
                    ? Gabagool.Writing.TextDB.BusinessDescription(focused, string.Empty)
                    : string.Empty;
            }
            string description = focused != null ? _textPromptDescription : string.Empty;
            float width = 560f;
            float height = string.IsNullOrEmpty(feedback) || focused == null ? 50f : 74f;
            if (!string.IsNullOrEmpty(description)) height += 48f;
            float x = (Screen.width - width) * 0.5f;
            float y = Screen.height - height - 32f;

            GUILayout.BeginArea(new Rect(x, y, width, height), _boxStyle);
            GUILayout.Label(text, _promptStyle);
            if (!string.IsNullOrEmpty(description))
                GUILayout.Label(description, _textDescriptionStyle);
            if (focused != null && !string.IsNullOrEmpty(feedback))
            {
                GUILayout.Label(feedback, _smallStyle);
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
