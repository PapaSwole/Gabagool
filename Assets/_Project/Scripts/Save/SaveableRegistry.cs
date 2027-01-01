using System;
using System.Collections.Generic;
using UnityEngine;
using Gabagool.Save;

namespace Gabagool.Save
{
    /// <summary>
    /// Collects ISaveable instances from the scene plus any explicitly registered systems.
    /// </summary>
    public sealed class SaveableRegistry
    {
        private readonly List<ISaveable> _explicit = new List<ISaveable>();

        public void Register(ISaveable saveable)
        {
            if (saveable == null)
                return;
            if (!_explicit.Contains(saveable))
                _explicit.Add(saveable);
        }

        public void Unregister(ISaveable saveable)
        {
            if (saveable == null)
                return;
            _explicit.Remove(saveable);
        }

        public List<ISaveable> GatherAll()
        {
            var found = new List<ISaveable>();
            var seenKeys = new HashSet<string>(StringComparer.Ordinal);

            MonoBehaviour[] behaviours = UnityEngine.Object.FindObjectsByType<MonoBehaviour>(
                FindObjectsInactive.Include,
                FindObjectsSortMode.None);

            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] is ISaveable saveable)
                    TryAdd(found, seenKeys, saveable);
            }

            for (int i = 0; i < _explicit.Count; i++)
                TryAdd(found, seenKeys, _explicit[i]);

            found.Sort(CompareRestoreOrder);
            return found;
        }

        public Dictionary<string, string> CaptureAll()
        {
            var blobs = new Dictionary<string, string>(StringComparer.Ordinal);
            List<ISaveable> saveables = GatherAll();
            for (int i = 0; i < saveables.Count; i++)
            {
                ISaveable saveable = saveables[i];
                if (saveable == null || string.IsNullOrEmpty(saveable.SaveKey))
                    continue;

                try
                {
                    blobs[saveable.SaveKey] = saveable.CaptureJson() ?? "{}";
                }
                catch (Exception ex)
                {
                    Debug.LogError($"[Gabagool][Save] Capture failed for '{saveable.SaveKey}': {ex.Message}");
                }
            }

            return blobs;
        }

        public void RestoreAll(IDictionary<string, string> blobs)
        {
            if (blobs == null)
                return;

            List<ISaveable> saveables = GatherAll();
            for (int i = 0; i < saveables.Count; i++)
            {
                ISaveable saveable = saveables[i];
                if (saveable == null || string.IsNullOrEmpty(saveable.SaveKey))
                    continue;
                if (!blobs.TryGetValue(saveable.SaveKey, out string json))
                    continue;

                try
                {
                    saveable.RestoreJson(json ?? "{}");
                }
                catch (Exception ex)
                {
                    Debug.LogError($"[Gabagool][Save] Restore failed for '{saveable.SaveKey}': {ex.Message}");
                }
            }
        }

        private static void TryAdd(List<ISaveable> found, HashSet<string> seenKeys, ISaveable saveable)
        {
            if (saveable == null || string.IsNullOrEmpty(saveable.SaveKey))
                return;
            if (!seenKeys.Add(saveable.SaveKey))
            {
                Debug.LogWarning($"[Gabagool][Save] Duplicate SaveKey '{saveable.SaveKey}' ignored.");
                return;
            }

            found.Add(saveable);
        }

        private static int CompareRestoreOrder(ISaveable a, ISaveable b)
        {
            int order = a.RestoreOrder.CompareTo(b.RestoreOrder);
            if (order != 0)
                return order;
            return string.CompareOrdinal(a.SaveKey, b.SaveKey);
        }
    }
}
