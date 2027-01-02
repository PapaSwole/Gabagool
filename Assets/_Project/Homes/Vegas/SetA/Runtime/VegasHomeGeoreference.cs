using System;
using System.IO;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA
{
    /// <summary>
    /// Reads Tools/CityPipeline/city/vegas.json when present. Falls back to the
    /// Fremont Street origin 36.17005, -115.14155 with the pipeline local
    /// tangent-plane projection: +X east, +Z north, 1 unit = 1 m.
    /// </summary>
    public static class VegasHomeGeoreference
    {
        public const string VegasJsonRelative = "Tools/CityPipeline/city/vegas.json";
        public const double FallbackLat = 36.17005;
        public const double FallbackLon = -115.14155;
        public const string FallbackName = "Fremont Street / Downtown Las Vegas geographic anchor";

        public const double StripCheckLat = 36.1147;
        public const double StripCheckLon = -115.1728;
        public const float StripCheckX = -2811.556f;
        public const float StripCheckZ = -6141.754f;
        public const float StripCheckToleranceMeters = 0.01f;

        [Serializable]
        class VegasJson
        {
            public double originLat = 0;
            public double originLon = 0;
            public string originName = "";
            public string projection = "";
        }

        public struct Frame
        {
            public double originLat;
            public double originLon;
            public string originName;
            public string source;
            public bool usedVegasJson;
        }

        public static Frame Load(string projectRoot = null)
        {
            string root = string.IsNullOrEmpty(projectRoot) ? Directory.GetCurrentDirectory() : projectRoot;
            string path = Path.Combine(root, VegasJsonRelative);
            if (File.Exists(path))
            {
                try
                {
                    VegasJson data = JsonUtility.FromJson<VegasJson>(File.ReadAllText(path));
                    if (data != null && Math.Abs(data.originLat) > 0.01)
                    {
                        return new Frame
                        {
                            originLat = data.originLat,
                            originLon = data.originLon,
                            originName = string.IsNullOrEmpty(data.originName) ? "vegas.json" : data.originName,
                            source = VegasJsonRelative,
                            usedVegasJson = true
                        };
                    }
                }
                catch (Exception)
                {
                    // Fall through to the Fremont Street origin.
                }
            }

            return FallbackFrame();
        }

        public static Frame FallbackFrame()
        {
            return new Frame
            {
                originLat = FallbackLat,
                originLon = FallbackLon,
                originName = FallbackName,
                source = "fallback-fremont-local-tangent-plane",
                usedVegasJson = false
            };
        }

        public static void MetersPerDegree(double originLat, out double metersPerDegLat, out double metersPerDegLon)
        {
            double lat = originLat * Math.PI / 180.0;
            metersPerDegLat = 111132.92 - 559.82 * Math.Cos(2.0 * lat) + 1.175 * Math.Cos(4.0 * lat);
            metersPerDegLon = 111412.84 * Math.Cos(lat) - 93.5 * Math.Cos(3.0 * lat);
        }

        public static void LatLonToWorld(Frame frame, double lat, double lon, out float x, out float z)
        {
            MetersPerDegree(frame.originLat, out double metersPerDegLat, out double metersPerDegLon);
            x = (float)((lon - frame.originLon) * metersPerDegLon);
            z = (float)((lat - frame.originLat) * metersPerDegLat);
        }

        public static bool StripCheckPointMatches(Frame frame, out float x, out float z)
        {
            LatLonToWorld(frame, StripCheckLat, StripCheckLon, out x, out z);
            return Math.Abs(x - StripCheckX) <= StripCheckToleranceMeters
                && Math.Abs(z - StripCheckZ) <= StripCheckToleranceMeters;
        }
    }
}
