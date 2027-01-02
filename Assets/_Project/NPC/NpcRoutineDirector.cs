using UnityEngine;
using Gabagool.City;
using Gabagool.NPC;
using Gabagool.World;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Low-frequency schedule driver. Only host/offline simulation moves walkers.
    /// Skips work when a city cell is unloaded.
    /// </summary>
    public sealed class NpcRoutineDirector : MonoBehaviour
    {
        private float _timer;
        private PedestrianSpawner _spawner;

        private void Update()
        {
            if (IsPureClient())
                return;

            _timer -= Time.deltaTime;
            if (_timer > 0f)
                return;

            float tick = 1.6f;
            NpcRoutineFile file = NpcDialogueCatalog.Routines;
            if (file != null && file.tickSeconds > 0.4f)
                tick = file.tickSeconds;
            _timer = tick;

            if (_spawner == null)
                _spawner = Object.FindAnyObjectByType<PedestrianSpawner>();
            if (_spawner == null)
                return;

            float hours = 18f;
            if (TimeOfDayManager.Instance != null)
                hours = TimeOfDayManager.Instance.TimeOfDayHours;

            var walkers = _spawner.Walkers;
            for (int i = 0; i < walkers.Count; i++)
            {
                PedestrianWalker walker = walkers[i];
                if (walker == null)
                    continue;
                if (!ShouldSimulate(walker.gameObject))
                    continue;
                if (walker.ConversationHold)
                    continue;

                NpcPersona persona = NpcPersonaCatalog.ForWalker(walker.WalkerId);
                NpcRoutineSlot slot = NpcDialogueCatalog.SlotFor(persona != null ? persona.Category : null, hours);
                ApplySlot(walker, slot);
            }
        }

        public static void SetConversationHold(byte walkerId, bool hold)
        {
            var walkers = Object.FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
            {
                if (walkers[i] != null && walkers[i].WalkerId == walkerId)
                    walkers[i].SetConversationHold(hold);
            }
        }

        private void ApplySlot(PedestrianWalker walker, NpcRoutineSlot slot)
        {
            if (slot == null || _spawner == null)
                return;

            string activity = slot.activity ?? "commute";
            if (activity == "home" || activity == "commute")
            {
                if (_spawner.TryGetSidewalkPoint(out Vector3 sidewalk, walker.transform.position, preferHidden: false))
                    walker.SetRoutineDestination(sidewalk, null, visit: false);
                return;
            }

            string buildingId = NpcDialogueCatalog.BuildingIdForHint(slot.buildingHint);
            if (!string.IsNullOrEmpty(buildingId) &&
                _spawner.TryGetVisitTargetForBuilding(buildingId, out Vector3 stand))
            {
                walker.SetRoutineDestination(stand, buildingId, visit: true);
                return;
            }

            if (_spawner.TryGetVisitTarget(out Vector3 anyStand, out string anyId, walker.transform.position))
                walker.SetRoutineDestination(anyStand, anyId, visit: true);
        }

        public static bool ShouldSimulate(GameObject go)
        {
            if (go == null)
                return false;

            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer == null || streamer.LoadedCellCount <= 0)
                return true;

            string sceneName = go.scene.name;
            if (string.IsNullOrEmpty(sceneName))
                return true;
            if (sceneName.IndexOf("Block01", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            if (sceneName.IndexOf("Vegas", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                sceneName.IndexOf("Cell", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return streamer.IsCellLoaded(sceneName) || streamer.IsSceneWanted(sceneName);

            return true;
        }

        private static bool IsPureClient()
        {
            var nm = Unity.Netcode.NetworkManager.Singleton;
            return nm != null && nm.IsListening && nm.IsClient && !nm.IsServer;
        }
    }
}
