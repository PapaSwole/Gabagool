using System;
using System.Reflection;
using UnityEngine;
using UnityEngine.UI;
using Gabagool.Characters;

namespace Gabagool.Audio
{
    /// <summary>
    /// Watches typewriter-style UI text and optional dialogue components so
    /// blips still play if a caller forgets <see cref="CharacterVoice.Speak"/>.
    /// Unknown dialogue types are discovered by name through reflection.
    /// </summary>
    public class CharacterVoiceFallback : MonoBehaviour
    {
        private Text[] _uiTexts = Array.Empty<Text>();
        private string[] _lastUi = Array.Empty<string>();
        private float _scanTimer;
        private MonoBehaviour[] _dialogueBehaviours = Array.Empty<MonoBehaviour>();
        private string[] _lastDialogue = Array.Empty<string>();
        private Text _npcBody;
        private Text _npcSpeaker;
        private string _npcFullLine = string.Empty;
        private string _npcVisible = string.Empty;
        private float _npcTypeAccum;
        private GameObject _npcTalker;

        public static CharacterVoiceFallback EnsureOn(GameObject host)
        {
            if (host == null)
                return null;
            var fallback = host.GetComponent<CharacterVoiceFallback>();
            if (fallback == null)
                fallback = host.AddComponent<CharacterVoiceFallback>();
            return fallback;
        }

        private void Update()
        {
            _scanTimer -= Time.unscaledDeltaTime;
            if (_scanTimer <= 0f)
            {
                _scanTimer = 0.45f;
                Rescan();
            }

            WatchNpcDialogue();
            WatchUiText();
            WatchDialogueBehaviours();
        }

        private void WatchNpcDialogue()
        {
            Gabagool.NpcLife.NpcLifeRuntime runtime = Gabagool.NpcLife.NpcLifeRuntime.Instance;
            if (runtime == null || runtime.Dialogue == null || !runtime.Dialogue.IsOpen)
            {
                if (!string.IsNullOrEmpty(_npcFullLine) && _npcTalker != null)
                    CharacterVoice.Stop(_npcTalker);
                _npcFullLine = string.Empty;
                _npcVisible = string.Empty;
                _npcTalker = null;
                return;
            }

            if (_npcBody == null || _npcSpeaker == null)
                FindNpcDialogueLabels();
            if (_npcBody == null)
                return;

            string body = _npcBody.text ?? string.Empty;
            bool ours = !string.IsNullOrEmpty(_npcFullLine) &&
                        (_npcFullLine.StartsWith(body, StringComparison.Ordinal) || body == _npcVisible);
            if (!ours && !string.IsNullOrEmpty(body) && body != _npcFullLine)
            {
                _npcFullLine = body;
                _npcVisible = string.Empty;
                _npcTypeAccum = 0f;
                _npcTalker = ResolveNpcTalker(_npcSpeaker != null ? _npcSpeaker.text : null);
                if (_npcTalker != null)
                {
                    CharacterVoice.SetActiveSpeaker(_npcTalker);
                    CharacterVoice.NotifyTyped(_npcTalker, string.Empty, VoiceProfileResolver.FromSpeaker(_npcTalker));
                }
            }

            if (string.IsNullOrEmpty(_npcFullLine) || _npcTalker == null)
                return;

            if (_npcVisible.Length < _npcFullLine.Length)
            {
                VoiceProfile profile = VoiceProfileResolver.FromSpeaker(_npcTalker);
                float charsPerSecond = 32f * Mathf.Max(0.6f, profile.Speed);
                _npcTypeAccum += Time.unscaledDeltaTime * charsPerSecond;
                int add = Mathf.Max(0, Mathf.FloorToInt(_npcTypeAccum));
                if (add > 0)
                {
                    _npcTypeAccum -= add;
                    int next = Mathf.Min(_npcFullLine.Length, _npcVisible.Length + add);
                    _npcVisible = _npcFullLine.Substring(0, next);
                    _npcBody.text = _npcVisible;
                    CharacterVoice.NotifyTyped(_npcTalker, _npcVisible, profile);
                }
            }
        }

        private void FindNpcDialogueLabels()
        {
            Text[] labels = FindObjectsByType<Text>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < labels.Length; i++)
            {
                Text label = labels[i];
                if (label == null)
                    continue;
                if (label.name == "Body" && label.transform.parent != null && label.transform.parent.name == "Dialogue")
                    _npcBody = label;
                if (label.name == "Speaker" && label.transform.parent != null && label.transform.parent.name == "Dialogue")
                    _npcSpeaker = label;
            }
        }

        private static GameObject ResolveNpcTalker(string speakerName)
        {
            Gabagool.NpcLife.NpcPersonaTag[] tags =
                FindObjectsByType<Gabagool.NpcLife.NpcPersonaTag>(FindObjectsSortMode.None);
            Gabagool.NpcLife.NpcPersonaTag named = null;
            Gabagool.NpcLife.NpcPersonaTag nearest = null;
            float best = float.MaxValue;
            Vector3 origin = PlayerOrCamera();
            for (int i = 0; i < tags.Length; i++)
            {
                Gabagool.NpcLife.NpcPersonaTag tag = tags[i];
                if (tag == null || tag.Persona == null)
                    continue;
                if (!string.IsNullOrEmpty(speakerName) &&
                    string.Equals(tag.Persona.DisplayName, speakerName, StringComparison.Ordinal))
                    named = tag;

                float d = (tag.transform.position - origin).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    nearest = tag;
                }
            }

            if (named != null)
                return named.gameObject;
            if (nearest != null)
                return nearest.gameObject;
            return CharacterVoice.ActiveSpeaker;
        }

        private static Vector3 PlayerOrCamera()
        {
            if (Gabagool.Player.PlayerController.LocalPlayer != null)
                return Gabagool.Player.PlayerController.LocalPlayer.transform.position;
            if (Camera.main != null)
                return Camera.main.transform.position;
            return Vector3.zero;
        }

        private void Rescan()
        {
            _uiTexts = FindObjectsByType<Text>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            if (_lastUi.Length != _uiTexts.Length)
                _lastUi = new string[_uiTexts.Length];

            var found = new System.Collections.Generic.List<MonoBehaviour>(8);
            for (int i = 0; i < _uiTexts.Length; i++)
            {
                Text label = _uiTexts[i];
                if (label == null)
                    continue;
                MonoBehaviour[] parents = label.GetComponentsInParent<MonoBehaviour>(true);
                for (int p = 0; p < parents.Length; p++)
                {
                    MonoBehaviour behaviour = parents[p];
                    if (behaviour == null || !LooksLikeDialogue(behaviour.GetType()))
                        continue;
                    if (!found.Contains(behaviour))
                        found.Add(behaviour);
                }
            }

            _dialogueBehaviours = found.ToArray();
            if (_lastDialogue.Length != _dialogueBehaviours.Length)
                _lastDialogue = new string[_dialogueBehaviours.Length];
        }

        private void WatchUiText()
        {
            for (int i = 0; i < _uiTexts.Length; i++)
            {
                Text label = _uiTexts[i];
                if (label == null || label == _npcBody)
                    continue;

                string current = label.text ?? string.Empty;
                string previous = i < _lastUi.Length ? _lastUi[i] : null;
                if (i < _lastUi.Length)
                    _lastUi[i] = current;

                if (!LooksLikeTypewriter(previous, current))
                    continue;
                if (!LooksLikeDialogueLabel(label))
                    continue;

                GameObject speaker = ResolveSpeaker(label.gameObject);
                if (speaker == null)
                    continue;
                CharacterVoiceSession session = speaker.GetComponent<CharacterVoiceSession>();
                if (session != null && session.IsActive && !session.DrivenByTypewriter)
                    continue;

                CharacterVoice.NotifyTyped(speaker, current);
            }
        }

        private void WatchDialogueBehaviours()
        {
            for (int i = 0; i < _dialogueBehaviours.Length; i++)
            {
                MonoBehaviour behaviour = _dialogueBehaviours[i];
                if (behaviour == null)
                    continue;

                string current = ReadDialogueText(behaviour);
                string previous = i < _lastDialogue.Length ? _lastDialogue[i] : null;
                if (i < _lastDialogue.Length)
                    _lastDialogue[i] = current;

                GameObject speaker = ReadSpeaker(behaviour) ?? CharacterVoice.ActiveSpeaker ?? behaviour.gameObject;
                if (string.IsNullOrEmpty(current))
                    continue;

                if (LooksLikeTypewriter(previous, current))
                {
                    CharacterVoice.NotifyTyped(speaker, current);
                    continue;
                }

                if (!string.Equals(previous, current, StringComparison.Ordinal) &&
                    current.Length >= 2 &&
                    !CharacterVoice.IsSpeaking(speaker))
                {
                    CharacterVoice.Speak(speaker, current);
                }
            }
        }

        private static bool LooksLikeTypewriter(string previous, string current)
        {
            if (string.IsNullOrEmpty(current) || current.Length < 1)
                return false;
            if (string.IsNullOrEmpty(previous))
                return current.Length <= 3;
            if (current.Length <= previous.Length)
                return false;
            if (!current.StartsWith(previous, StringComparison.Ordinal))
                return false;
            return current.Length - previous.Length <= 4;
        }

        private static bool LooksLikeDialogueLabel(Text label)
        {
            Transform t = label.transform;
            int depth = 0;
            while (t != null && depth < 6)
            {
                string n = t.name;
                if (ContainsHint(n))
                    return true;
                t = t.parent;
                depth++;
            }

            return false;
        }

        private static bool ContainsHint(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            return name.IndexOf("Dialogue", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Bark", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Speech", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Talk", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Subtitle", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Conversation", StringComparison.OrdinalIgnoreCase) >= 0
                || name.IndexOf("Typewriter", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static bool LooksLikeDialogue(Type type)
        {
            if (type == null)
                return false;
            if (type == typeof(CharacterVoiceFallback) || type == typeof(CharacterVoiceSession))
                return false;
            string n = type.Name;
            return n.IndexOf("Dialogue", StringComparison.OrdinalIgnoreCase) >= 0
                || n.IndexOf("Bark", StringComparison.OrdinalIgnoreCase) >= 0
                || n.IndexOf("Conversation", StringComparison.OrdinalIgnoreCase) >= 0
                || n.IndexOf("Speech", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static GameObject ResolveSpeaker(GameObject uiObject)
        {
            if (CharacterVoice.ActiveSpeaker != null)
                return CharacterVoice.ActiveSpeaker;

            CharacterVisualHost nearest = null;
            float best = 64f;
            Vector3 origin = Camera.main != null ? Camera.main.transform.position : Vector3.zero;
            CharacterVisualHost[] hosts = FindObjectsByType<CharacterVisualHost>(FindObjectsSortMode.None);
            for (int i = 0; i < hosts.Length; i++)
            {
                if (hosts[i] == null)
                    continue;
                float d = (hosts[i].transform.position - origin).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    nearest = hosts[i];
                }
            }

            if (nearest != null)
                return nearest.gameObject;
            return uiObject;
        }

        private static GameObject ReadSpeaker(MonoBehaviour behaviour)
        {
            object value = ReadMember(behaviour, "Speaker", "speaker", "SpeakerObject", "Npc", "npc", "Talker");
            if (value is GameObject go)
                return go;
            if (value is Component component)
                return component.gameObject;
            if (value is Transform tr)
                return tr.gameObject;
            return null;
        }

        private static string ReadDialogueText(MonoBehaviour behaviour)
        {
            object value = ReadMember(behaviour, "VisibleText", "visibleText", "CurrentText", "currentText", "Line", "line", "Text", "text");
            return value as string;
        }

        private static object ReadMember(object target, params string[] names)
        {
            if (target == null)
                return null;
            Type type = target.GetType();
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            for (int i = 0; i < names.Length; i++)
            {
                FieldInfo field = type.GetField(names[i], flags);
                if (field != null)
                    return SafeGet(() => field.GetValue(target));
                PropertyInfo property = type.GetProperty(names[i], flags);
                if (property != null && property.GetIndexParameters().Length == 0)
                    return SafeGet(() => property.GetValue(target, null));
            }

            return null;
        }

        private static object SafeGet(Func<object> getter)
        {
            try { return getter(); }
            catch (Exception) { return null; }
        }

    }
}
