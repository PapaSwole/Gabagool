using System.Collections.Generic;
using System.IO;
using Gabagool.Interiors.LA;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Builds LA restaurant and retail interior kits as plain prefabs.
    /// Menu: Tools > Gabagool > LA Interiors > Build Restaurant + Retail Kits
    /// Does not stream, does not edit City/, Scripts/, or Block01_Play.unity.
    /// </summary>
    public static class LARestaurantRetailKitBuilder
    {
        const string RestaurantPrefabDir = "Assets/_Project/Interiors/LA/Restaurant/Prefabs";
        const string RetailPrefabDir = "Assets/_Project/Interiors/LA/Retail/Prefabs";
        const string RestaurantKitDir = "Assets/_Project/Interiors/LA/Restaurant/Kits";
        const string RetailKitDir = "Assets/_Project/Interiors/LA/Retail/Kits";
        const string RegistryPath = "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset";
        const string RegistryResourcesPath = "Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset";

        const float DoorW = 2.4f;
        const float DoorH = 2.8f;
        const float Ceiling = 3.6f;
        const float WallT = 0.16f;

        static readonly Dictionary<string, Vector2> SizeFootprint = new Dictionary<string, Vector2>
        {
            { "S", new Vector2(6f, 8f) },
            { "M", new Vector2(10f, 14f) },
            { "L", new Vector2(16f, 24f) },
        };

        [MenuItem("Tools/Gabagool/LA Interiors/Build Restaurant Kits")]
        public static void BuildRestaurantMenu()
        {
            BuildCategory(LAInteriorCategory.Restaurant);
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Build Retail Kits")]
        public static void BuildRetailMenu()
        {
            BuildCategory(LAInteriorCategory.Retail);
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Build Restaurant + Retail Kits")]
        public static void BuildAllMenu()
        {
            BuildAll();
        }

        public static void BuildAll()
        {
            BuildCategory(LAInteriorCategory.Restaurant);
            BuildCategory(LAInteriorCategory.Retail);
            RegisterKits();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Fabio-LA-int-3] Restaurant + retail kits built and registered.");
        }

        static void BuildCategory(LAInteriorCategory category)
        {
            EnsureFolders();
            string[] kinds = category == LAInteriorCategory.Restaurant
                ? new[] { "Diner", "Steakhouse", "TacoBurger" }
                : new[] { "Souvenir", "Convenience", "Boutique" };
            foreach (string kind in kinds)
            {
                foreach (string size in new[] { "S", "M", "L" })
                {
                    foreach (string variant in new[] { "A", "B" })
                        BuildOne(category, kind, size, variant);
                }
            }
        }

        static void BuildOne(LAInteriorCategory category, string kind, string size, string variant)
        {
            Vector2 fp = SizeFootprint[size];
            float width = fp.x;
            float depth = fp.y;
            string catName = category == LAInteriorCategory.Restaurant ? "Restaurant" : "Retail";
            string prefabName = "LA_" + catName + "_" + kind + "_" + size + "_" + variant;
            string prefabDir = category == LAInteriorCategory.Restaurant ? RestaurantPrefabDir : RetailPrefabDir;
            string kitDir = category == LAInteriorCategory.Restaurant ? RestaurantKitDir : RetailKitDir;

            var root = new GameObject(prefabName);
            try
            {
                var hook = root.AddComponent<LAInteriorOwnershipHook>();
                hook.businessId = prefabName;
                hook.category = category;
                Prices(category, size, out hook.leasePerDay, out hook.purchasePrice);
                hook.leasable = true;
                hook.purchasable = true;

                Palette pal = MakePalette(kind, variant);
                BuildShell(root.transform, width, depth, pal, category == LAInteriorCategory.Restaurant ? "KitchenDoor" : "StockroomDoor");
                AddLights(root.transform, width, depth, pal, size);
                AddSocket(root.transform, "DoorSocket", Vector3.zero, 0f, true);
                AddSocket(root.transform, "DoorSocket_Back", new Vector3(0f, 0f, depth), 180f, false);
                var counterAnchor = new GameObject("CounterAnchor");
                counterAnchor.transform.SetParent(root.transform, false);
                counterAnchor.transform.localPosition = new Vector3(0f, 0f, 2.05f);
                Dress(root.transform, category, kind, width, depth, pal, size, variant);
                MarkStatic(root);
                CapRealtimeLights(root, 2);

                string prefabPath = prefabDir + "/" + prefabName + ".prefab";
                PrefabUtility.SaveAsPrefabAsset(root, prefabPath);

                string kitPath = kitDir + "/" + prefabName + ".asset";
                var kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(kitPath);
                if (kit == null)
                {
                    kit = ScriptableObject.CreateInstance<LAInteriorKit>();
                    AssetDatabase.CreateAsset(kit, kitPath);
                }
                kit.category = category;
                kit.size = size == "S" ? LAInteriorSize.S : size == "M" ? LAInteriorSize.M : LAInteriorSize.L;
                kit.variantId = variant;
                kit.prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
                bool lofted = kind == "Steakhouse" && size == "L";
                kit.footprint = new Vector3(width, lofted ? 7.2f : Ceiling, depth);
                kit.defaultLeasePerDay = hook.leasePerDay;
                kit.defaultPurchasePrice = hook.purchasePrice;
                kit.mapMarkers = new[] { "B" };
                EditorUtility.SetDirty(kit);
                Debug.Log("[Fabio-LA-int-3] Built " + prefabName);
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        static void RegisterKits()
        {
            RegisterInto(RegistryPath);
            RegisterInto(RegistryResourcesPath);
        }

        static void RegisterInto(string registryPath)
        {
            var registry = AssetDatabase.LoadAssetAtPath<LAInteriorRegistry>(registryPath);
            if (registry == null)
            {
                Debug.LogWarning("[Fabio-LA-int-3] Registry missing at " + registryPath + "; skip register.");
                return;
            }
            if (registry.kits == null)
                registry.kits = new List<LAInteriorKit>();

            var keep = new List<LAInteriorKit>();
            foreach (var existing in registry.kits)
            {
                if (existing == null) continue;
                if (existing.category == LAInteriorCategory.Restaurant || existing.category == LAInteriorCategory.Retail)
                    continue;
                keep.Add(existing);
            }

            foreach (string dir in new[] { RestaurantKitDir, RetailKitDir })
            {
                if (!Directory.Exists(dir)) continue;
                foreach (string guid in AssetDatabase.FindAssets("t:LAInteriorKit", new[] { dir }))
                {
                    string path = AssetDatabase.GUIDToAssetPath(guid);
                    var kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(path);
                    if (kit != null) keep.Add(kit);
                }
            }
            registry.kits = keep;
            EditorUtility.SetDirty(registry);
        }

        static void BuildShell(Transform root, float width, float depth, Palette pal, string backName)
        {
            float hw = width * 0.5f;
            float mid = depth * 0.5f;
            Box(root, "Floor", new Vector3(0f, -0.04f, mid), new Vector3(width, 0.08f, depth), pal.floor, true);
            Box(root, "Ceiling", new Vector3(0f, Ceiling + 0.05f, mid), new Vector3(width, 0.10f, depth), pal.ceiling, false);
            Box(root, "Wall_Left", new Vector3(-hw + WallT * 0.5f, Ceiling * 0.5f, mid), new Vector3(WallT, Ceiling, depth), pal.wall, true);
            Box(root, "Wall_Right", new Vector3(hw - WallT * 0.5f, Ceiling * 0.5f, mid), new Vector3(WallT, Ceiling, depth), pal.wall, true);
            float side = (width - DoorW) * 0.5f;
            Box(root, "Wall_Front_L", new Vector3(-DoorW * 0.5f - side * 0.5f, Ceiling * 0.5f, WallT * 0.5f), new Vector3(side, Ceiling, WallT), pal.wall, true);
            Box(root, "Wall_Front_R", new Vector3(DoorW * 0.5f + side * 0.5f, Ceiling * 0.5f, WallT * 0.5f), new Vector3(side, Ceiling, WallT), pal.wall, true);
            float headerH = Ceiling - DoorH;
            Box(root, "Wall_Front_Header", new Vector3(0f, DoorH + headerH * 0.5f, WallT * 0.5f), new Vector3(DoorW, headerH, WallT), pal.wall, false);
            Box(root, "Wall_Back_L", new Vector3(-DoorW * 0.5f - side * 0.5f, Ceiling * 0.5f, depth - WallT * 0.5f), new Vector3(side, Ceiling, WallT), pal.wall, true);
            Box(root, "Wall_Back_R", new Vector3(DoorW * 0.5f + side * 0.5f, Ceiling * 0.5f, depth - WallT * 0.5f), new Vector3(side, Ceiling, WallT), pal.wall, true);
            Box(root, "Wall_Back_Header", new Vector3(0f, DoorH + headerH * 0.5f, depth - WallT * 0.5f), new Vector3(DoorW, headerH, WallT), pal.wall, false);
            Box(root, "DoorFrame_Main_L", new Vector3(-DoorW * 0.5f - 0.05f, DoorH * 0.5f, 0.08f), new Vector3(0.10f, DoorH, 0.12f), pal.trim, false);
            Box(root, "DoorFrame_Main_R", new Vector3(DoorW * 0.5f + 0.05f, DoorH * 0.5f, 0.08f), new Vector3(0.10f, DoorH, 0.12f), pal.trim, false);
            Box(root, "DoorFrame_Main_T", new Vector3(0f, DoorH + 0.05f, 0.08f), new Vector3(DoorW + 0.2f, 0.10f, 0.12f), pal.trim, false);
            Box(root, "DoorFrame_" + backName + "_L", new Vector3(-DoorW * 0.5f - 0.05f, DoorH * 0.5f, depth - 0.08f), new Vector3(0.10f, DoorH, 0.12f), pal.trim, false);
            Box(root, "DoorFrame_" + backName + "_R", new Vector3(DoorW * 0.5f + 0.05f, DoorH * 0.5f, depth - 0.08f), new Vector3(0.10f, DoorH, 0.12f), pal.trim, false);
            Box(root, "DoorFrame_" + backName + "_T", new Vector3(0f, DoorH + 0.05f, depth - 0.08f), new Vector3(DoorW + 0.2f, 0.10f, 0.12f), pal.trim, false);
        }

        static void AddLights(Transform root, float width, float depth, Palette pal, string size)
        {
            int count = size == "S" ? 3 : size == "M" ? 5 : 8;
            for (int i = 0; i < count; i++)
            {
                float z = depth * (i + 1) / (count + 1);
                float x = width >= 10f ? ((i % 2 == 0) ? -width * 0.22f : width * 0.22f) : 0f;
                Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Light_Ceiling1.fbx",
                    "CeilingFixture_" + i, new Vector3(x, Ceiling, z), 0f, 1f, false, true);
                PointLight(root, "BakedLight_" + i, new Vector3(x, Ceiling - 0.45f, z), pal.light, 4.8f, size == "S" ? 8f : 11f, true);
            }
            PointLight(root, "RealtimeAccent", new Vector3(0f, 2.6f, 1.8f), pal.light, 1.6f, 6f, false);
        }

        static void AddSocket(Transform root, string name, Vector3 pos, float yaw, bool main)
        {
            var go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var socket = go.AddComponent<LAInteriorDoorSocket>();
            socket.openingSize = new Vector2(DoorW, DoorH);
            socket.isMainEntrance = main;
        }

        static void Dress(Transform root, LAInteriorCategory category, string kind, float width, float depth, Palette pal, string size, string variant)
        {
            if (category == LAInteriorCategory.Restaurant)
            {
                float passZ = BuildKitchen(root, width, depth, pal, size, kind == "TacoBurger");
                if (kind == "Diner") DressDiner(root, width, depth, pal, size, variant, passZ);
                else if (kind == "TacoBurger") DressTaco(root, width, depth, pal, size, variant, passZ);
                else DressSitDown(root, width, depth, pal, size, variant, passZ);
            }
            else
            {
                float wallZ = BuildStockroom(root, width, depth, pal, size);
                if (kind == "Boutique") DressBoutique(root, width, depth, pal, size, variant, wallZ);
                else if (kind == "Convenience") DressConvenience(root, width, depth, pal, size, variant, wallZ);
                else DressSouvenir(root, width, depth, pal, size, variant, wallZ);
            }
        }

        static float BuildKitchen(Transform root, float width, float depth, Palette pal, string size, bool taco)
        {
            float hw = width * 0.5f;
            float kitchenD = Mathf.Max(2.6f, depth * 0.30f);
            float passZ = depth - kitchenD;
            float openHalf = 0.95f;
            float leftW = hw - WallT - openHalf;
            Box(root, "KitchenWall_L", new Vector3(-openHalf - leftW * 0.5f, Ceiling * 0.5f, passZ), new Vector3(leftW, Ceiling, WallT), pal.wall, true);
            Box(root, "KitchenWall_R", new Vector3(openHalf + leftW * 0.5f, Ceiling * 0.5f, passZ), new Vector3(leftW, Ceiling, WallT), pal.wall, true);
            Box(root, "PassShelf", new Vector3(-0.2f, 1.15f, passZ - 0.12f), new Vector3(Mathf.Min(2.4f, leftW - 0.4f), 0.08f, 0.36f), pal.steel, false);
            Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Kitchen_Cabinet1.fbx",
                "Cabinet_L", new Vector3(-hw + 0.7f, 0f, passZ + 0.85f), 90f, 1f, true, true);
            Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Kitchen_Cabinet2.fbx",
                "Cabinet_R", new Vector3(hw - 0.7f, 0f, passZ + 0.85f), -90f, 1f, true, true);
            Box(root, "Range", new Vector3(-hw + 0.7f, 0.5f, depth - 2.3f), new Vector3(0.9f, 1.0f, 0.7f), pal.steel, true);
            Box(root, "PrepTable", new Vector3(hw - 0.85f, 0.5f, depth - 2.3f), new Vector3(1.1f, 1.0f, 0.7f), pal.steel, true);
            if (taco)
                Box(root, "Plancha", new Vector3(0f, 0.95f, passZ + 0.7f), new Vector3(1.4f, 0.12f, 0.6f), pal.steel, false);
            return passZ;
        }

        static float BuildStockroom(Transform root, float width, float depth, Palette pal, string size)
        {
            float hw = width * 0.5f;
            float stockD = Mathf.Max(2.6f, depth * 0.28f);
            float wallZ = depth - stockD;
            float openHalf = 0.95f;
            float leftW = hw - WallT - openHalf;
            Box(root, "StockWall_L", new Vector3(-openHalf - leftW * 0.5f, Ceiling * 0.5f, wallZ), new Vector3(leftW, Ceiling, WallT), pal.wall, true);
            Box(root, "StockWall_R", new Vector3(openHalf + leftW * 0.5f, Ceiling * 0.5f, wallZ), new Vector3(leftW, Ceiling, WallT), pal.wall, true);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/shelf-boxes.fbx",
                "StockShelf_L", new Vector3(-hw + 0.55f, 0f, wallZ + 0.9f), 90f, 1.8f, true, false);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/shelf-bags.fbx",
                "StockShelf_R", new Vector3(hw - 0.55f, 0f, wallZ + 0.9f), -90f, 1.8f, true, false);
            return wallZ;
        }

        static void Counter(Transform root, float x, float z, float width, Palette pal)
        {
            Box(root, "CounterBody", new Vector3(x, 0.52f, z), new Vector3(width, 1.04f, 0.70f), pal.seat, true);
            Box(root, "CounterTop", new Vector3(x, 1.07f, z), new Vector3(width + 0.08f, 0.06f, 0.78f), pal.top, false);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/cash-register.fbx",
                "Register", new Vector3(x + width * 0.28f, 1.10f, z), 180f, 0.85f, false, false);
        }

        static void DressDiner(Transform root, float width, float depth, Palette pal, string size, string variant, float passZ)
        {
            float hw = width * 0.5f;
            float cx = variant == "A" ? -0.9f : 0.9f;
            Counter(root, cx, passZ - 0.85f, Mathf.Min(3.2f, width - 2.6f), pal);
            float z = 2.3f;
            int i = 0;
            while (z < passZ - 1.6f)
            {
                Booth(root, "Booth_L_" + i, -hw + 1.15f, z, pal);
                if (width >= 10f || variant == "B")
                    Booth(root, "Booth_R_" + i, hw - 1.15f, z, pal);
                z += size == "S" ? 2.1f : 2.3f;
                i++;
            }
            Box(root, "MenuBoard", new Vector3(0f, 2.7f, passZ - 0.12f), new Vector3(2.4f, 0.9f, 0.05f), pal.menu, false);
        }

        static void DressTaco(Transform root, float width, float depth, Palette pal, string size, string variant, float passZ)
        {
            float hw = width * 0.5f;
            float cz = size == "S" ? 3.3f : 4.0f;
            Counter(root, 0f, cz, Mathf.Min(width - 2.4f, 4.6f), pal);
            Box(root, "SalsaBar", new Vector3(-hw + 0.7f, 0.55f, cz + 1.3f), new Vector3(0.7f, 1.1f, 1.4f), pal.trim, true);
            float z = cz + 2.0f;
            int i = 0;
            while (z < passZ - 1.4f)
            {
                Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Table_RoundSmall.fbx",
                    "Table_" + i, new Vector3(-hw + 1.3f, 0f, z), 0f, 0.55f, true, true);
                z += 2.2f;
                i++;
            }
        }

        static void DressSitDown(Transform root, float width, float depth, Palette pal, string size, string variant, float passZ)
        {
            float hw = width * 0.5f;
            float hx = variant == "A" ? -hw + 0.85f : hw - 0.85f;
            Box(root, "HostStand", new Vector3(hx, 0.55f, 2.0f), new Vector3(0.7f, 1.1f, 0.5f), pal.trim, true);
            Counter(root, 0f, passZ - 0.9f, Mathf.Min(3.6f, width - 2.8f), pal);
            float z = 3.4f;
            int idx = 0;
            while (z < passZ - 1.8f)
            {
                Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Table_RoundSmall.fbx",
                    "DineTable_" + idx, new Vector3(-hw + 1.6f, 0f, z), 0f, 0.62f, true, true);
                Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Chair_1.fbx",
                    "DineChair_" + idx, new Vector3(-hw + 1.6f, 0f, z - 0.75f), 0f, 0.72f, false, true);
                z += 2.4f;
                idx++;
            }
            if (size == "L")
                Box(root, "LoftSlab", new Vector3(0f, 4.6f, depth * 0.45f), new Vector3(width - 1.2f, 0.12f, depth * 0.35f), pal.trim, false);
        }

        static void DressBoutique(Transform root, float width, float depth, Palette pal, string size, string variant, float wallZ)
        {
            float hw = width * 0.5f;
            Counter(root, variant == "A" ? 1.1f : -1.1f, wallZ - 1.0f, Mathf.Min(2.8f, width - 2.8f), pal);
            float z = 2.4f;
            int i = 0;
            while (z < wallZ - 1.6f)
            {
                Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Shelf_1.fbx",
                    "Rack_L_" + i, new Vector3(-hw + 0.55f, 0f, z), 90f, 0.7f, true, true);
                z += 2.0f;
                i++;
            }
        }

        static void DressConvenience(Transform root, float width, float depth, Palette pal, string size, string variant, float wallZ)
        {
            float hw = width * 0.5f;
            Counter(root, 0f, wallZ - 1.05f, Mathf.Min(3.4f, width - 2.6f), pal);
            Box(root, "Cooler", new Vector3(hw - 0.45f, 1.2f, (2.2f + wallZ) * 0.5f), new Vector3(0.55f, 2.3f, Mathf.Max(2.0f, wallZ - 3.2f)), pal.cooler, true);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/shelf-boxes.fbx",
                "Gondola_0", new Vector3(-hw + 1.5f, 0f, 3.2f), 0f, 1.9f, true, false);
        }

        static void DressSouvenir(Transform root, float width, float depth, Palette pal, string size, string variant, float wallZ)
        {
            float hw = width * 0.5f;
            Counter(root, -hw + 1.2f, wallZ - 1.05f, 1.7f, pal);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/shelf-boxes.fbx",
                "GiftShelf_L", new Vector3(-hw + 0.55f, 0f, 2.6f), 90f, 1.7f, true, false);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/display-small.fbx",
                "PostcardRack_R", new Vector3(hw - 0.5f, 0f, 2.6f), -90f, 1.4f, true, false);
        }

        static void Booth(Transform root, string name, float x, float z, Palette pal)
        {
            var b = new GameObject(name);
            b.transform.SetParent(root, false);
            b.transform.localPosition = new Vector3(x, 0f, z);
            Box(b.transform, name + "_SeatA", new Vector3(0f, 0.25f, -0.55f), new Vector3(1.55f, 0.50f, 0.48f), pal.seat, true);
            Box(b.transform, name + "_SeatB", new Vector3(0f, 0.25f, 0.55f), new Vector3(1.55f, 0.50f, 0.48f), pal.seat, true);
            Box(b.transform, name + "_Table", new Vector3(0f, 0.74f, 0f), new Vector3(1.35f, 0.06f, 0.62f), pal.top, false);
            var lod = b.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(0.18f, b.GetComponentsInChildren<Renderer>()) });
            lod.RecalculateBounds();
        }

        static GameObject Box(Transform parent, string name, Vector3 pos, Vector3 size, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.DestroyImmediate(c);
            }
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = size;
            var r = go.GetComponent<Renderer>();
            if (r != null && mat != null) r.sharedMaterial = mat;
            go.isStatic = true;
            return go;
        }

        static void PointLight(Transform parent, string name, Vector3 pos, Color color, float intensity, float range, bool baked)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = color;
            light.intensity = intensity;
            light.range = range;
            light.shadows = LightShadows.None;
            light.lightmapBakeType = baked ? LightmapBakeType.Baked : LightmapBakeType.Realtime;
        }

        static GameObject Model(Transform parent, string path, string name, Vector3 localPos, float yaw, float scale, bool collider, bool zUp)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var pivot = new GameObject(name);
            pivot.transform.SetParent(parent, false);
            pivot.transform.localPosition = new Vector3(localPos.x, 0f, localPos.z);
            pivot.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            if (asset == null)
            {
                Debug.LogWarning("[Fabio-LA-int-3] Missing model " + path);
                return pivot;
            }
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(asset, pivot.transform);
            inst.transform.localPosition = Vector3.zero;
            inst.transform.localRotation = zUp ? Quaternion.Euler(-90f, 0f, 0f) : Quaternion.identity;
            inst.transform.localScale = inst.transform.localScale * scale;
            if (collider)
            {
                var bc = pivot.AddComponent<BoxCollider>();
                bc.center = new Vector3(0f, 0.6f, 0f);
                bc.size = new Vector3(0.8f, 1.2f, 0.8f);
            }
            var lod = pivot.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(0.15f, pivot.GetComponentsInChildren<Renderer>()) });
            lod.RecalculateBounds();
            return pivot;
        }

        static void MarkStatic(GameObject root)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (t.name.StartsWith("DoorSocket") || t.name.StartsWith("ClearZone") || t.GetComponent<Light>() != null)
                    continue;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject,
                    StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic |
                    StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic);
            }
        }

        static void CapRealtimeLights(GameObject root, int cap)
        {
            int live = 0;
            foreach (var light in root.GetComponentsInChildren<Light>(true))
            {
                if (light.lightmapBakeType != LightmapBakeType.Realtime) continue;
                live++;
                if (live > cap) light.lightmapBakeType = LightmapBakeType.Baked;
            }
        }

        static void Prices(LAInteriorCategory category, string size, out int lease, out int price)
        {
            if (category == LAInteriorCategory.Restaurant)
            {
                if (size == "S") { lease = 160; price = 72000; }
                else if (size == "M") { lease = 310; price = 155000; }
                else { lease = 540; price = 310000; }
            }
            else
            {
                if (size == "S") { lease = 140; price = 64000; }
                else if (size == "M") { lease = 280; price = 138000; }
                else { lease = 490; price = 275000; }
            }
        }

        static Palette MakePalette(string kind, string variant)
        {
            var p = new Palette
            {
                floor = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Floor.mat"),
                wall = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Wall.mat"),
                trim = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Trim.mat"),
                seat = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Booth.mat"),
                top = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Cream.mat"),
                ceiling = LoadMat("Assets/_Project/Interiors/Materials/M_Ceiling.mat"),
                steel = LoadMat("Assets/_Project/Interiors/Materials/M_Steel.mat"),
                menu = LoadMat("Assets/_Project/Interiors/Materials/M_MenuBoard.mat"),
                cooler = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Cooler.mat"),
                light = new Color(1f, 0.93f, 0.8f),
            };
            if (kind == "TacoBurger")
            {
                p.floor = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Taco_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Taco_Wall.mat");
                p.trim = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Taco_Trim.mat");
            }
            else if (kind == "Steakhouse")
            {
                p.floor = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Sitdown_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Sitdown_Wall.mat");
                p.top = LoadMat("Assets/_Project/Interiors/LA/Restaurant/Materials/M_LA_Sitdown_Cloth.mat");
            }
            else if (kind == "Boutique")
            {
                p.floor = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Boutique_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Boutique_Wall.mat");
                p.trim = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Boutique_Accent.mat");
            }
            else if (kind == "Convenience")
            {
                p.floor = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Convenience_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Convenience_Wall.mat");
            }
            else if (kind == "Souvenir")
            {
                p.floor = LoadMat("Assets/_Project/Interiors/LA/Retail/Materials/M_LA_Boutique_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Stucco_Sand.mat");
                p.trim = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Gold.mat");
                p.seat = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
            }
            EnableInstancing(p.floor);
            EnableInstancing(p.wall);
            EnableInstancing(p.trim);
            return p;
        }

        static Material LoadMat(string path)
        {
            return AssetDatabase.LoadAssetAtPath<Material>(path);
        }

        static void EnableInstancing(Material mat)
        {
            if (mat != null) mat.enableInstancing = true;
        }

        static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Interiors/LA/Restaurant/Prefabs");
            CreateFolder("Assets/_Project/Interiors/LA/Restaurant/Kits");
            CreateFolder("Assets/_Project/Interiors/LA/Retail/Prefabs");
            CreateFolder("Assets/_Project/Interiors/LA/Retail/Kits");
        }

        static void CreateFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace("\\", "/");
            string name = Path.GetFileName(path);
            if (!AssetDatabase.IsValidFolder(parent)) CreateFolder(parent);
            AssetDatabase.CreateFolder(parent, name);
        }

        class Palette
        {
            public Material floor, wall, trim, seat, top, ceiling, steel, menu, cooler;
            public Color light;
        }
    }
}
