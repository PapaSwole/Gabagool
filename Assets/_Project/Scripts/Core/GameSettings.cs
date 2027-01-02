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
        // Set to 1 only when the player picks a resolution or window mode in a settings menu.
        public const string PrefResolutionChosen = "Gabagool.ResolutionChosen";
        public const int MinReadableWidth = 1280;

        public const float DefaultMouseSensitivity = 0.18f;
        public const float MinMouseSensitivity = 0.04f;
        public const float MaxMouseSensitivity = 0.60f;
        public const int MaxDisplayNameChars = 16;

        public static event Action Changed;

        public const float DefaultMasterVolume = 0.15f;
        public const float DefaultMusicVolume = 0.10f;
        public const float DefaultSfxVolume = 0.20f;
        private const string PrefQuietVolumeMigration = "Gabagool.QuietVolumeDefaults.v1";

        public static float MasterVolume { get; private set; } = DefaultMasterVolume;
        public static float MusicVolume { get; private set; } = DefaultMusicVolume;
        public static float SfxVolume { get; private set; } = DefaultSfxVolume;

        public static bool LaunchMuted
        {
            get
            {
                foreach (string arg in Environment.GetCommandLineArgs())
                    if (string.Equals(arg, "-mute", StringComparison.OrdinalIgnoreCase))
                        return true;
                return false;
            }
        }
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
            if (PlayerPrefs.GetInt(PrefQuietVolumeMigration, 0) == 0)
            {
                PlayerPrefs.SetFloat(PrefMasterVolume, DefaultMasterVolume);
                PlayerPrefs.SetFloat(PrefMusicVolume, DefaultMusicVolume);
                PlayerPrefs.SetFloat(PrefSfxVolume, DefaultSfxVolume);
                PlayerPrefs.SetFloat("vol_master", 1f);
                PlayerPrefs.SetFloat("vol_music", DefaultMusicVolume);
                PlayerPrefs.SetFloat("vol_sfx", DefaultSfxVolume);
                PlayerPrefs.DeleteKey("vol_ambience");
                PlayerPrefs.DeleteKey("vol_ui");
                PlayerPrefs.SetInt(PrefQuietVolumeMigration, 1);
                PlayerPrefs.Save();
            }
            MasterVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefMasterVolume, DefaultMasterVolume));
            MusicVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefMusicVolume, DefaultMusicVolume));
            SfxVolume = Mathf.Clamp01(PlayerPrefs.GetFloat(PrefSfxVolume, DefaultSfxVolume));
            MouseSensitivity = Mathf.Clamp(
                PlayerPrefs.GetFloat(PrefMouseSensitivity, DefaultMouseSensitivity),
                MinMouseSensitivity,
                MaxMouseSensitivity);
            InvertY = PlayerPrefs.GetInt(PrefInvertY, 0) == 1;
            DisplayName = SanitizeDisplayName(PlayerPrefs.GetString(PrefDisplayName, "Boss"));

            // Only a resolution the player chose in settings counts. Unity's own Screenmanager
            // values and older saved values are ignored unless they came from the settings menu.
            bool chosen = PlayerPrefs.GetInt(PrefResolutionChosen, 0) == 1 && PlayerPrefs.HasKey(PrefResolutionWidth);
            ResolutionWidth = chosen ? PlayerPrefs.GetInt(PrefResolutionWidth, 0) : 0;
            ResolutionHeight = chosen ? PlayerPrefs.GetInt(PrefResolutionHeight, 0) : 0;
            int storedMode = chosen
                ? PlayerPrefs.GetInt(PrefFullScreenMode, (int)FullScreenMode.FullScreenWindow)
                : (int)FullScreenMode.FullScreenWindow;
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
            AudioListener.volume = LaunchMuted ? 0f : MasterVolume;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSplashScreen)]
        private static void ApplyAudioBeforeStartup()
        {
            Load();
            ApplyAudio();
        }

        public static bool HasCommandLineScreenSize()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-screen-width", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(args[i], "-screen-height", StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        public static bool IsTooSmallResolution(int width, int height)
        {
            if (width < MinReadableWidth)
                return true;
            if (width == 640 && height == 360)
                return true;
            if (width == 1024 && height == 768)
                return true;
            return false;
        }

        public static bool HasCliFlag(string[] args, string flag)
        {
            if (args == null || string.IsNullOrEmpty(flag)) return false;
            for (int i = 0; i < args.Length; i++)
                if (string.Equals(args[i], flag, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        public static void ApplyDisplay()
        {
            // Command-line sizes and automated test runs win and are never saved as the player's choice.
            string[] cliArgs = Environment.GetCommandLineArgs();
            if (HasCliFlag(cliArgs, "-screen-fullscreen") || HasCliFlag(cliArgs, "-screen-width") || HasCliFlag(cliArgs, "-screen-height") || HasCliFlag(cliArgs, "-playtest") || HasCliFlag(cliArgs, "-autoplay") || HasCliFlag(cliArgs, "-pelicantest"))
                return;
            if (HasCliFlag(cliArgs, "-audiocheck"))
            {
                Screen.SetResolution(640, 360, FullScreenMode.Windowed);
                return;
            }

            EnsureLoaded();

            bool chosen = PlayerPrefs.GetInt(PrefResolutionChosen, 0) == 1 && ResolutionWidth > 0 && ResolutionHeight > 0;
            if (chosen && !IsTooSmallResolution(ResolutionWidth, ResolutionHeight))
            {
                Screen.SetResolution(ResolutionWidth, ResolutionHeight, FullScreenMode);
                return;
            }

            // No usable player choice: if the window Unity restored is tiny (for example 640x360
            // left by a minimized test run) or nothing was chosen, use the monitor's native size.
            Resolution native = Screen.currentResolution;
            if (!chosen || IsTooSmallResolution(Screen.width, Screen.height) || IsTooSmallResolution(ResolutionWidth, ResolutionHeight))
            {
                if (native.width > 0 && native.height > 0)
                {
                    Screen.SetResolution(native.width, native.height, FullScreenMode.FullScreenWindow);
                    Debug.Log("[Gabagool] Display set to native " + native.width + "x" + native.height + " borderless (no saved player resolution).");
                }
            }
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
            PlayerPrefs.SetInt(PrefResolutionChosen, 1);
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
