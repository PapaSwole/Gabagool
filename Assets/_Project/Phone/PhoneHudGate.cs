using UnityEngine;

namespace Gabagool.Phone
{
    /// <summary>
    /// Shared flags so existing HUD scripts can hide persistent panels once the phone is installed.
    /// F1 still reveals the legacy in-game overlay for debugging.
    /// </summary>
    public static class PhoneHudGate
    {
        public static bool Installed { get; private set; }
        public static bool HidePersistentHud { get; private set; }
        public static bool LegacyHudVisible { get; private set; }
        public static bool IsPhoneOpen { get; private set; }
        public static bool ShowGlanceStrip { get; set; } = true;

        public static bool ShouldDrawLegacyPersistentHud =>
            !HidePersistentHud || LegacyHudVisible;

        public static void MarkInstalled()
        {
            Installed = true;
            HidePersistentHud = true;
        }

        public static void SetPhoneOpen(bool open)
        {
            IsPhoneOpen = open;
        }

        public static void ToggleLegacyHud()
        {
            LegacyHudVisible = !LegacyHudVisible;
        }

        public static bool BlocksMouseLook => IsPhoneOpen;
    }
}
