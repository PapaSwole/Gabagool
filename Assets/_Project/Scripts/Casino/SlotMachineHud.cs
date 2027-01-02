using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Core;
using Gabagool.Player;

namespace Gabagool.Casino
{
    /// <summary>
    /// Local IMGUI prompt and stub cash readout. Lives on a runtime bootstrap object so
    /// LobbyOverlayUI does not need to change while the economy branch is in flight.
    /// </summary>
    public class SlotMachineHud : MonoBehaviour
    {
        public static SlotMachineHud Instance { get; private set; }

        public string CurrentStatus =>
            !string.IsNullOrEmpty(_status) && Time.unscaledTime <= _statusUntil ? _status : string.Empty;

        private GUIStyle _boxStyle;
        private GUIStyle _labelStyle;
        private GUIStyle _promptStyle;
        private string _status = string.Empty;
        private float _statusUntil;
        private readonly int[] _cashByCompany = { -1, -1, -1, -1 };
        private bool _requestedCash;

        private void Awake()
        {
            Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            if (PlayerController.LocalPlayer == null)
                _requestedCash = false;

            TryRequestCashSnapshot();

            if (GameplayInputGate.BlocksGameplayInput) return;

            SlotMachine nearby = FindNearestMachineInRange();
            if (nearby == null) return;

            var kb = Keyboard.current;
            bool pressed = kb != null && kb.eKey.wasPressedThisFrame;
            var pad = Gamepad.current;
            if (pad != null && pad.buttonWest.wasPressedThisFrame)
                pressed = true;

            if (pressed)
                nearby.RequestSpinFromLocalPlayer();
        }

        private void OnGUI()
        {
            EnsureStyles();
            if (Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud)
                DrawCashChip();

            SlotMachine nearby = FindNearestMachineInRange();
            if (nearby != null)
            {
                string prompt;
                if (nearby.IsSpinning.Value)
                    prompt = "Spinning...";
                else
                    prompt = $"Press E to spin (${nearby.BetAmount} bet)  -  Just for fun, it's all play money!";

                GUILayout.BeginArea(new Rect(Screen.width * 0.5f - 180f, Screen.height - 92f, 360f, 70f), _boxStyle);
                GUILayout.Label(prompt, _promptStyle);
                GUILayout.EndArea();
            }

            if (!string.IsNullOrEmpty(_status) && Time.unscaledTime <= _statusUntil)
            {
                GUILayout.BeginArea(new Rect(Screen.width * 0.5f - 180f, Screen.height - 150f, 360f, 50f), _boxStyle);
                GUILayout.Label(_status, _labelStyle);
                GUILayout.EndArea();
            }
        }

        public static void NotifyCash(int companyId, int balance)
        {
            if (Instance == null) return;
            if (companyId < 0 || companyId >= Instance._cashByCompany.Length) return;
            Instance._cashByCompany[companyId] = balance;
        }

        public static void NotifyReject(string reason)
        {
            if (Instance == null) return;
            Instance._status = reason;
            Instance._statusUntil = Time.unscaledTime + 2.2f;
        }

        public static void NotifySpinStarted(int bet)
        {
            if (Instance == null) return;
            Instance._status = $"Bet ${bet}...";
            Instance._statusUntil = Time.unscaledTime + 1.2f;
        }

        public static void NotifySpinFinished(int payout, int companyId, int houseProfit)
        {
            if (Instance == null) return;
            PlayerController local = PlayerController.LocalPlayer;
            bool mine = local != null && local.CompanyId.Value == companyId;
            if (payout > 0)
                Instance._status = mine ? $"Won ${payout}!" : $"Company {companyId} won ${payout}";
            else
                Instance._status = mine ? "No win" : $"Company {companyId} lost the spin";

            Instance._statusUntil = Time.unscaledTime + 2.4f;
            Debug.Log($"[Gabagool] SlotHud result company={companyId} payout={payout} houseProfit={houseProfit}");
        }

        private void DrawCashChip()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null) return;

            int companyId = local.CompanyId.Value;
            int cash = companyId >= 0 && companyId < _cashByCompany.Length ? _cashByCompany[companyId] : -1;
            string cashText = cash >= 0 ? $"${cash}" : (CasinoWallet.IsUsingStub ? "stub wallet" : "—");

            GUILayout.BeginArea(new Rect(Screen.width - 280f, 16f, 264f, 78f), _boxStyle);
            GUILayout.Label("CASINO", _promptStyle);
            GUILayout.Label($"{GameConfig.GetCompanyName(companyId)}  Cash: {cashText}", _labelStyle);
            if (CasinoWallet.IsUsingStub)
                GUILayout.Label("Temporary in-memory wallet", _labelStyle);
            GUILayout.EndArea();
        }

        private void TryRequestCashSnapshot()
        {
            if (_requestedCash) return;
            if (PlayerController.LocalPlayer == null) return;

            SlotMachine[] machines = FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            for (int i = 0; i < machines.Length; i++)
            {
                if (machines[i] != null && machines[i].IsSpawned)
                {
                    machines[i].RequestCashSnapshotFromLocalPlayer();
                    _requestedCash = true;
                    return;
                }
            }
        }

        private static SlotMachine FindNearestMachineInRange()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null) return null;

            SlotMachine[] machines = FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            SlotMachine best = null;
            float bestDist = float.MaxValue;
            Vector3 pos = local.transform.position;

            for (int i = 0; i < machines.Length; i++)
            {
                SlotMachine machine = machines[i];
                if (machine == null || !machine.IsSpawned) continue;
                float dist = Vector3.Distance(pos, machine.transform.position);
                if (dist <= machine.InteractRange && dist < bestDist)
                {
                    bestDist = dist;
                    best = machine;
                }
            }

            return best;
        }

        private void EnsureStyles()
        {
            if (_boxStyle != null) return;

            _boxStyle = new GUIStyle(GUI.skin.box)
            {
                padding = new RectOffset(12, 12, 8, 8)
            };
            _labelStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 13,
                alignment = TextAnchor.MiddleCenter,
                normal = { textColor = Color.white }
            };
            _promptStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 16,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleCenter,
                normal = { textColor = Color.white }
            };
        }
    }
}
