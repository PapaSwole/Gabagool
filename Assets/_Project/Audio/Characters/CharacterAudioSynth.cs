using UnityEngine;

namespace Gabagool.Audio
{
    /// <summary>
    /// Runtime PCM helpers. All character blips and footsteps are synthesized so
    /// the folder stays self-contained and CC0-equivalent (original waveforms).
    /// </summary>
    public static class CharacterAudioSynth
    {
        public const int SampleRate = 22050;

        public static AudioClip CreateClip(string name, float[] samples)
        {
            if (samples == null || samples.Length == 0)
                samples = new float[] { 0f };

            AudioClip clip = AudioClip.Create(name, samples.Length, 1, SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        public static float[] AllocSeconds(float seconds)
        {
            int count = Mathf.Max(16, Mathf.RoundToInt(SampleRate * Mathf.Max(0.01f, seconds)));
            return new float[count];
        }

        public static void Normalize(float[] samples, float peak)
        {
            float max = 0.0001f;
            for (int i = 0; i < samples.Length; i++)
            {
                float a = samples[i] < 0f ? -samples[i] : samples[i];
                if (a > max) max = a;
            }

            float gain = peak / max;
            for (int i = 0; i < samples.Length; i++)
                samples[i] = Mathf.Clamp(samples[i] * gain, -1f, 1f);
        }

        public static float Envelope(int i, int length, float attack, float release)
        {
            float t = length <= 1 ? 1f : i / (float)(length - 1);
            float a = attack <= 0f ? 1f : Mathf.Clamp01(t / attack);
            float r = release <= 0f ? 1f : Mathf.Clamp01((1f - t) / release);
            return a * r;
        }

        public static float NextNoise(ref uint state)
        {
            state = state * 1664525u + 1013904223u;
            return ((state >> 9) / 8388607f) * 2f - 1f;
        }

        public static float OnePoleLowpass(float input, ref float z, float cutoffHz)
        {
            float x = Mathf.Exp(-2f * Mathf.PI * cutoffHz / SampleRate);
            z = input * (1f - x) + z * x;
            return z;
        }
    }

    /// <summary>
    /// Tiny Animal Crossing / Sims-style syllable set. Each character maps onto a
    /// cached vowel or consonant blip that is later pitched by the voice profile.
    /// </summary>
    public static class SyllableBank
    {
        public const int TimbreBuckets = 4;
        public const int SyllableCount = 12;

        private static AudioClip[,,] _clips;
        private static bool _ready;

        public static void EnsureReady()
        {
            if (_ready)
                return;

            _clips = new AudioClip[TimbreBuckets, 3, SyllableCount];
            for (int timbre = 0; timbre < TimbreBuckets; timbre++)
            {
                for (int nasal = 0; nasal < 3; nasal++)
                {
                    for (int syllable = 0; syllable < SyllableCount; syllable++)
                        _clips[timbre, nasal, syllable] = BuildSyllable(timbre, nasal, syllable);
                }
            }

            _ready = true;
        }

        public static AudioClip Pick(char c, VoiceProfile profile, int salt)
        {
            EnsureReady();
            int timbre = Mathf.Clamp(Mathf.RoundToInt((profile != null ? profile.Timbre : 0.5f) * (TimbreBuckets - 1)), 0, TimbreBuckets - 1);
            int nasal = Mathf.Clamp(Mathf.RoundToInt((profile != null ? profile.Nasal : 0.2f) * 2f), 0, 2);
            int syllable = SyllableIndex(c, salt);
            return _clips[timbre, nasal, syllable];
        }

        public static bool IsSpeakable(char c)
        {
            return char.IsLetterOrDigit(c);
        }

        public static bool IsPause(char c)
        {
            return c == '.' || c == '!' || c == '?' || c == ',' || c == ';' || c == ':' || c == '—' || c == '-';
        }

        private static int SyllableIndex(char c, int salt)
        {
            char lower = char.ToLowerInvariant(c);
            switch (lower)
            {
                case 'a': return 0;
                case 'e': return 1;
                case 'i':
                case 'y': return 2;
                case 'o': return 3;
                case 'u':
                case 'w': return 4;
                case 'm':
                case 'n': return 5;
                case 'l':
                case 'r': return 6;
                case 's':
                case 'z':
                case 'f':
                case 'v': return 7;
                case 't':
                case 'd': return 8;
                case 'k':
                case 'g':
                case 'c':
                case 'q':
                case 'x': return 9;
                case 'p':
                case 'b': return 10;
                default:
                    int hash = CharacterHash(lower, salt);
                    return hash % SyllableCount;
            }
        }

        private static int CharacterHash(char c, int salt)
        {
            unchecked
            {
                int hash = c * 31 + salt * 17;
                hash ^= hash >> 5;
                return hash & 0x7FFFFFFF;
            }
        }

        private static AudioClip BuildSyllable(int timbre, int nasal, int syllable)
        {
            float brightness = 0.35f + timbre * 0.18f;
            float nasalAmt = nasal * 0.22f;
            float duration = syllable <= 4 ? 0.072f : 0.048f;
            float[] samples = CharacterAudioSynth.AllocSeconds(duration);
            uint noise = (uint)(0xA341316Cu + timbre * 97 + nasal * 13 + syllable * 31);

            float f0 = 210f + timbre * 18f;
            float f1;
            float f2;
            Formants(syllable, out f1, out f2);
            f1 *= 1f + brightness * 0.08f;
            f2 *= 1f + brightness * 0.12f;

            bool consonant = syllable >= 5;
            float lp = 0f;
            for (int i = 0; i < samples.Length; i++)
            {
                float t = i / (float)CharacterAudioSynth.SampleRate;
                float env = CharacterAudioSynth.Envelope(i, samples.Length, consonant ? 0.08f : 0.12f, 0.42f);
                float vibrato = 1f + 0.012f * Mathf.Sin(2f * Mathf.PI * 6.5f * t);
                float tone =
                    Mathf.Sin(2f * Mathf.PI * f0 * vibrato * t) * 0.55f +
                    Mathf.Sin(2f * Mathf.PI * f1 * t) * 0.32f +
                    Mathf.Sin(2f * Mathf.PI * f2 * t) * (0.18f + brightness * 0.12f) +
                    Mathf.Sin(2f * Mathf.PI * (f1 * 0.5f) * t) * nasalAmt;

                if (consonant)
                {
                    float n = CharacterAudioSynth.NextNoise(ref noise);
                    float cutoff = syllable >= 7 ? 2800f + brightness * 1800f : 900f + brightness * 400f;
                    n = CharacterAudioSynth.OnePoleLowpass(n, ref lp, cutoff);
                    float click = syllable >= 8 ? Mathf.Exp(-t * 90f) * n * 0.9f : n * 0.35f;
                    tone = tone * 0.35f + click;
                }

                samples[i] = tone * env;
            }

            CharacterAudioSynth.Normalize(samples, 0.72f);
            return CharacterAudioSynth.CreateClip("voice_" + timbre + "_" + nasal + "_" + syllable, samples);
        }

        private static void Formants(int syllable, out float f1, out float f2)
        {
            switch (syllable)
            {
                case 0: f1 = 730f; f2 = 1090f; break; // a
                case 1: f1 = 530f; f2 = 1840f; break; // e
                case 2: f1 = 270f; f2 = 2290f; break; // i
                case 3: f1 = 570f; f2 = 840f; break;  // o
                case 4: f1 = 300f; f2 = 870f; break;  // u
                case 5: f1 = 280f; f2 = 1100f; break; // nasal
                case 6: f1 = 400f; f2 = 1200f; break; // liquid
                default: f1 = 500f; f2 = 1600f; break;
            }
        }
    }
}
