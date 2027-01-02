#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// <summary>
/// Builds a gray-block district scene from committed city_layout JSON.
/// Menu: Tools > Gabagool > Build District > Fremont
/// Visual children are the art-swap point for later Art_* prefabs.
/// </summary>
public static class CityDistrictBuilder
{
    const string CityRoot = "Assets/_Project/City";
    const string WrapperFolder = CityRoot + "/Prefabs/Wrappers";
    const float WallThickness = 0.3f;
    const float FloorThickness = 0.2f;
    const float RoofThickness = 0.3f;
    const float CounterWidth = 3f;
    const float CounterHeight = 1.05f;
    const float CounterDepth = 0.7f;
    const float GroundFloorHeight = 4.2f;

    static readonly StaticEditorFlags WalkableStaticFlags =
        StaticEditorFlags.ContributeGI |
        StaticEditorFlags.OccluderStatic |
        StaticEditorFlags.BatchingStatic |
        StaticEditorFlags.NavigationStatic |
        StaticEditorFlags.OccludeeStatic |
        StaticEditorFlags.OffMeshLinkGeneration |
        StaticEditorFlags.ReflectionProbeStatic;

    static readonly StaticEditorFlags ObstacleStaticFlags =
        StaticEditorFlags.ContributeGI |
        StaticEditorFlags.OccluderStatic |
        StaticEditorFlags.BatchingStatic |
        StaticEditorFlags.OccludeeStatic |
        StaticEditorFlags.OffMeshLinkGeneration |
        StaticEditorFlags.ReflectionProbeStatic;

    [MenuItem("Tools/Gabagool/Build District/Fremont")]
    public static void BuildFremontFromMenu()
    {
        BuildDistrict("fremont");
        EditorUtility.DisplayDialog("Gabagool District", "Rebuilt Fremont_District from fremont_layout.json.", "OK");
    }

    public static void BuildDistrict(string districtId)
    {
        string layoutPath = CityRoot + "/Data/" + districtId + "_layout.json";
        string json = File.ReadAllText(layoutPath);
        CityLayout layout = JsonUtility.FromJson<CityLayout>(json);
        if (layout == null || layout.buildings == null)
        {
            throw new IOException("Could not parse " + layoutPath);
        }

        EnsureFolders(districtId);
        MaterialSet mats = LoadMaterials();
        BuildWrapperTemplates(layout, mats);
        GameObject fastPrefab = BuildFastTravelPrefab(mats);

        string prefabFolder = CityRoot + "/Prefabs/" + Capitalize(districtId);
        var buildingPrefabs = new Dictionary<string, GameObject>();
        foreach (CityBuilding building in layout.buildings)
        {
            buildingPrefabs[building.id] = BuildAndSaveBuilding(building, layout, mats, prefabFolder);
        }

        BuildDistrictScenes(districtId, layout, mats, buildingPrefabs, fastPrefab);
        BuildBootstrapScene();
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        Debug.Log("Gabagool district rebuilt: " + districtId);
    }

    static string Capitalize(string id)
    {
        if (string.IsNullOrEmpty(id)) return id;
        return char.ToUpperInvariant(id[0]) + id.Substring(1);
    }

    static void EnsureFolders(string districtId)
    {
        CreateFolderIfMissing("Assets/_Project", "City");
        CreateFolderIfMissing(CityRoot, "Data");
        CreateFolderIfMissing(CityRoot, "Editor");
        CreateFolderIfMissing(CityRoot, "Fremont");
        CreateFolderIfMissing(CityRoot + "/Fremont", "Cells");
        CreateFolderIfMissing(CityRoot, "Prefabs");
        CreateFolderIfMissing(CityRoot + "/Prefabs", "Wrappers");
        CreateFolderIfMissing(CityRoot + "/Prefabs", Capitalize(districtId));
        CreateFolderIfMissing(CityRoot, Capitalize(districtId));
        CreateFolderIfMissing(CityRoot + "/" + Capitalize(districtId), "Cells");
    }

    static void CreateFolderIfMissing(string parent, string name)
    {
        string path = parent + "/" + name;
        if (!AssetDatabase.IsValidFolder(path)) AssetDatabase.CreateFolder(parent, name);
    }

    struct MaterialSet
    {
        public Material Ground, Street, Sidewalk, Building, Interior, Counter, Roof, Marker;
    }

    static MaterialSet LoadMaterials()
    {
        return new MaterialSet
        {
            Ground = LoadCityMat("M_City_Ground", "Mat_Ground"),
            Street = LoadCityMat("M_City_Asphalt", "Mat_Street"),
            Sidewalk = LoadCityMat("M_City_Sidewalk", "Mat_Sidewalk"),
            Building = LoadCityMat("M_City_Concrete", "Mat_Building"),
            Interior = LoadCityMat("M_City_Interior", "Mat_Interior"),
            Counter = LoadCityMat("M_City_Counter", "Mat_Counter"),
            Roof = LoadCityMat("M_City_Roof", "Mat_Roof"),
            Marker = LoadCityMat("M_City_Sign", "Mat_ScaleCheck"),
        };
    }

    static Material LoadCityMat(string cityName, string fallback)
    {
        Material mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/City/Materials/" + cityName + ".mat");
        if (mat != null) return mat;
        return AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Environment/Materials/" + fallback + ".mat");
    }

    static Material LoadMat(string name)
    {
        return AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Environment/Materials/" + name + ".mat");
    }

    static void BuildWrapperTemplates(CityLayout layout, MaterialSet mats)
    {
        SaveTemplate("Building_Commercial", "commercial", true, 12.6f, 10.8f, 8f, layout, mats);
        SaveTemplate("Building_Residential", "residential", false, 12.6f, 10.8f, 8f, layout, mats);
        SaveTemplate("Building_Tower", "tower", true, 12.6f, 10.8f, 28f, layout, mats);
        SaveTemplate("Building_Resort", "resort", true, 12.6f, 10.8f, 28f, layout, mats);
        SaveTemplate("Building_Solid", "solid", false, 12.6f, 10.8f, 8f, layout, mats);
    }

    static void SaveTemplate(string name, string archetype, bool enterable, float w, float d, float h, CityLayout layout, MaterialSet mats)
    {
        var spec = new CityBuilding
        {
            id = name,
            archetype = archetype,
            enterable = enterable,
            width = w,
            depth = d,
            height = h,
        };
        GameObject root = BuildBuilding(spec, layout, mats);
        root.name = name;
        PrefabUtility.SaveAsPrefabAsset(root, WrapperFolder + "/" + name + ".prefab");
        UnityEngine.Object.DestroyImmediate(root);
    }

    static GameObject BuildAndSaveBuilding(CityBuilding building, CityLayout layout, MaterialSet mats, string folder)
    {
        GameObject root = BuildBuilding(building, layout, mats);
        string path = folder + "/Bld_" + building.id + ".prefab";
        GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        UnityEngine.Object.DestroyImmediate(root);
        return prefab;
    }

    static GameObject BuildBuilding(CityBuilding building, CityLayout layout, MaterialSet mats)
    {
        var root = new GameObject("Bld_" + building.id);
        var visual = new GameObject("Visual");
        visual.transform.SetParent(root.transform, false);
        var swap = new GameObject("ArtSwapPoint");
        swap.transform.SetParent(root.transform, false);

        float w = building.width;
        float d = building.depth;
        float h = Mathf.Max(3.2f, building.height);
        if (building.enterable)
        {
            BuildEnterableVisual(visual.transform, building, layout, mats, w, d, h);
            var doorway = new GameObject("Doorway");
            doorway.transform.SetParent(root.transform, false);
            doorway.transform.localPosition = new Vector3(0f, layout.doorHeight * 0.5f, -d * 0.5f);
            if (building.archetype == "resort")
            {
                CreateSlot(root.transform, "BusinessSlot_Casino", new Vector3(-w * 0.25f, 0f, d * 0.5f - WallThickness - 0.45f - CounterDepth * 0.5f), mats);
                CreateSlot(root.transform, "BusinessSlot_HotelDesk", new Vector3(w * 0.25f, 0f, d * 0.5f - WallThickness - 0.45f - CounterDepth * 0.5f), mats);
                CreateSlot(root.transform, "BusinessSlot_Restaurant", new Vector3(-w * 0.25f, 0f, 0f), mats);
                CreateSlot(root.transform, "BusinessSlot_Shop", new Vector3(w * 0.25f, 0f, 0f), mats);
            }
            else
            {
                float cz = d * 0.5f - WallThickness - 0.45f - CounterDepth * 0.5f;
                CreateCounterAndRegister(root.transform, "", new Vector3(0f, 0f, cz), mats);
            }
        }
        else
        {
            CreateBox("Body", visual.transform, new Vector3(0f, h * 0.5f, 0f), new Vector3(w, h, d), mats.Building, ObstacleStaticFlags);
            CreateBox("Roof", visual.transform, new Vector3(0f, h + RoofThickness * 0.5f, 0f), new Vector3(w, RoofThickness, d), mats.Roof, ObstacleStaticFlags);
        }

        AttachGeneratedLods(visual.transform, building);
        GameObjectUtility.SetStaticEditorFlags(root, ObstacleStaticFlags);
        return root;
    }

    static void AttachGeneratedLods(Transform visual, CityBuilding building)
    {
        var renderers = new List<Renderer>();
        for (int lod = 0; lod < 3; lod++)
        {
            string path = "Assets/_Project/City/Meshes/Fremont/Bld_" + building.id + "_LOD" + lod + ".obj";
            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh == null) continue;
            var go = new GameObject("LOD" + lod);
            go.transform.SetParent(visual, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = LoadFacadeMaterials(mesh.subMeshCount, building);
            GameObjectUtility.SetStaticEditorFlags(go, ObstacleStaticFlags);
            renderers.Add(mr);
        }
        if (renderers.Count == 0) return;
        LODGroup group = visual.gameObject.GetComponent<LODGroup>();
        if (group == null) group = visual.gameObject.AddComponent<LODGroup>();
        var lods = new LOD[renderers.Count];
        float[] heights = { 0.28f, 0.1f, 0.02f };
        for (int i = 0; i < renderers.Count; i++)
        {
            lods[i] = new LOD(heights[Mathf.Min(i, heights.Length - 1)], new[] { renderers[i] });
        }
        group.SetLODs(lods);
        group.RecalculateBounds();
        group.fadeMode = LODFadeMode.CrossFade;
    }

    static Material[] LoadFacadeMaterials(int subMeshCount, CityBuilding building)
    {
        Material wall = LoadCityMat("M_City_Stucco", "Mat_Building");
        if (building.archetype == "tower") wall = LoadCityMat("M_City_Concrete", "Mat_Building");
        else if ((building.seed & 1) == 0) wall = LoadCityMat("M_City_Brick", "Mat_Building");
        Material[] slots =
        {
            wall,
            LoadCityMat("M_City_Trim", "Mat_Building"),
            LoadCityMat("M_City_Glass", "Mat_Building"),
            LoadCityMat("M_City_Metal", "Mat_Roof"),
            LoadCityMat("M_City_Roof", "Mat_Roof"),
            LoadCityMat("M_City_Neon", "Mat_ScaleCheck"),
            LoadCityMat("M_City_Sign", "Mat_ScaleCheck"),
        };
        int n = Mathf.Max(1, subMeshCount);
        var mats = new Material[n];
        for (int i = 0; i < n; i++) mats[i] = slots[Mathf.Min(i, slots.Length - 1)];
        return mats;
    }

    static void BuildEnterableVisual(Transform visual, CityBuilding building, CityLayout layout, MaterialSet mats, float w, float d, float h)
    {
        float wallH = building.archetype == "commercial" ? Mathf.Clamp(h, 3.2f, 8f) : GroundFloorHeight;
        if (building.archetype == "tower" || building.archetype == "resort") wallH = GroundFloorHeight;
        float interiorH = wallH - RoofThickness;
        float halfW = w * 0.5f;
        float halfD = d * 0.5f;
        CreateBox("Floor", visual, new Vector3(0f, -FloorThickness * 0.5f, 0f), new Vector3(w, FloorThickness, d), mats.Interior, WalkableStaticFlags);
        CreateBox("Roof", visual, new Vector3(0f, interiorH + RoofThickness * 0.5f, 0f), new Vector3(w, RoofThickness, d), mats.Roof, ObstacleStaticFlags);
        CreateBox("Wall_Back", visual, new Vector3(0f, interiorH * 0.5f, halfD - WallThickness * 0.5f), new Vector3(w, interiorH, WallThickness), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Left", visual, new Vector3(-halfW + WallThickness * 0.5f, interiorH * 0.5f, 0f), new Vector3(WallThickness, interiorH, Mathf.Max(0.2f, d - WallThickness * 2f)), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Right", visual, new Vector3(halfW - WallThickness * 0.5f, interiorH * 0.5f, 0f), new Vector3(WallThickness, interiorH, Mathf.Max(0.2f, d - WallThickness * 2f)), mats.Building, ObstacleStaticFlags);

        float side = Mathf.Max(0.2f, halfW - layout.doorWidth * 0.5f);
        float frontZ = -halfD + WallThickness * 0.5f;
        CreateBox("Wall_Front_Left", visual, new Vector3(-halfW + side * 0.5f, interiorH * 0.5f, frontZ), new Vector3(side, interiorH, WallThickness), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Front_Right", visual, new Vector3(halfW - side * 0.5f, interiorH * 0.5f, frontZ), new Vector3(side, interiorH, WallThickness), mats.Building, ObstacleStaticFlags);
        float headerH = Mathf.Max(0.2f, interiorH - layout.doorHeight);
        CreateBox("Wall_Front_Header", visual, new Vector3(0f, layout.doorHeight + headerH * 0.5f, frontZ), new Vector3(layout.doorWidth, headerH, WallThickness), mats.Building, ObstacleStaticFlags);

        if ((building.archetype == "tower" || building.archetype == "resort") && h > wallH + 0.5f)
        {
            float upperH = h - wallH;
            CreateBox("UpperFacade", visual, new Vector3(0f, wallH + upperH * 0.5f, 0f), new Vector3(w, upperH, d), mats.Building, ObstacleStaticFlags);
        }
    }

    static void CreateSlot(Transform root, string name, Vector3 localPos, MaterialSet mats)
    {
        var slot = new GameObject(name);
        slot.transform.SetParent(root, false);
        slot.transform.localPosition = localPos;
        CreateCounterAndRegister(slot.transform, "", Vector3.zero, mats);
    }

    static void CreateCounterAndRegister(Transform parent, string prefix, Vector3 localPos, MaterialSet mats)
    {
        string counterName = string.IsNullOrEmpty(prefix) ? "Counter" : prefix + "_Counter";
        string registerName = string.IsNullOrEmpty(prefix) ? "RegisterPoint" : prefix + "_RegisterPoint";
        CreateBox(counterName, parent, localPos + new Vector3(0f, CounterHeight * 0.5f, 0f), new Vector3(CounterWidth, CounterHeight, CounterDepth), mats.Counter, ObstacleStaticFlags);
        var register = new GameObject(registerName);
        register.transform.SetParent(parent, false);
        register.transform.localPosition = localPos + new Vector3(0f, CounterHeight, 0f);
        register.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
    }

    static GameObject BuildFastTravelPrefab(MaterialSet mats)
    {
        var root = new GameObject("FastTravel_Marker");
        var visual = new GameObject("Visual");
        visual.transform.SetParent(root.transform, false);
        CreateBox("Base", visual.transform, new Vector3(0f, 0.15f, 0f), new Vector3(3.6f, 0.3f, 1.8f), mats.Sidewalk, WalkableStaticFlags);
        CreateBox("Kiosk", visual.transform, new Vector3(0f, 1.3f, 0f), new Vector3(1.2f, 2.2f, 0.6f), mats.Marker, ObstacleStaticFlags);
        CreateBox("Sign", visual.transform, new Vector3(0f, 2.6f, 0f), new Vector3(2.4f, 0.5f, 0.2f), mats.Marker, ObstacleStaticFlags);
        var point = new GameObject("FastTravelPoint");
        point.transform.SetParent(root.transform, false);
        point.transform.localPosition = new Vector3(0f, 0.3f, 1.2f);
        var swap = new GameObject("ArtSwapPoint");
        swap.transform.SetParent(root.transform, false);
        GameObjectUtility.SetStaticEditorFlags(root, ObstacleStaticFlags);
        GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, WrapperFolder + "/FastTravel_Marker.prefab");
        UnityEngine.Object.DestroyImmediate(root);
        return prefab;
    }

    static Vector3 OffsetOf(CityLayout layout)
    {
        if (layout.worldOffset == null) return Vector3.zero;
        return new Vector3(layout.worldOffset.x, layout.worldOffset.y, layout.worldOffset.z);
    }

    static void BuildDistrictScenes(string districtId, CityLayout layout, MaterialSet mats, Dictionary<string, GameObject> prefabs, GameObject fastPrefab)
    {
        string cap = Capitalize(districtId);
        Vector3 worldOffset = OffsetOf(layout);

        Scene district = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var environment = new GameObject(cap + "_District");
        environment.transform.position = worldOffset;
        float groundW = layout.maxX - layout.minX;
        float groundD = layout.maxZ - layout.minZ;
        CreateBox("Ground", environment.transform, new Vector3((layout.minX + layout.maxX) * 0.5f, -0.35f, (layout.minZ + layout.maxZ) * 0.5f), new Vector3(groundW, 0.4f, groundD), mats.Ground, ObstacleStaticFlags);
        GameObject fast = (GameObject)PrefabUtility.InstantiatePrefab(fastPrefab, environment.transform);
        fast.name = "FastTravel_Marker";
        fast.transform.localPosition = new Vector3(layout.fastTravel.x, layout.fastTravel.y, layout.fastTravel.z);
        fast.transform.localRotation = Quaternion.Euler(0f, layout.fastTravel.yawDeg, 0f);
        EditorSceneManager.SaveScene(district, CityRoot + "/" + cap + "/" + cap + "_District.unity");

        var cellKeys = new HashSet<string>();
        foreach (CityBuilding building in layout.buildings) cellKeys.Add(building.cellX + "_" + building.cellZ);

        int streetI = 0;
        int walkI = 0;
        var streetsByCell = new Dictionary<string, List<RoadSeg>>();
        var walksByCell = new Dictionary<string, List<RoadSeg>>();
        foreach (CityRoad road in layout.roads)
        {
            if (road.points == null) continue;
            for (int i = 0; i < road.points.Length - 1; i++)
            {
                Vector2 a = new Vector2(road.points[i].x, road.points[i].z);
                Vector2 b = new Vector2(road.points[i + 1].x, road.points[i + 1].z);
                Vector2 delta = b - a;
                float length = delta.magnitude;
                if (length < 1f) continue;
                Vector2 mid = (a + b) * 0.5f;
                float yaw = Mathf.Atan2(delta.x, delta.y) * Mathf.Rad2Deg;
                streetI++;
                string streetCell = Mathf.FloorToInt(mid.x / layout.cellSizeMeters) + "_" + Mathf.FloorToInt(mid.y / layout.cellSizeMeters);
                cellKeys.Add(streetCell);
                AddSeg(streetsByCell, streetCell, new RoadSeg { name = "Street_" + streetI.ToString("000"), x = mid.x, z = mid.y, width = road.width, length = length, yaw = yaw, y = -0.1f, height = 0.2f });

                Vector2 n = new Vector2(delta.y, -delta.x).normalized;
                float side = road.width * 0.5f + layout.sidewalkWidth * 0.5f;
                walkI++;
                Vector2 left = mid + n * side;
                string leftCell = Mathf.FloorToInt(left.x / layout.cellSizeMeters) + "_" + Mathf.FloorToInt(left.y / layout.cellSizeMeters);
                cellKeys.Add(leftCell);
                AddSeg(walksByCell, leftCell, new RoadSeg { name = "Sidewalk_" + walkI.ToString("000") + "_L", x = left.x, z = left.y, width = layout.sidewalkWidth, length = length, yaw = yaw, y = layout.sidewalkHeight * 0.5f, height = layout.sidewalkHeight });
                walkI++;
                Vector2 right = mid - n * side;
                string rightCell = Mathf.FloorToInt(right.x / layout.cellSizeMeters) + "_" + Mathf.FloorToInt(right.y / layout.cellSizeMeters);
                cellKeys.Add(rightCell);
                AddSeg(walksByCell, rightCell, new RoadSeg { name = "Sidewalk_" + walkI.ToString("000") + "_R", x = right.x, z = right.y, width = layout.sidewalkWidth, length = length, yaw = yaw, y = layout.sidewalkHeight * 0.5f, height = layout.sidewalkHeight });
            }
        }

        string cellFolder = CityRoot + "/" + cap + "/Cells";
        foreach (string key in cellKeys)
        {
            string[] parts = key.Split('_');
            int cx = int.Parse(parts[0]);
            int cz = int.Parse(parts[1]);
            Scene cellScene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject(cap + "_Cell_" + cx + "_" + cz);
            root.transform.position = worldOffset;
            var roadsRoot = new GameObject("Roads");
            roadsRoot.transform.SetParent(root.transform, false);
            var walksRoot = new GameObject("Sidewalks");
            walksRoot.transform.SetParent(root.transform, false);
            var bldRoot = new GameObject("Buildings");
            bldRoot.transform.SetParent(root.transform, false);

            if (streetsByCell.ContainsKey(key))
            {
                foreach (RoadSeg seg in streetsByCell[key])
                {
                    GameObject street = CreateBox(seg.name, roadsRoot.transform, new Vector3(seg.x, seg.y, seg.z), new Vector3(seg.width, seg.height, seg.length), mats.Street, WalkableStaticFlags);
                    street.transform.localRotation = Quaternion.Euler(0f, seg.yaw, 0f);
                }
            }
            if (walksByCell.ContainsKey(key))
            {
                foreach (RoadSeg seg in walksByCell[key])
                {
                    GameObject walk = CreateBox(seg.name, walksRoot.transform, new Vector3(seg.x, seg.y, seg.z), new Vector3(seg.width, seg.height, seg.length), mats.Sidewalk, WalkableStaticFlags);
                    walk.transform.localRotation = Quaternion.Euler(0f, seg.yaw, 0f);
                }
            }
            foreach (CityBuilding building in layout.buildings)
            {
                if (building.cellX != cx || building.cellZ != cz) continue;
                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefabs[building.id], bldRoot.transform);
                instance.name = "Bld_" + building.id;
                instance.transform.localPosition = new Vector3(building.centerX, layout.sidewalkHeight, building.centerZ);
                instance.transform.localRotation = Quaternion.Euler(0f, building.yawDeg, 0f);
            }
            EditorSceneManager.SaveScene(cellScene, cellFolder + "/" + cap + "_Cell_" + cx + "_" + cz + ".unity");
        }
    }

    struct RoadSeg
    {
        public string name;
        public float x, y, z, width, height, length, yaw;
    }

    static void AddSeg(Dictionary<string, List<RoadSeg>> map, string key, RoadSeg seg)
    {
        if (!map.ContainsKey(key)) map[key] = new List<RoadSeg>();
        map[key].Add(seg);
    }

    static void BuildBootstrapScene()
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.38f, 0.52f, 0.78f);
        RenderSettings.ambientEquatorColor = new Color(0.55f, 0.48f, 0.42f);
        RenderSettings.ambientGroundColor = new Color(0.22f, 0.16f, 0.12f);
        RenderSettings.ambientIntensity = 1.05f;
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogColor = new Color(0.72f, 0.64f, 0.54f);
        RenderSettings.fogDensity = 0.0024f;
        var lighting = new GameObject("Lighting");
        CreateSun(lighting.transform);
        CreateCamera();
        CreateGlobalVolume();
        EditorSceneManager.SaveScene(scene, CityRoot + "/City_Bootstrap.unity");
    }

    static GameObject CreateBox(string name, Transform parent, Vector3 localPosition, Vector3 scale, Material material, StaticEditorFlags staticFlags)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPosition;
        go.transform.localRotation = Quaternion.identity;
        go.transform.localScale = scale;
        go.GetComponent<MeshRenderer>().sharedMaterial = material;
        GameObjectUtility.SetStaticEditorFlags(go, staticFlags);
        return go;
    }

    static void CreateCamera()
    {
        var cameraGo = new GameObject("Main Camera");
        cameraGo.tag = "MainCamera";
        cameraGo.transform.position = new Vector3(40f, 55f, -90f);
        cameraGo.transform.LookAt(new Vector3(0f, 2f, 0f));
        var camera = cameraGo.AddComponent<Camera>();
        camera.clearFlags = CameraClearFlags.Skybox;
        camera.fieldOfView = 60f;
        camera.nearClipPlane = 0.3f;
        camera.farClipPlane = 2000f;
        cameraGo.AddComponent<AudioListener>();
    }

    static void CreateSun(Transform parent)
    {
        var lightGo = new GameObject("Directional Light");
        lightGo.transform.SetParent(parent, false);
        lightGo.transform.rotation = Quaternion.Euler(14f, -32f, 0f);
        var light = lightGo.AddComponent<Light>();
        light.type = LightType.Directional;
        light.intensity = 2.05f;
        light.color = new Color(1f, 0.78f, 0.52f);
        light.shadows = LightShadows.Soft;
        light.shadowStrength = 0.92f;
        light.shadowBias = 0.04f;
        light.shadowNormalBias = 0.32f;
        light.useColorTemperature = true;
        light.colorTemperature = 3400f;
    }

    static void CreateGlobalVolume()
    {
        var volumeGo = new GameObject("Global Volume");
        var volume = volumeGo.AddComponent<UnityEngine.Rendering.Volume>();
        volume.isGlobal = true;
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset");
        if (profile == null) profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/_Project/City/Lighting/City_DayProfile.asset");
        if (profile == null) profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Settings/SampleSceneProfile.asset");
        if (profile != null) volume.sharedProfile = profile;
    }
}
#endif
