using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City
{
    /// <summary>
    /// Places baked reflection probes along the Strip and light probe grids.
    /// Probe objects have no colliders and sit above the roadway.
    /// </summary>
    public sealed class VegasProbeRig : MonoBehaviour
    {
        public float stripProbeHeight = 28f;
        private readonly List<ReflectionProbe> _probes = new List<ReflectionProbe>();
        private ReflectionProbe _follow;
        private LightProbeGroup _stripGroup;
        private LightProbeGroup _valleyGroup;

        private void Start()
        {
            VegasGeoreference.EnsureLoaded();
            PlaceReflectionProbes();
            PlaceLightProbes();
            CreateFollowProbe();
        }

        private void LateUpdate()
        {
            if (_follow == null)
                return;
            Camera cam = Camera.main;
            if (cam == null)
                return;
            _follow.transform.position = cam.transform.position + Vector3.up * 2.5f;
        }

        private void PlaceReflectionProbes()
        {
            TextAsset json = Resources.Load<TextAsset>("VegasLighting/probe_layout");
            if (json != null)
            {
                PlaceFromJson(json.text);
                if (_probes.Count > 0)
                    return;
            }

            PlaceFallbackStrip();
        }

        private void PlaceFromJson(string json)
        {
            const string key = "\"id\"";
            int search = json.IndexOf("\"reflectionProbes\"", System.StringComparison.Ordinal);
            if (search < 0)
                return;
            int idx = search;
            while (idx < json.Length)
            {
                int idPos = json.IndexOf(key, idx, System.StringComparison.Ordinal);
                if (idPos < 0)
                    break;
                int nextSection = json.IndexOf("\"lightProbes\"", idx, System.StringComparison.Ordinal);
                if (nextSection >= 0 && idPos > nextSection)
                    break;

                string id = ReadString(json, idPos);
                float x = ReadFloatAfter(json, idPos, "\"x\"");
                float y = ReadFloatAfter(json, idPos, "\"y\"");
                float z = ReadFloatAfter(json, idPos, "\"z\"");
                float size = ReadFloatAfter(json, idPos, "\"boxSize\"");
                if (size < 8f)
                    size = 80f;
                CreateReflectionProbe(id, new Vector3(x, y, z), size, baked: true);
                idx = idPos + key.Length;
            }
        }

        private void PlaceFallbackStrip()
        {
            Vector3 strip = VegasGeoreference.StripWorld(stripProbeHeight);
            for (int i = 0; i < 12; i++)
            {
                Vector3 pos = strip + new Vector3(0f, 0f, i * 180f);
                CreateReflectionProbe("strip_" + i, pos, 100f, baked: true);
            }

            CreateReflectionProbe("fremont", VegasGeoreference.ToWorld(36.1706f, -115.1435f, 18f), 80f, baked: true);
        }

        private void PlaceLightProbes()
        {
            _stripGroup = CreateProbeGroup("VegasStripLightProbes", BuildStripLightProbes());
            _valleyGroup = CreateProbeGroup("VegasValleyLightProbes", BuildValleyLightProbes());
        }

        private static Vector3[] BuildStripLightProbes()
        {
            var list = new List<Vector3>(512);
            Vector3 strip = VegasGeoreference.StripWorld(4.5f);
            for (int z = -400; z <= 2200; z += 24)
            {
                for (int x = -80; x <= 80; x += 24)
                    list.Add(strip + new Vector3(x, 0f, z));
            }

            Vector3 downtown = VegasGeoreference.ToWorld(36.1702f, -115.1424f, 4f);
            for (int z = -200; z <= 200; z += 20)
            {
                for (int x = -200; x <= 200; x += 20)
                    list.Add(downtown + new Vector3(x, 0f, z));
            }

            return list.ToArray();
        }

        private static Vector3[] BuildValleyLightProbes()
        {
            var list = new List<Vector3>(256);
            Vector3 sw = VegasGeoreference.ToWorld(36.02f, -115.34f, 6f);
            Vector3 ne = VegasGeoreference.ToWorld(36.32f, -115.04f, 6f);
            float minX = Mathf.Min(sw.x, ne.x);
            float maxX = Mathf.Max(sw.x, ne.x);
            float minZ = Mathf.Min(sw.z, ne.z);
            float maxZ = Mathf.Max(sw.z, ne.z);
            for (float x = minX; x <= maxX; x += 192f)
            {
                for (float z = minZ; z <= maxZ; z += 192f)
                    list.Add(new Vector3(x, 6f, z));
            }

            return list.ToArray();
        }

        private LightProbeGroup CreateProbeGroup(string name, Vector3[] positions)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            LightProbeGroup group = go.AddComponent<LightProbeGroup>();
            #if UNITY_EDITOR
            group.probePositions = positions;
            #endif
            return group;
        }

        private void CreateReflectionProbe(string id, Vector3 position, float size, bool baked)
        {
            var go = new GameObject("VegasReflection_" + id);
            go.transform.SetParent(transform, false);
            go.transform.position = position;
            ReflectionProbe probe = go.AddComponent<ReflectionProbe>();
            probe.mode = baked ? ReflectionProbeMode.Baked : ReflectionProbeMode.Realtime;
            probe.hdr = true;
            probe.resolution = 256;
            probe.boxProjection = true;
            probe.size = new Vector3(size, size * 0.7f, size);
            probe.importance = 1;
            probe.intensity = 1f;
            probe.nearClipPlane = 0.3f;
            probe.farClipPlane = Mathf.Max(80f, size * 1.5f);
            probe.refreshMode = ReflectionProbeRefreshMode.OnAwake;
            _probes.Add(probe);
        }

        private void CreateFollowProbe()
        {
            var go = new GameObject("VegasReflection_FollowGlass");
            go.transform.SetParent(transform, false);
            _follow = go.AddComponent<ReflectionProbe>();
            _follow.mode = ReflectionProbeMode.Realtime;
            _follow.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
            _follow.timeSlicingMode = ReflectionProbeTimeSlicingMode.IndividualFaces;
            _follow.hdr = true;
            _follow.resolution = 128;
            _follow.boxProjection = true;
            _follow.size = new Vector3(48f, 32f, 48f);
            _follow.importance = 3;
            _follow.nearClipPlane = 0.2f;
            _follow.farClipPlane = 90f;
            _follow.RenderProbe();
        }

        private void Update()
        {
            if (_follow != null && Time.frameCount % 8 == 0)
                _follow.RenderProbe();
        }

        private static string ReadString(string json, int keyPos)
        {
            int colon = json.IndexOf(':', keyPos);
            int q1 = json.IndexOf('"', colon + 1);
            int q2 = json.IndexOf('"', q1 + 1);
            if (q1 < 0 || q2 < 0)
                return "probe";
            return json.Substring(q1 + 1, q2 - q1 - 1);
        }

        private static float ReadFloatAfter(string json, int from, string key)
        {
            int idx = json.IndexOf(key, from, System.StringComparison.Ordinal);
            if (idx < 0 || idx > from + 280)
                return 0f;
            int colon = json.IndexOf(':', idx);
            int end = colon + 1;
            while (end < json.Length && (char.IsWhiteSpace(json[end]) || json[end] == '"'))
                end++;
            int start = end;
            while (end < json.Length && "0123456789+-.".IndexOf(json[end]) >= 0)
                end++;
            float.TryParse(json.Substring(start, end - start), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float value);
            return value;
        }
    }
}
