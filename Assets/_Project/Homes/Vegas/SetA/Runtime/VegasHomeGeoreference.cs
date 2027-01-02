using System;
using System.IO;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA
{
    /// <summary>
    /// Reads Tools/CityPipeline/city/vegas.json when present. Falls back to the
    /// Las Vegas Strip anchor with equirectangular meters.
    /// </summary>
    public static class VegasHomeGeoreference
    {
        public const string VegasJsonRelative = "Tools/CityPipeline/city/vegas.json";
        public const double FallbackLat = 36.1147;
        public const double FallbackLon = -115.1728;
        public const string FallbackName = "Las Vegas Strip";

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
            public bool equirectangular;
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
                        bool tangent = data.projection != null &&
                                       data.projection.IndexOf("tangent", StringComparison.OrdinalIgnoreCase) >= 0;
                        return new Frame
                        {
                            originLat = data.originLat,
                            originLon = data.originLon,
                            originName = string.IsNullOrEmpty(data.originName) ? "vegas.json" : data.originName,
                            source = VegasJsonRelative,
                            usedVegasJson = true,
                            equirectangular = !tangent
                        };
                    }
                }
                catch (Exception)
                {
                    // Fall through to the Strip anchor.
                }
            }

            return new Frame
            {
                originLat = FallbackLat,
                originLon = FallbackLon,
                originName = FallbackName,
                source = "fallback-strip-equirectangular",
                usedVegasJson = false,
                equirectangular = true
            };
        }

        public static void LatLonToWorld(Frame frame, double lat, double lon, out float x, out float z)
        {
            const double metersPerDegLat = 110540.0;
            double metersPerDegLon = 111320.0 * Math.Cos(frame.originLat * Math.PI / 180.0);
            x = (float)((lon - frame.originLon) * metersPerDegLon);
            z = (float)((lat - frame.originLat) * metersPerDegLat);
        }
    }
}
