using System;
using UnityEngine;

namespace Gabagool.Performance
{
    /// <summary>
    /// Display pacing only: VSync and frame rate cap. Does not touch any visual quality setting.
    /// Saved to PlayerPrefs and applied live. Until the player picks a value, the game keeps its existing defaults.
    /// Also mutes the game when launched with -mute (used by automated tests).
    /// </summary>
    public static class DisplayOptions
    {
        public const string VSyncKey = "Gabagool.Display.VSync";
        public const string FrameCapKey = "Gabagool.Display.FrameCap";
        public static readonly int[] FrameCaps = { 30, 60, 120, 144, 0 };

        public static bool Muted { get; private set; }
        public static event Action Changed;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Boot()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-mute", StringComparison.OrdinalIgnoreCase) ||
                    string.Equals(args[i], "-perfprobe", StringComparison.OrdinalIgnoreCase))
                {
                    Muted = true;
                }
            }

            if (Muted)
                AudioListener.volume = 0f;

            Apply();
            Application.onBeforeRender += KeepMute;
        }

        private static void KeepMute()
        {
            if (Muted && AudioListener.volume != 0f)
                AudioListener.volume = 0f;
        }

        public static bool HasVSync => PlayerPrefs.HasKey(VSyncKey);
        public static bool HasFrameCap => PlayerPrefs.HasKey(FrameCapKey);

        public static int VSync => PlayerPrefs.GetInt(VSyncKey, QualitySettings.vSyncCount > 0 ? 1 : 0);
        public static int FrameCap => PlayerPrefs.GetInt(FrameCapKey, Application.targetFrameRate > 0 ? Application.targetFrameRate : 0);

        public static void SetVSync(bool on)
        {
            PlayerPrefs.SetInt(VSyncKey, on ? 1 : 0);
            PlayerPrefs.Save();
            Apply();
        }

        public static void SetFrameCap(int cap)
        {
            PlayerPrefs.SetInt(FrameCapKey, Mathf.Max(0, cap));
            PlayerPrefs.Save();
            Apply();
        }

        public static void Apply()
        {
            if (HasVSync)
                QualitySettings.vSyncCount = PlayerPrefs.GetInt(VSyncKey, 0) > 0 ? 1 : 0;
            if (HasFrameCap)
            {
                int cap = PlayerPrefs.GetInt(FrameCapKey, 0);
                Application.targetFrameRate = cap <= 0 ? -1 : cap;
            }
            Changed?.Invoke();
        }
    }

    /// <summary>Re-applies the player's VSync / frame cap after other systems change them.</summary>
    public class DisplayOptionsKeeper : MonoBehaviour
    {
        private float _next;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            var go = new GameObject("DisplayOptionsKeeper");
            DontDestroyOnLoad(go);
            go.AddComponent<DisplayOptionsKeeper>();
        }

        private void LateUpdate()
        {
            if (DisplayOptions.Muted && AudioListener.volume != 0f)
                AudioListener.volume = 0f;

            if (Time.unscaledTime < _next)
                return;
            _next = Time.unscaledTime + 1f;

            if (DisplayOptions.HasVSync)
            {
                int want = PlayerPrefs.GetInt(DisplayOptions.VSyncKey, 0) > 0 ? 1 : 0;
                if (QualitySettings.vSyncCount != want)
                    QualitySettings.vSyncCount = want;
            }
            if (DisplayOptions.HasFrameCap)
            {
                int cap = PlayerPrefs.GetInt(DisplayOptions.FrameCapKey, 0);
                int want = cap <= 0 ? -1 : cap;
                if (Application.targetFrameRate != want)
                    Application.targetFrameRate = want;
            }
        }
    }
}
