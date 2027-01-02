using System;
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Per-player tutorial flags. Host save restore fills this; each client also
    /// writes PlayerPrefs so a finished local run stays finished.
    /// </summary>
    public static class IntroProgressStore
    {
        private static readonly HashSet<string> Completed = new HashSet<string>(StringComparer.Ordinal);
        private static readonly HashSet<string> Skipped = new HashSet<string>(StringComparer.Ordinal);
        private static bool _loadedFromSave;

        public static bool LoadedFromSave => _loadedFromSave;

        public static event Action Changed;

        public static void ResetSession()
        {
            Completed.Clear();
            Skipped.Clear();
            _loadedFromSave = false;
            Changed?.Invoke();
        }

        public static bool IsComplete(string playerKey, string companyKey)
        {
            _ = companyKey;
            if (Contains(Completed, playerKey) || Contains(Skipped, playerKey))
                return true;
            if (ReadPref(playerKey))
                return true;
            return false;
        }

        public static void MarkComplete(string playerKey, string companyKey, bool skipped)
        {
            _ = companyKey;
            Add(playerKey, skipped);
            WritePref(playerKey, skipped);
            Changed?.Invoke();
        }

        public static IntroProgressDto Capture()
        {
            var dto = new IntroProgressDto();
            dto.completedPlayerKeys = ToArray(Completed);
            dto.skippedPlayerKeys = ToArray(Skipped);
            return dto;
        }

        public static void Restore(IntroProgressDto dto)
        {
            Completed.Clear();
            Skipped.Clear();
            _loadedFromSave = true;
            if (dto != null)
            {
                AddRange(Completed, dto.completedPlayerKeys);
                AddRange(Skipped, dto.skippedPlayerKeys);
            }

            Changed?.Invoke();
        }

        private static void Add(string key, bool skipped)
        {
            if (string.IsNullOrEmpty(key))
                return;
            Completed.Add(key);
            if (skipped)
                Skipped.Add(key);
        }

        private static bool Contains(HashSet<string> set, string key)
        {
            return !string.IsNullOrEmpty(key) && set.Contains(key);
        }

        private static bool ReadPref(string key)
        {
            if (string.IsNullOrEmpty(key))
                return false;
            return PlayerPrefs.GetInt(IntroTutorialIds.PrefPrefix + key, 0) == 1;
        }

        private static void WritePref(string key, bool skipped)
        {
            if (string.IsNullOrEmpty(key))
                return;
            PlayerPrefs.SetInt(IntroTutorialIds.PrefPrefix + key, 1);
            PlayerPrefs.SetInt(IntroTutorialIds.PrefPrefix + key + ".skipped", skipped ? 1 : 0);
            PlayerPrefs.Save();
        }

        private static void AddRange(HashSet<string> set, string[] keys)
        {
            if (keys == null)
                return;
            for (int i = 0; i < keys.Length; i++)
            {
                if (!string.IsNullOrEmpty(keys[i]))
                    set.Add(keys[i]);
            }
        }

        private static string[] ToArray(HashSet<string> set)
        {
            var list = new string[set.Count];
            set.CopyTo(list);
            return list;
        }
    }

    [Serializable]
    public class IntroProgressDto
    {
        public string[] completedPlayerKeys;
        public string[] skippedPlayerKeys;
    }
}
