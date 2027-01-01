using System;
using System.Collections.Generic;

namespace Gabagool.Save
{
    /// <summary>
    /// In-memory Dictionary of JSON blobs with JsonUtility-friendly array conversion.
    /// </summary>
    public static class SaveBlobMap
    {
        public static SaveBlobDto[] ToArray(IDictionary<string, string> blobs)
        {
            if (blobs == null || blobs.Count == 0)
                return Array.Empty<SaveBlobDto>();

            var keys = new List<string>(blobs.Keys);
            keys.Sort(StringComparer.Ordinal);
            var result = new SaveBlobDto[keys.Count];
            for (int i = 0; i < keys.Count; i++)
            {
                string key = keys[i];
                result[i] = new SaveBlobDto
                {
                    key = key ?? string.Empty,
                    json = blobs[key] ?? "{}"
                };
            }

            return result;
        }

        public static Dictionary<string, string> FromArray(SaveBlobDto[] blobs)
        {
            var map = new Dictionary<string, string>(StringComparer.Ordinal);
            if (blobs == null)
                return map;

            for (int i = 0; i < blobs.Length; i++)
            {
                SaveBlobDto blob = blobs[i];
                if (blob == null || string.IsNullOrEmpty(blob.key))
                    continue;
                map[blob.key] = string.IsNullOrEmpty(blob.json) ? "{}" : blob.json;
            }

            return map;
        }
    }
}
