using Unity.Collections;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using Gabagool.Audio;
using Gabagool.City;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Networking;
using Gabagool.UI;

namespace Gabagool.Player
{
    [RequireComponent(typeof(CharacterController))]
    public class PlayerController : NetworkBehaviour
    {
        public static PlayerController LocalPlayer { get; private set; }

        public const float DefaultCoyoteTime = 0.12f;
        public const float DefaultJumpBufferTime = 0.12f;
        public const float FallRecoveryMinY = -10f;
        public const float DefaultCityBoundaryRadius = 2200f;

        [Header("Movement")]
        public float walkSpeed = 6.0f;
        public float sprintSpeed = 10.5f;
        public float jumpHeight = 1.6f;
        public float gravity = -22.0f;
        public float groundAcceleration = 22.0f;
        public float groundDeceleration = 26.0f;
        public float airAcceleration = 8.0f;
        public float coyoteTime = DefaultCoyoteTime;
        public float jumpBufferTime = DefaultJumpBufferTime;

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

        public Vector3 LastSafeGroundedPosition => _lastSafeGroundedPos;
        public int FallRecoveryCount { get; private set; }

        private CharacterController _cc;
        private PlayerCameraController _cameraController;
        private Vector3 _planarVelocity;
        private float _verticalVelocity;
        private float _coyoteTimer;
        private float _jumpBufferTimer;
        private float _yaw;
        private float _pitch = 0f;
        private Material _runtimeMaterial;
        private Vector3 _lastSafeGroundedPos;
        private Quaternion _lastSafeGroundedRot = Quaternion.identity;
        private bool _hasSafeGroundedPos;
        private float _nextBoundaryToastTime;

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
                _lastSafeGroundedPos = transform.position;
                _lastSafeGroundedRot = transform.rotation;
                _hasSafeGroundedPos = true;

                _cameraController = gameObject.GetComponent<PlayerCameraController>();
                if (_cameraController == null)
                    _cameraController = gameObject.AddComponent<PlayerCameraController>();

                Renderer[] ownRenderers = GetComponentsInChildren<Renderer>(true);
                _cameraController.BindToLocalPlayer(transform, cameraPivot, ownRenderers);
                LocalPlayerViewGuard.SnapNextFrame();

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
                        TeleportSafely(spawnPosition, spawnRotation);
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

            if (CityCellStreamer.Instance != null)
                CityCellStreamer.Instance.UnregisterAnchor(transform);

            base.OnNetworkDespawn();
        }

        public override void OnDestroy()
        {
            if (_runtimeMaterial != null)
                Destroy(_runtimeMaterial);
            base.OnDestroy();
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

        public void TeleportSafely(Vector3 position, Quaternion rotation)
        {
            bool wasEnabled = _cc != null && _cc.enabled;
            if (_cc != null) _cc.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            if (_cc != null && wasEnabled && !CityPlayFlow.HoldPlayers) _cc.enabled = true;

            _yaw = rotation.eulerAngles.y;
            _planarVelocity = Vector3.zero;
            _verticalVelocity = 0f;
            _jumpBufferTimer = 0f;

            var nt = GetComponent<NetworkTransform>();
            if (nt != null && IsSpawned)
                nt.Teleport(position, rotation, transform.localScale);

            if (IsOwner)
                LocalPlayerViewGuard.SnapNextFrame();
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

            if (GameplayInputGate.BlocksGameplayInput)
            {
                _jumpBufferTimer = 0f;
                _planarVelocity = Vector3.MoveTowards(_planarVelocity, Vector3.zero, groundDeceleration * Time.deltaTime);
                return;
            }

            HandleCursorToggle();
            HandleCameraToggleInput();
            HandleLook();
            if (CityPlayFlow.HoldPlayers || _cc == null || !_cc.enabled)
                return;
            HandleMovement();
            EnforceWorldSafety();
        }

        private void HandleCursorToggle()
        {
            if (GameplayInputGate.BlocksMouseLook)
                return;

            var mouse = Mouse.current;
            if (mouse == null)
                return;

            if (mouse.rightButton.wasPressedThisFrame)
            {
                Cursor.lockState = CursorLockMode.Locked;
                Cursor.visible = false;
            }
            else if (Cursor.lockState != CursorLockMode.Locked && mouse.leftButton.wasPressedThisFrame)
            {
                bool overUi = EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();
                if (!overUi)
                {
                    Cursor.lockState = CursorLockMode.Locked;
                    Cursor.visible = false;
                }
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

            if (!GameplayInputGate.BlocksMouseLook)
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
            float dt = Time.deltaTime;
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
            if (moveDir.sqrMagnitude > 0.0001f)
                moveDir.Normalize();

            float targetSpeed = sprint ? sprintSpeed : walkSpeed;
            Vector3 desiredPlanar = moveDir * (targetSpeed * moveInput.magnitude);

            bool grounded = _cc.isGrounded;
            float accel = grounded
                ? (moveInput.sqrMagnitude > 0.001f ? groundAcceleration : groundDeceleration)
                : airAcceleration;
            _planarVelocity = Vector3.MoveTowards(_planarVelocity, desiredPlanar, accel * dt);

            if (grounded && _verticalVelocity < 0f)
                _verticalVelocity = -2f;

            if (EvaluateJump(grounded, jumpPressed, dt, coyoteTime, jumpBufferTime, ref _coyoteTimer, ref _jumpBufferTimer))
                _verticalVelocity = Mathf.Sqrt(jumpHeight * -2f * gravity);

            // Prevent plummeting through the map while an adjacent city cell is still streaming in
            bool hasGroundBelow = Physics.Raycast(transform.position + Vector3.up * 1.2f, Vector3.down, 40f, ~0, QueryTriggerInteraction.Ignore);
            if (!grounded && !hasGroundBelow && CityCellStreamer.Instance != null && CityCellStreamer.Instance.PendingLoadCount > 0)
            {
                _verticalVelocity = Mathf.Max(_verticalVelocity, 0f);
            }
            else
            {
                _verticalVelocity += gravity * dt;
            }

            Vector3 velocity = _planarVelocity + Vector3.up * _verticalVelocity;
            _cc.Move(velocity * dt);

            if (_cc.isGrounded && transform.position.y > FallRecoveryMinY + 2f)
            {
                _lastSafeGroundedPos = transform.position;
                _lastSafeGroundedRot = transform.rotation;
                _hasSafeGroundedPos = true;
            }
        }

        private void EnforceWorldSafety()
        {
            Vector3 pos = transform.position;

            // 1. Fall-through-world recovery (kill height OR falling with no ground collider beneath player)
            bool noGroundBelow = pos.y < -1.5f && _verticalVelocity < -6f &&
                !Physics.Raycast(pos + Vector3.up * 1.2f, Vector3.down, 60f, ~0, QueryTriggerInteraction.Ignore);
            if (ShouldRecoverFromFall(pos.y, FallRecoveryMinY) || noGroundBelow)
            {
                Vector3 recoverPos = _hasSafeGroundedPos ? _lastSafeGroundedPos + Vector3.up * 0.5f : FindFallbackSpawn();
                Quaternion recoverRot = _hasSafeGroundedPos ? _lastSafeGroundedRot : Quaternion.identity;
                FallRecoveryCount++;
                TeleportSafely(recoverPos, recoverRot);
                GameplayFeedbackHud.ShowToast("Recovered from out-of-bounds fall");
                Debug.LogWarning($"[Gabagool][Safety] FellOutOfWorldRecovered clientId={OwnerClientId} fromY={pos.y:F2} to={recoverPos}");
                return;
            }

            // 2. Soft city boundary so players cannot walk off into the infinite empty void
            if (TryClampToCityBoundary(pos, DefaultCityBoundaryRadius, out Vector3 clamped))
            {
                TeleportSafely(clamped, transform.rotation);
                if (Time.unscaledTime >= _nextBoundaryToastTime)
                {
                    _nextBoundaryToastTime = Time.unscaledTime + 3f;
                    GameplayFeedbackHud.ShowToast("City limit reached — turning back toward Las Vegas");
                }
            }
        }

        private static Vector3 FindFallbackSpawn()
        {
            var sp = FindFirstObjectByType<SpawnPoint>();
            if (sp != null)
                return sp.transform.position + Vector3.up * 0.3f;
            return new Vector3(0f, 1.5f, 0f);
        }

        /// <summary>Pure helper for coyote time + jump input buffering (tested in EditMode).</summary>
        public static bool EvaluateJump(
            bool isGrounded,
            bool jumpPressedThisFrame,
            float deltaTime,
            float coyoteDuration,
            float bufferDuration,
            ref float coyoteTimer,
            ref float jumpBufferTimer)
        {
            coyoteTimer = isGrounded ? coyoteDuration : Mathf.Max(0f, coyoteTimer - deltaTime);
            jumpBufferTimer = jumpPressedThisFrame ? bufferDuration : Mathf.Max(0f, jumpBufferTimer - deltaTime);

            if (jumpBufferTimer > 0f && coyoteTimer > 0f)
            {
                jumpBufferTimer = 0f;
                coyoteTimer = 0f;
                return true;
            }

            return false;
        }

        public static bool ShouldRecoverFromFall(float y, float minY = FallRecoveryMinY)
        {
            return y < minY;
        }

        public static bool TryClampToCityBoundary(Vector3 pos, float maxRadius, out Vector3 clamped)
        {
            Vector2 xz = new Vector2(pos.x, pos.z);
            float dist = xz.magnitude;
            if (dist <= maxRadius)
            {
                clamped = pos;
                return false;
            }

            Vector2 pulled = xz.normalized * (maxRadius - 2f);
            clamped = new Vector3(pulled.x, pos.y, pulled.y);
            return true;
        }
    }
}
