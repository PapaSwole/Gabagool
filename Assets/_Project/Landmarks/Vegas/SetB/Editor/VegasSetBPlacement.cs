using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.Vegas.SetB.Editor
{
    public static class VegasSetBGeoreference
    {
        public const string VegasJsonPath = "Tools/CityPipeline/city/vegas.json";
        public const double FallbackLat = 36.1147;
        public const double FallbackLon = -115.1728;

        public static Vector3 LatLonToWorld(double lat, double lon)
        {
            ReadOrigin(out double originLat, out double originLon);
            double latRad = originLat * System.Math.PI / 180.0;
            double mLat = 111132.92 - 559.82 * System.Math.Cos(2.0 * latRad) + 1.175 * System.Math.Cos(4.0 * latRad);
            double mLon = 111412.84 * System.Math.Cos(latRad) - 93.5 * System.Math.Cos(3.0 * latRad);
            float x = (float)((lon - originLon) * mLon);
            float z = (float)((lat - originLat) * mLat);
            return new Vector3(x, 0f, z);
        }

        public static void ReadOrigin(out double lat, out double lon)
        {
            lat = FallbackLat;
            lon = FallbackLon;
            if (!File.Exists(VegasJsonPath))
            {
                return;
            }

            string json = File.ReadAllText(VegasJsonPath);
            lat = ReadNumber(json, "originLat", FallbackLat);
            lon = ReadNumber(json, "originLon", FallbackLon);
        }

        static double ReadNumber(string json, string key, double fallback)
        {
            string token = "\"" + key + "\"";
            int i = json.IndexOf(token, System.StringComparison.Ordinal);
            if (i < 0)
            {
                return fallback;
            }

            int colon = json.IndexOf(':', i + token.Length);
            if (colon < 0)
            {
                return fallback;
            }

            int start = colon + 1;
            while (start < json.Length && char.IsWhiteSpace(json[start]))
            {
                start++;
            }

            int end = start;
            while (end < json.Length && "0123456789+-.".IndexOf(json[end]) >= 0)
            {
                end++;
            }

            if (double.TryParse(json.Substring(start, end - start), NumberStyles.Float, CultureInfo.InvariantCulture, out double value))
            {
                return value;
            }

            return fallback;
        }
    }

    public static class VegasSetBPlacement
    {
        [MenuItem("Tools/Gabagool/Landmarks/Place Vegas Set B In Open Scene")]
        public static void Place()
        {
            string[] paths =
            {
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_Luxor.prefab",
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_NewYorkNewYork.prefab",
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_FremontCanopy.prefab",
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_AllegiantStadium.prefab",
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_NeonMuseum.prefab",
                "Assets/_Project/Landmarks/Vegas/SetB/Prefabs/VG_CaesarsFrontage.prefab"
            };

            var parent = GameObject.Find("Vegas_Landmarks_SetB") ?? new GameObject("Vegas_Landmarks_SetB");
            foreach (string path in paths)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null)
                {
                    Debug.LogError("[VegasSetB] Missing " + path);
                    continue;
                }

                VegasLandmarkIdentity id = prefab.GetComponent<VegasLandmarkIdentity>();
                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                instance.transform.SetParent(parent.transform, true);
                instance.transform.SetPositionAndRotation(
                    VegasSetBGeoreference.LatLonToWorld(id.latitude, id.longitude),
                    Quaternion.Euler(0f, id.headingDeg, 0f));
            }
        }
    }
}
