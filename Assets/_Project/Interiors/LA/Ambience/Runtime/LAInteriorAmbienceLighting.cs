using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Adds a room reflection probe, a small light-probe group, and one capped
    /// warm practical when a kit is dressed. Does not edit kit prefabs.
    /// </summary>
    public static class LAInteriorAmbienceLighting
    {
        public static void Ensure(Transform ambience, Bounds floor, string categoryName)
        {
            if (ambience == null)
                return;

            if (ambience.Find("ReflectionProbe") == null)
            {
                var probeGo = new GameObject("ReflectionProbe");
                probeGo.transform.SetParent(ambience, false);
                probeGo.transform.position = floor.center + Vector3.up * 1.7f;
                var probe = probeGo.AddComponent<ReflectionProbe>();
                probe.mode = ReflectionProbeMode.Realtime;
                probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
                probe.timeSlicingMode = ReflectionProbeTimeSlicingMode.IndividualFaces;
                probe.resolution = 128;
                probe.hdr = true;
                probe.boxProjection = true;
                probe.size = new Vector3(
                    Mathf.Max(4f, floor.size.x - 0.4f),
                    3.4f,
                    Mathf.Max(4f, floor.size.z - 0.4f));
                probe.intensity = 0.85f;
                probe.RenderProbe();
            }

            if (ambience.Find("LightProbes") == null)
            {
                var probesGo = new GameObject("LightProbes");
                probesGo.transform.SetParent(ambience, false);
                var group = probesGo.AddComponent<LightProbeGroup>();
                #if UNITY_EDITOR
                group.probePositions = BuildProbeGrid(floor, ambience);
                #endif
            }

            if (ambience.Find("WarmPractical") == null)
            {
                var lightGo = new GameObject("WarmPractical");
                lightGo.transform.SetParent(ambience, false);
                lightGo.transform.position = floor.center + Vector3.up * 3.15f;
                var light = lightGo.AddComponent<Light>();
                light.type = LightType.Point;
                light.color = WarmColor(categoryName);
                light.intensity = 1.35f;
                light.range = Mathf.Clamp(Mathf.Max(floor.size.x, floor.size.z) * 0.55f, 4.5f, 11f);
                light.shadows = LightShadows.Soft;
                light.renderMode = LightRenderMode.Auto;
            }
        }

        private static Vector3[] BuildProbeGrid(Bounds floor, Transform ambience)
        {
            var points = new Vector3[8];
            int i = 0;
            for (int x = 0; x < 2; x++)
            {
                for (int z = 0; z < 2; z++)
                {
                    for (int y = 0; y < 2; y++)
                    {
                        Vector3 world = new Vector3(
                            Mathf.Lerp(floor.min.x + 0.8f, floor.max.x - 0.8f, x),
                            floor.min.y + (y == 0 ? 0.6f : 2.4f),
                            Mathf.Lerp(floor.min.z + 0.8f, floor.max.z - 0.8f, z));
                        points[i++] = ambience.InverseTransformPoint(world);
                    }
                }
            }
            return points;
        }

        private static Color WarmColor(string categoryName)
        {
            if (categoryName == "Casino" || categoryName == "Nightclub" || categoryName == "Showroom")
                return new Color(1f, 0.78f, 0.52f);
            if (categoryName == "WeddingChapel")
                return new Color(1f, 0.90f, 0.78f);
            if (categoryName == "Warehouse" || categoryName == "SupplyHub")
                return new Color(1f, 0.86f, 0.70f);
            return new Color(1f, 0.82f, 0.62f);
        }
    }
}
