using UnityEngine;

namespace Gabagool.Audio
{
    public enum VoiceGender
    {
        Neutral = 0,
        Male = 1,
        Female = 2
    }

    public enum VoiceAge
    {
        Young = 0,
        Adult = 1,
        Senior = 2
    }

    /// <summary>
    /// Per-character blip voice. Build with <see cref="VoiceProfileResolver"/> or
    /// fill fields directly. Pitch is an AudioSource multiplier around 1.0.
    /// </summary>
    [System.Serializable]
    public class VoiceProfile
    {
        public int Seed;
        public VoiceGender Gender = VoiceGender.Neutral;
        public VoiceAge Age = VoiceAge.Adult;
        public string ArchetypeId;
        public string Personality;
        public float Pitch = 1f;
        public float PitchVariance = 0.06f;
        public float Timbre = 0.5f;
        public float Nasal = 0.2f;
        public float Speed = 1f;
        public float Volume = 0.55f;
        public int SyllablesPerBlip = 2;

        public VoiceProfile Clone()
        {
            return (VoiceProfile)MemberwiseClone();
        }

        public static VoiceProfile Default()
        {
            return new VoiceProfile();
        }
    }
}
