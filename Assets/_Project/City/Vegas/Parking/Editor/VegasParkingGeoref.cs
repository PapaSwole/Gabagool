#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using UnityEngine;

namespace Gabagool.City.Vegas.Parking.Editor
{
    /// <summary>
    /// WGS84 to Unity meters. Reads coordinator vegas.json when present.
    /// Fallback: Las Vegas Strip 36.1147, -115.1728, +X east, +Z north, 1 unit = 1 m.
    /// </summary>
    public static class VegasParkingGeoref
    {
        public const double FallbackLat = 36.1147;
        public const double FallbackLon = -115.1728;

        public struct Frame
        {
            public double OriginLat;
            public double OriginLon;
            public string Source;
            public string Path;
        }

        static readonly string[] Candidates =
        {
            "Tools/CityPipeline/city/vegas.json",
            "Assets/_Project/City/Data/vegas/vegas.json",
            "Assets/_Project/City/Data/vegas/vegas_georeference.json",
            "Tools/CityPipeline/vegas/config.json"
        };

        public static Frame Resolve()
        {
            foreach (string path in Candidates)
            {
                if (!File.Exists(path))
                    continue;
                if (TryRead(path, out Frame frame))
                    return frame;
            }

            return new Frame
            {
                OriginLat = FallbackLat,
                OriginLon = FallbackLon,
                Source = "fallback-strip-equirectangular",
                Path = ""
            };
        }

        public static Vector3 LatLonToWorld(double lat, double lon, Frame frame, float y = 0f)
        {
            MetersPerDegree(frame.OriginLat, out double mLat, out double mLon);
            float x = (float)((lon - frame.OriginLon) * mLon);
            float z = (float)((lat - frame.OriginLat) * mLat);
            return new Vector3(x, y, z);
        }

        public static Quaternion HeadingRotation(float headingDeg)
        {
            return Quaternion.Euler(0f, headingDeg, 0f);
        }

        public static void MetersPerDegree(double latDeg, out double mLat, out double mLon)
        {
            double lat = latDeg * Math.PI / 180.0;
            mLat = 111132.92 - 559.82 * Math.Cos(2 * lat) + 1.175 * Math.Cos(4 * lat);
            mLon = 111412.84 * Math.Cos(lat) - 93.5 * Math.Cos(3 * lat);
        }

        static bool TryRead(string path, out Frame frame)
        {
            frame = default;
            string json;
            try { json = File.ReadAllText(path); }
            catch { return false; }

            if (TryFindDouble(json, out double lat, "originLat", "lat") &&
                TryFindDouble(json, out double lon, "originLon", "lon"))
            {
                // Prefer explicit origin keys; worldOrigin uses lat/lon too.
                if (json.Contains("originLat") || json.Contains("worldOrigin"))
                {
                    if (json.Contains("\"originLat\""))
                    {
                        TryFindDouble(json, out lat, "originLat");
                        TryFindDouble(json, out lon, "originLon");
                    }
                    else if (json.Contains("worldOrigin"))
                    {
                        Match block = Regex.Match(json, "\"worldOrigin\"\\s*:\\s*\\{([^}]*)\\}");
                        if (block.Success)
                        {
                            TryFindDouble(block.Groups[1].Value, out lat, "lat");
                            TryFindDouble(block.Groups[1].Value, out lon, "lon");
                        }
                    }

                    frame = new Frame
                    {
                        OriginLat = lat,
                        OriginLon = lon,
                        Source = path,
                        Path = path
                    };
                    return true;
                }
            }

            return false;
        }

        static bool TryFindDouble(string json, out double value, params string[] keys)
        {
            foreach (string key in keys)
            {
                Match m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?)");
                if (m.Success && double.TryParse(m.Groups[1].Value, NumberStyles.Float, CultureInfo.InvariantCulture, out value))
                    return true;
            }

            value = 0;
            return false;
        }
    }
}
#endif
