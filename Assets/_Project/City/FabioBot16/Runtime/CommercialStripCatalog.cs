using System;
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.City.FabioBot16
{
    /// <summary>
    /// Loads the committed commercial-strip catalog. Falls back to selector
    /// heuristics when a streamed building is missing from the catalog.
    /// </summary>
    public static class CommercialStripCatalog
    {
        public const string ResourcePath = "FabioBot16/commercial_strip_catalog";

        [Serializable]
        public class Entry
        {
            public string id;
            public float x;
            public float z;
            public float yaw;
            public float w;
            public float d;
            public float h;
            public int s;
            public int seed;
            public int street;
        }

        [Serializable]
        class File
        {
            public int version;
            public string visualArchetype;
            public float doorWidth;
            public float doorHeight;
            public int count;
            public Entry[] buildings;
        }

        static Dictionary<string, List<Entry>> _byId;
        static bool _loaded;

        public static int Count
        {
            get
            {
                EnsureLoaded();
                return _byId != null ? _byId.Count : 0;
            }
        }

        public static void EnsureLoaded()
        {
            if (_loaded) return;
            _loaded = true;
            _byId = new Dictionary<string, List<Entry>>(2048);
            TextAsset asset = Resources.Load<TextAsset>(ResourcePath);
            if (asset == null || string.IsNullOrEmpty(asset.text))
                return;
            File file = JsonUtility.FromJson<File>(asset.text);
            if (file == null || file.buildings == null)
                return;
            for (int i = 0; i < file.buildings.Length; i++)
            {
                Entry e = file.buildings[i];
                if (e == null || string.IsNullOrEmpty(e.id))
                    continue;
                if (!_byId.TryGetValue(e.id, out List<Entry> list))
                {
                    list = new List<Entry>(1);
                    _byId[e.id] = list;
                }
                list.Add(e);
            }
        }

        public static bool TryGet(string buildingId, out Entry entry)
        {
            return TryGetNear(buildingId, Vector3.zero, false, out entry);
        }

        public static bool TryGetNear(string buildingId, Vector3 worldPos, out Entry entry)
        {
            return TryGetNear(buildingId, worldPos, true, out entry);
        }

        static bool TryGetNear(string buildingId, Vector3 worldPos, bool matchPosition, out Entry entry)
        {
            EnsureLoaded();
            entry = null;
            if (_byId == null || string.IsNullOrEmpty(buildingId))
                return false;
            if (!_byId.TryGetValue(buildingId, out List<Entry> list) || list == null || list.Count == 0)
                return false;
            if (!matchPosition)
            {
                entry = list[0];
                return true;
            }
            float best = 12f * 12f;
            for (int i = 0; i < list.Count; i++)
            {
                Entry candidate = list[i];
                float dx = candidate.x - worldPos.x;
                float dz = candidate.z - worldPos.z;
                float d2 = dx * dx + dz * dz;
                if (d2 <= best)
                {
                    best = d2;
                    entry = candidate;
                }
            }
            return entry != null;
        }

        public static string IdFromBuildingName(string buildingName)
        {
            if (string.IsNullOrEmpty(buildingName))
                return "";
            if (buildingName.StartsWith("Bld_", StringComparison.Ordinal))
                return buildingName.Substring(4);
            return buildingName;
        }
    }
}
