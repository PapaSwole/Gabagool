using Unity.Netcode;
using UnityEngine;

namespace Gabagool.Save
{
    /// <summary>
    /// Tiny host-only IMGUI readout so F5/F9 can be verified without a dedicated save UI.
    /// </summary>
    public sealed class SaveDebugHud : MonoBehaviour
    {
        private GUIStyle _style;

        private void OnGUI()
        {
            if (!Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud)
                return;

            var manager = SaveManager.Instance;
            if (manager == null)
                return;

            var nm = NetworkManager.Singleton;
            bool inSession = nm != null && (nm.IsListening || nm.IsClient);
            if (!inSession && string.IsNullOrEmpty(manager.LastStatus))
                return;

            if (_style == null)
            {
                _style = new GUIStyle(GUI.skin.box)
                {
                    alignment = TextAnchor.UpperLeft,
                    fontSize = 12,
                    padding = new RectOffset(8, 8, 6, 6),
                    normal = { textColor = Color.white }
                };
            }

            var debug = manager.GetComponent<DebugTestSaveable>();
            string tick = debug != null ? debug.TickCount.ToString() : "-";
            string role = nm != null && nm.IsServer ? "HOST" : (nm != null && nm.IsClient ? "CLIENT" : "MENU");
            string text =
                $"SAVE [{role}]  F5 save  F9 load\n" +
                $"Autosave: {(manager.Config.autosaveEnabled ? manager.Config.autosaveIntervalMinutes.ToString("0.##") + " min" : "off")}\n" +
                $"Debug ticks: {tick}\n" +
                manager.LastStatus;

            GUI.Box(new Rect(16, Screen.height - 108, 460, 92), text, _style);
        }
    }
}
