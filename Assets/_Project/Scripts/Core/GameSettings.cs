using System;
using Unity.Collections;
using UnityEngine;

namespace Gabagool.Core
{
    /// <summary>
    /// Persistent player-facing settings. Volumes are AudioMixer-free so a later
    /// audio system can read <see cref="MasterVolume"/>, <see cref="MusicVolume"/>,
    /// and <see cref="SfxVolume"/> (or the matching PlayerPrefs keys) directly.
    /// </summary>
    public static class GameSettings
    {
        public const string PrefMasterVolume = "Gabagool.MasterVolume";
        public const string PrefMusicVolume = "Gabagool.MusicVolume";
        public const string PrefSfxVolume = "Gabagool.SfxVolume";
        public const string PrefMouseSensitivity = "Gabagool.MouseSensitivity";
        public const string PrefInvertY = "Gabagool.InvertY";
        public const string PrefDisplayName = "Gabagool.DisplayName";
        public const string PrefResolutionWidth = "Gabagool.ResolutionWidth";
        public const string PrefResolutionHeight = "Gabagool.ResolutionHeight";
        public const string PrefFullScreenMode = "Gabagool.FullScreenMode";
        public const string PrefUseVegasCity = "Gabagool.UseVegasCity";

        public const float DefaultMouseSensitivity = 0.18f;
        public const float MinMouseSensitivity = 0.04f;
        public const float MaxMouseSensitivity = 0.60f;
        public const int MaxDisplayNameChars = 16;

        public static event Action Changed;

        public static float MasterVolume { get; private set; } = 1f;
        public static float MusicVolume { get; private set; } = 0.8f;
        public static float SfxVolume { get; private set; } = 1f;
        public static float MouseSensitivity { get; private set; } = DefaultMouseSensitivity;
        public static bool InvertY { get; private set; }
        public static string DisplayName { get; private set; } = "Boss";
        public static int ResolutionWidth { get; private set; }
        public static int ResolutionHeight { get; private set; }
        public static FullScreenMode FullScreenMode { get; private set; } = FullScreenMode.FullScreenWindow;
        public static bool UseVegasCity { get; private set; } = true;

        private static bool _loaded;

        public static void Load()
        {
            MasterVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefMasterVolume, 1f));
            MusicVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefMusicVolume, 0.8f));
            SfxVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefSfxVolume, 1f));
            MouseSensitivity = Mathf.Clamp(
                PlayerPrefs.GetFloat(PrefMouseSensitivity, DefaultMouseSensitivity),
                MinMouseSensitivity,
                MaxMouseSensitivity);
            InvertY = PlayerPrefs.GetInt(PrefInvertY, 0) == 1;
            DisplayName = SanitizeDisplayName(PlayerPrefs.GetString(PrefDisplayName, "Boss"));

            ResolutionWidth = PlayerPrefs.GetInt(PrefResolutionWidth, Screen.width);
            ResolutionHeight = PlayerPrefs.GetInt(PrefResolutionHeight, Screen.height);
            int storedMode = PlayerPrefs.GetInt(PrefFullScreenMode, (int)FullScreenMode.FullScreenWindow);
            FullScreenMode = Enum.IsDefined(typeof(FullScreenMode), storedMode)
                ? (FullScreenMode)storedMode
                : FullScreenMode.FullScreenWindow;
            UseVegasCity = PlayerPrefs.GetInt(PrefUseVegasCity, 1) == 1;

            _loaded = true;
        }

        public static void EnsureLoaded()
        {
            if (!_loaded)
                Load();
        }

        public static void ApplyDisplayAndAudio()
        {
            EnsureLoaded();
            ApplyAudio();
            ApplyDisplay();
        }

        public static void ApplyAudio()
        {
            EnsureLoaded();
            AudioListener.volume = MasterVolume;
        }

        public static void ApplyDisplay()
        {
            EnsureLoaded();
            int width = ResolutionWidth > 0 ? ResolutionWidth : Screen.width;
            int height = ResolutionHeight > 0 ? ResolutionHeight : Screen.height;
            Screen.SetResolution(width, height, FullScreenMode);
        }

        public static void SetMasterVolume(float value)
        {
            MasterVolume = Mathf.Clamp01(value);
            PlayerPrefs.SetFloat(PrefMasterVolume, MasterVolume);
            ApplyAudio();
            NotifyChanged();
        }

        public static void SetMusicVolume(float value)
        {
            MusicVolume = Mathf.Clamp01(value);
            PlayerPrefs.SetFloat(PrefMusicVolume, MusicVolume);
            NotifyChanged();
        }

        public static void SetSfxVolume(float value)
        {
            SfxVolume = Mathf.Clamp01(value);
            PlayerPrefs.SetFloat(PrefSfxVolume, SfxVolume);
            NotifyChanged();
        }

        public static void SetMouseSensitivity(float value)
        {
            MouseSensitivity = Mathf.Clamp(value, MinMouseSensitivity, MaxMouseSensitivity);
            PlayerPrefs.SetFloat(PrefMouseSensitivity, MouseSensitivity);
            NotifyChanged();
        }

        public static void SetInvertY(bool invert)
        {
            InvertY = invert;
            PlayerPrefs.SetInt(PrefInvertY, invert ? 1 : 0);
            NotifyChanged();
        }

        public static void SetDisplayName(string name)
        {
            DisplayName = SanitizeDisplayName(name);
            PlayerPrefs.SetString(PrefDisplayName, DisplayName);
            NotifyChanged();
        }

        public static void SetUseVegasCity(bool useCity)
        {
            UseVegasCity = useCity;
            PlayerPrefs.SetInt(PrefUseVegasCity, useCity ? 1 : 0);
            NotifyChanged();
        }

        public static void SetResolution(int width, int height, FullScreenMode mode)
        {
            ResolutionWidth = Mathf.Max(640, width);
            ResolutionHeight = Mathf.Max(480, height);
            FullScreenMode = mode;
            PlayerPrefs.SetInt(PrefResolutionWidth, ResolutionWidth);
            PlayerPrefs.SetInt(PrefResolutionHeight, ResolutionHeight);
            PlayerPrefs.SetInt(PrefFullScreenMode, (int)FullScreenMode);
            ApplyDisplay();
            NotifyChanged();
        }

        public static void Save()
        {
            PlayerPrefs.Save();
        }

        public static string SanitizeDisplayName(string name)
        {
            if (string.IsNullOrWhiteSpace(name))
                return "Boss";

            char[] buffer = name.Trim().ToCharArray();
            int write = 0;
            for (int i = 0; i < buffer.Length && write < MaxDisplayNameChars; i++)
            {
                char c = buffer[i];
                if (char.IsControl(c))
                    continue;
                buffer[write++] = c;
            }

            if (write == 0)
                return "Boss";

            return new string(buffer, 0, write);
        }

        public static FixedString32Bytes ToFixedDisplayName(string name = null)
        {
            string sanitized = SanitizeDisplayName(name ?? DisplayName);
            var fixedName = new FixedString32Bytes();
            while (sanitized.Length > 0 && System.Text.Encoding.UTF8.GetByteCount(sanitized) > FixedString32Bytes.UTF8MaxLengthInBytes)
                sanitized = sanitized.Substring(0, sanitized.Length - 1);

            if (string.IsNullOrEmpty(sanitized))
                sanitized = "Boss";

            fixedName.CopyFromTruncated(sanitized);
            return fixedName;
        }

        public static string FormatDisplayName(FixedString32Bytes networkedName, ulong clientId)
        {
            string value = networkedName.ToString();
            if (string.IsNullOrWhiteSpace(value))
                return "Player " + clientId;
            return value;
        }

        private static void NotifyChanged()
        {
            Save();
            Changed?.Invoke();
        }
    }
}
