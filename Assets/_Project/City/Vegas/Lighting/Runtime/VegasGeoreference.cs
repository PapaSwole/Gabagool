using System;
using System.IO;
using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Reads vegas.json / vegas_georeference.json when the coordinator files exist.
    /// Ring 0-2 stay on the Fremont origin so lighting probes line up with the city.
    /// </summary>
    public static class VegasGeoreference
    {
        public const float FremontLat = 36.17005f;
        public const float FremontLon = -115.14155f;
        public const float StripLat = 36.1147f;
        public const float StripLon = -115.1728f;

        public static float OriginLat { get; private set; } = FremontLat;
        public static float OriginLon { get; private set; } = FremontLon;
        public static string Source { get; private set; } = "fremont-fallback";

        private static bool _loaded;
        private static double _metersPerDegLat = 110962.131;
        private static double _metersPerDegLon = 89969.807;

        public static void EnsureLoaded()
        {
            if (_loaded)
                return;
            _loaded = true;
            TryReadGeoref();
            RecalcMeters();
        }

        public static Vector3 ToWorld(float lat, float lon, float y = 0f)
        {
            EnsureLoaded();
            float x = (float)((lon - OriginLon) * _metersPerDegLon);
            float z = (float)((lat - OriginLat) * _metersPerDegLat);
            return new Vector3(x, y, z);
        }

        public static Vector3 StripWorld(float y = 0f)
        {
            return ToWorld(StripLat, StripLon, y);
        }

        private static void RecalcMeters()
        {
            double lat = OriginLat * Math.PI / 180.0;
            const double a = 6378137.0;
            const double e2 = 6.69437999014e-3;
            double sinLat = Math.Sin(lat);
            double denom = Math.Sqrt(1.0 - e2 * sinLat * sinLat);
            double n = a / denom;
            double m = a * (1.0 - e2) / (denom * denom * denom);
            _metersPerDegLat = m * Math.PI / 180.0;
            _metersPerDegLon = n * Math.Cos(lat) * Math.PI / 180.0;
        }

        private static void TryReadGeoref()
        {
            string[] candidates =
            {
                Path.Combine(Application.dataPath, "_Project/City/Data/vegas/vegas_georeference.json"),
                Path.Combine(Application.dataPath, "_Project/City/Data/vegas/vegas.json"),
                Path.Combine(Directory.GetParent(Application.dataPath)?.FullName ?? "", "Tools/CityPipeline/city/vegas.json"),
                Path.Combine(Directory.GetParent(Application.dataPath)?.FullName ?? "", "Tools/CityPipeline/vegas/config.json"),
            };

            foreach (string path in candidates)
            {
                if (string.IsNullOrEmpty(path) || !File.Exists(path))
                    continue;
                string json = File.ReadAllText(path);
                if (TryParseOrigin(json, out float lat, out float lon))
                {
                    OriginLat = lat;
                    OriginLon = lon;
                    Source = path;
                    return;
                }
            }
        }

        private static bool TryParseOrigin(string json, out float lat, out float lon)
        {
            lat = FremontLat;
            lon = FremontLon;
            if (TryFindFloat(json, "\"originLat\"", out lat) && TryFindFloat(json, "\"originLon\"", out lon))
                return true;

            int origin = json.IndexOf("\"worldOrigin\"", StringComparison.Ordinal);
            if (origin >= 0)
            {
                string slice = json.Substring(origin, Math.Min(400, json.Length - origin));
                if (TryFindFloat(slice, "\"lat\"", out lat) && TryFindFloat(slice, "\"lon\"", out lon))
                    return true;
            }

            return false;
        }

        private static bool TryFindFloat(string json, string key, out float value)
        {
            value = 0f;
            int idx = json.IndexOf(key, StringComparison.Ordinal);
            if (idx < 0)
                return false;
            int colon = json.IndexOf(':', idx + key.Length);
            if (colon < 0)
                return false;
            int end = colon + 1;
            while (end < json.Length && (char.IsWhiteSpace(json[end]) || json[end] == '"'))
                end++;
            int start = end;
            while (end < json.Length && "0123456789+-.".IndexOf(json[end]) >= 0)
                end++;
            return float.TryParse(json.Substring(start, end - start), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out value);
        }
    }
}
