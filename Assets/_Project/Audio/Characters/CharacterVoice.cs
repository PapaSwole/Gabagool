using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Audio
{
    /// <summary>
    /// Static dialogue voice API. NPC dialogue can call
    /// <see cref="Speak(GameObject, string, VoiceProfile)"/> when a line starts.
    /// A self-hooking fallback also plays blips if typewriter UI appears without
    /// an explicit call.
    /// </summary>
    public static class CharacterVoice
    {
        public static GameObject ActiveSpeaker { get; private set; }

        private static readonly Dictionary<int, CharacterVoiceSession> Sessions =
            new Dictionary<int, CharacterVoiceSession>();

        public static void Speak(GameObject speaker, string line)
        {
            Speak(speaker, line, null);
        }

        public static void Speak(GameObject speaker, string line, VoiceProfile profile)
        {
            if (speaker == null || string.IsNullOrEmpty(line))
                return;

            CharacterAudioRuntime.EnsureExists();
            AudioManager.EnsureExists();

            VoiceProfile resolved = profile ?? VoiceProfileResolver.FromSpeaker(speaker);
            CharacterVoiceSession session = GetOrAddSession(speaker);
            session.Begin(speaker, line, resolved, drivenByTypewriter: false);
            ActiveSpeaker = speaker;
        }

        /// <summary>
        /// Drive blips from an external typewriter. Safe to call every revealed
        /// prefix; only newly added letters produce sound.
        /// </summary>
        public static void NotifyTyped(GameObject speaker, string visibleText, VoiceProfile profile = null)
        {
            if (speaker == null)
                return;

            CharacterAudioRuntime.EnsureExists();
            CharacterVoiceSession session = GetOrAddSession(speaker);
            if (!session.IsActive)
            {
                VoiceProfile resolved = profile ?? VoiceProfileResolver.FromSpeaker(speaker);
                session.Begin(speaker, visibleText ?? string.Empty, resolved, drivenByTypewriter: true);
            }

            session.SetVisibleText(visibleText ?? string.Empty);
            ActiveSpeaker = speaker;
        }

        public static void Stop(GameObject speaker)
        {
            if (speaker == null)
                return;

            CharacterVoiceSession session;
            if (Sessions.TryGetValue(speaker.GetInstanceID(), out session) && session != null)
                session.StopSpeaking();

            if (ActiveSpeaker == speaker)
                ActiveSpeaker = null;
        }

        public static void StopAll()
        {
            foreach (var pair in Sessions)
            {
                if (pair.Value != null)
                    pair.Value.StopSpeaking();
            }

            ActiveSpeaker = null;
        }

        public static bool IsSpeaking(GameObject speaker)
        {
            if (speaker == null)
                return false;
            CharacterVoiceSession session;
            return Sessions.TryGetValue(speaker.GetInstanceID(), out session) && session != null && session.IsActive;
        }

        public static void SetActiveSpeaker(GameObject speaker)
        {
            ActiveSpeaker = speaker;
        }

        internal static void PlayBlip(GameObject speaker, VoiceProfile profile, char c, int index)
        {
            if (speaker == null || profile == null)
                return;
            if (!SyllableBank.IsSpeakable(c))
                return;

            CharacterAudioRuntime runtime = CharacterAudioRuntime.EnsureExists();
            Vector3 position = speaker.transform.position + Vector3.up * 1.5f;
            bool local = IsLocalListenerSpeaker(speaker);
            if (!local && runtime.IsBeyond(position, runtime.voiceCullDistance))
                return;

            int salt = profile.Seed + index * 13;
            AudioClip clip = SyllableBank.Pick(c, profile, salt);
            float jitter = 1f;
            if (profile.PitchVariance > 0f)
            {
                float n = ((salt * 1103515245 + 12345) & 0x7FFFFFFF) / 2147483647f;
                jitter += (n * 2f - 1f) * profile.PitchVariance;
            }

            float pitch = profile.Pitch * jitter;
            if (char.IsUpper(c))
                pitch *= 1.04f;

            runtime.Play(
                clip,
                position,
                speaker.transform,
                pitch,
                profile.Volume,
                spatial3D: !local,
                minDistance: 1.2f,
                maxDistance: runtime.voiceCullDistance,
                spatialBlend: local ? 0.15f : 1f);
        }

        private static CharacterVoiceSession GetOrAddSession(GameObject speaker)
        {
            int id = speaker.GetInstanceID();
            CharacterVoiceSession session;
            if (Sessions.TryGetValue(id, out session) && session != null)
                return session;

            session = speaker.GetComponent<CharacterVoiceSession>();
            if (session == null)
                session = speaker.AddComponent<CharacterVoiceSession>();
            Sessions[id] = session;
            return session;
        }

        private static bool IsLocalListenerSpeaker(GameObject speaker)
        {
            var player = speaker.GetComponent<Gabagool.Player.PlayerController>();
            if (player == null)
                player = speaker.GetComponentInParent<Gabagool.Player.PlayerController>();
            if (player == null)
                return false;
            if (player.IsSpawned)
                return player.IsOwner;
            return Gabagool.Player.PlayerController.LocalPlayer == player;
        }
    }

    /// <summary>
    /// Per-speaker playback. Added automatically by <see cref="CharacterVoice"/>.
    /// </summary>
    public class CharacterVoiceSession : MonoBehaviour
    {
        public bool IsActive { get; private set; }
        public bool DrivenByTypewriter { get; private set; }

        private VoiceProfile _profile;
        private string _line = string.Empty;
        private string _visible = string.Empty;
        private int _playedUntil;
        private Coroutine _routine;

        public void Begin(GameObject speaker, string line, VoiceProfile profile, bool drivenByTypewriter)
        {
            _ = speaker;
            _profile = profile ?? VoiceProfile.Default();
            _line = line ?? string.Empty;
            _visible = string.Empty;
            _playedUntil = 0;
            DrivenByTypewriter = drivenByTypewriter;
            IsActive = true;

            if (_routine != null)
                StopCoroutine(_routine);

            if (!DrivenByTypewriter)
                _routine = StartCoroutine(AutoBlipRoutine());
        }

        public void SetVisibleText(string visible)
        {
            DrivenByTypewriter = true;
            if (_routine != null)
            {
                StopCoroutine(_routine);
                _routine = null;
            }

            _visible = visible ?? string.Empty;
            if (_visible.Length > _line.Length)
                _line = _visible;
            PlayThrough(_visible.Length);
            if (_line.Length > 0 && _visible.Length >= _line.Length && !HasPendingLetters())
                IsActive = false;
        }

        public void StopSpeaking()
        {
            if (_routine != null)
            {
                StopCoroutine(_routine);
                _routine = null;
            }

            IsActive = false;
            DrivenByTypewriter = false;
            _playedUntil = 0;
            _visible = string.Empty;
        }

        private void OnDisable()
        {
            StopSpeaking();
        }

        private IEnumerator AutoBlipRoutine()
        {
            float charsPerSecond = 28f * Mathf.Max(0.5f, _profile.Speed);
            float delay = 1f / charsPerSecond;
            int i = 0;
            while (i < _line.Length)
            {
                char c = _line[i];
                i++;
                PlayLetter(c, i);
                if (SyllableBank.IsPause(c))
                    yield return new WaitForSeconds(0.11f / Mathf.Max(0.5f, _profile.Speed));
                else if (c == ' ')
                    yield return new WaitForSeconds(delay * 0.65f);
                else if (SyllableBank.IsSpeakable(c) && ((i % Mathf.Max(1, _profile.SyllablesPerBlip)) == 0))
                    yield return new WaitForSeconds(delay * _profile.SyllablesPerBlip);
                else if (!SyllableBank.IsSpeakable(c))
                    yield return null;
            }

            IsActive = false;
            _routine = null;
        }

        private void PlayThrough(int visibleLength)
        {
            int end = Mathf.Min(visibleLength, _line.Length > 0 ? _line.Length : visibleLength);
            string source = _line.Length > 0 ? _line : _visible;
            for (int i = _playedUntil; i < end && i < source.Length; i++)
                PlayLetter(source[i], i + 1);
            _playedUntil = end;
        }

        private void PlayLetter(char c, int index)
        {
            if (!SyllableBank.IsSpeakable(c))
                return;
            if (_profile.SyllablesPerBlip > 1 && (index % _profile.SyllablesPerBlip) != 0 && index != 1)
                return;
            CharacterVoice.PlayBlip(gameObject, _profile, c, index);
        }

        private bool HasPendingLetters()
        {
            return _playedUntil < _visible.Length;
        }
    }
}
