using UnityEngine;

namespace Gabagool.Audio
{
    /// <summary>
    /// PlayerPrefs keys written by the settings menu and read by <see cref="AudioManager"/>.
    /// Values are linear loudness in the 0–1 range. Missing keys use the defaults below.
    /// Extra keys <see cref="Ambience"/> and <see cref="Ui"/> are optional; if they are
    /// absent, ambience follows music and UI follows SFX so a 3-slider menu still works.
    /// </summary>
    public static class AudioVolumeKeys
    {
        public const string Master = "vol_master";
        public const string Music = "vol_music";
        public const string Sfx = "vol_sfx";
        public const string Ambience = "vol_ambience";
        public const string Ui = "vol_ui";

        public const float DefaultMaster = 1f; // GameSettings applies master volume through AudioListener.
        public const float DefaultMusic = 0.10f;
        public const float DefaultSfx = 0.20f;
        public const float DefaultAmbience = 0.20f;
        public const float DefaultUi = 0.20f;

        public static float Read(string key, float fallback)
        {
            if (!PlayerPrefs.HasKey(key))
                return Mathf.Clamp01(fallback);

            float value = PlayerPrefs.GetFloat(key, fallback);
            // Tolerate a 0–100 slider that wrote an un-normalized value.
            if (value > 1f && value <= 100f)
                value *= 0.01f;
            return Mathf.Clamp01(value);
        }
    }
}
