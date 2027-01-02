using System;
using System.IO;
using System.Reflection;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    /// <summary>
    /// Lat/lon to Unity world. Uses the coordinator georeference when that
    /// type is present; otherwise the documented Downtown LA anchor.
    /// +X east, +Z north, 1 unit = 1 m, equirectangular / local tangent.
    /// </summary>
    public static class LaSetBGeoreference
    {
        public const double AnchorLat = 34.0483;
        public const double AnchorLon = -118.2517;
        public const string LaJsonPath = "Tools/CityPipeline/city/la.json";

        public static Vector3 LatLonToWorld(double lat, double lon, float y = 0f)
        {
            if (TryCoordinator(lat, lon, out Vector3 world))
            {
                world.y = y;
                return world;
            }

            ReadAnchor(out double originLat, out double originLon);
            MetersPerDegree(originLat, out double mLat, out double mLon);
            float x = (float)((lon - originLon) * mLon);
            float z = (float)((lat - originLat) * mLat);
            return new Vector3(x, y, z);
        }

        public static void ReadAnchor(out double lat, out double lon)
        {
            lat = AnchorLat;
            lon = AnchorLon;
            if (!File.Exists(LaJsonPath))
            {
                return;
            }

            string json = File.ReadAllText(LaJsonPath);
            lat = ReadJsonNumber(json, "originLat", AnchorLat);
            lon = ReadJsonNumber(json, "originLon", AnchorLon);
        }

        static double ReadJsonNumber(string json, string key, double fallback)
        {
            string token = "\"" + key + "\"";
            int i = json.IndexOf(token, StringComparison.Ordinal);
            if (i < 0)
            {
                return fallback;
            }

            int colon = json.IndexOf(':', i + token.Length);
            if (colon < 0)
            {
                return fallback;
            }

            int end = colon + 1;
            while (end < json.Length && (char.IsWhiteSpace(json[end]) || json[end] == '"'))
            {
                end++;
            }

            int start = end;
            while (end < json.Length && "0123456789+-.".IndexOf(json[end]) >= 0)
            {
                end++;
            }

            if (double.TryParse(json.Substring(start, end - start), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out double value))
            {
                return value;
            }

            return fallback;
        }

        public static Quaternion HeadingRotation(float headingDeg)
        {
            return Quaternion.Euler(0f, headingDeg, 0f);
        }

        public static void MetersPerDegree(double latDeg, out double mLat, out double mLon)
        {
            double lat = latDeg * Math.PI / 180.0;
            mLat = 111132.92 - 559.82 * Math.Cos(2.0 * lat) + 1.175 * Math.Cos(4.0 * lat);
            mLon = 111412.84 * Math.Cos(lat) - 93.5 * Math.Cos(3.0 * lat);
        }

        static bool TryCoordinator(double lat, double lon, out Vector3 world)
        {
            world = default;
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type type = FindType(assembly, "LaGeoreference")
                    ?? FindType(assembly, "LosAngelesGeoreference")
                    ?? FindType(assembly, "LaCityGeoreference");
                if (type == null)
                {
                    continue;
                }

                MethodInfo method = type.GetMethod(
                    "LatLonToWorld",
                    BindingFlags.Public | BindingFlags.Static,
                    null,
                    new[] { typeof(double), typeof(double) },
                    null);
                if (method == null)
                {
                    method = type.GetMethod(
                        "ToWorld",
                        BindingFlags.Public | BindingFlags.Static,
                        null,
                        new[] { typeof(double), typeof(double) },
                        null);
                }

                if (method == null)
                {
                    continue;
                }

                object result = method.Invoke(null, new object[] { lat, lon });
                if (result is Vector3 v)
                {
                    world = v;
                    return true;
                }

                if (result is Vector2 xz)
                {
                    world = new Vector3(xz.x, 0f, xz.y);
                    return true;
                }
            }

            return false;
        }

        static Type FindType(Assembly assembly, string name)
        {
            try
            {
                foreach (Type type in assembly.GetTypes())
                {
                    if (type.Name == name)
                    {
                        return type;
                    }
                }
            }
            catch (ReflectionTypeLoadException)
            {
            }

            return null;
        }
    }
}
