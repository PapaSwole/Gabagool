#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// <summary>
/// Deterministic gray-block builder for Phase 1 Block 01.
/// Menu: Tools > Gabagool > Build Block01
/// Regenerates materials, Building_01-04 prefabs, and Block01_Environment.unity.
/// </summary>
public static class Block01EnvironmentBuilder
{
    const string EnvironmentRoot = "Assets/_Project/Environment";
    const string PrefabFolder = EnvironmentRoot + "/Prefabs";
    const string MaterialFolder = EnvironmentRoot + "/Materials";
    const string ScenePath = EnvironmentRoot + "/Block01_Environment.unity";

    const float StreetLength = 120f;
    const float StreetWidth = 12f;
    const float SidewalkWidth = 3.5f;
    const float SidewalkHeight = 0.15f;
    const float WallThickness = 0.3f;
    const float FloorThickness = 0.2f;
    const float RoofThickness = 0.3f;
    const float BuildingHeight = 8f;
    const float DoorWidth = 2.4f;
    const float DoorHeight = 2.8f;
    const float CounterWidth = 3f;
    const float CounterHeight = 1.05f;
    const float CounterDepth = 0.7f;
    const float BuildingGap = 1f;
    const float InteriorWallHeight = BuildingHeight - RoofThickness;
    const int NavigationStaticBit = (int)StaticEditorFlags.NavigationStatic;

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

    struct BuildingSpec
    {
        public string Name;
        public float Width;
        public float Depth;
    }

    static readonly BuildingSpec[] Buildings =
    {
        new BuildingSpec { Name = "Building_01", Width = 12f, Depth = 10f },
        new BuildingSpec { Name = "Building_02", Width = 10f, Depth = 12f },
        new BuildingSpec { Name = "Building_03", Width = 14f, Depth = 10f },
        new BuildingSpec { Name = "Building_04", Width = 11f, Depth = 11f },
    };

    [MenuItem("Tools/Gabagool/Build Block01")]
    public static void BuildFromMenu()
    {
        Build();
        EditorUtility.DisplayDialog(
            "Gabagool Block01",
            "Rebuilt Block01_Environment, Building_01-04 prefabs, and gray-block materials.",
            "OK");
    }

    [MenuItem("Tools/Gabagool/Validate Block01")]
    public static void ValidateFromMenu()
    {
        string report = Validate();
        EditorUtility.DisplayDialog("Gabagool Block01 Validation", report, "OK");
        Debug.Log(report);
    }

    public static void Build()
    {
        EnsureFolders();
        MaterialSet mats = EnsureMaterials();
        GameObject[] prefabs = new GameObject[Buildings.Length];
        for (int i = 0; i < Buildings.Length; i++)
        {
            prefabs[i] = BuildAndSavePrefab(Buildings[i], mats);
        }

        BuildScene(mats, prefabs);
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        Debug.Log("Gabagool Block01 environment rebuilt.");
    }

    public static string Validate()
    {
        var sb = new System.Text.StringBuilder();
        sb.AppendLine("Block01 validation");
        int pass = 0;
        int fail = 0;

        void Check(bool ok, string label)
        {
            if (ok) pass++;
            else fail++;
            sb.AppendLine((ok ? "PASS: " : "FAIL: ") + label);
        }

        Check(File.Exists(ScenePath), "Scene exists at " + ScenePath);
        for (int i = 0; i < Buildings.Length; i++)
        {
            string path = PrefabFolder + "/" + Buildings[i].Name + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Check(prefab != null, "Prefab " + Buildings[i].Name);
            if (prefab == null) continue;

            Transform doorway = prefab.transform.Find("Doorway");
            Transform floor = prefab.transform.Find("Floor");
            Transform counter = prefab.transform.Find("Counter");
            Check(doorway != null, Buildings[i].Name + " has Doorway marker");
            Check(floor != null, Buildings[i].Name + " has Floor");
            Check(prefab.transform.Find("Roof") != null, Buildings[i].Name + " has Roof");
            Check(counter != null, Buildings[i].Name + " has Counter");
            Check(Buildings[i].Width >= 10f && Buildings[i].Width <= 14f, Buildings[i].Name + " width 10-14 m");
            Check(DoorWidth >= 2f && DoorHeight >= 2.5f, Buildings[i].Name + " doorway at least 2 x 2.5 m");
            Check(DoorWidth > 1.05f && DoorHeight > 2.05f, Buildings[i].Name + " doorway clears a 1x2x1 m cube");
            Check(floor != null && IsNavigationStatic(floor.gameObject), Buildings[i].Name + " Floor is Navigation Static");
            CheckRegisterPoint(Check, prefab.transform, Buildings[i].Name);
        }

        ValidateSceneWalkablesAndRegisters(Check);

        sb.AppendLine(fail == 0 ? "All checks passed (" + pass + ")." : fail + " check(s) failed, " + pass + " passed.");
        return sb.ToString();
    }

    static void ValidateSceneWalkablesAndRegisters(System.Action<bool, string> check)
    {
        var sceneAsset = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
        check(sceneAsset != null, "Scene asset loads");
        if (sceneAsset == null) return;

        Scene scene = SceneManager.GetSceneByPath(ScenePath);
        bool openedHere = false;
        if (!scene.IsValid() || !scene.isLoaded)
        {
            scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
            openedHere = true;
        }

        try
        {
            CheckNamedNavigationStatic(check, scene, "Street");
            CheckNamedNavigationStatic(check, scene, "Sidewalk_North");
            CheckNamedNavigationStatic(check, scene, "Sidewalk_South");

            for (int i = 0; i < Buildings.Length; i++)
            {
                GameObject building = FindInScene(scene, Buildings[i].Name);
                check(building != null, "Scene instance " + Buildings[i].Name);
                if (building == null) continue;

                Transform floor = building.transform.Find("Floor");
                check(floor != null && IsNavigationStatic(floor.gameObject), "Scene " + Buildings[i].Name + " Floor is Navigation Static");
                CheckRegisterPoint(check, building.transform, "Scene " + Buildings[i].Name);
            }
        }
        finally
        {
            if (openedHere && scene.IsValid())
            {
                EditorSceneManager.CloseScene(scene, true);
            }
        }
    }

    static void CheckNamedNavigationStatic(System.Action<bool, string> check, Scene scene, string name)
    {
        GameObject go = FindInScene(scene, name);
        check(go != null, "Scene has " + name);
        check(go != null && IsNavigationStatic(go), name + " is Navigation Static");
    }

    static void CheckRegisterPoint(System.Action<bool, string> check, Transform building, string label)
    {
        Transform[] registers = FindNamedChildren(building, "RegisterPoint");
        check(registers.Length == 1, label + " has exactly one RegisterPoint");
        if (registers.Length != 1) return;

        Transform register = registers[0];
        Transform counter = building.Find("Counter");
        Transform doorway = building.Find("Doorway");
        check(counter != null, label + " Counter exists for RegisterPoint");
        if (counter == null) return;

        float counterTop = counter.localPosition.y + counter.localScale.y * 0.5f;
        bool aboveCounter =
            Mathf.Abs(register.localPosition.x - counter.localPosition.x) < 0.05f &&
            Mathf.Abs(register.localPosition.z - counter.localPosition.z) < 0.05f &&
            Mathf.Abs(register.localPosition.y - counterTop) < 0.05f;
        check(aboveCounter, label + " RegisterPoint sits on top of the Counter");

        Vector3 toCustomer = doorway != null
            ? (doorway.position - register.position)
            : building.TransformDirection(Vector3.back);
        toCustomer.y = 0f;
        bool facesCustomer = toCustomer.sqrMagnitude > 0.0001f &&
            Vector3.Dot(register.forward, toCustomer.normalized) > 0.9f;
        check(facesCustomer, label + " RegisterPoint forward faces the doorway/customer side");
    }

    static Transform[] FindNamedChildren(Transform root, string name)
    {
        var found = new System.Collections.Generic.List<Transform>();
        foreach (Transform child in root)
        {
            if (child.name == name) found.Add(child);
        }
        return found.ToArray();
    }

    static GameObject FindInScene(Scene scene, string name)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            Transform match = FindDeep(root.transform, name);
            if (match != null) return match.gameObject;
        }
        return null;
    }

    static Transform FindDeep(Transform root, string name)
    {
        if (root.name == name) return root;
        foreach (Transform child in root)
        {
            Transform match = FindDeep(child, name);
            if (match != null) return match;
        }
        return null;
    }

    static bool IsNavigationStatic(GameObject go)
    {
        StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(go);
        return ((int)flags & NavigationStaticBit) != 0;
    }

    struct MaterialSet
    {
        public Material Ground;
        public Material Street;
        public Material Sidewalk;
        public Material Building;
        public Material Interior;
        public Material Counter;
        public Material Roof;
        public Material ScaleCheck;
    }

    static void EnsureFolders()
    {
        CreateFolderIfMissing("Assets", "_Project");
        CreateFolderIfMissing("Assets/_Project", "Environment");
        CreateFolderIfMissing(EnvironmentRoot, "Prefabs");
        CreateFolderIfMissing(EnvironmentRoot, "Materials");
        CreateFolderIfMissing(EnvironmentRoot, "Editor");
    }

    static void CreateFolderIfMissing(string parent, string name)
    {
        string path = parent + "/" + name;
        if (!AssetDatabase.IsValidFolder(path))
        {
            AssetDatabase.CreateFolder(parent, name);
        }
    }

    static MaterialSet EnsureMaterials()
    {
        return new MaterialSet
        {
            Ground = GetOrCreateMaterial("Mat_Ground", new Color(0.38f, 0.38f, 0.36f)),
            Street = GetOrCreateMaterial("Mat_Street", new Color(0.22f, 0.22f, 0.23f)),
            Sidewalk = GetOrCreateMaterial("Mat_Sidewalk", new Color(0.55f, 0.55f, 0.54f)),
            Building = GetOrCreateMaterial("Mat_Building", new Color(0.62f, 0.62f, 0.62f)),
            Interior = GetOrCreateMaterial("Mat_Interior", new Color(0.72f, 0.72f, 0.70f)),
            Counter = GetOrCreateMaterial("Mat_Counter", new Color(0.45f, 0.42f, 0.38f)),
            Roof = GetOrCreateMaterial("Mat_Roof", new Color(0.40f, 0.40f, 0.41f)),
            ScaleCheck = GetOrCreateMaterial("Mat_ScaleCheck", new Color(0.92f, 0.55f, 0.12f)),
        };
    }

    static Material GetOrCreateMaterial(string name, Color color)
    {
        string path = MaterialFolder + "/" + name + ".mat";
        var existing = AssetDatabase.LoadAssetAtPath<Material>(path);
        Shader shader = Shader.Find("Universal Render Pipeline/Lit");
        if (shader == null) shader = Shader.Find("Standard");

        if (existing != null)
        {
            existing.shader = shader;
            existing.SetColor("_BaseColor", color);
            existing.SetColor("_Color", color);
            existing.SetFloat("_Smoothness", 0.15f);
            EditorUtility.SetDirty(existing);
            return existing;
        }

        var mat = new Material(shader) { name = name };
        mat.SetColor("_BaseColor", color);
        mat.SetColor("_Color", color);
        mat.SetFloat("_Smoothness", 0.15f);
        AssetDatabase.CreateAsset(mat, path);
        return mat;
    }

    static GameObject BuildAndSavePrefab(BuildingSpec spec, MaterialSet mats)
    {
        GameObject root = BuildBuilding(spec, mats);
        string path = PrefabFolder + "/" + spec.Name + ".prefab";
        GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        Object.DestroyImmediate(root);
        return prefab;
    }

    static GameObject BuildBuilding(BuildingSpec spec, MaterialSet mats)
    {
        var root = new GameObject(spec.Name);
        float w = spec.Width;
        float d = spec.Depth;
        float halfW = w * 0.5f;
        float halfD = d * 0.5f;
        float wallY = InteriorWallHeight * 0.5f;

        CreateBox("Floor", root.transform, new Vector3(0f, -FloorThickness * 0.5f, 0f), new Vector3(w, FloorThickness, d), mats.Interior, WalkableStaticFlags);
        CreateBox("Roof", root.transform, new Vector3(0f, InteriorWallHeight + RoofThickness * 0.5f, 0f), new Vector3(w, RoofThickness, d), mats.Roof, ObstacleStaticFlags);
        CreateBox("Wall_Back", root.transform, new Vector3(0f, wallY, halfD - WallThickness * 0.5f), new Vector3(w, InteriorWallHeight, WallThickness), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Left", root.transform, new Vector3(-halfW + WallThickness * 0.5f, wallY, 0f), new Vector3(WallThickness, InteriorWallHeight, d - WallThickness * 2f), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Right", root.transform, new Vector3(halfW - WallThickness * 0.5f, wallY, 0f), new Vector3(WallThickness, InteriorWallHeight, d - WallThickness * 2f), mats.Building, ObstacleStaticFlags);

        float sideWidth = halfW - DoorWidth * 0.5f;
        float leftCenterX = -halfW + sideWidth * 0.5f;
        float rightCenterX = halfW - sideWidth * 0.5f;
        float frontZ = -halfD + WallThickness * 0.5f;
        CreateBox("Wall_Front_Left", root.transform, new Vector3(leftCenterX, wallY, frontZ), new Vector3(sideWidth, InteriorWallHeight, WallThickness), mats.Building, ObstacleStaticFlags);
        CreateBox("Wall_Front_Right", root.transform, new Vector3(rightCenterX, wallY, frontZ), new Vector3(sideWidth, InteriorWallHeight, WallThickness), mats.Building, ObstacleStaticFlags);

        float headerHeight = InteriorWallHeight - DoorHeight;
        CreateBox("Wall_Front_Header", root.transform, new Vector3(0f, DoorHeight + headerHeight * 0.5f, frontZ), new Vector3(DoorWidth, headerHeight, WallThickness), mats.Building, ObstacleStaticFlags);

        float counterZ = halfD - WallThickness - 0.45f - CounterDepth * 0.5f;
        CreateBox("Counter", root.transform, new Vector3(0f, CounterHeight * 0.5f, counterZ), new Vector3(CounterWidth, CounterHeight, CounterDepth), mats.Counter, ObstacleStaticFlags);

        var register = new GameObject("RegisterPoint");
        register.transform.SetParent(root.transform, false);
        register.transform.localPosition = new Vector3(0f, CounterHeight, counterZ);
        register.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);

        var doorway = new GameObject("Doorway");
        doorway.transform.SetParent(root.transform, false);
        doorway.transform.localPosition = new Vector3(0f, DoorHeight * 0.5f, -halfD);

        GameObjectUtility.SetStaticEditorFlags(root, ObstacleStaticFlags);
        return root;
    }

    static void BuildScene(MaterialSet mats, GameObject[] prefabs)
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.55f, 0.58f, 0.62f);
        RenderSettings.ambientEquatorColor = new Color(0.42f, 0.42f, 0.40f);
        RenderSettings.ambientGroundColor = new Color(0.22f, 0.21f, 0.19f);
        RenderSettings.ambientIntensity = 1f;
        RenderSettings.subtractiveShadowColor = new Color(0.42f, 0.478f, 0.627f);

        var environment = new GameObject("Block01_Environment");
        var lighting = new GameObject("Lighting");
        lighting.transform.SetParent(environment.transform, false);

        CreateBox("Ground", environment.transform, new Vector3(0f, -0.35f, 0f), new Vector3(180f, 0.4f, 90f), mats.Ground, ObstacleStaticFlags);
        CreateBox("Street", environment.transform, new Vector3(0f, -0.1f, 0f), new Vector3(StreetLength, 0.2f, StreetWidth), mats.Street, WalkableStaticFlags);

        float sidewalkCenterZ = StreetWidth * 0.5f + SidewalkWidth * 0.5f;
        CreateBox("Sidewalk_North", environment.transform, new Vector3(0f, SidewalkHeight * 0.5f, sidewalkCenterZ), new Vector3(StreetLength, SidewalkHeight, SidewalkWidth), mats.Sidewalk, WalkableStaticFlags);
        CreateBox("Sidewalk_South", environment.transform, new Vector3(0f, SidewalkHeight * 0.5f, -sidewalkCenterZ), new Vector3(StreetLength, SidewalkHeight, SidewalkWidth), mats.Sidewalk, WalkableStaticFlags);

        var buildingsRoot = new GameObject("Buildings");
        buildingsRoot.transform.SetParent(environment.transform, false);

        float totalWidth = 0f;
        for (int i = 0; i < Buildings.Length; i++) totalWidth += Buildings[i].Width;
        totalWidth += BuildingGap * (Buildings.Length - 1);

        float cursor = -totalWidth * 0.5f;
        float frontZ = StreetWidth * 0.5f + SidewalkWidth;
        for (int i = 0; i < Buildings.Length; i++)
        {
            float x = cursor + Buildings[i].Width * 0.5f;
            float z = frontZ + Buildings[i].Depth * 0.5f;
            GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefabs[i], buildingsRoot.transform);
            instance.name = Buildings[i].Name;
            instance.transform.position = new Vector3(x, SidewalkHeight, z);

            var interiorLight = new GameObject(Buildings[i].Name + "_InteriorLight");
            interiorLight.transform.SetParent(lighting.transform, false);
            interiorLight.transform.position = new Vector3(x, SidewalkHeight + 3.2f, z);
            var point = interiorLight.AddComponent<Light>();
            point.type = LightType.Point;
            point.range = 12f;
            point.intensity = 4.5f;
            point.color = new Color(1f, 0.96f, 0.90f);
            point.shadows = LightShadows.Soft;
            AddUrpLightData(interiorLight);

            cursor += Buildings[i].Width + BuildingGap;
        }

        CreateBox("ScaleCheck_1x2x1", environment.transform, new Vector3(-22f, SidewalkHeight + 1f, 7.6f), new Vector3(1f, 2f, 1f), mats.ScaleCheck, 0);

        CreateCamera();
        CreateSun(lighting.transform);
        CreateGlobalVolume();

        EditorSceneManager.SaveScene(scene, ScenePath);
    }

    static GameObject CreateBox(string name, Transform parent, Vector3 localPosition, Vector3 scale, Material material, StaticEditorFlags staticFlags)
    {
        GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPosition;
        go.transform.localRotation = Quaternion.identity;
        go.transform.localScale = scale;
        var renderer = go.GetComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        GameObjectUtility.SetStaticEditorFlags(go, staticFlags);
        return go;
    }

    static void CreateCamera()
    {
        var cameraGo = new GameObject("Main Camera");
        cameraGo.tag = "MainCamera";
        cameraGo.transform.position = new Vector3(10f, 16f, -26f);
        cameraGo.transform.LookAt(new Vector3(0f, 2f, 8f));
        var camera = cameraGo.AddComponent<Camera>();
        camera.clearFlags = CameraClearFlags.Skybox;
        camera.fieldOfView = 60f;
        camera.nearClipPlane = 0.3f;
        camera.farClipPlane = 1000f;
        cameraGo.AddComponent<AudioListener>();
        AddUrpCameraData(cameraGo);
    }

    static void CreateSun(Transform parent)
    {
        var lightGo = new GameObject("Directional Light");
        lightGo.transform.SetParent(parent, false);
        lightGo.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
        var light = lightGo.AddComponent<Light>();
        light.type = LightType.Directional;
        light.intensity = 1.6f;
        light.color = Color.white;
        light.shadows = LightShadows.Soft;
        light.useColorTemperature = true;
        light.colorTemperature = 5000f;
        AddUrpLightData(lightGo);
    }

    static void CreateGlobalVolume()
    {
        var volumeGo = new GameObject("Global Volume");
        var volume = volumeGo.AddComponent<Volume>();
        volume.isGlobal = true;
        volume.priority = 0f;
        volume.weight = 1f;
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Settings/SampleSceneProfile.asset");
        if (profile != null) volume.sharedProfile = profile;
    }

    static void AddUrpCameraData(GameObject cameraGo)
    {
        var type = System.Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
        if (type != null && cameraGo.GetComponent(type) == null) cameraGo.AddComponent(type);
    }

    static void AddUrpLightData(GameObject lightGo)
    {
        var type = System.Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalLightData, Unity.RenderPipelines.Universal.Runtime");
        if (type != null && lightGo.GetComponent(type) == null) lightGo.AddComponent(type);
    }

}
#endif
