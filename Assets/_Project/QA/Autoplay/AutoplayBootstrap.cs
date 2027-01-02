using System;
using UnityEngine;

namespace Gabagool.QA
{
    /// <summary>
    /// Installs the autoplay runner only when the process was launched with -autoplay.
    /// Without that argument nothing is created and the game behaves normally.
    /// </summary>
    public static class AutoplayBootstrap
    {
        public const string EnableArg = "-autoplay";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (!HasArg(EnableArg))
                return;

            if (UnityEngine.Object.FindAnyObjectByType<AutoplayRunner>() != null)
                return;

            var go = new GameObject("GabagoolAutoplay");
            UnityEngine.Object.DontDestroyOnLoad(go);
            go.AddComponent<AutoplayRunner>();
            Debug.Log("[AUTOPLAY] INFO bootstrap installed (-autoplay present)");
        }

        public static bool HasArg(string name)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        public static string GetArg(string name, string fallback)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase) &&
                    !args[i + 1].StartsWith("-", StringComparison.Ordinal))
                    return args[i + 1];
            }
            return fallback;
        }

        public static float GetFloatArg(string name, float fallback)
        {
            string raw = GetArg(name, null);
            if (raw != null && float.TryParse(raw, System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out float value))
                return value;
            return fallback;
        }

        public static int GetIntArg(string name, int fallback)
        {
            string raw = GetArg(name, null);
            if (raw != null && int.TryParse(raw, out int value))
                return value;
            return fallback;
        }
    }
}
