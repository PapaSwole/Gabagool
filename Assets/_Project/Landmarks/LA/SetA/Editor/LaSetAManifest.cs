#if UNITY_EDITOR
using System;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    [Serializable]
    public class LaSetAManifest
    {
        public string format;
        public int version;
        public string set;
        public LaSetAManifestGeoref georef;
        public LaSetALandmarkRecord[] landmarks;
    }

    [Serializable]
    public class LaSetAManifestGeoref
    {
        public string source;
        public double anchor_lat;
        public double anchor_lon;
        public string axis_x;
        public string axis_z;
        public float meters_per_unit;
        public string projection;
        public string heading_convention;
        public string coordinator_la_json;
    }

    [Serializable]
    public class LaSetAFootprintPoint
    {
        public float x;
        public float z;
    }

    [Serializable]
    public class LaSetALandmarkRecord
    {
        public string id;
        public string name;
        public string prefab;
        public double lat;
        public double lon;
        public float heading_deg;
        public float headingDeg;
        public float heading;
        public float facade_heading_deg;
        public float[] footprint_m;
        public float height_m;
        public float heightMeters;
        public LaSetAFootprintPoint[] clear_footprint_xz;
        public string road_clearance_note;
        public int lod0_tris;
        public int lod1_tris;
        public int lod2_tris;
    }

    public static class LaSetAManifestIO
    {
        public const string ManifestPath = "Assets/_Project/Landmarks/LA/SetA/la_landmarks_setA.json";

        public static LaSetAManifest Load()
        {
            string json = System.IO.File.ReadAllText(ManifestPath);
            LaSetAManifest manifest = JsonUtility.FromJson<LaSetAManifest>(json);
            if (manifest == null || manifest.landmarks == null)
                throw new InvalidOperationException("Could not parse " + ManifestPath);
            return manifest;
        }

        public static void Save(LaSetAManifest manifest)
        {
            string json = JsonUtility.ToJson(manifest, true);
            System.IO.File.WriteAllText(ManifestPath, json + "\n");
        }
    }
}
#endif
