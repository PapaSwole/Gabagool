#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.Vegas.Transit.Editor
{
    /// <summary>
    /// Places transit prefabs from vegas_transit_manifest.json using vegas.json when present.
    /// </summary>
    public static class VegasTransitPlacement
    {
        const string ManifestPath = "Assets/_Project/City/Data/vegas/transit/vegas_transit_manifest.json";

        [MenuItem("Tools/Gabagool/Vegas/Transit/Place In Open Scene")]
        public static void PlaceInOpenScene()
        {
            int n = Place(SceneManager.GetActiveScene());
            EditorUtility.DisplayDialog("Vegas Transit", "Placed " + n + " transit pieces.", "OK");
        }

        public static int Place(Scene scene)
        {
            if (!File.Exists(ManifestPath))
            {
                Debug.LogError("[Vegas Transit] Missing " + ManifestPath);
                return 0;
            }

            VegasTransitGeoref.Frame frame = VegasTransitGeoref.Resolve();
            string json = File.ReadAllText(ManifestPath);
            var parent = GameObject.Find("Vegas_Transit_Prefabs");
            if (parent == null)
                parent = new GameObject("Vegas_Transit_Prefabs");

            int placed = 0;
            foreach (MatchItem item in ParseItems(json))
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(item.prefab);
                if (prefab == null)
                {
                    Debug.LogError("[Vegas Transit] Missing prefab " + item.prefab);
                    continue;
                }

                Transform existing = parent.transform.Find(item.id);
                GameObject instance = existing != null
                    ? existing.gameObject
                    : (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                instance.name = item.id;
                instance.transform.SetParent(parent.transform, true);
                Vector3 pos = item.hasWorld
                    ? new Vector3(item.x, item.y, item.z)
                    : VegasTransitGeoref.LatLonToWorld(item.lat, item.lon, frame, item.y);
                instance.transform.SetPositionAndRotation(pos, VegasTransitGeoref.HeadingRotation(item.heading));
                placed++;
            }

            EditorSceneManager.MarkSceneDirty(scene);
            Debug.Log("[Vegas Transit] Placed " + placed + " pieces using " + frame.Source);
            return placed;
        }

        struct MatchItem
        {
            public string id;
            public string prefab;
            public double lat;
            public double lon;
            public float x, y, z, heading;
            public bool hasWorld;
        }

        static System.Collections.Generic.List<MatchItem> ParseItems(string json)
        {
            var list = new System.Collections.Generic.List<MatchItem>();
            var blocks = System.Text.RegularExpressions.Regex.Matches(
                json, "\\{[^{}]*\"prefab\"\\s*:\\s*\"[^\"]+\"[^{}]*\\}");
            foreach (System.Text.RegularExpressions.Match block in blocks)
            {
                string b = block.Value;
                var item = new MatchItem
                {
                    id = FindString(b, "id"),
                    prefab = FindString(b, "prefab"),
                    lat = FindDouble(b, "lat"),
                    lon = FindDouble(b, "lon"),
                    heading = (float)FindDouble(b, "heading_deg"),
                    x = (float)FindDouble(b, "x"),
                    y = (float)FindDouble(b, "y"),
                    z = (float)FindDouble(b, "z"),
                    hasWorld = b.Contains("\"x\"")
                };
                if (!string.IsNullOrEmpty(item.prefab))
                    list.Add(item);
            }
            return list;
        }

        static string FindString(string json, string key)
        {
            var m = System.Text.RegularExpressions.Regex.Match(json, "\"" + key + "\"\\s*:\\s*\"([^\"]*)\"");
            return m.Success ? m.Groups[1].Value : "";
        }

        static double FindDouble(string json, string key)
        {
            var m = System.Text.RegularExpressions.Regex.Match(json, "\"" + key + "\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
            if (!m.Success)
                return 0;
            double.TryParse(m.Groups[1].Value, System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out double v);
            return v;
        }

        public static void PlaceBatch()
        {
            Place(SceneManager.GetActiveScene());
        }
    }
}
#endif
