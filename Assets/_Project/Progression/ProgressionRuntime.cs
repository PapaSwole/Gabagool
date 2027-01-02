using UnityEngine;

namespace Gabagool.Progression
{
    /// <summary>
    /// Cross-component notices so the HUD and save restore can run before the hub spawns.
    /// </summary>
    public static class ProgressionRuntime
    {
        public static event System.Action ProgressChanged;
        public static event System.Action Restored;

        private static ProgressionSaveRecord[] _queuedRestore;
        private static int _lastSeenLevelSerial = -1;
        private static int _lastSeenLevel = -1;

        public static void NotifyHubReady(ProgressionNetworkHub hub)
        {
            if (hub != null && _queuedRestore != null)
            {
                hub.RestoreSaveRecords(_queuedRestore);
                _queuedRestore = null;
            }

            NotifyProgressChanged();
        }

        public static void QueueRestore(ProgressionSaveRecord[] records)
        {
            _queuedRestore = records;
        }

        public static void NotifyProgressChanged()
        {
            ProgressChanged?.Invoke();
        }

        public static void NotifyRestored()
        {
            Restored?.Invoke();
            NotifyProgressChanged();
        }

        public static bool TryConsumeLevelUp(out int newLevel)
        {
            newLevel = ProgressionIds.StartingLevel;
            if (!ProgressionQuery.TryGetLocal(out PlayerProgressNet state))
                return false;

            if (_lastSeenLevelSerial < 0)
            {
                _lastSeenLevelSerial = state.LevelUpSerial;
                _lastSeenLevel = state.Level;
                return false;
            }

            if (state.LevelUpSerial > _lastSeenLevelSerial || state.Level > _lastSeenLevel)
            {
                _lastSeenLevelSerial = state.LevelUpSerial;
                _lastSeenLevel = state.Level;
                newLevel = state.Level;
                return true;
            }

            _lastSeenLevelSerial = state.LevelUpSerial;
            _lastSeenLevel = state.Level;
            return false;
        }

        public static void ResetToastTracking()
        {
            _lastSeenLevelSerial = -1;
            _lastSeenLevel = -1;
        }
    }
}
