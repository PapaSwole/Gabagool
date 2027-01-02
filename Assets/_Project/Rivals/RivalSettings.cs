using System;
using UnityEngine;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Local PlayerPrefs for rival tycoons. The listen-server host's values drive
    /// the live session; clients still keep their own copy for the next host.
    /// </summary>
    public static class RivalSettings
    {
        public const string PrefEnabled = "Gabagool.Rivals.Enabled";
        public const string PrefDifficulty = "Gabagool.Rivals.Difficulty";

        public static event Action Changed;

        public static bool Enabled { get; private set; } = true;
        public static RivalDifficulty Difficulty { get; private set; } = RivalDifficulty.Normal;

        private static bool _loaded;

        public static void EnsureLoaded()
        {
            if (_loaded)
                return;
            Load();
        }

        public static void Load()
        {
            Enabled = PlayerPrefs.GetInt(PrefEnabled, 1) == 1;
            int stored = PlayerPrefs.GetInt(PrefDifficulty, (int)RivalDifficulty.Normal);
            Difficulty = Enum.IsDefined(typeof(RivalDifficulty), stored)
                ? (RivalDifficulty)stored
                : RivalDifficulty.Normal;
            _loaded = true;
        }

        public static void SetEnabled(bool enabled)
        {
            EnsureLoaded();
            Enabled = enabled;
            PlayerPrefs.SetInt(PrefEnabled, enabled ? 1 : 0);
            NotifyChanged();
        }

        public static void SetDifficulty(RivalDifficulty difficulty)
        {
            EnsureLoaded();
            Difficulty = difficulty;
            PlayerPrefs.SetInt(PrefDifficulty, (int)difficulty);
            NotifyChanged();
        }

        public static void CycleDifficulty(int delta)
        {
            EnsureLoaded();
            int next = ((int)Difficulty + delta) % 3;
            if (next < 0)
                next += 3;
            SetDifficulty((RivalDifficulty)next);
        }

        public static string DifficultyLabel(RivalDifficulty difficulty)
        {
            switch (difficulty)
            {
                case RivalDifficulty.Easy: return "Easy";
                case RivalDifficulty.Hard: return "Hard";
                default: return "Normal";
            }
        }

        public static float TickSeconds(RivalDifficulty difficulty)
        {
            switch (difficulty)
            {
                case RivalDifficulty.Easy: return 60f;
                case RivalDifficulty.Hard: return 30f;
                default: return 45f;
            }
        }

        public static int StartingCash(RivalDifficulty difficulty)
        {
            switch (difficulty)
            {
                case RivalDifficulty.Easy: return 7000;
                case RivalDifficulty.Hard: return 22000;
                default: return 14000;
            }
        }

        public static float BuyChanceScale(RivalDifficulty difficulty)
        {
            switch (difficulty)
            {
                case RivalDifficulty.Easy: return 0.55f;
                case RivalDifficulty.Hard: return 1.25f;
                default: return 1f;
            }
        }

        private static void NotifyChanged()
        {
            PlayerPrefs.Save();
            Changed?.Invoke();
        }
    }
}
