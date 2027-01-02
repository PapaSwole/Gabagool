using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Gabagool.Player;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Self-installing story cast runtime: spawn, talk, quest HUD, local inbox.
    /// </summary>
    public class StoryCastRuntime : MonoBehaviour
    {
        public static StoryCastRuntime Instance { get; private set; }

        private const float TalkRange = 2.8f;
        private const float RelocateSeconds = 8f;

        private readonly List<StoryCastActor> _actors = new List<StoryCastActor>();
        private StoryCastQuestDirector _director;
        private StoryCastActor _focused;
        private string[] _dialogue;
        private int _dialogueIndex;
        private string _speaker;
        private float _relocateUntil;
        private GUIStyle _boxStyle;
        private GUIStyle _labelStyle;
        private GUIStyle _titleStyle;
        private bool _stylesReady;

        private void Awake()
        {
            Instance = this;
            _director = gameObject.GetComponent<StoryCastQuestDirector>();
            if (_director == null)
                _director = gameObject.AddComponent<StoryCastQuestDirector>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            TryBegin();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlowMainMenu(scene))
            {
                ClearActors();
                CloseDialogue();
                return;
            }

            TryBegin();
        }

        private void Update()
        {
            if (!StoryCastSpawner.IsPlayWorldLoaded())
                return;

            if (_actors.Count == 0)
                TryBegin();

            if (Time.unscaledTime < _relocateUntil)
                StoryCastSpawner.SpawnOrRelocate(transform, _actors);

            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
            {
                _focused = null;
                return;
            }

            if (StoryCastPhoneBridge.IsPhoneOpen() || StoryCastPhoneBridge.IsNpcDialogueOpen())
                return;

            if (_dialogue != null)
            {
                Keyboard kb = Keyboard.current;
                if (kb != null && kb.escapeKey.wasPressedThisFrame)
                {
                    CloseDialogue();
                    return;
                }

                if (TalkPressed())
                    AdvanceDialogue();
                return;
            }

            _focused = FindFocused(local.transform.position);
            if (_focused != null && TalkPressed())
                BeginTalk(_focused, local);
        }

        private void OnGUI()
        {
            if (!StoryCastSpawner.IsPlayWorldLoaded())
                return;
            if (StoryCastPhoneBridge.IsPhoneOpen() || StoryCastPhoneBridge.IsNpcDialogueOpen())
                return;

            EnsureStyles();
            DrawQuestTracker();

            if (_dialogue != null)
            {
                DrawDialogue();
                return;
            }

            if (_focused != null && _focused.Data != null)
            {
                string prompt = "Press F to talk to " + _focused.Data.displayName;
                GUILayout.BeginArea(new Rect(Screen.width * 0.5f - 220f, Screen.height - 168f, 440f, 64f), _boxStyle);
                GUILayout.Label(prompt, _labelStyle);
                GUILayout.EndArea();
            }
        }

        private void TryBegin()
        {
            if (!StoryCastSpawner.IsPlayWorldLoaded())
                return;

            StoryCastCatalog.EnsureLoaded();
            StoryCastSpawner.SpawnOrRelocate(transform, _actors);
            _relocateUntil = Time.unscaledTime + RelocateSeconds;
        }

        private void BeginTalk(StoryCastActor actor, PlayerController local)
        {
            if (actor == null || actor.Data == null || _director == null)
                return;

            int companyId = local.CompanyId.Value;
            if (!_director.TryTalk(actor.Data, companyId, out string[] lines, out bool completed))
                return;

            _speaker = actor.Data.displayName;
            _dialogue = lines != null && lines.Length > 0 ? lines : new[] { "..." };
            _dialogueIndex = 0;
            SpeakCurrent(actor.gameObject);
            _ = completed;
        }

        private void AdvanceDialogue()
        {
            if (_dialogue == null)
                return;

            _dialogueIndex++;
            if (_dialogueIndex >= _dialogue.Length)
            {
                CloseDialogue();
                return;
            }

            if (_focused != null)
                SpeakCurrent(_focused.gameObject);
        }

        private void SpeakCurrent(GameObject speaker)
        {
            if (_dialogue == null || _dialogueIndex < 0 || _dialogueIndex >= _dialogue.Length)
                return;
            StoryCastAudioBridge.TrySpeak(speaker, _dialogue[_dialogueIndex]);
        }

        private void CloseDialogue()
        {
            _dialogue = null;
            _dialogueIndex = 0;
            _speaker = null;
        }

        private StoryCastActor FindFocused(Vector3 playerPos)
        {
            StoryCastActor best = null;
            float bestDist = TalkRange;
            for (int i = 0; i < _actors.Count; i++)
            {
                StoryCastActor actor = _actors[i];
                if (actor == null)
                    continue;

                Vector3 delta = actor.transform.position - playerPos;
                delta.y = 0f;
                float dist = delta.magnitude;
                if (dist <= bestDist)
                {
                    bestDist = dist;
                    best = actor;
                }
            }

            return best;
        }

        private void DrawQuestTracker()
        {
            if (_director == null)
                return;

            int companyId = _director.ResolveCompanyId();
            StoryQuestlineFile quest = StoryCastCatalog.Questline;
            StoryQuestBeat beat = _director.CurrentBeat;

            GUILayout.BeginArea(new Rect(16f, 16f, 360f, 118f), _boxStyle);
            GUILayout.Label(quest != null ? quest.title : "Story", _titleStyle);
            if (_director.QuestComplete)
            {
                GUILayout.Label("Questline complete.", _labelStyle);
            }
            else if (beat != null)
            {
                int total = quest != null && quest.beats != null ? quest.beats.Length : 0;
                GUILayout.Label("Beat " + (_director.BeatIndex + 1) + "/" + total + "  ·  " + beat.title, _labelStyle);
                GUILayout.Label(_director.StatusLine(companyId), _labelStyle);
            }

            GUILayout.EndArea();
        }

        private void DrawDialogue()
        {
            string line = _dialogue != null && _dialogueIndex >= 0 && _dialogueIndex < _dialogue.Length
                ? _dialogue[_dialogueIndex]
                : string.Empty;

            GUILayout.BeginArea(new Rect(Screen.width * 0.5f - 320f, Screen.height - 210f, 640f, 150f), _boxStyle);
            GUILayout.Label(_speaker ?? "Story", _titleStyle);
            GUILayout.Label(line, _labelStyle);
            GUILayout.Label("F to continue", _labelStyle);
            GUILayout.EndArea();
        }

        private void EnsureStyles()
        {
            if (_stylesReady)
                return;

            _boxStyle = new GUIStyle(GUI.skin.box)
            {
                padding = new RectOffset(12, 12, 10, 10)
            };
            _labelStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 14,
                wordWrap = true,
                normal = { textColor = Color.white }
            };
            _titleStyle = new GUIStyle(_labelStyle)
            {
                fontSize = 16,
                fontStyle = FontStyle.Bold,
                normal = { textColor = new Color(0.98f, 0.86f, 0.42f) }
            };
            _stylesReady = true;
        }

        private static bool TalkPressed()
        {
            Keyboard kb = Keyboard.current;
            if (kb != null && kb.fKey.wasPressedThisFrame)
                return true;

            Gamepad pad = Gamepad.current;
            return pad != null && pad.buttonNorth.wasPressedThisFrame;
        }

        private void ClearActors()
        {
            for (int i = 0; i < _actors.Count; i++)
            {
                if (_actors[i] != null)
                    Destroy(_actors[i].gameObject);
            }

            _actors.Clear();
        }

        private static bool GameFlowMainMenu(Scene scene)
        {
            return scene.IsValid() && scene.name == Gabagool.Core.GameFlow.MainMenuSceneName;
        }
    }
}
