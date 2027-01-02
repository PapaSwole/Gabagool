
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private bool _scenesInitialized;
        private float _nextSceneCheck;
        private readonly HashSet<string> _seenScenes = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<TextDB.StoryScene> _sceneQueue = new List<TextDB.StoryScene>();
        private TextDB.StoryScene _activeScene;
        private float _sceneElapsed;
        private int _sceneLine = -1;
        private Canvas _sceneCanvas;
        private Text _sceneTitle;
        private Text _sceneSubtitle;
        private Text _sceneSkip;
        private Button _sceneSkipButton;

        /// <summary>Queues a story scene by its r6_scene_ id.</summary>
        public static bool PlayStoryScene(string id)
        {
            if (_instance == null) return false;
            TextDB.StoryScene scene = TextDB.FindScene(id);
            if (scene == null) return false;
            if (!SceneIsWired(scene)) return false;
            if (!_instance._seenScenes.Add(scene.id)) return false;
            _instance._sceneQueue.Add(scene);
            return true;
        }

        private static bool SceneIsWired(TextDB.StoryScene scene)
        {
            if (scene.lines == null) return false;
            // These scenes use events that already exist in the game.
            // Region-unlock scenes and the tier-based ending remain stored only.
            switch (scene.id)
            {
                case "r6_scene_opening":
                case "r6_scene_first_business":
                case "r6_scene_first_100k":
                case "r6_scene_megacasino":
                    return true;
                default:
                    return false;
            }
        }

        public static void SkipStoryScene()
        {
            if (_instance != null && _instance._activeScene != null && _instance._activeScene.skippable)
                _instance.EndStoryScene();
        }

        private void LateStoryScenes()
        {
            PlayerController player = PlayerController.LocalPlayer;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (!_started || _restoring || player == null || !player.IsSpawned || economy == null || !economy.IsSpawned)
            {
                if (_sceneCanvas != null) _sceneCanvas.gameObject.SetActive(false);
                return;
            }

            bool hidden = HollywoodArtUI.IsLoading ||
                          Gabagool.Story.Intro.IntroWorldLookup.WorldHeld() ||
                          Gabagool.Story.Intro.IntroWorldLookup.SessionOverlayOpen();
            PauseMenuController pause = PauseMenuController.Instance;
            bool paused = pause != null && pause.IsOpen;

            if (!_scenesInitialized)
                InitializeStoryScenes(player.CompanyId.Value, economy);
            else if (Time.unscaledTime >= _nextSceneCheck)
            {
                _nextSceneCheck = Time.unscaledTime + 0.25f;
                CheckStoryScenes(player.CompanyId.Value, economy, false);
            }

            if (hidden || paused || (_dialogue != null && _dialogue.IsOpen))
            {
                if (_sceneCanvas != null) _sceneCanvas.gameObject.SetActive(false);
                return;
            }

            if (_activeScene == null)
            {
                if (_sceneQueue.Count == 0) return;
                if (GetPhoneFeed() == null) return;
                StartStoryScene(_sceneQueue[0]);
            }
            if (_activeScene == null) return;

            Keyboard kb = Keyboard.current;
            Gamepad pad = Gamepad.current;
            bool skip = (kb != null && kb.backspaceKey.wasPressedThisFrame) ||
                        (pad != null && pad.rightStickButton.wasPressedThisFrame && pad.leftStickButton.isPressed);
            if (skip && _activeScene.skippable && !IsTypingText())
            {
                EndStoryScene();
                return;
            }

            if (_sceneCanvas != null) _sceneCanvas.gameObject.SetActive(true);
            _sceneElapsed += Time.unscaledDeltaTime;
            if (_sceneElapsed >= _activeScene.duration)
            {
                EndStoryScene();
                return;
            }
            ShowStoryLine();
        }

        private static bool IsTypingText()
        {
            var events = UnityEngine.EventSystems.EventSystem.current;
            GameObject selected = events != null ? events.currentSelectedGameObject : null;
            if (selected == null) return false;
            InputField input = selected.GetComponent<InputField>();
            return input != null && input.isFocused;
        }

        private void InitializeStoryScenes(int company, CompanyEconomyManager economy)
        {
            _scenesInitialized = true;
            _nextSceneCheck = Time.unscaledTime + 0.25f;
            bool restored = Gabagool.Story.Intro.IntroProgressStore.LoadedFromSave ||
                            _lastSaveStatus.StartsWith("Loaded '", StringComparison.Ordinal);

            // Check progression first? Opening and Downtown must be first in a new game.
            if (!restored)
            {
                PlayStoryScene("r6_scene_opening");
                PlayStoryScene("r6_scene_region_downtown");
            }
            else
            {
                _seenScenes.Add("r6_scene_opening");
                _seenScenes.Add("r6_scene_region_downtown");
            }
            CheckStoryScenes(company, economy, true);
        }

        private void CheckStoryScenes(int company, CompanyEconomyManager economy, bool suppress)
        {
            int cash = economy.GetCash(company);
            long netWorth = cash;
            bool ownsBusiness = economy.GetOwnedBusinessCount(company) > 0;
            bool ownsMegacasino = false;
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned || b.OwnerCompanyId.Value != company) continue;
                ownsBusiness = true;
                netWorth += Math.Max(0, b.purchasePrice);
                if (string.Equals(b.businessName, "Gabagool Grand Megacasino", StringComparison.OrdinalIgnoreCase))
                    ownsMegacasino = true;
            }

            foreach (TextDB.StoryScene scene in TextDB.StoryScenes)
            {
                if (scene == null || _seenScenes.Contains(scene.id)) continue;
                bool triggered = false;
                switch (scene.trigger)
                {
                    case "cash_at_least":
                        triggered = cash >= scene.value;
                        break;
                    case "milestone":
                        if (scene.id == "r6_scene_first_business") triggered = ownsBusiness;
                        else if (scene.id == "r6_scene_megacasino") triggered = ownsMegacasino;
                        // The main businesses do not yet expose upgrade tiers.
                        break;
                    case "region_unlocked":
                        if (scene.unlock == "net_worth") triggered = netWorth >= scene.netWorth;
                        else if (scene.unlock == "megacasino") triggered = ownsMegacasino;
                        break;
                }
                if (!triggered) continue;
                if (suppress) _seenScenes.Add(scene.id);
                else PlayStoryScene(scene.id);
            }
        }

        private void QueueRegionStoryScene(string region)
        {
            if (string.IsNullOrEmpty(region)) return;
            PlayStoryScene("r6_scene_region_" + region);
        }

        private void BuildStorySceneUi()
        {
            if (_sceneCanvas != null) return;
            _sceneCanvas = VegasUi.CreateCanvas("StorySubtitleCanvas", 85);
            DontDestroyOnLoad(_sceneCanvas.gameObject);

            RectTransform panel = VegasUi.CreatePanel(_sceneCanvas.transform, "StorySubtitles",
                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(-430f, -230f), new Vector2(430f, -65f), VegasUi.Panel);
            panel.GetComponent<Image>().raycastTarget = false;

            RectTransform border = VegasUi.CreatePanel(panel, "GoldLine",
                new Vector2(0f, 1f), new Vector2(1f, 1f),
                new Vector2(0f, -4f), Vector2.zero, VegasUi.Gold);
            border.GetComponent<Image>().raycastTarget = false;

            RectTransform title = CreateSceneBand(panel, "TitleBand", 1f, -43f, -12f);
            _sceneTitle = VegasUi.CreateText(title, "Title", "", 20, VegasUi.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);

            RectTransform body = CreateSceneBand(panel, "SubtitleBand", 1f, -111f, -45f);
            _sceneSubtitle = VegasUi.CreateText(body, "Subtitle", "", 23, VegasUi.Cream, TextAnchor.MiddleLeft);
            _sceneSubtitle.resizeTextForBestFit = true;
            _sceneSubtitle.resizeTextMinSize = 16;
            _sceneSubtitle.resizeTextMaxSize = 23;

            _sceneSkipButton = VegasUi.CreateButton(panel, "SkipScene", "Skip", SkipStoryScene, VegasUi.Button);
            RectTransform skip = _sceneSkipButton.GetComponent<RectTransform>();
            skip.anchorMin = skip.anchorMax = new Vector2(1f, 0f);
            skip.pivot = new Vector2(1f, 0f);
            skip.anchoredPosition = new Vector2(-14f, 9f);
            skip.sizeDelta = new Vector2(440f, 38f);
            _sceneSkip = _sceneSkipButton.GetComponentInChildren<Text>();
            if (_sceneSkip != null) _sceneSkip.fontSize = 16;

            // Keep keyboard and gamepad submit controls from unexpectedly interacting with gameplay.
            Navigation navigation = _sceneSkipButton.navigation;
            navigation.mode = Navigation.Mode.None;
            _sceneSkipButton.navigation = navigation;
        }

        private static RectTransform CreateSceneBand(RectTransform parent, string name, float anchor, float bottom, float top)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = new Vector2(0f, anchor);
            rect.anchorMax = new Vector2(1f, anchor);
            rect.offsetMin = new Vector2(18f, bottom);
            rect.offsetMax = new Vector2(-18f, top);
            return rect;
        }

        private void StartStoryScene(TextDB.StoryScene scene)
        {
            _sceneQueue.RemoveAt(0);
            _activeScene = scene;
            _sceneElapsed = 0f;
            _sceneLine = -1;
            BuildStorySceneUi();
            _sceneCanvas.gameObject.SetActive(true);
            _sceneTitle.text = scene.title;
            _sceneSubtitle.text = "";
            if (_sceneSkip != null)
                _sceneSkip.text = scene.skipPrompt + "  (Backspace)";
            _sceneSkipButton.gameObject.SetActive(scene.skippable);
        }

        private void ShowStoryLine()
        {
            TextDB.SceneLine[] lines = _activeScene.lines;
            if (lines == null) return;
            for (int i = _sceneLine + 1; i < lines.Length; i++)
            {
                TextDB.SceneLine line = lines[i];
                if (line == null || _sceneElapsed < line.start) break;
                _sceneLine = i;
                PhoneFeed feed = GetPhoneFeed();
                if (feed != null) feed.PushToHistory(SceneSpeaker(line), line.text);
            }

            if (_sceneLine >= 0 && _sceneLine < lines.Length)
            {
                TextDB.SceneLine line = lines[_sceneLine];
                if (line != null && _sceneElapsed <= line.start + line.duration)
                    _sceneSubtitle.text = SceneSpeaker(line) + ": " + line.text;
                else
                    _sceneSubtitle.text = "";
            }
        }

        private static string SceneSpeaker(TextDB.SceneLine line)
        {
            if (line.speaker == "Player" && PlayerController.LocalPlayer != null)
            {
                string name = PlayerController.LocalPlayer.GetDisplayName();
                if (!string.IsNullOrWhiteSpace(name)) return name;
            }
            return string.IsNullOrEmpty(line.speaker) ? "Uncle Sal" : line.speaker;
        }

        private void EndStoryScene()
        {
            _activeScene = null;
            _sceneElapsed = 0f;
            _sceneLine = -1;
            if (_sceneCanvas != null) _sceneCanvas.gameObject.SetActive(false);
        }

        private void ResetStoryScenes()
        {
            _scenesInitialized = false;
            _seenScenes.Clear();
            _sceneQueue.Clear();
            EndStoryScene();
        }
    }
}
