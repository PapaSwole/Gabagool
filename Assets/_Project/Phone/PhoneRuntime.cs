using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Player;

namespace Gabagool.Phone
{
    /// <summary>
    /// Owns phone toggle, cursor lock, UI refresh, and per-player held props.
    /// Tab / P / gamepad View open the phone. Esc closes it.
    /// </summary>
    public sealed class PhoneRuntime : MonoBehaviour
    {
        private readonly PhoneFeed _feed = new PhoneFeed();
        private readonly PhoneUi _ui = new PhoneUi();
        private readonly Dictionary<int, PhoneProp> _props = new Dictionary<int, PhoneProp>();
        private CursorLockMode _savedLock;
        private bool _savedCursorVisible;
        private bool _open;

        private void Awake()
        {
            PhoneHudGate.MarkInstalled();
            _ui.Build();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (!IsPlayContext(scene) && _open)
                ClosePhone(restoreCursor: false);
        }

        private void Update()
        {
            bool play = IsPlayContext(SceneManager.GetActiveScene()) && PlayerController.LocalPlayer != null;
            _ui.SetVisibleForPlay(play || _open);

            if (play)
            {
                _feed.Tick();
                HandleToggleInput();
            }
            else if (_open)
            {
                ClosePhone(restoreCursor: false);
            }

            if (_open && !GameplayInputGate.EscapeConsumedThisFrame && Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame)
            {
                GameplayInputGate.ConsumeEscapeThisFrame();
                ClosePhone(restoreCursor: true);
            }

            _ui.Tick(_feed);
            SyncLocalNetworkFlag();
        }

        private void LateUpdate()
        {
            UpdateProps();
        }

        private void HandleToggleInput()
        {
            if (GameplayInputGate.IsPauseMenuOpen || GameplayInputGate.IsModalOpen)
                return;

            bool pressed = false;
            Keyboard kb = Keyboard.current;
            if (kb != null && (kb.tabKey.wasPressedThisFrame || kb.pKey.wasPressedThisFrame))
                pressed = true;

            Gamepad pad = Gamepad.current;
            if (pad != null && pad.selectButton.wasPressedThisFrame)
                pressed = true;

            if (!pressed)
                return;

            if (_open)
                ClosePhone(restoreCursor: true);
            else
                OpenPhone();
        }

        private void OpenPhone()
        {
            if (_open)
                return;

            _open = true;
            PhoneHudGate.SetPhoneOpen(true);
            _savedLock = Cursor.lockState;
            _savedCursorVisible = Cursor.visible;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            _ui.SetOpen(true);
            SyncLocalNetworkFlag();
        }

        private void ClosePhone(bool restoreCursor)
        {
            if (!_open)
                return;

            _open = false;
            PhoneHudGate.SetPhoneOpen(false);
            _ui.SetOpen(false);
            if (restoreCursor)
            {
                Cursor.lockState = _savedLock;
                Cursor.visible = _savedCursorVisible;
            }

            SyncLocalNetworkFlag();
        }

        private void SyncLocalNetworkFlag()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || !local.IsSpawned || !local.IsOwner)
                return;
            if (local.IsPhoneOpen.Value != _open)
                local.IsPhoneOpen.Value = _open;
        }

        private void UpdateProps()
        {
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            var seen = new HashSet<int>();
            bool firstPerson = PlayerCameraController.LocalInstance != null &&
                               PlayerCameraController.LocalInstance.IsFirstPerson;

            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null)
                    continue;

                int id = player.GetHashCode(); // GetInstanceID is an error in this Unity version
                seen.Add(id);
                if (!_props.TryGetValue(id, out PhoneProp prop) || prop == null)
                {
                    prop = PhoneProp.Create();
                    _props[id] = prop;
                }

                bool open = player.IsOwner ? _open : (player.IsSpawned && player.IsPhoneOpen.Value);
                prop.Bind(player, open, player.IsOwner && firstPerson);
            }

            var stale = new List<int>();
            foreach (var pair in _props)
            {
                if (!seen.Contains(pair.Key))
                    stale.Add(pair.Key);
            }

            for (int i = 0; i < stale.Count; i++)
            {
                PhoneProp prop = _props[stale[i]];
                if (prop != null)
                    Destroy(prop.gameObject);
                _props.Remove(stale[i]);
            }
        }

        private static bool IsPlayContext(Scene scene)
        {
            if (GameFlow.IsPlayScene(scene))
                return true;

            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && (nm.IsListening || nm.IsClient);
        }

        private void OnDestroy()
        {
            if (_open)
                ClosePhone(restoreCursor: false);
        }
    }
}
