using System;
using UnityEngine;

namespace Gabagool.Core
{
    public enum TransportMode
    {
        UnityTransport = 0,
        Steam = 1
    }

    public static class GameConfig
    {
        // Single config place for Steam App ID.
        // 480 is Valve's free Spacewar test App ID. Swap to your real Steam Direct App ID before release
        // and update steam_appid.txt at the project root to match.
        public const uint SteamAppId = 480u;

        public const int MaxPlayers = 4;
        public const ushort DefaultPort = 7777;
        public const string DefaultAddress = "127.0.0.1";

        // Economy settings (server-authoritative)
        public const int StartingCash = 10000;
        public const float IncomeTickIntervalSeconds = 5f;
        public const float BusinessInteractRange = 2.2f;

        public static readonly Color[] CompanyColors =
        {
            new Color(0.95f, 0.76f, 0.18f), // 0: Vegas Gold
            new Color(0.18f, 0.78f, 0.92f), // 1: Neon Cyan
            new Color(0.92f, 0.28f, 0.32f), // 2: Strip Crimson
            new Color(0.24f, 0.84f, 0.48f)  // 3: Emerald Felt
        };

        public static readonly string[] CompanyNames =
        {
            "Company 0 (Gold)",
            "Company 1 (Cyan)",
            "Company 2 (Crimson)",
            "Company 3 (Emerald)"
        };

        /// <summary>
        /// Optional lookup so later systems (rival tycoons) can label company ids
        /// outside the 0-3 player range without rewriting callers.
        /// </summary>
        public static Func<int, string> ExtraCompanyNameLookup;
        public static Func<int, Color?> ExtraCompanyColorLookup;

        public static Color GetCompanyColor(int companyId)
        {
            if (ExtraCompanyColorLookup != null)
            {
                Color? extra = ExtraCompanyColorLookup(companyId);
                if (extra.HasValue)
                    return extra.Value;
            }

            int idx = Mathf.Abs(companyId) % CompanyColors.Length;
            return CompanyColors[idx];
        }

        public static string GetCompanyName(int companyId)
        {
            if (ExtraCompanyNameLookup != null)
            {
                string extra = ExtraCompanyNameLookup(companyId);
                if (!string.IsNullOrEmpty(extra))
                    return extra;
            }

            int idx = Mathf.Abs(companyId) % CompanyNames.Length;
            return CompanyNames[idx];
        }
    }
}
