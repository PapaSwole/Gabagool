using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Rebuilds Vegas signature interior prefabs.
    /// Menu: Tools > Gabagool > LA Interiors > Build Vegas Signature Interiors
    /// </summary>
    public static class LAVegasSignatureInteriorBuilder
    {
        private const string Root = "Assets/_Project/Interiors/LA/Vegas";
        private const string PrefabFolder = Root + "/Prefabs";
        private const string KitFolder = Root + "/Kits";

        [MenuItem("Tools/Gabagool/LA Interiors/Build Vegas Signature Interiors")]
        public static void BuildMenu()
        {
            BuildAll();
        }

        public static void BuildAll()
        {
            EnsureFolders();
            int built = 0;
            built += BuildKind("casino", LAInteriorCategory.Casino, "B", new[] { "M", "L", "XL" },
                new[] { new Vector2(16f, 24f), new Vector2(24f, 36f), new Vector2(36f, 48f) },
                new[] { 1, 2, 2 }, new[] { 1800, 3200, 5400 }, new[] { 920000, 1800000, 3200000 }, false);
            built += BuildKind("showroom", LAInteriorCategory.Showroom, "N", new[] { "S", "M", "L" },
                StandardFootprints(), new[] { 0, 1, 2 }, new[] { 420, 860, 1600 }, new[] { 160000, 340000, 720000 }, true);
            built += BuildKind("buffet", LAInteriorCategory.Buffet, "B", new[] { "S", "M", "L" },
                StandardFootprints(), new[] { 0, 1, 2 }, new[] { 240, 460, 880 }, new[] { 88000, 180000, 360000 }, false);
            built += BuildKind("chapel", LAInteriorCategory.WeddingChapel, "B", new[] { "S", "M", "L" },
                StandardFootprints(), new[] { 0, 1, 2 }, new[] { 200, 380, 720 }, new[] { 76000, 150000, 310000 }, false);
            built += BuildKind("pawn", LAInteriorCategory.PawnShop, "!", new[] { "S", "M", "L" },
                StandardFootprints(), new[] { 0, 1, 2 }, new[] { 180, 340, 640 }, new[] { 64000, 128000, 260000 }, false);
            built += BuildKind("fremont_bar", LAInteriorCategory.Bar, "N", new[] { "S", "M", "L" },
                StandardFootprints(), new[] { 0, 1, 2 }, new[] { 190, 360, 680 }, new[] { 70000, 148000, 305000 }, false);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Fabio-LA-int-6] Built " + built + " Vegas signature kits.");
        }

        private static Vector2[] StandardFootprints()
        {
            return new[] { new Vector2(6f, 8f), new Vector2(10f, 14f), new Vector2(16f, 24f) };
        }

        private static int BuildKind(string kind, LAInteriorCategory category, string marker, string[] sizes, Vector2[] footprints, int[] sizeIds, int[] lease, int[] price, bool loftL)
        {
            int built = 0;
            for (int s = 0; s < sizes.Length; s++)
            {
                for (int v = 0; v < 2; v++)
                {
                    string variant = v == 0 ? "a" : "b";
                    BuildOne(kind, category, marker, sizes[s], footprints[s], sizeIds[s], variant, lease[s], price[s], loftL && sizes[s] == "L");
                    built++;
                }
            }
            return built;
        }

        private static void BuildOne(string kind, LAInteriorCategory category, string marker, string sizeKey, Vector2 footprint, int sizeId, string variant, int lease, int price, bool loft)
        {
            float w = footprint.x;
            float d = footprint.y;
            float h = 3.6f;
            string variantId = kind + "-" + sizeKey.ToLowerInvariant() + "-" + variant;
            string prefabName = "LV_Sig_" + kind + "_" + sizeKey + "_" + variant.ToUpperInvariant();
            var root = new GameObject(prefabName);
            try
            {
                bool backDoor = sizeKey != "S";
                BuildShell(root.transform, w, d, h, backDoor, loft);
                Dress(root.transform, kind, sizeKey, variant, w, d, category);
                PlaceLights(root.transform, w, d, h, sizeKey);

                var hook = root.AddComponent<LAInteriorOwnershipHook>();
                hook.businessId = variantId;
                hook.category = category;
                hook.leasePerDay = lease;
                hook.purchasePrice = price;
                hook.leasable = true;
                hook.purchasable = true;

                string prefabPath = PrefabFolder + "/" + prefabName + ".prefab";
                GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);

                string kitPath = KitFolder + "/" + prefabName + "_Kit.asset";
                var kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(kitPath);
                if (kit == null)
                {
                    kit = ScriptableObject.CreateInstance<LAInteriorKit>();
                    AssetDatabase.CreateAsset(kit, kitPath);
                }
                kit.category = category;
                kit.size = (LAInteriorSize)sizeId;
                kit.variantId = variantId;
                kit.prefab = prefab;
                kit.footprint = new Vector3(w, loft ? 7.2f : 3.6f, d);
                kit.defaultLeasePerDay = lease;
                kit.defaultPurchasePrice = price;
                kit.mapMarkers = new[] { marker };
                EditorUtility.SetDirty(kit);
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        private static void BuildShell(Transform root, float w, float d, float h, bool backDoor, bool loft)
        {
            float hw = w * 0.5f;
            Material floor = Load("Assets/_Project/Interiors/Materials/M_Casino_Carpet.mat");
            Material wall = Load("Assets/_Project/Interiors/Materials/M_Casino_Wall.mat");
            Material trim = Load("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
            Material ceiling = Load("Assets/_Project/Interiors/Materials/M_Ceiling.mat");
            Box(root, "Floor", new Vector3(0f, -0.05f, d * 0.5f), new Vector3(w, 0.1f, d), floor, true);
            float ceilY = h + (loft ? 3.4f : 0f);
            Box(root, "Ceiling", new Vector3(0f, ceilY + 0.05f, d * 0.5f), new Vector3(w, 0.1f, d), ceiling, false);
            Box(root, "Wall_L", new Vector3(-hw - 0.08f, h * 0.5f, d * 0.5f), new Vector3(0.16f, h, d), wall, true);
            Box(root, "Wall_R", new Vector3(hw + 0.08f, h * 0.5f, d * 0.5f), new Vector3(0.16f, h, d), wall, true);
            float side = (w - 2.4f) * 0.5f;
            if (side > 0.05f)
            {
                Box(root, "Wall_Front_L", new Vector3(-1.2f - side * 0.5f, h * 0.5f, -0.08f), new Vector3(side, h, 0.16f), wall, true);
                Box(root, "Wall_Front_R", new Vector3(1.2f + side * 0.5f, h * 0.5f, -0.08f), new Vector3(side, h, 0.16f), wall, true);
            }
            float header = h - 2.8f;
            if (header > 0.05f)
                Box(root, "Wall_Front_Header", new Vector3(0f, 2.8f + header * 0.5f, -0.08f), new Vector3(2.4f, header, 0.16f), wall, true);
            if (!backDoor)
                Box(root, "Wall_Back", new Vector3(0f, h * 0.5f, d + 0.08f), new Vector3(w + 0.32f, h, 0.16f), wall, true);
            else
            {
                if (side > 0.05f)
                {
                    Box(root, "Wall_Back_L", new Vector3(-1.2f - side * 0.5f, h * 0.5f, d + 0.08f), new Vector3(side, h, 0.16f), wall, true);
                    Box(root, "Wall_Back_R", new Vector3(1.2f + side * 0.5f, h * 0.5f, d + 0.08f), new Vector3(side, h, 0.16f), wall, true);
                }
                if (header > 0.05f)
                    Box(root, "Wall_Back_Header", new Vector3(0f, 2.8f + header * 0.5f, d + 0.08f), new Vector3(2.4f, header, 0.16f), wall, true);
                AddSocket(root, "DoorSocket_Back", new Vector3(0f, 0f, d), Quaternion.Euler(0f, 180f, 0f), false);
            }
            Marker(root, "ClearZone_Main", new Vector3(0f, 0f, 0.75f));
            Marker(root, "CounterAnchor", new Vector3(0f, 0f, 2.5f));
            AddSocket(root, "DoorSocket", Vector3.zero, Quaternion.identity, true);
        }

        private static void Dress(Transform root, string kind, string sizeKey, string variant, float w, float d, LAInteriorCategory category)
        {
            float left = -w * 0.5f + 1.3f;
            float right = w * 0.5f - 1.3f;
            Material wood = Load("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
            Material felt = Load("Assets/_Project/Interiors/Materials/M_Casino_Felt.mat");
            Material gold = Load("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
            LodBox(root, "CounterBody", new Vector3(left, 0.55f, 3.1f), new Vector3(1.5f, 1.1f, 0.8f), wood);

            if (kind == "casino")
            {
                LodBox(root, "Cage", new Vector3(right, 1.1f, d * 0.42f), new Vector3(1.4f, 2.2f, 1.6f), gold);
                LodBox(root, "TableGame", new Vector3(left + 1.6f, 0.4f, d * 0.4f), new Vector3(1.8f, 0.8f, 1.2f), felt);
                AddBusinessSlot(root, "Slot_Bar", new Vector3(left, 0f, d * 0.28f), kind + "-" + sizeKey.ToLowerInvariant() + "-" + variant + "-bar", LAInteriorCategory.Bar, 260, 90000);
                AddBusinessSlot(root, "Slot_Shop", new Vector3(right, 0f, d * 0.28f), kind + "-" + sizeKey.ToLowerInvariant() + "-" + variant + "-shop", LAInteriorCategory.Retail, 220, 80000);
            }
            else if (kind == "showroom")
            {
                LodBox(root, "Stage_L", new Vector3(-2.2f, 0.35f, d - 3.2f), new Vector3(2.0f, 0.7f, 2.0f), Load("Assets/_Project/Interiors/Materials/M_Lounge_Stage.mat"));
                LodBox(root, "Stage_R", new Vector3(2.2f, 0.35f, d - 3.2f), new Vector3(2.0f, 0.7f, 2.0f), Load("Assets/_Project/Interiors/Materials/M_Lounge_Stage.mat"));
            }
            else if (kind == "pawn")
            {
                float split = d * 0.62f;
                float gap = 2.6f;
                float wing = (w - gap) * 0.5f;
                Material wall = Load("Assets/_Project/Interiors/Materials/M_Pawn_Wall.mat");
                Box(root, "HiddenWall_L", new Vector3(-(gap * 0.5f + wing * 0.5f), 1.8f, split), new Vector3(wing, 3.6f, 0.12f), wall, true);
                Box(root, "HiddenWall_R", new Vector3(gap * 0.5f + wing * 0.5f, 1.8f, split), new Vector3(wing, 3.6f, 0.12f), wall, true);
                AddSocket(root, "DoorSocket_Hidden", new Vector3(0f, 0f, split), Quaternion.identity, false);
                LodBox(root, "WallRack_L", new Vector3(left, 1.2f, 3.4f), new Vector3(0.35f, 2.4f, 1.1f), Load("Assets/_Project/Interiors/Materials/M_Pawn_RackMetal.mat"));
            }
            else if (kind == "fremont_bar")
            {
                LodBox(root, "BarBody", new Vector3(left, 0.55f, d * 0.45f), new Vector3(0.9f, 1.1f, Mathf.Min(4.8f, d * 0.5f)), Load("Assets/_Project/Interiors/Materials/M_Lounge_BarBody.mat"));
                Box(root, "CanopyVault", new Vector3(0f, 3.35f, d * 0.5f), new Vector3(w - 0.6f, 0.08f, d - 0.8f), Load("Assets/_Project/Interiors/Materials/M_Neon_Cyan.mat"), false);
            }
            else if (kind == "chapel")
            {
                LodBox(root, "Pew_L", new Vector3(left, 0.35f, 4.0f), new Vector3(1.5f, 0.7f, 0.55f), wood);
                LodBox(root, "Pew_R", new Vector3(right, 0.35f, 4.0f), new Vector3(1.5f, 0.7f, 0.55f), wood);
            }
            else if (kind == "buffet")
            {
                LodBox(root, "Carving_L", new Vector3(left, 0.5f, 5.0f), new Vector3(1.3f, 1.0f, 1.4f), Load("Assets/_Project/Interiors/Materials/M_Chrome.mat"));
                LodBox(root, "Carving_R", new Vector3(right, 0.5f, 5.0f), new Vector3(1.3f, 1.0f, 1.4f), Load("Assets/_Project/Interiors/Materials/M_Chrome.mat"));
            }

            if (variant == "b")
                LodBox(root, "VariantB_Feature", new Vector3(right, 0.45f, 3.2f), new Vector3(1.1f, 0.9f, 1.1f), gold);
        }

        private static void AddBusinessSlot(Transform parent, string name, Vector3 pos, string businessId, LAInteriorCategory category, int lease, int price)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            var hook = go.AddComponent<LAInteriorOwnershipHook>();
            hook.businessId = businessId;
            hook.category = category;
            hook.leasePerDay = lease;
            hook.purchasePrice = price;
            hook.leasable = true;
            hook.purchasable = true;
        }

        private static void PlaceLights(Transform root, float w, float d, float h, string sizeKey)
        {
            int baked = sizeKey == "S" ? 2 : sizeKey == "M" ? 3 : 4;
            for (int i = 0; i < baked; i++)
            {
                float z = 1.8f + i * ((d - 3.4f) / Mathf.Max(1, baked - 1));
                var go = new GameObject("BakedFill_" + i);
                go.transform.SetParent(root, false);
                go.transform.localPosition = new Vector3(0f, h - 0.35f, z);
                var light = go.AddComponent<Light>();
                light.type = LightType.Point;
                light.range = 7f;
                light.intensity = 1.5f;
                light.lightmapBakeType = LightmapBakeType.Baked;
                light.shadows = LightShadows.None;
            }
            int realtime = sizeKey == "S" ? 2 : 3;
            for (int i = 0; i < realtime; i++)
            {
                var go = new GameObject("RealtimeAccent_" + i);
                go.transform.SetParent(root, false);
                go.transform.localPosition = new Vector3((i % 2 == 0) ? -w * 0.28f : w * 0.28f, h - 0.4f, Mathf.Min(2.4f + i * 1.8f, d - 1.4f));
                var light = go.AddComponent<Light>();
                light.type = LightType.Point;
                light.range = 6f;
                light.intensity = 1.7f;
                light.lightmapBakeType = LightmapBakeType.Realtime;
                light.shadows = LightShadows.None;
            }
        }

        private static void AddSocket(Transform parent, string name, Vector3 pos, Quaternion rot, bool main)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = rot;
            var socket = go.AddComponent<LAInteriorDoorSocket>();
            socket.openingSize = new Vector2(2.4f, 2.8f);
            socket.isMainEntrance = main;
        }

        private static void Marker(Transform parent, string name, Vector3 pos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
        }

        private static GameObject Box(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.isStatic = true;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.DestroyImmediate(c);
            }
            var r = go.GetComponent<Renderer>();
            if (r != null && mat != null) r.sharedMaterial = mat;
            return go;
        }

        private static void LodBox(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat)
        {
            var holder = new GameObject(name);
            holder.transform.SetParent(parent, false);
            holder.transform.localPosition = pos;
            holder.isStatic = true;
            var lod0 = Box(holder.transform, name + "_LOD0", Vector3.zero, scale, mat, true);
            var lod1 = Box(holder.transform, name + "_LOD1", Vector3.zero, scale * 0.98f, mat, false);
            var group = holder.AddComponent<LODGroup>();
            group.SetLODs(new[]
            {
                new LOD(0.18f, new[] { lod0.GetComponent<Renderer>() }),
                new LOD(0.04f, new[] { lod1.GetComponent<Renderer>() }),
            });
            group.RecalculateBounds();
        }

        private static Material Load(string path)
        {
            return AssetDatabase.LoadAssetAtPath<Material>(path);
        }

        private static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Interiors/LA", "Vegas");
            CreateFolder(Root, "Prefabs");
            CreateFolder(Root, "Kits");
            CreateFolder(Root, "Editor");
        }

        private static void CreateFolder(string parent, string name)
        {
            string path = parent + "/" + name;
            if (!AssetDatabase.IsValidFolder(path))
                AssetDatabase.CreateFolder(parent, name);
        }
    }
}
