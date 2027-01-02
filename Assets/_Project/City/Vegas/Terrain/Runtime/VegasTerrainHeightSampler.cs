using System;
using System.IO;
using UnityEngine;

namespace Gabagool.City.Vegas.Terrain
{
    /// <summary>
    /// Bilinear height sampler in the Fremont local frame.
    /// SampleHeight(x, z) returns meters above the Ring 0-2 ground plane.
    /// </summary>
    public static class VegasTerrainHeightSampler
    {
        const string ResourceGrid = "VegasTerrain/height_grid_f32";
        const string ResourceHeader = "VegasTerrain/height_grid_header";

        static bool _loaded;
        static int _cols;
        static int _rows;
        static float _minX;
        static float _minZ;
        static float _spacing;
        static float[] _heights;

        public static float SampleHeight(float x, float z)
        {
            EnsureLoaded();
            if (_heights == null || _heights.Length == 0)
                return 0f;

            float u = (x - _minX) / _spacing;
            float v = (z - _minZ) / _spacing;
            if (u < 0f || v < 0f || u > _cols - 1 || v > _rows - 1)
                return 0f;

            int x0 = (int)u;
            int z0 = (int)v;
            int x1 = Math.Min(x0 + 1, _cols - 1);
            int z1 = Math.Min(z0 + 1, _rows - 1);
            float tx = u - x0;
            float tz = v - z0;
            float h00 = _heights[z0 * _cols + x0];
            float h10 = _heights[z0 * _cols + x1];
            float h01 = _heights[z1 * _cols + x0];
            float h11 = _heights[z1 * _cols + x1];
            return (h00 * (1f - tx) + h10 * tx) * (1f - tz) + (h01 * (1f - tx) + h11 * tx) * tz;
        }

        public static Vector3 SnapToTerrain(Vector3 world)
        {
            world.y = SampleHeight(world.x, world.z);
            return world;
        }

        static void EnsureLoaded()
        {
            if (_loaded)
                return;
            _loaded = true;

            TextAsset headerAsset = Resources.Load<TextAsset>(ResourceHeader);
            TextAsset gridAsset = Resources.Load<TextAsset>(ResourceGrid);
            if (headerAsset == null || gridAsset == null)
            {
                Debug.LogWarning("Vegas terrain height grid is missing from Resources/VegasTerrain.");
                return;
            }

            ParseHeader(headerAsset.text);
            byte[] bytes = gridAsset.bytes;
            int count = _cols * _rows;
            if (bytes == null || bytes.Length < count * 4)
            {
                Debug.LogWarning("Vegas terrain height grid bytes are truncated.");
                return;
            }

            _heights = new float[count];
            Buffer.BlockCopy(bytes, 0, _heights, 0, count * 4);
        }

        static void ParseHeader(string json)
        {
            _cols = ReadInt(json, "cols", 2);
            _rows = ReadInt(json, "rows", 2);
            _minX = ReadFloat(json, "minX", 0f);
            _minZ = ReadFloat(json, "minZ", 0f);
            _spacing = ReadFloat(json, "spacingMeters", 32f);
        }

        static int ReadInt(string json, string key, int fallback)
        {
            string token = "\"" + key + "\":";
            int i = json.IndexOf(token, StringComparison.Ordinal);
            if (i < 0)
                return fallback;
            i += token.Length;
            int j = i;
            while (j < json.Length && (char.IsDigit(json[j]) || json[j] == '-' || json[j] == ' '))
                j++;
            return int.TryParse(json.Substring(i, j - i).Trim(), out int value) ? value : fallback;
        }

        static float ReadFloat(string json, string key, float fallback)
        {
            string token = "\"" + key + "\":";
            int i = json.IndexOf(token, StringComparison.Ordinal);
            if (i < 0)
                return fallback;
            i += token.Length;
            int j = i;
            while (j < json.Length && "0123456789+-.eE ".IndexOf(json[j]) >= 0)
                j++;
            return float.TryParse(json.Substring(i, j - i).Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float value)
                ? value
                : fallback;
        }
    }
}
