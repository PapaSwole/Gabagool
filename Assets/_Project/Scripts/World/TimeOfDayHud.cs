using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Minimal IMGUI clock in the top-right so the existing lobby HUD stays untouched.
    /// </summary>
    public class TimeOfDayHud : MonoBehaviour
    {
        private GUIStyle _boxStyle;
        private GUIStyle _clockStyle;
        private GUIStyle _metaStyle;

        private void OnGUI()
        {
            if (!Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud)
                return;

            TimeOfDayManager clock = TimeOfDayManager.Instance;
            if (clock == null) return;

            EnsureStyles();

            const float width = 168f;
            const float height = 62f;
            var rect = new Rect(Screen.width - width - 16f, 16f, width, height);
            GUILayout.BeginArea(rect, _boxStyle);
            GUILayout.Label(clock.FormatClock(), _clockStyle);
            string phase = clock.IsNight ? "Night" : (clock.IsDusk ? "Dusk" : "Day");
            GUILayout.Label($"Day {clock.DayIndex + 1}  ·  {phase}", _metaStyle);
            GUILayout.EndArea();
        }

        private void EnsureStyles()
        {
            if (_boxStyle != null) return;

            _boxStyle = new GUIStyle(GUI.skin.box)
            {
                padding = new RectOffset(10, 10, 6, 6)
            };
            _clockStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 20,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleRight,
                normal = { textColor = new Color(1f, 0.92f, 0.55f) }
            };
            _metaStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 12,
                alignment = TextAnchor.MiddleRight,
                normal = { textColor = Color.white }
            };
        }
    }
}
