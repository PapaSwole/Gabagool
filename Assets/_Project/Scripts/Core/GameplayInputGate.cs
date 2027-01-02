using UnityEngine;
using Gabagool.Phone;

namespace Gabagool.Core
{
    /// <summary>
    /// Single gate that coordinates modal/panel focus so gameplay inputs (WASD, Jump,
    /// Camera toggle, Interact, Mouse look) never leak through open menus or the phone,
    /// and a single Escape press closes only the top panel.
    /// </summary>
    public static class GameplayInputGate
    {
        public static bool IsPauseMenuOpen { get; private set; }
        public static bool IsModalOpen { get; private set; }

        private static int _escapeConsumedFrame = -1;

        public static bool IsPhoneOpen => PhoneHudGate.IsPhoneOpen;

        public static bool BlocksGameplayInput =>
            IsPauseMenuOpen || IsModalOpen || IsPhoneOpen || Gabagool.Characters.CharacterCreatorScreen.IsOpen;

        public static bool BlocksMouseLook =>
            BlocksGameplayInput || PhoneHudGate.BlocksMouseLook;

        public static bool EscapeConsumedThisFrame =>
            _escapeConsumedFrame == Time.frameCount;

        public static void SetPauseMenuOpen(bool open)
        {
            IsPauseMenuOpen = open;
        }

        public static void SetModalOpen(bool open)
        {
            IsModalOpen = open;
        }

        public static void ConsumeEscapeThisFrame()
        {
            _escapeConsumedFrame = Time.frameCount;
        }

        public static void ResetAll()
        {
            IsPauseMenuOpen = false;
            IsModalOpen = false;
            _escapeConsumedFrame = -1;
        }
    }
}
