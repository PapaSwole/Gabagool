#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA.Editor
{
    /// <summary>
    /// Places Set A catalog samples using vegas.json origin/projection when that
    /// file is on disk, otherwise the Fremont Street origin. Does not edit city
    /// pipeline code.
    /// </summary>
    public static class VegasHomePlacement
    {
        public const string CatalogPath = "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json";

        [MenuItem("Tools/Gabagool/Vegas Homes/Place Set A Samples In Open Scene")]
        public static void PlaceMenu()
        {
            int n = PlaceSamples();
            Debug.Log("[VegasHomePlacement] Placed " + n + " Set A samples.");
        }

        public static int PlaceSamples()
        {
            string projectRoot = Directory.GetParent(Application.dataPath).FullName;
            VegasHomeGeoreference.Frame frame = VegasHomeGeoreference.Load(projectRoot);
            string json = File.ReadAllText(CatalogPath);
            Catalog catalog = JsonUtility.FromJson<Catalog>(Wrap(json));
            if (catalog == null || catalog.placements == null)
                return 0;

            var root = GameObject.Find("VegasHomes_SetA");
            if (root == null)
                root = new GameObject("VegasHomes_SetA");

            int placed = 0;
            for (int i = 0; i < catalog.placements.Length; i++)
            {
                Placement p = catalog.placements[i];
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(p.prefab);
                if (prefab == null)
                    continue;
                VegasHomeGeoreference.LatLonToWorld(frame, p.lat, p.lon, out float x, out float z);
                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                instance.name = p.id;
                instance.transform.SetParent(root.transform, true);
                instance.transform.position = new Vector3(x, 0f, z);
                instance.transform.rotation = Quaternion.Euler(0f, p.heading_deg, 0f);
                VegasHomeInstance home = instance.GetComponent<VegasHomeInstance>();
                if (home != null)
                    home.ApplyArea(p.areaId);
                placed++;
            }

            Debug.Log("[VegasHomePlacement] Georeference source=" + frame.source +
                      " origin=" + frame.originName + " " + frame.originLat + "," + frame.originLon);
            return placed;
        }

        // JsonUtility cannot parse top-level arrays; catalog fields used here are objects/arrays of objects.
        static string Wrap(string json) => json;

        [System.Serializable]
        class Catalog
        {
            public Placement[] placements = new Placement[0];
        }

        [System.Serializable]
        class Placement
        {
            public string id = "";
            public string name = "";
            public string prefab = "";
            public string areaId = "";
            public double lat = 0;
            public double lon = 0;
            public float heading_deg = 0;
        }
    }
}
#endif
