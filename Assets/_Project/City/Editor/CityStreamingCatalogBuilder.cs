#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using Gabagool.City;

/// <summary>
/// Rebuilds Resources/GabagoolCity/streaming_catalog.json from committed manifests
/// and Ring 1 sector layouts. Menu: Tools > Gabagool > Performance > Rebuild Streaming Catalog
/// </summary>
public static class CityStreamingCatalogBuilder
{
    public const string CatalogAssetPath = "Assets/_Project/City/Resources/GabagoolCity/streaming_catalog.json";
    const string VegasManifestPath = "Assets/_Project/City/Data/vegas_manifest.json";
    const string CityManifestPath = "Assets/_Project/City/Data/city_manifest.json";
    const string Ring01Folder = "Assets/_Project/City/Data/ring01";

    [MenuItem("Tools/Gabagool/Performance/Rebuild Streaming Catalog")]
    public static void RebuildFromMenu()
    {
        string report = Rebuild();
        EditorUtility.DisplayDialog("Gabagool Streaming Catalog", report, "OK");
        Debug.Log(report);
    }

    public static string Rebuild()
    {
        var catalog = new CityStreamingCatalogData
        {
            id = "gabagool_streaming_catalog",
            cellSizeMeters = 128f,
            worldOffset = new CityStreamingOffset(),
            districts = System.Array.Empty<CityStreamingDistrict>()
        };

        var districts = new List<CityStreamingDistrict>();
        if (File.Exists(VegasManifestPath))
            AddVegasRings(File.ReadAllText(VegasManifestPath), districts);
        AddRing01(districts);
        if (File.Exists(CityManifestPath))
            AddFremont(File.ReadAllText(CityManifestPath), districts);

        int cells = 0;
        for (int i = 0; i < districts.Count; i++)
        {
            districts[i].cellCount = districts[i].cells != null ? districts[i].cells.Length : 0;
            cells += districts[i].cellCount;
        }

        catalog.districts = districts.ToArray();
        catalog.districtCount = districts.Count;
        catalog.cellCount = cells;

        Directory.CreateDirectory(Path.GetDirectoryName(CatalogAssetPath));
        File.WriteAllText(CatalogAssetPath, JsonUtility.ToJson(catalog, true) + "\n");
        AssetDatabase.ImportAsset(CatalogAssetPath);
        return "Wrote " + CatalogAssetPath + " with " + districts.Count + " districts and " + cells + " cells.";
    }

    static void AddVegasRings(string json, List<CityStreamingDistrict> districts)
    {
        VegasManifestDto manifest = JsonUtility.FromJson<VegasManifestDto>(json);
        if (manifest == null || manifest.rings == null)
            return;

        for (int i = 0; i < manifest.rings.Length; i++)
        {
            VegasRingDto ring = manifest.rings[i];
            if (ring == null || ring.cells == null || ring.cells.Length == 0)
                continue;

            var district = new CityStreamingDistrict
            {
                id = "vegas_r" + ring.index.ToString("00"),
                displayName = ring.displayName,
                kind = "vegas",
                includeByDefault = true,
                districtSceneName = string.IsNullOrEmpty(ring.districtSceneName)
                    ? "Vegas_R" + ring.index.ToString("00") + "_District"
                    : ring.districtSceneName,
                districtScenePath = ring.districtScenePath,
                worldOffset = manifest.worldOffset ?? new CityStreamingOffset(),
                cells = ConvertCells(ring.cells, "vegas_r" + ring.index.ToString("00"))
            };
            districts.Add(district);
        }
    }

    static void AddRing01(List<CityStreamingDistrict> districts)
    {
        for (int i = 0; i < districts.Count; i++)
        {
            if (districts[i].id == "vegas_r01")
                return;
        }

        if (!Directory.Exists(Ring01Folder))
            return;

        var cells = new List<CityStreamingCell>();
        var seen = new HashSet<string>();
        string[] layouts = Directory.GetFiles(Ring01Folder, "s*_layout.json");
        for (int i = 0; i < layouts.Length; i++)
        {
            RingLayoutDto layout = JsonUtility.FromJson<RingLayoutDto>(File.ReadAllText(layouts[i]));
            if (layout == null || layout.cells == null)
                continue;
            CityStreamingCell[] converted = ConvertCells(layout.cells, "vegas_r01");
            for (int c = 0; c < converted.Length; c++)
            {
                if (converted[c] == null || string.IsNullOrEmpty(converted[c].sceneName))
                    continue;
                if (!seen.Add(converted[c].sceneName))
                    continue;
                cells.Add(converted[c]);
            }
        }

        if (cells.Count == 0)
            return;

        districts.Add(new CityStreamingDistrict
        {
            id = "vegas_r01",
            displayName = "Surrounding Downtown, Arts District, Medical District",
            kind = "vegas",
            includeByDefault = true,
            districtSceneName = "Vegas_R01_District",
            districtScenePath = "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity",
            worldOffset = new CityStreamingOffset(),
            cells = cells.ToArray()
        });
    }

    static void AddFremont(string json, List<CityStreamingDistrict> districts)
    {
        CityManifestDto manifest = JsonUtility.FromJson<CityManifestDto>(json);
        if (manifest == null || manifest.districts == null)
            return;

        for (int i = 0; i < manifest.districts.Length; i++)
        {
            CityDistrictDto district = manifest.districts[i];
            if (district == null || district.id != "fremont" || district.cells == null)
                continue;

            districts.Add(new CityStreamingDistrict
            {
                id = "fremont",
                displayName = district.displayName,
                kind = "fremont",
                includeByDefault = false,
                districtSceneName = district.districtSceneName,
                districtScenePath = district.districtScenePath,
                worldOffset = district.worldOffset ?? new CityStreamingOffset(),
                cells = ConvertCells(district.cells, "fremont")
            });
        }
    }

    static CityStreamingCell[] ConvertCells(ManifestCellDto[] source, string districtId)
    {
        var cells = new CityStreamingCell[source.Length];
        for (int i = 0; i < source.Length; i++)
        {
            ManifestCellDto raw = source[i];
            cells[i] = new CityStreamingCell
            {
                districtId = districtId,
                x = raw.x,
                z = raw.z,
                sceneName = raw.sceneName,
                scenePath = raw.scenePath,
                minX = raw.minX,
                maxX = raw.maxX,
                minZ = raw.minZ,
                maxZ = raw.maxZ,
                buildingCount = raw.buildingCount,
                dressingCount = raw.dressingCount
            };
        }
        return cells;
    }

    [System.Serializable]
    class VegasManifestDto
    {
        public CityStreamingOffset worldOffset;
        public VegasRingDto[] rings;
    }

    [System.Serializable]
    class VegasRingDto
    {
        public string id;
        public int index;
        public string displayName;
        public string districtSceneName;
        public string districtScenePath;
        public ManifestCellDto[] cells;
    }

    [System.Serializable]
    class RingLayoutDto
    {
        public ManifestCellDto[] cells;
    }

    [System.Serializable]
    class CityManifestDto
    {
        public CityDistrictDto[] districts;
    }

    [System.Serializable]
    class CityDistrictDto
    {
        public string id;
        public string displayName;
        public string districtSceneName;
        public string districtScenePath;
        public CityStreamingOffset worldOffset;
        public ManifestCellDto[] cells;
    }

    [System.Serializable]
    class ManifestCellDto
    {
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
    }
}
#endif
