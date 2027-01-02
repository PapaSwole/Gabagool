#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    /// <summary>
    /// Converts WGS84 lat/lon to Unity world meters.
    /// Prefers the coordinator la.json georeference when that file exists.
    /// Fallback: Downtown LA 34.0483, -118.2517, +X east, +Z north, 1 unit = 1 m,
    /// equirectangular at the anchor latitude.
    /// </summary>
    public static class LaSetAGeoref
    {
        public const double FallbackAnchorLat = 34.0483;
        public const double FallbackAnchorLon = -118.2517;
        public const double MetersPerDegLat = 111320.0;

        public struct Frame
        {
            public double AnchorLat;
            public double AnchorLon;
            public string Source;
            public string Path;
        }

        static readonly string[] CandidatePaths =
        {
            "Tools/CityPipeline/city/la.json",
            "Assets/_Project/City/Data/la/la.json",
            "Assets/_Project/City/Data/la/la_georeference.json",
            "Assets/_Project/City/Data/la.json",
            "Tools/CityPipeline/la/la.json",
            "Tools/CityPipeline/la.json"
        };

        public static Frame Resolve()
        {
            foreach (string path in CandidatePaths)
            {
                if (!File.Exists(path))
                    continue;
                if (TryReadLaJson(path, out Frame frame))
                    return frame;
            }

            return new Frame
            {
                AnchorLat = FallbackAnchorLat,
                AnchorLon = FallbackAnchorLon,
                Source = "fallback-equirectangular",
                Path = ""
            };
        }

        public static Vector3 LatLonToWorld(double lat, double lon, Frame frame, float y = 0f)
        {
            double mPerDegLon = MetersPerDegLat * Math.Cos(frame.AnchorLat * Math.PI / 180.0);
            float x = (float)((lon - frame.AnchorLon) * mPerDegLon);
            float z = (float)((lat - frame.AnchorLat) * MetersPerDegLat);
            return new Vector3(x, y, z);
        }

        public static Quaternion HeadingRotation(float headingDeg)
        {
            return Quaternion.Euler(0f, headingDeg, 0f);
        }

        public static bool TryReadLaJson(string path, out Frame frame)
        {
            frame = default;
            string json;
            try { json = File.ReadAllText(path); }
            catch { return false; }

            if (!TryFindDouble(json, out double lat, "originLat", "anchor_lat", "anchorLat", "origin_lat", "lat") ||
                !TryFindDouble(json, out double lon, "originLon", "anchor_lon", "anchorLon", "origin_lon", "lon"))
            {
                if (!TryFindDouble(json, out lat, "latitude") || !TryFindDouble(json, out lon, "longitude"))
                    return false;
            }

            frame = new Frame
            {
                AnchorLat = lat,
                AnchorLon = lon,
                Source = "coordinator-la.json",
                Path = path
            };
            return true;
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

        [MenuItem("Tools/Gabagool/Landmarks/LA/Set A/Log Georeference")]
        public static void LogGeoreference()
        {
            Frame frame = Resolve();
            Debug.Log("[LA SetA] georef source=" + frame.Source + " path=" + frame.Path +
                      " anchor=" + frame.AnchorLat.ToString("F6") + "," + frame.AnchorLon.ToString("F6"));
        }
    }
}
#endif
