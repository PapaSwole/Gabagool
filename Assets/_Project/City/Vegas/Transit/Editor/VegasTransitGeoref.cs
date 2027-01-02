#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace Gabagool.City.Vegas.Transit.Editor
{
    /// <summary>
    /// Converts WGS84 lat/lon to Unity world meters.
    /// Prefers coordinator vegas.json (Fremont origin). Strip fallback is used
    /// only when that georeference is missing.
    /// </summary>
    public static class VegasTransitGeoref
    {
        public const double FallbackFremontLat = 36.17005;
        public const double FallbackFremontLon = -115.14155;
        public const double FallbackStripLat = 36.1147;
        public const double FallbackStripLon = -115.1728;

        public struct Frame
        {
            public double AnchorLat;
            public double AnchorLon;
            public double MetersPerDegLat;
            public double MetersPerDegLon;
            public string Source;
            public string Path;
        }

        static readonly string[] CandidatePaths =
        {
            "config/cities/vegas.json",
            "Tools/CityPipeline/city/vegas.json",
            "Assets/_Project/City/Data/vegas/vegas_georeference.json",
            "Assets/_Project/City/Data/vegas/transit/georef_used.json"
        };

        public static Frame Resolve()
        {
            foreach (string path in CandidatePaths)
            {
                if (!File.Exists(path))
                    continue;
                if (TryRead(path, out Frame frame))
                    return frame;
            }

            return MakeFrame(FallbackFremontLat, FallbackFremontLon, "fallback-fremont-equirectangular", "");
        }

        public static Vector3 LatLonToWorld(double lat, double lon, Frame frame, float y = 0f)
        {
            float x = (float)((lon - frame.AnchorLon) * frame.MetersPerDegLon);
            float z = (float)((lat - frame.AnchorLat) * frame.MetersPerDegLat);
            return new Vector3(x, y, z);
        }

        public static Quaternion HeadingRotation(float headingDeg)
        {
            return Quaternion.Euler(0f, headingDeg, 0f);
        }

        public static bool TryRead(string path, out Frame frame)
        {
            frame = default;
            string json;
            try { json = File.ReadAllText(path); }
            catch { return false; }

            if (!TryFindDouble(json, out double lat, "originLat", "anchorLat", "lat") ||
                !TryFindDouble(json, out double lon, "originLon", "anchorLon", "lon"))
            {
                Match latM = Regex.Match(json, "\"worldOrigin\"\\s*:\\s*\\{[^}]*\"lat\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
                Match lonM = Regex.Match(json, "\"worldOrigin\"\\s*:\\s*\\{[^}]*\"lon\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
                if (!latM.Success || !lonM.Success)
                    return false;
                lat = double.Parse(latM.Groups[1].Value, CultureInfo.InvariantCulture);
                lon = double.Parse(lonM.Groups[1].Value, CultureInfo.InvariantCulture);
            }

            frame = MakeFrame(lat, lon, "vegas.json", path);
            return true;
        }

        static Frame MakeFrame(double lat, double lon, string source, string path)
        {
            double rad = lat * Math.PI / 180.0;
            double mLat = 111132.92 - 559.82 * Math.Cos(2 * rad) + 1.175 * Math.Cos(4 * rad);
            double mLon = 111412.84 * Math.Cos(rad) - 93.5 * Math.Cos(3 * rad);
            return new Frame
            {
                AnchorLat = lat,
                AnchorLon = lon,
                MetersPerDegLat = mLat,
                MetersPerDegLon = mLon,
                Source = source,
                Path = path
            };
        }

        static bool TryFindDouble(string json, out double value, params string[] keys)
        {
            foreach (string key in keys)
            {
                Match m = Regex.Match(json, "\"" + Regex.Escape(key) + "\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
                if (m.Success && double.TryParse(m.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out value))
                    return true;
            }
            value = 0;
            return false;
        }

        [MenuItem("Tools/Gabagool/Vegas/Transit/Log Georeference")]
        public static void LogGeoreference()
        {
            Frame frame = Resolve();
            Debug.Log("[Vegas Transit] georef source=" + frame.Source + " path=" + frame.Path +
                      " anchor=" + frame.AnchorLat.ToString("F6") + "," + frame.AnchorLon.ToString("F6"));
        }
    }
}
#endif
