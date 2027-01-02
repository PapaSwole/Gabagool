#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Reports roads that pass through building OBBs in the committed Vegas layouts.
/// Menu: Tools > Gabagool > Validate Vegas 1:1 > Road Building Intersections
/// </summary>
public static class CityRoadBuildingValidator
{
    const float OverlapEps = 0.15f;

    [MenuItem("Tools/Gabagool/Validate Vegas 1:1/Road Building Intersections")]
    public static void ValidateFromMenu()
    {
        string report = Validate();
        EditorUtility.DisplayDialog("Gabagool road-building check", report, "OK");
        Debug.Log(report);
    }

    public static string Validate()
    {
        var sb = new StringBuilder();
        int hits = 0;
        hits += CheckLayout("Assets/_Project/City/Data/ring00_layout.json", sb);
        string ring01 = "Assets/_Project/City/Data/ring01_layout.json";
        if (File.Exists(ring01))
        {
            hits += CheckLayout(ring01, sb);
        }
        else if (Directory.Exists("Assets/_Project/City/Data/ring01"))
        {
            foreach (string path in Directory.GetFiles("Assets/_Project/City/Data/ring01", "s*_layout.json"))
            {
                hits += CheckLayout(path, sb);
            }
        }

        sb.AppendLine(hits == 0
            ? "PASS: no road passes through a building"
            : "FAIL: " + hits + " road-building intersection(s)");
        return sb.ToString();
    }

    static int CheckLayout(string path, StringBuilder sb)
    {
        if (!File.Exists(path))
        {
            sb.AppendLine("SKIP: missing " + path);
            return 0;
        }

        var layout = JsonUtility.FromJson<VegasRoadLayout>(File.ReadAllText(path));
        if (layout == null || layout.buildings == null || layout.roads == null)
        {
            sb.AppendLine("SKIP: " + path + " has no buildings/roads arrays");
            return 0;
        }

        int hits = 0;
        foreach (var building in layout.buildings)
        {
            foreach (var road in layout.roads)
            {
                if (road.points == null || road.points.Length < 2) continue;
                if (road.area) continue;
                for (int i = 0; i < road.points.Length - 1; i++)
                {
                    Vector2 a = new Vector2(road.points[i].x, road.points[i].z);
                    Vector2 b = new Vector2(road.points[i + 1].x, road.points[i + 1].z);
                    float length = Vector2.Distance(a, b);
                    if (length < 1f) continue;
                    Vector2 mid = (a + b) * 0.5f;
                    float yaw = Mathf.Atan2(b.x - a.x, b.y - a.y) * Mathf.Rad2Deg;
                    float pen = SatOverlap(
                        building.centerX, building.centerZ, building.width, building.depth, building.yawDeg,
                        mid.x, mid.y, road.width, length, yaw);
                    if (pen > OverlapEps)
                    {
                        hits++;
                        if (hits <= 20)
                        {
                            sb.AppendLine("HIT " + building.id + " x " + (string.IsNullOrEmpty(road.name) ? road.id : road.name) + " pen=" + pen.ToString("0.00"));
                        }
                        i = road.points.Length;
                        break;
                    }
                }
            }
        }

        sb.AppendLine(path + ": " + hits + " intersection(s) in " + layout.buildings.Length + " buildings");
        return hits;
    }

    static float SatOverlap(
        float ax, float az, float aw, float ad, float ayaw,
        float bx, float bz, float bw, float bd, float byaw)
    {
        Vector2[] ac = Corners(ax, az, aw, ad, ayaw);
        Vector2[] bc = Corners(bx, bz, bw, bd, byaw);
        float minPen = float.MaxValue;
        if (!OverlapOnAxes(ac, bc, ref minPen) || !OverlapOnAxes(bc, ac, ref minPen)) return 0f;
        return minPen;
    }

    static bool OverlapOnAxes(Vector2[] a, Vector2[] b, ref float minPen)
    {
        for (int i = 0; i < a.Length; i++)
        {
            Vector2 edge = a[(i + 1) % a.Length] - a[i];
            Vector2 axis = new Vector2(-edge.y, edge.x).normalized;
            float amin = float.MaxValue, amax = float.MinValue, bmin = float.MaxValue, bmax = float.MinValue;
            foreach (var p in a)
            {
                float d = Vector2.Dot(p, axis);
                amin = Mathf.Min(amin, d); amax = Mathf.Max(amax, d);
            }
            foreach (var p in b)
            {
                float d = Vector2.Dot(p, axis);
                bmin = Mathf.Min(bmin, d); bmax = Mathf.Max(bmax, d);
            }
            if (amax < bmin + OverlapEps || bmax < amin + OverlapEps) return false;
            minPen = Mathf.Min(minPen, Mathf.Min(amax, bmax) - Mathf.Max(amin, bmin));
        }
        return true;
    }

    static Vector2[] Corners(float cx, float cz, float width, float depth, float yawDeg)
    {
        float yaw = yawDeg * Mathf.Deg2Rad;
        float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
        Vector2 xAxis = new Vector2(c, -s);
        Vector2 zAxis = new Vector2(s, c);
        float hw = width * 0.5f, hd = depth * 0.5f;
        Vector2 center = new Vector2(cx, cz);
        return new[]
        {
            center - xAxis * hw - zAxis * hd,
            center + xAxis * hw - zAxis * hd,
            center + xAxis * hw + zAxis * hd,
            center - xAxis * hw + zAxis * hd,
        };
    }

    [System.Serializable]
    class VegasRoadLayout
    {
        public VegasRoad[] roads;
        public VegasBuilding[] buildings;
    }

    [System.Serializable]
    class VegasRoad
    {
        public string id;
        public string name;
        public string highway;
        public float width;
        public bool area;
        public CityPoint[] points;
    }

    [System.Serializable]
    class VegasBuilding
    {
        public string id;
        public float centerX;
        public float centerZ;
        public float width;
        public float depth;
        public float yawDeg;
    }
}
#endif
