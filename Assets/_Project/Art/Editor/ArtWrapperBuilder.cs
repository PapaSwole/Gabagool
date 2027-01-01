#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Builds the swappable art wrapper prefabs from ThirdParty imports.
/// Menu: Tools > Gabagool > Build Art Wrappers
/// Scenes and gameplay should reference only Assets/_Project/Art/Prefabs.
/// </summary>
public static class ArtWrapperBuilder
{
    const string ArtRoot = "Assets/_Project/Art";
    const string PrefabRoot = ArtRoot + "/Prefabs";
    const string MaterialRoot = ArtRoot + "/Materials";
    const float DoorWidth = 2.4f;
    const float DoorHeight = 2.8f;

    struct WrapperDef
    {
        public string PrefabPath;
        public string SourcePath;
        public string MaterialPath;
        public bool Humanoid;
        public bool GroundCenterPivot;
    }

    static readonly WrapperDef[] Wrappers =
    {
        // Counters / shop
        W("Counters/Art_Counter_Register.prefab", "ThirdParty/Kenney_MiniShop/FBX/cash-register.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Counters/Art_Counter_Register_Self.prefab", "ThirdParty/Kenney_MiniShop/FBX/cash-register-self.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Counters/Art_Counter_Cabinet.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Kitchen_Cabinet1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Counters/Art_Counter_Cabinet_Wide.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Kitchen_Cabinet2.fbx", "Materials/MAT_Quaternius_Palette.mat"),

        // Shelves / displays
        W("Shelves/Art_Shelf.prefab", "ThirdParty/Kenney_MiniShop/FBX/shelf-boxes.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Shelves/Art_Shelf_Bags.prefab", "ThirdParty/Kenney_MiniShop/FBX/shelf-bags.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Shelves/Art_Shelf_End.prefab", "ThirdParty/Kenney_MiniShop/FBX/shelf-end.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Shelves/Art_Shelf_House.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Shelf_1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Shelves/Art_Shelf_Large.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Shelf_Large.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Shelves/Art_Bookshelf.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Bookshelf.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Shelves/Art_Display_Small.prefab", "ThirdParty/Kenney_MiniShop/FBX/display-small.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Shelves/Art_Display_Cans.prefab", "ThirdParty/Kenney_MiniShop/FBX/display-cans.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),

        // Storefront
        W("Storefront/Art_Storefront_Facade_KenneyDoor.prefab", "ThirdParty/Kenney_MiniShop/FBX/wall-door-rotate.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Storefront/Art_Storefront_Facade_KenneyWindow.prefab", "ThirdParty/Kenney_MiniShop/FBX/wall-window.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Storefront/Art_Storefront_Facade_KenneyWall.prefab", "ThirdParty/Kenney_MiniShop/FBX/wall.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Storefront/Art_Storefront_Facade_KenneyCorner.prefab", "ThirdParty/Kenney_MiniShop/FBX/wall-corner.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Storefront/Art_Storefront_Facade_Brick.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Brick_Plain_3.fbx", "Materials/MAT_Downtown_Brick.mat"),
        W("Storefront/Art_Storefront_Facade_BrickWindow.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Brick_Inset_Window.fbx", "Materials/MAT_Downtown_Brick.mat"),
        W("Storefront/Art_Storefront_Facade_BrickWindowSquare.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Brick_Window_Square_Single.fbx", "Materials/MAT_Downtown_Brick.mat"),
        W("Storefront/Art_Storefront_Facade_MetalWindow.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Metal_FirstFloor_Window.fbx", "Materials/MAT_Downtown_Metal.mat"),
        W("Storefront/Art_Storefront_DoorFrame_Wood.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/DoorFrame_Wooden.fbx", "Materials/MAT_Downtown_Trim.mat"),
        W("Storefront/Art_Storefront_DoorFrame_Metal.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/DoorFrame_Metal_Single.fbx", "Materials/MAT_Downtown_Metal.mat"),
        W("Storefront/Art_Storefront_DoorFrame_Trim.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/DoorFrame_Trim.fbx", "Materials/MAT_Downtown_Trim.mat"),
        W("Storefront/Art_Storefront_Door_Downtown.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Door_1.fbx", "Materials/MAT_Downtown_Trim.mat"),
        W("Storefront/Art_Storefront_Door_Interior.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Door_1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Storefront/Art_Storefront_Door_Double.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Door_Double.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Storefront/Art_Storefront_Window_Interior.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Window_Large1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Storefront/Art_Storefront_Entrance_Concrete.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Entrance_Concrete_2x1.fbx", "Materials/MAT_Downtown_Concrete.mat"),
        W("Storefront/Art_Storefront_Building_Small.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Building_Small_1.fbx", "Materials/MAT_Downtown_Brick.mat"),
        W("Storefront/Art_Floor_Shop.prefab", "ThirdParty/Kenney_MiniShop/FBX/floor.fbx", "Materials/MAT_Kenney_MiniShop_Atlas.mat"),
        W("Storefront/Art_Floor_Downtown.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Floor_4x4.fbx", "Materials/MAT_Downtown_Concrete.mat"),

        // Street
        W("Street/Art_StreetLamp.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Streetlight_Single.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_StreetLamp_Double.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Streetlight_Double.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Street_Straight.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Street_Straight.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Street_Empty.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Street_Empty.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Street_4Way.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Street_4Way.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Street_Curve.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Street_Curve.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Street_Downtown_2Lane.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Street_2Lane.fbx", "Materials/MAT_Downtown_Asphalt.mat"),
        W("Street/Art_Street_Downtown_4Way.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Street_4WayIntersection.fbx", "Materials/MAT_Downtown_Asphalt.mat"),
        W("Street/Art_Street_Downtown_T.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Street_TIntersection.fbx", "Materials/MAT_Downtown_Asphalt.mat"),
        W("Street/Art_Sidewalk_Straight.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Sidewalk_Straight_3m.fbx", "Materials/MAT_Downtown_Concrete.mat"),
        W("Street/Art_Sidewalk_Corner.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Sidewalk_Corner_Round_3m.fbx", "Materials/MAT_Downtown_Concrete.mat"),
        W("Street/Art_Sign_Stop.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Sign_Stop.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Sign_NoParking.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/Sign_NoParking.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_TrafficLight.prefab", "ThirdParty/Quaternius_ModularStreets/FBX/TrafficLight.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_TrafficCone.prefab", "ThirdParty/Quaternius_PublicTransport/FBX/TrafficCone.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_TrafficSign.prefab", "ThirdParty/Quaternius_PublicTransport/FBX/TrafficSign1.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_TrafficSign_Alt.prefab", "ThirdParty/Quaternius_PublicTransport/FBX/TrafficSign2.fbx", "Materials/MAT_Quaternius_Street.mat"),
        W("Street/Art_Bollard.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Prop_Bollard.fbx", "Materials/MAT_Downtown_Metal.mat"),
        W("Street/Art_Planter.prefab", "ThirdParty/Quaternius_DowntownCityMegaKit/FBX/Prop_Planter_Single.fbx", "Materials/MAT_Downtown_Concrete.mat"),

        // Vehicles
        W("Vehicles/Art_Taxi.prefab", "ThirdParty/Quaternius_Cars/FBX/Taxi.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),
        W("Vehicles/Art_Car_Normal1.prefab", "ThirdParty/Quaternius_Cars/FBX/NormalCar1.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),
        W("Vehicles/Art_Car_Normal2.prefab", "ThirdParty/Quaternius_Cars/FBX/NormalCar2.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),
        W("Vehicles/Art_Car_SUV.prefab", "ThirdParty/Quaternius_Cars/FBX/SUV.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),
        W("Vehicles/Art_Monorail_Car.prefab", "ThirdParty/Quaternius_PublicTransport/FBX/Train.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),
        W("Vehicles/Art_Bus.prefab", "ThirdParty/Quaternius_PublicTransport/FBX/Bus.fbx", "Materials/MAT_Quaternius_Vehicle.mat"),

        // Characters
        W("Characters/Art_Customer_Man_Casual.prefab", "ThirdParty/Quaternius_UltimateModularMen/FBX/Casual.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Man_Casual2.prefab", "ThirdParty/Quaternius_UltimateModularMen/FBX/Casual2.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Man_Suit.prefab", "ThirdParty/Quaternius_UltimateModularMen/FBX/Suit.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Man_Worker.prefab", "ThirdParty/Quaternius_UltimateModularMen/FBX/Worker.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Woman_Casual.prefab", "ThirdParty/Quaternius_UltimateModularWomen/FBX/Casual.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Woman_Formal.prefab", "ThirdParty/Quaternius_UltimateModularWomen/FBX/Formal.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Woman_Suit.prefab", "ThirdParty/Quaternius_UltimateModularWomen/FBX/Suit.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),
        W("Characters/Art_Customer_Woman_Worker.prefab", "ThirdParty/Quaternius_UltimateModularWomen/FBX/Worker.fbx", "Materials/MAT_Quaternius_Character.mat", true, false),

        // Interior props
        W("Props/Art_Chair.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Chair_1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Props/Art_Stool.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Stool.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Props/Art_Table_Round.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Table_RoundSmall.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Props/Art_Light_Ceiling.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Light_Ceiling1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
        W("Props/Art_Trashcan.prefab", "ThirdParty/Quaternius_UltimateHouseInterior/FBX/Trashcan_Small1.fbx", "Materials/MAT_Quaternius_Palette.mat"),
    };

    static WrapperDef W(string prefab, string source, string material, bool humanoid = false, bool groundCenter = true)
    {
        return new WrapperDef
        {
            PrefabPath = PrefabRoot + "/" + prefab,
            SourcePath = ArtRoot + "/" + source,
            MaterialPath = MaterialRoot + "/" + Path.GetFileName(material),
            Humanoid = humanoid,
            GroundCenterPivot = groundCenter
        };
    }

    [MenuItem("Tools/Gabagool/Build Art Wrappers")]
    public static void BuildArtWrappersMenu()
    {
        BuildArtWrappers();
    }

    public static void BuildArtWrappers()
    {
        EnsureFolders();
        ConfigureImporters();
        AssetDatabase.Refresh();

        int built = 0;
        var missing = new List<string>();
        foreach (var def in Wrappers)
        {
            if (!File.Exists(def.SourcePath))
            {
                missing.Add(def.SourcePath);
                continue;
            }

            BuildOne(def);
            built++;
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        ReportDoorFits();

        if (missing.Count > 0)
            Debug.LogWarning("[Gabagool Art] Missing sources:\n" + string.Join("\n", missing));

        Debug.Log($"[Gabagool Art] Built {built} wrapper prefabs under {PrefabRoot}.");
    }

    static void EnsureFolders()
    {
        string[] folders =
        {
            PrefabRoot,
            PrefabRoot + "/Counters",
            PrefabRoot + "/Shelves",
            PrefabRoot + "/Storefront",
            PrefabRoot + "/Street",
            PrefabRoot + "/Vehicles",
            PrefabRoot + "/Characters",
            PrefabRoot + "/Props"
        };
        foreach (var folder in folders)
        {
            if (!AssetDatabase.IsValidFolder(folder))
            {
                var parent = Path.GetDirectoryName(folder)?.Replace('\\', '/');
                var name = Path.GetFileName(folder);
                if (!string.IsNullOrEmpty(parent) && !string.IsNullOrEmpty(name))
                    AssetDatabase.CreateFolder(parent, name);
            }
        }
    }

    static void ConfigureImporters()
    {
        foreach (var def in Wrappers)
        {
            var importer = AssetImporter.GetAtPath(def.SourcePath) as ModelImporter;
            if (importer == null)
                continue;

            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.useFileScale = true;
            importer.animationType = def.Humanoid ? ModelImporterAnimationType.Human : ModelImporterAnimationType.None;
            importer.avatarSetup = def.Humanoid ? ModelImporterAvatarSetup.CreateFromThisModel : ModelImporterAvatarSetup.NoAvatar;
            importer.SaveAndReimport();
        }
    }

    static void BuildOne(WrapperDef def)
    {
        var source = AssetDatabase.LoadAssetAtPath<GameObject>(def.SourcePath);
        if (source == null)
        {
            Debug.LogError("[Gabagool Art] Could not load " + def.SourcePath);
            return;
        }

        var material = AssetDatabase.LoadAssetAtPath<Material>(def.MaterialPath);
        var root = new GameObject(Path.GetFileNameWithoutExtension(def.PrefabPath));
        var visual = (GameObject)PrefabUtility.InstantiatePrefab(source);
        visual.name = "Visual";
        visual.transform.SetParent(root.transform, false);

        if (def.Humanoid)
        {
            var animator = visual.GetComponent<Animator>();
            if (animator == null)
                animator = visual.AddComponent<Animator>();
            animator.applyRootMotion = false;
        }
        else if (def.GroundCenterPivot)
        {
            RecenterToGround(root.transform, visual.transform);
        }

        if (material != null)
            AssignMaterial(visual, material);

        Directory.CreateDirectory(Path.GetDirectoryName(def.PrefabPath) ?? PrefabRoot);
        PrefabUtility.SaveAsPrefabAsset(root, def.PrefabPath);
        Object.DestroyImmediate(root);
    }

    static void RecenterToGround(Transform root, Transform visual)
    {
        var renderers = visual.GetComponentsInChildren<Renderer>();
        if (renderers.Length == 0)
            return;

        var bounds = renderers[0].bounds;
        for (int i = 1; i < renderers.Length; i++)
            bounds.Encapsulate(renderers[i].bounds);

        var worldCenter = bounds.center;
        var ground = new Vector3(worldCenter.x, bounds.min.y, worldCenter.z);
        visual.position -= ground;
        visual.SetParent(root, true);
        root.position = Vector3.zero;
        root.rotation = Quaternion.identity;
    }

    static void AssignMaterial(GameObject visual, Material material)
    {
        foreach (var renderer in visual.GetComponentsInChildren<Renderer>(true))
        {
            var mats = renderer.sharedMaterials;
            for (int i = 0; i < mats.Length; i++)
                mats[i] = material;
            renderer.sharedMaterials = mats;
        }
    }

    static void ReportDoorFits()
    {
        string[] doors =
        {
            PrefabRoot + "/Storefront/Art_Storefront_Facade_KenneyDoor.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_DoorFrame_Wood.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_DoorFrame_Metal.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_DoorFrame_Trim.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_Door_Downtown.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_Door_Interior.prefab",
            PrefabRoot + "/Storefront/Art_Storefront_Door_Double.prefab"
        };

        foreach (var path in doors)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
                continue;

            var renderers = prefab.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0)
                continue;

            var bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                bounds.Encapsulate(renderers[i].bounds);

            float width = Mathf.Max(bounds.size.x, bounds.size.z);
            float height = bounds.size.y;
            bool fits = width + 0.05f >= DoorWidth && height + 0.05f >= DoorHeight
                        && width <= DoorWidth + 0.6f && height <= DoorHeight + 0.6f;
            Debug.Log($"[Gabagool Art] Door check {Path.GetFileNameWithoutExtension(path)}: {width:0.00}m x {height:0.00}m vs standard {DoorWidth}m x {DoorHeight}m. Fit={(fits ? "yes" : "no")}");
        }
    }
}
#endif
