using Unity.Collections;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Audio;
using Gabagool.City;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Networking;

namespace Gabagool.Player
{
    [RequireComponent(typeof(CharacterController))]
    public class PlayerController : NetworkBehaviour
    {
        public static PlayerController LocalPlayer { get; private set; }

        [Header("Movement")]
        public float walkSpeed = 6.0f;
        public float sprintSpeed = 10.5f;
        public float jumpHeight = 1.6f;
        public float gravity = -22.0f;

        [Header("Look")]
        public float mouseSensitivity = 0.18f;
        public float gamepadLookSensitivity = 140f;
        public float minPitch = -65f;
        public float maxPitch = 75f;

        [Header("References")]
        public Transform cameraPivot;
        public Renderer bodyRenderer;

        public NetworkVariable<int> CompanyId = new NetworkVariable<int>(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server
        );

        public NetworkVariable<FixedString32Bytes> DisplayName = new NetworkVariable<FixedString32Bytes>(
            default,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner
        );

        /// <summary>Owner-written so other clients can show the held phone prop.</summary>
        public NetworkVariable<bool> IsPhoneOpen = new NetworkVariable<bool>(
            false,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner
        );

        private CharacterController _cc;
        private PlayerCameraController _cameraController;
        private float _verticalVelocity;
        private float _yaw;
        private float _pitch = 0f;
        private Material _runtimeMaterial;

        private void Awake()
        {
            _cc = GetComponent<CharacterController>();
            if (cameraPivot == null)
            {
                Transform found = transform.Find("CameraPivot");
                if (found != null) cameraPivot = found;
            }
            if (bodyRenderer == null)
            {
                Transform visual = transform.Find("Visual");
                if (visual != null) bodyRenderer = visual.GetComponent<Renderer>();
            }
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();

            CompanyId.OnValueChanged += OnCompanyIdChanged;
            DisplayName.OnValueChanged += OnDisplayNameChanged;
            GameSettings.Changed += OnLocalSettingsChanged;

            // A joining client's player is created from the prefab at (0,0,0), where its
            // CharacterController records its own internal position, and only afterwards moved
            // to the spawn point NGO sends. The controller's first Move() then puts the player
            // back at that recorded origin. Cycling the controller off and on makes it record
            // the current (spawn) position instead. The host creates its player straight at the
            // spawn point, which is why only joining clients were affected.
            if (IsOwner && _cc != null)
            {
                bool controllerWasEnabled = _cc.enabled && !CityPlayFlow.HoldPlayers;
                _cc.enabled = false;
                _cc.enabled = controllerWasEnabled;
                Debug.Log($"[Gabagool] ClientSpawnControllerSynced clientId={OwnerClientId} pos={transform.position}");
            }

            if (CityPlayFlow.HoldPlayers && _cc != null)
                _cc.enabled = false;

            RegisterCityStreamingAnchor();

            if (IsOwner && !IsServer)
                StartCoroutine(PreserveClientSpawn(transform.position, transform.rotation));

            if (IsServer)
            {
                int slot = GabagoolNetworkController.Instance != null
                    ? GabagoolNetworkController.Instance.GetAssignedSlot(OwnerClientId)
                    : (int)(OwnerClientId % (ulong)GameConfig.MaxPlayers);

                CompanyId.Value = slot % GameConfig.MaxPlayers;
            }

            ApplyCompanyColor(CompanyId.Value);
            PlayerFootsteps.Attach(this);

            if (IsOwner)
            {
                LocalPlayer = this;
                PushLocalDisplayName();
                _yaw = transform.eulerAngles.y;

                _cameraController = gameObject.GetComponent<PlayerCameraController>();
                if (_cameraController == null)
                    _cameraController = gameObject.AddComponent<PlayerCameraController>();

                Renderer[] ownRenderers = GetComponentsInChildren<Renderer>(true);
                _cameraController.BindToLocalPlayer(transform, cameraPivot, ownRenderers);

                if (gameObject.GetComponent<BusinessInteractor>() == null)
                    gameObject.AddComponent<BusinessInteractor>();
            }

            Debug.Log($"[Gabagool] PlayerSpawned clientId={OwnerClientId} isOwner={IsOwner} companyId={CompanyId.Value} pos={transform.position}");
        }

        private System.Collections.IEnumerator PreserveClientSpawn(Vector3 spawnPosition, Quaternion spawnRotation)
        {
            float deadline = Time.realtimeSinceStartup + 2f;
            Vector3 last = transform.position;
            while (IsSpawned && Time.realtimeSinceStartup < deadline)
            {
                yield return new WaitForEndOfFrame();
                if (!IsSpawned) yield break;

                Vector3 current = transform.position;
                if ((current - last).sqrMagnitude > 4f)
                {
                    Debug.Log($"[Gabagool] ClientPositionJump clientId={OwnerClientId} from={last} to={current}");
                    bool nearOrigin = new Vector2(current.x, current.z).sqrMagnitude < 1f;
                    bool spawnAwayFromOrigin = new Vector2(spawnPosition.x, spawnPosition.z).sqrMagnitude > 4f;
                    if (nearOrigin && spawnAwayFromOrigin)
                    {
                        _cc.enabled = false;
                        transform.SetPositionAndRotation(spawnPosition, spawnRotation);
                        _cc.enabled = true;
                        var nt = GetComponent<Unity.Netcode.Components.NetworkTransform>();
                        if (nt != null)
                            nt.Teleport(spawnPosition, spawnRotation, transform.localScale);
                        _verticalVelocity = 0f;
                        Debug.Log($"[Gabagool] ClientSpawnRestored clientId={OwnerClientId} pos={transform.position}");
                    }
                }
                last = transform.position;
            }
        }

        public override void OnNetworkDespawn()
        {
            CompanyId.OnValueChanged -= OnCompanyIdChanged;
            DisplayName.OnValueChanged -= OnDisplayNameChanged;
            GameSettings.Changed -= OnLocalSettingsChanged;

            if (LocalPlayer == this)
                LocalPlayer = null;

            if (_cameraController != null)
                _cameraController.UnbindLocalPlayer();

            if (_runtimeMaterial != null)
                Destroy(_runtimeMaterial);

            CityPlayFlow.UnregisterPlayerAnchor(transform);

            base.OnNetworkDespawn();
        }

        private void RegisterCityStreamingAnchor()
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer == null)
                return;

            NetworkManager nm = NetworkManager.Singleton;
            bool hostOrStandalone = nm == null || !nm.IsListening || nm.IsServer;
            if (hostOrStandalone || IsOwner)
                streamer.RegisterAnchor(transform);
        }

        private void OnCompanyIdChanged(int previousValue, int newValue)
        {
            ApplyCompanyColor(newValue);
        }

        private void OnDisplayNameChanged(FixedString32Bytes previousValue, FixedString32Bytes newValue)
        {
            Debug.Log($"[Gabagool] DisplayName clientId={OwnerClientId} name={newValue}");
        }

        private void OnLocalSettingsChanged()
        {
            if (IsOwner && IsSpawned)
                PushLocalDisplayName();
        }

        public void PushLocalDisplayName()
        {
            if (!IsOwner || !IsSpawned)
                return;

            GameSettings.EnsureLoaded();
            DisplayName.Value = GameSettings.ToFixedDisplayName();
        }

        public string GetDisplayName()
        {
            return GameSettings.FormatDisplayName(DisplayName.Value, OwnerClientId);
        }

        private void ApplyCompanyColor(int companyId)
        {
            if (bodyRenderer == null) return;

            Color tint = GameConfig.GetCompanyColor(companyId);
            if (_runtimeMaterial == null)
            {
                _runtimeMaterial = new Material(bodyRenderer.sharedMaterial);
                bodyRenderer.material = _runtimeMaterial;
            }

            if (_runtimeMaterial.HasProperty("_BaseColor"))
                _runtimeMaterial.SetColor("_BaseColor", tint);
            else if (_runtimeMaterial.HasProperty("_Color"))
                _runtimeMaterial.SetColor("_Color", tint);
        }

        private void Update()
        {
            if (!IsOwner || !IsSpawned) return;

            HandleCursorToggle();
            HandleCameraToggleInput();
            HandleLook();
            if (CityPlayFlow.HoldPlayers || _cc == null || !_cc.enabled)
                return;
            HandleMovement();
        }

        private void HandleCursorToggle()
        {
            if (Gabagool.Phone.PhoneHudGate.BlocksMouseLook)
                return;

            var kb = Keyboard.current;
            var mouse = Mouse.current;

            if (kb != null && kb.escapeKey.wasPressedThisFrame)
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }
            else if (mouse != null && mouse.rightButton.wasPressedThisFrame)
            {
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }
        }

        private void HandleCameraToggleInput()
        {
            bool togglePressed = false;

            var kb = Keyboard.current;
            if (kb != null && kb.vKey.wasPressedThisFrame)
                togglePressed = true;

            var pad = Gamepad.current;
            if (pad != null && pad.buttonNorth.wasPressedThisFrame)
                togglePressed = true;

            if (togglePressed && _cameraController != null)
                _cameraController.ToggleCameraMode();
        }

        private void HandleLook()
        {
            float lookX = 0f;
            float lookY = 0f;

            GameSettings.EnsureLoaded();
            float sensitivity = GameSettings.MouseSensitivity > 0f ? GameSettings.MouseSensitivity : mouseSensitivity;
            float invert = GameSettings.InvertY ? 1f : -1f;

            if (!Gabagool.Phone.PhoneHudGate.BlocksMouseLook)
            {
                var mouse = Mouse.current;
                if (mouse != null && (Cursor.lockState == CursorLockMode.Locked || mouse.rightButton.isPressed))
                {
                    Vector2 delta = mouse.delta.ReadValue();
                    lookX += delta.x * sensitivity;
                    lookY += delta.y * sensitivity;
                }

                var pad = Gamepad.current;
                if (pad != null)
                {
                    Vector2 rightStick = pad.rightStick.ReadValue();
                    if (rightStick.sqrMagnitude > 0.02f)
                    {
                        lookX += rightStick.x * gamepadLookSensitivity * Time.deltaTime;
                        lookY += rightStick.y * gamepadLookSensitivity * Time.deltaTime;
                    }
                }
            }

            if (Mathf.Abs(lookX) > 0.0001f || Mathf.Abs(lookY) > 0.0001f)
            {
                _yaw += lookX;
                _pitch = Mathf.Clamp(_pitch + invert * lookY, minPitch, maxPitch);

                transform.rotation = Quaternion.Euler(0f, _yaw, 0f);
                if (cameraPivot != null)
                    cameraPivot.localRotation = Quaternion.Euler(_pitch, 0f, 0f);
            }
        }

        private void HandleMovement()
        {
            Vector2 moveInput = Vector2.zero;
            bool sprint = false;
            bool jumpPressed = false;

            var kb = Keyboard.current;
            if (kb != null)
            {
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed) moveInput.y += 1f;
                if (kb.sKey.isPressed || kb.downArrowKey.isPressed) moveInput.y -= 1f;
                if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) moveInput.x += 1f;
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) moveInput.x -= 1f;

                sprint = kb.leftShiftKey.isPressed || kb.rightShiftKey.isPressed;
                jumpPressed = kb.spaceKey.wasPressedThisFrame;
            }

            var pad = Gamepad.current;
            if (pad != null)
            {
                Vector2 stick = pad.leftStick.ReadValue();
                if (stick.sqrMagnitude > 0.02f)
                    moveInput += stick;

                if (pad.leftStickButton.isPressed) sprint = true;
                if (pad.buttonSouth.wasPressedThisFrame) jumpPressed = true;
            }

            if (moveInput.sqrMagnitude > 1f)
                moveInput.Normalize();

            Vector3 moveDir = transform.forward * moveInput.y + transform.right * moveInput.x;
            moveDir.y = 0f;

            float speed = sprint ? sprintSpeed : walkSpeed;

            if (_cc.isGrounded && _verticalVelocity < 0f)
                _verticalVelocity = -2f;

            if (jumpPressed && _cc.isGrounded)
                _verticalVelocity = Mathf.Sqrt(jumpHeight * -2f * gravity);

            _verticalVelocity += gravity * Time.deltaTime;

            Vector3 velocity = moveDir * speed + Vector3.up * _verticalVelocity;
            _cc.Move(velocity * Time.deltaTime);
        }
    }
}
