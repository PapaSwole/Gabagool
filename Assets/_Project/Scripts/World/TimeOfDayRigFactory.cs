using Unity.Netcode;
using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Builds the TimeOfDay GameObject used by the editor scene builder and the
    /// runtime installer. NetworkObject is required for the server-owned clock.
    /// </summary>
    public static class TimeOfDayRigFactory
    {
        public const string RigName = "TimeOfDay";

        public static GameObject CreateRigGameObject()
        {
            var go = new GameObject(RigName);
            go.AddComponent<NetworkObject>();
            go.AddComponent<TimeOfDayManager>();
            go.AddComponent<DayNightLightingController>();
            go.AddComponent<StreetLightPlacer>();
            go.AddComponent<NeonSignDresser>();
            go.AddComponent<VegasNightVolume>();
            go.AddComponent<TimeOfDayHud>();
            return go;
        }

        public static TimeOfDayManager FindExisting()
        {
            TimeOfDayManager[] found = Object.FindObjectsByType<TimeOfDayManager>(FindObjectsSortMode.None);
            return found.Length > 0 ? found[0] : null;
        }
    }
}
