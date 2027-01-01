using System;
using System.IO;
using UnityEngine;

namespace Gabagool.City
{
    [Serializable]
    public class CityStreamingOffset
    {
        public float x;
        public float y;
        public float z;

        public Vector3 ToVector3()
        {
            return new Vector3(x, y, z);
        }
    }

    [Serializable]
    public class CityStreamingCell
    {
        public string districtId;
        public int x;
        public int z;
        public string sceneName;
        public string scenePath;
        public float minX;
        public float maxX;
        public float minZ;
        public float maxZ;
        public int buildingCount;
        public int dressingCount;

        public float DistanceSqXZ(Vector3 worldPosition)
        {
            float dx = 0f;
            if (worldPosition.x < minX)
                dx = minX - worldPosition.x;
            else if (worldPosition.x > maxX)
                dx = worldPosition.x - maxX;

            float dz = 0f;
            if (worldPosition.z < minZ)
                dz = minZ - worldPosition.z;
            else if (worldPosition.z > maxZ)
                dz = worldPosition.z - maxZ;

            return dx * dx + dz * dz;
        }

        public bool ContainsXZ(Vector3 worldPosition)
        {
            return worldPosition.x >= minX && worldPosition.x < maxX &&
                   worldPosition.z >= minZ && worldPosition.z < maxZ;
        }
    }

    [Serializable]
    public class CityStreamingDistrict
    {
        public string id;
        public string displayName;
        public string kind;
        public bool includeByDefault;
        public string districtSceneName;
        public string districtScenePath;
        public CityStreamingOffset worldOffset;
        public int cellCount;
        public CityStreamingCell[] cells;
    }

    [Serializable]
    public class CityStreamingCatalogData
    {
        public string id;
        public float cellSizeMeters;
        public CityStreamingOffset worldOffset;
        public int districtCount;
        public int cellCount;
        public CityStreamingDistrict[] districts;
    }

    /// <summary>
    /// Loads the committed streaming catalog from Resources, with an optional inspector override.
    /// </summary>
    public static class CityStreamingCatalog
    {
        public const string ResourcesPath = "GabagoolCity/streaming_catalog";
        public const string StreamingRelativePath = "GabagoolCity/streaming_catalog.json";

        public static CityStreamingCatalogData Load(TextAsset overrideAsset = null)
        {
            string json = null;
            if (overrideAsset != null)
                json = overrideAsset.text;

            if (string.IsNullOrEmpty(json))
            {
                string streamingPath = Path.Combine(Application.streamingAssetsPath, StreamingRelativePath);
                if (File.Exists(streamingPath))
                    json = File.ReadAllText(streamingPath);
            }

            if (string.IsNullOrEmpty(json))
            {
                TextAsset asset = Resources.Load<TextAsset>(ResourcesPath);
                if (asset != null)
                    json = asset.text;
            }

            if (string.IsNullOrEmpty(json))
            {
                Debug.LogError("[Gabagool.City] streaming_catalog.json is missing. Run Tools > Gabagool > Performance > Rebuild Streaming Catalog.");
                return null;
            }

            CityStreamingCatalogData data = JsonUtility.FromJson<CityStreamingCatalogData>(json);
            if (data == null || data.districts == null)
            {
                Debug.LogError("[Gabagool.City] streaming_catalog.json failed to parse.");
                return null;
            }

            return data;
        }
    }
}
