using UnityEngine;

namespace Gabagool.Core
{
    public enum TransportMode
    {
        UnityTransport = 0
    }

    public static class GameConfig
    {
        public const int MaxPlayers = 4;
        public const ushort DefaultPort = 7777;
        public const string DefaultAddress = "127.0.0.1";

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

        public static Color GetCompanyColor(int companyId)
        {
            int idx = Mathf.Abs(companyId) % CompanyColors.Length;
            return CompanyColors[idx];
        }

        public static string GetCompanyName(int companyId)
        {
            int idx = Mathf.Abs(companyId) % CompanyNames.Length;
            return CompanyNames[idx];
        }
    }
}
