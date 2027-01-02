using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Gabagool.City.Vegas.Signage
{
    /// <summary>
    /// Loads the valley signage manifest up front. Does not stream cells.
    /// </summary>
    public sealed class VegasSignageLoader : MonoBehaviour
    {
        public const string ManifestPath = "Assets/_Project/City/Data/vegas/signage/vegas_signage_manifest.json";

        [Serializable]
        class WorldPos
        {
            public float x;
            public float y;
            public float z;
        }

        [Serializable]
        class SignRec
        {
            public string id;
            public string name;
            public string prefab;
            public float heading_deg;
            public WorldPos world;
            public bool ownable;
            public string slotId;
            public string businessId;
            public string defaultLabel;
            public string ownerName;
            public string category;
        }

        [Serializable]
        class Manifest
        {
            public SignRec[] signs;
        }

        readonly Dictionary<string, GameObject> _prefabs = new Dictionary<string, GameObject>();

        void Start()
        {
            LoadAll();
        }

        public void LoadAll()
        {
            string path = Path.Combine(Application.dataPath, "_Project/City/Data/vegas/signage/vegas_signage_manifest.json");
            if (!File.Exists(path))
            {
                Debug.LogWarning("[VegasSignage] manifest missing: " + ManifestPath);
                return;
            }

            Manifest manifest = JsonUtility.FromJson<Manifest>(File.ReadAllText(path));
            if (manifest == null || manifest.signs == null)
                return;

            Transform root = transform;
            for (int i = 0; i < manifest.signs.Length; i++)
            {
                SignRec rec = manifest.signs[i];
                GameObject prefab = ResolvePrefab(rec.prefab);
                if (prefab == null)
                    continue;
                Quaternion rot = Quaternion.Euler(0f, rec.heading_deg, 0f);
                Vector3 pos = new Vector3(rec.world.x, rec.world.y, rec.world.z);
                GameObject go = Instantiate(prefab, pos, rot, root);
                go.name = rec.id;
                VegasSignageMarker marker = go.GetComponent<VegasSignageMarker>();
                if (marker != null)
                {
                    marker.signId = rec.id;
                    marker.headingDeg = rec.heading_deg;
                }
                VegasSignSlot slot = go.GetComponent<VegasSignSlot>();
                if (slot != null)
                {
                    slot.slotId = rec.slotId;
                    slot.businessId = rec.businessId;
                    slot.defaultLabel = string.IsNullOrEmpty(rec.defaultLabel) ? rec.name : rec.defaultLabel;
                    slot.ownerName = rec.ownerName ?? "";
                    slot.category = rec.category;
                    slot.ownable = rec.ownable;
                }
            }
        }

        GameObject ResolvePrefab(string assetPath)
        {
            if (string.IsNullOrEmpty(assetPath))
                return null;
            if (_prefabs.TryGetValue(assetPath, out GameObject cached))
                return cached;
            GameObject prefab = Resources.Load<GameObject>(Path.GetFileNameWithoutExtension(assetPath));
            _prefabs[assetPath] = prefab;
            return prefab;
        }
    }
}
