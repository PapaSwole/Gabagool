#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using UnityEngine;

namespace Gabagool.City.Vegas.Signage.Editor
{
    /// <summary>
    /// Reads coordinator vegas.json when present. Fallback is the Fremont origin
    /// used by Ring 0-2. Strip 36.1147, -115.1728 is used only if no config exists.
    /// </summary>
    public static class VegasSignageGeoref
    {
        public const double FremontLat = 36.17005;
        public const double FremontLon = -115.14155;
        public const double StripLat = 36.1147;
        public const double StripLon = -115.1728;

        public struct Frame
        {
            public double OriginLat;
            public double OriginLon;
            public string Source;
        }

        static readonly string[] CandidatePaths =
        {
            "config/cities/vegas.json",
            "Tools/CityPipeline/city/vegas.json",
            "Assets/_Project/City/Data/vegas/vegas_georeference.json",
            "Assets/_Project/City/Data/vegas/signage/inputs/vegas.json"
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

            return new Frame
            {
                OriginLat = StripLat,
                OriginLon = StripLon,
                Source = "fallback-strip"
            };
        }

        public static Vector3 LatLonToWorld(double lat, double lon, Frame frame, float y = 0f)
        {
            double mLat = 111132.92 - 559.82 * Math.Cos(2.0 * frame.OriginLat * Math.PI / 180.0);
            double mLon = 111412.84 * Math.Cos(frame.OriginLat * Math.PI / 180.0);
            float x = (float)((lon - frame.OriginLon) * mLon);
            float z = (float)((lat - frame.OriginLat) * mLat);
            return new Vector3(x, y, z);
        }

        static bool TryRead(string path, out Frame frame)
        {
            frame = default;
            string json;
            try { json = File.ReadAllText(path); }
            catch { return false; }

            if (!TryFindDouble(json, out double lat, "originLat", "lat") ||
                !TryFindDouble(json, out double lon, "originLon", "lon"))
            {
                if (json.Contains("worldOrigin"))
                {
                    Match latM = Regex.Match(json, "\"worldOrigin\"[\\s\\S]*?\"lat\"\\s*:\\s*([-0-9.]+)");
                    Match lonM = Regex.Match(json, "\"worldOrigin\"[\\s\\S]*?\"lon\"\\s*:\\s*([-0-9.]+)");
                    if (latM.Success && lonM.Success)
                    {
                        lat = double.Parse(latM.Groups[1].Value, CultureInfo.InvariantCulture);
                        lon = double.Parse(lonM.Groups[1].Value, CultureInfo.InvariantCulture);
                    }
                    else return false;
                }
                else return false;
            }

            frame = new Frame { OriginLat = lat, OriginLon = lon, Source = path };
            return true;
        }

        static bool TryFindDouble(string json, out double value, params string[] keys)
        {
            foreach (string key in keys)
            {
                Match m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*([-0-9.]+)");
                if (m.Success)
                {
                    value = double.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture);
                    return true;
                }
            }
            value = 0;
            return false;
        }
    }
}

#endif
