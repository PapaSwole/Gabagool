using UnityEngine;
using UnityEngine.InputSystem;

namespace Gabagool.Save
{
    /// <summary>
    /// Temporary host debug bindings: F5 saves, F9 loads the most recent slot.
    /// </summary>
    public sealed class SaveDebugInput : MonoBehaviour
    {
        private void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard == null)
                return;

            var manager = SaveManager.Instance;
            if (manager == null)
                return;

            if (keyboard.f5Key.wasPressedThisFrame)
                manager.SaveQuicksave();

            if (keyboard.f9Key.wasPressedThisFrame)
                manager.LoadMostRecent();
        }
    }
}
