using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Characters
{
    /// <summary>
    /// Character creator shown after Host or Join, alongside the graphics picker.
    /// </summary>
    public class CharacterCreatorScreen : MonoBehaviour
    {
        public static CharacterCreatorScreen Instance { get; private set; }
        public static bool IsOpen => Instance != null && Instance._open;

        private Canvas _canvas;
        private RawImage _previewImage;
        private Text _summary;
        private RenderTexture _rt;
        private Camera _previewCam;
        private Transform _previewRoot;
        private GameObject _previewVisual;
        private CharacterVisualHost _previewHost;
        private PlayerLookData _look;
        private bool _open;
        private bool _shownForSession;
        private bool _hookedNetwork;
        private float _yaw = 160f;
        private CursorLockMode _savedLock;
        private bool _savedCursorVisible;
        private CharacterController _heldController;
        private bool _heldControllerWasEnabled;
        private readonly System.Collections.Generic.List<Text> _valueLabels = new System.Collections.Generic.List<Text>();

        public static void Ensure()
        {
            if (Instance != null)
                return;
            var go = new GameObject("CharacterCreatorScreen");
            DontDestroyOnLoad(go);
            go.AddComponent<CharacterCreatorScreen>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            _look = PlayerLookStore.LoadOrDefault(0);
        }

        private void Update()
        {
            HookNetworkIfNeeded();
            PollNetworkStart();

            Keyboard kb = Keyboard.current;
            if (kb != null && kb.f9Key.wasPressedThisFrame)
            {
                if (_open) Close(save: false);
                else Open();
            }

            if (_open)
            {
                HoldLocalPlayer(true);
                RotatePreview();
            }
        }

        public void Open()
        {
            if (_open)
                return;

            ulong clientId = 0;
            if (PlayerController.LocalPlayer != null)
                clientId = PlayerController.LocalPlayer.OwnerClientId;
            _look = PlayerLookStore.LoadOrDefault(clientId);
            BuildUi();
            BuildPreview();
            RefreshPreview();
            RefreshLabels();

            _open = true;
            _savedLock = Cursor.lockState;
            _savedCursorVisible = Cursor.visible;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            if (_canvas != null)
                _canvas.gameObject.SetActive(true);
        }

        public void Close(bool save)
        {
            if (!_open)
                return;

            if (save)
            {
                PlayerLookStore.Save(_look);
                PushLookToLocalPlayer();
            }

            _open = false;
            HoldLocalPlayer(false);
            if (_canvas != null)
                _canvas.gameObject.SetActive(false);
            Cursor.lockState = _savedLock;
            Cursor.visible = _savedCursorVisible;
        }

        private void PushLookToLocalPlayer()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;
            PlayerCharacterAppearance appearance = local.GetComponent<PlayerCharacterAppearance>();
            if (appearance != null)
                appearance.ApplyLocalLook(_look);
        }

        private void HookNetworkIfNeeded()
        {
            if (_hookedNetwork)
                return;
            NetworkManager network = NetworkManager.Singleton;
            if (network == null)
                return;
            network.OnClientStarted += HandleNetworkStarted;
            network.OnServerStarted += HandleNetworkStarted;
            _hookedNetwork = true;
        }

        private void PollNetworkStart()
        {
            if (_shownForSession)
                return;
            NetworkManager network = NetworkManager.Singleton;
            if (network == null)
                return;
            if (!network.IsClient && !network.IsServer && !network.IsHost)
                return;
            HandleNetworkStarted();
        }

        private void HandleNetworkStarted()
        {
            if (_shownForSession)
                return;
            _shownForSession = true;
            Open();
        }

        private void BuildUi()
        {
            if (_canvas != null)
                return;

            VegasUi.EnsureEventSystem();
            _canvas = VegasUi.CreateCanvas("CharacterCreatorCanvas", 220);
            DontDestroyOnLoad(_canvas.gameObject);

            RectTransform backdrop = VegasUi.CreatePanel(_canvas.transform, "Backdrop", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, new Color(0.04f, 0.03f, 0.05f, 0.92f));
            RectTransform panel = VegasUi.CreatePanel(backdrop, "Panel", new Vector2(0.08f, 0.08f), new Vector2(0.92f, 0.92f), Vector2.zero, Vector2.zero, VegasUi.Panel);

            VegasUi.CreateText(panel, "Title", "Create your character", 34, VegasUi.Gold, TextAnchor.UpperCenter, FontStyle.Bold)
                .rectTransform.offsetMin = new Vector2(20f, -70f);

            var previewGo = new GameObject("Preview", typeof(RectTransform), typeof(CanvasRenderer), typeof(RawImage));
            var previewRect = previewGo.GetComponent<RectTransform>();
            previewRect.SetParent(panel, false);
            previewRect.anchorMin = new Vector2(0.04f, 0.16f);
            previewRect.anchorMax = new Vector2(0.42f, 0.86f);
            previewRect.offsetMin = Vector2.zero;
            previewRect.offsetMax = Vector2.zero;
            _previewImage = previewGo.GetComponent<RawImage>();
            _previewImage.color = Color.white;

            _summary = VegasUi.CreateText(panel, "Summary", "", 16, VegasUi.Cream, TextAnchor.UpperLeft);
            RectTransform summaryRect = _summary.rectTransform;
            summaryRect.anchorMin = new Vector2(0.04f, 0.04f);
            summaryRect.anchorMax = new Vector2(0.42f, 0.16f);
            summaryRect.offsetMin = Vector2.zero;
            summaryRect.offsetMax = Vector2.zero;

            RectTransform options = VegasUi.CreatePanel(panel, "Options", new Vector2(0.45f, 0.16f), new Vector2(0.96f, 0.86f), Vector2.zero, Vector2.zero, new Color(0.07f, 0.06f, 0.07f, 0.9f));
            float y = -12f;
            y = AddCycleRow(options, "Body", y, () => Cycle(ref _look.BodyType, PlayerLookCatalog.BodyTypes.Length), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.BodyTypes, _look.BodyType));
            y = AddCycleRow(options, "Gender", y, () => { _look.Gender = (byte)(1 - _look.Gender); if (_look.Gender == 1) _look.FacialHair = 0; }, () => _look.Gender == 0 ? "male" : "female");
            y = AddCycleRow(options, "Skin", y, () => Cycle(ref _look.Skin, PlayerLookCatalog.SkinTones.Length), () => "tone " + (_look.Skin + 1));
            y = AddCycleRow(options, "Face", y, () => Cycle(ref _look.Face, PlayerLookCatalog.Faces.Length), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Faces, _look.Face));
            y = AddCycleRow(options, "Hair", y, () => Cycle(ref _look.HairStyle, PlayerLookCatalog.HairStyles.Length), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.HairStyles, _look.HairStyle));
            y = AddCycleRow(options, "Hair color", y, () => Cycle(ref _look.HairColor, PlayerLookCatalog.HairColors.Length), () => "color " + (_look.HairColor + 1));
            y = AddCycleRow(options, "Facial hair", y, () => Cycle(ref _look.FacialHair, PlayerLookCatalog.FacialHair.Length), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.FacialHair, _look.FacialHair));
            y = AddCycleRow(options, "Top", y, () => CycleUnlocked(ref _look.Top, PlayerLookCatalog.Tops.Length, PlayerShopSlot.Top), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Tops, _look.Top));
            y = AddCycleRow(options, "Top color", y, () => Cycle(ref _look.TopColor, PlayerLookCatalog.ClothColors.Length), () => "color " + (_look.TopColor + 1));
            y = AddCycleRow(options, "Bottom", y, () => Cycle(ref _look.Bottom, PlayerLookCatalog.Bottoms.Length), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Bottoms, _look.Bottom));
            y = AddCycleRow(options, "Shoes", y, () => CycleUnlocked(ref _look.Shoes, PlayerLookCatalog.Shoes.Length, PlayerShopSlot.Shoes), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Shoes, _look.Shoes));
            y = AddCycleRow(options, "Hat", y, () => CycleUnlocked(ref _look.Hat, PlayerLookCatalog.Hats.Length, PlayerShopSlot.Hat), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Hats, _look.Hat));
            y = AddCycleRow(options, "Eyewear", y, () => CycleUnlocked(ref _look.Eyewear, PlayerLookCatalog.Eyewear.Length, PlayerShopSlot.Eyewear), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Eyewear, _look.Eyewear));
            AddCycleRow(options, "Accessory", y, () => CycleUnlocked(ref _look.Accessory, PlayerLookCatalog.Accessories.Length, PlayerShopSlot.Accessory), () => PlayerLookCatalog.NameOf(PlayerLookCatalog.Accessories, _look.Accessory));

            Button random = VegasUi.CreateButton(panel, "Randomize", "Randomize", () =>
            {
                ulong id = PlayerController.LocalPlayer != null ? PlayerController.LocalPlayer.OwnerClientId : 0UL;
                _look = PlayerLookData.Randomize(id);
                RefreshPreview();
                RefreshLabels();
            });
            PlaceButton(random, new Vector2(0.45f, 0.05f), new Vector2(0.60f, 0.13f));

            Button done = VegasUi.CreateButton(panel, "Done", "Enter the city", () => Close(save: true), VegasUi.GoldDim);
            PlaceButton(done, new Vector2(0.62f, 0.05f), new Vector2(0.80f, 0.13f));

            Button later = VegasUi.CreateButton(panel, "Later", "F9 to reopen", () => Close(save: true));
            PlaceButton(later, new Vector2(0.82f, 0.05f), new Vector2(0.96f, 0.13f));
        }

        private float AddCycleRow(RectTransform parent, string label, float y, UnityEngine.Events.UnityAction onCycle, System.Func<string> value)
        {
            var row = new GameObject(label + "Row", typeof(RectTransform));
            var rect = row.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = new Vector2(0.04f, 1f);
            rect.anchorMax = new Vector2(0.96f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.anchoredPosition = new Vector2(0f, y);
            rect.sizeDelta = new Vector2(0f, 36f);

            Text name = VegasUi.CreateText(rect, "Name", label, 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            name.rectTransform.anchorMax = new Vector2(0.32f, 1f);

            Text val = VegasUi.CreateText(rect, "Value", value(), 18, VegasUi.Cream, TextAnchor.MiddleCenter);
            val.rectTransform.anchorMin = new Vector2(0.32f, 0f);
            val.rectTransform.anchorMax = new Vector2(0.78f, 1f);
            _valueLabels.Add(val);

            Button next = VegasUi.CreateButton(rect, "Next", ">", () =>
            {
                onCycle();
                RefreshPreview();
                RefreshLabels();
            });
            RectTransform nextRect = next.GetComponent<RectTransform>();
            nextRect.anchorMin = new Vector2(0.80f, 0.1f);
            nextRect.anchorMax = new Vector2(0.98f, 0.9f);
            nextRect.offsetMin = Vector2.zero;
            nextRect.offsetMax = Vector2.zero;
            return y - 40f;
        }

        private void RefreshLabels()
        {
            _look.Clamp();
            string[] values =
            {
                PlayerLookCatalog.NameOf(PlayerLookCatalog.BodyTypes, _look.BodyType),
                _look.Gender == 0 ? "male" : "female",
                "tone " + (_look.Skin + 1),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Faces, _look.Face),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.HairStyles, _look.HairStyle),
                "color " + (_look.HairColor + 1),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.FacialHair, _look.FacialHair),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Tops, _look.Top),
                "color " + (_look.TopColor + 1),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Bottoms, _look.Bottom),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Shoes, _look.Shoes),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Hats, _look.Hat),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Eyewear, _look.Eyewear),
                PlayerLookCatalog.NameOf(PlayerLookCatalog.Accessories, _look.Accessory)
            };

            for (int i = 0; i < _valueLabels.Count && i < values.Length; i++)
                _valueLabels[i].text = values[i];

            if (_summary != null)
            {
                int company = 0;
                if (PlayerController.LocalPlayer != null && PlayerController.LocalPlayer.IsSpawned)
                    company = PlayerController.LocalPlayer.CompanyId.Value;
                _summary.text = "Company color stays as an accent.\nDrag to rotate. F9 reopens this screen.";
                _ = company;
            }
        }

        private void Cycle(ref byte value, int length)
        {
            if (length <= 0)
                return;
            value = (byte)((value + 1) % length);
        }

        private void CycleUnlocked(ref byte value, int length, PlayerShopSlot slot)
        {
            if (length <= 0)
                return;
            int mask = PlayerLookStore.LoadUnlocks();
            for (int i = 0; i < length; i++)
            {
                value = (byte)((value + 1) % length);
                if (!PlayerLookStore.IsOptionLocked(slot, value, mask))
                    return;
            }
        }

        private void BuildPreview()
        {
            if (_previewRoot != null)
                return;

            var stage = new GameObject("CharacterPreviewStage");
            DontDestroyOnLoad(stage);
            stage.transform.position = new Vector3(0f, -250f, 0f);
            _previewRoot = stage.transform;

            _previewHost = stage.AddComponent<CharacterVisualHost>();

            var camGo = new GameObject("CharacterPreviewCamera");
            camGo.transform.SetParent(stage.transform, false);
            camGo.transform.localPosition = new Vector3(0f, 1.15f, 2.6f);
            camGo.transform.localRotation = Quaternion.Euler(8f, 180f, 0f);
            _previewCam = camGo.AddComponent<Camera>();
            _previewCam.clearFlags = CameraClearFlags.SolidColor;
            _previewCam.backgroundColor = new Color(0.10f, 0.09f, 0.12f, 1f);
            _previewCam.fieldOfView = 28f;
            _previewCam.nearClipPlane = 0.05f;
            _previewCam.farClipPlane = 12f;
            _previewCam.depth = -20f;
            _rt = new RenderTexture(512, 768, 16);
            _previewCam.targetTexture = _rt;
            if (_previewImage != null)
                _previewImage.texture = _rt;

            var lightGo = new GameObject("PreviewLight");
            lightGo.transform.SetParent(stage.transform, false);
            lightGo.transform.localRotation = Quaternion.Euler(35f, 160f, 0f);
            Light light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.15f;
        }

        private void RefreshPreview()
        {
            BuildPreview();
            CharacterCatalog catalog = CharacterCatalog.Load();
            int company = 0;
            ulong clientId = 0;
            if (PlayerController.LocalPlayer != null)
            {
                clientId = PlayerController.LocalPlayer.OwnerClientId;
                if (PlayerController.LocalPlayer.IsSpawned)
                    company = PlayerController.LocalPlayer.CompanyId.Value;
            }

            CharacterAppearance appearance = _look.ToAppearance(clientId, company, catalog);
            _previewHost.Apply(appearance, catalog);
            _previewVisual = _previewHost.VisualRoot;
            if (_previewVisual != null)
                _previewVisual.transform.localRotation = Quaternion.Euler(0f, _yaw, 0f);
        }

        private void RotatePreview()
        {
            Mouse mouse = Mouse.current;
            if (mouse != null && mouse.leftButton.isPressed)
                _yaw += mouse.delta.ReadValue().x * 0.25f;
            else
                _yaw += 18f * Time.unscaledDeltaTime;

            if (_previewVisual != null)
                _previewVisual.transform.localRotation = Quaternion.Euler(0f, _yaw, 0f);
        }

        private void HoldLocalPlayer(bool hold)
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;
            CharacterController cc = local.GetComponent<CharacterController>();
            if (cc == null)
                return;

            if (hold)
            {
                if (_heldController == null)
                {
                    _heldController = cc;
                    _heldControllerWasEnabled = cc.enabled;
                }
                cc.enabled = false;
            }
            else if (_heldController != null)
            {
                _heldController.enabled = _heldControllerWasEnabled && !CityPlayFlow.HoldPlayers;
                _heldController = null;
            }
        }

        private static void PlaceButton(Button button, Vector2 min, Vector2 max)
        {
            RectTransform rect = button.GetComponent<RectTransform>();
            rect.anchorMin = min;
            rect.anchorMax = max;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }

        private void OnDestroy()
        {
            NetworkManager network = NetworkManager.Singleton;
            if (network != null && _hookedNetwork)
            {
                network.OnClientStarted -= HandleNetworkStarted;
                network.OnServerStarted -= HandleNetworkStarted;
            }

            if (_rt != null)
                _rt.Release();
            if (Instance == this)
                Instance = null;
        }
    }
}
