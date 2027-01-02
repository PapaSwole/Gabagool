using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.World;

namespace Gabagool.City
{
    /// <summary>
    /// Furnishes four Ring 1 shops when their streamed cells load.
    /// Matches the Block01 business interiors: walk in and out through the existing
    /// 2.4 x 2.8 m doorway, furniture stays inside the hollow shell, and the
    /// dressing is local scene geometry so every client that has the cell loaded
    /// sees the same shop. Does not edit cell scenes, building prefabs, or the
    /// existing Block01 business interiors.
    /// </summary>
    public static class Ring1ShopInteriorDresser
    {
        public const string InteriorRootName = "Ring1ShopInterior";

        const float WallThickness = 0.3f;
        const float DoorClearHalfWidth = 1.35f;
        const float DoorClearDepth = 1.8f;
        const float DressingCeilingCap = 4.4f;

        static readonly ShopSpec[] Shops =
        {
            new ShopSpec("Bld_way_537085144", "7-ELEVEN", ShopKind.Convenience, "Vegas_R01_Cell_4_-8"),
            new ShopSpec("Bld_way_543178410", "NEON MUSEUM GIFT SHOP", ShopKind.Souvenir, "Vegas_R01_Cell_4_6"),
            new ShopSpec("Bld_way_1380483074", "TAQUERIA KTRINA", ShopKind.Diner, "Vegas_R01_Cell_-3_-8"),
            new ShopSpec("Bld_way_227012746", "GAMBLERS GENERAL STORE", ShopKind.General, "Vegas_R01_Cell_-7_-6"),
        };

        static readonly Dictionary<string, Material> Mats = new Dictionary<string, Material>();
        static readonly HashSet<string> DressedScenes = new HashSet<string>();
        static bool _hooked;
        static Material _textMat;
        static Font _font;

        enum ShopKind
        {
            Convenience,
            Souvenir,
            Diner,
            General
        }

        struct ShopSpec
        {
            public readonly string BuildingName;
            public readonly string DisplayName;
            public readonly ShopKind Kind;
            public readonly string CellScene;

            public ShopSpec(string buildingName, string displayName, ShopKind kind, string cellScene)
            {
                BuildingName = buildingName;
                DisplayName = displayName;
                Kind = kind;
                CellScene = cellScene;
            }
        }

        struct Room
        {
            public Transform Root;
            public float HalfW;
            public float FrontZ;
            public float BackZ;
            public float Ceiling;
            public float MidZ;
            public float CounterZ;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (!_hooked)
            {
                SceneManager.sceneLoaded += OnSceneLoaded;
                SceneManager.sceneUnloaded += OnSceneUnloaded;
                _hooked = true;
            }

            for (int i = 0; i < SceneManager.sceneCount; i++)
                DressScene(SceneManager.GetSceneAt(i));
        }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            DressScene(scene);
        }

        static void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid() && !string.IsNullOrEmpty(scene.name))
                DressedScenes.Remove(scene.name);
        }

        public static int DressScene(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return 0;
            if (scene.name == null || !scene.name.StartsWith("Vegas_R01_Cell_"))
                return 0;

            bool wantsShop = false;
            for (int s = 0; s < Shops.Length; s++)
            {
                if (scene.name == Shops[s].CellScene)
                    wantsShop = true;
            }

            if (!wantsShop)
                return 0;
            if (DressedScenes.Contains(scene.name))
                return 0;

            int dressed = 0;
            int expected = 0;
            GameObject[] roots = scene.GetRootGameObjects();
            for (int s = 0; s < Shops.Length; s++)
            {
                if (scene.name != Shops[s].CellScene)
                    continue;

                expected++;
                Transform building = FindBuilding(roots, Shops[s].BuildingName);
                if (building == null)
                {
                    Debug.LogWarning("[Gabagool] Ring 1 shop missing in " + scene.name + ": " + Shops[s].BuildingName);
                    continue;
                }

                if (building.Find(InteriorRootName) != null)
                {
                    dressed++;
                    continue;
                }

                if (DressBuilding(building, Shops[s]))
                    dressed++;
            }

            if (dressed >= expected && expected > 0)
                DressedScenes.Add(scene.name);

            if (dressed > 0)
                Debug.Log("[Gabagool] Ring 1 shop interiors dressed in " + scene.name + ": " + dressed);
            return dressed;
        }

        static Transform FindBuilding(GameObject[] roots, string name)
        {
            for (int i = 0; i < roots.Length; i++)
            {
                Transform found = FindNamed(roots[i].transform, name);
                if (found != null)
                    return found;
            }

            return null;
        }

        static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindNamed(t.GetChild(i), name);
                if (found != null)
                    return found;
            }

            return null;
        }

        static bool DressBuilding(Transform building, ShopSpec spec)
        {
            Transform doorway = building.Find("Doorway");
            Transform visual = building.Find("Visual");
            Transform floor = visual != null ? visual.Find("Floor") : null;
            Transform wallBack = visual != null ? visual.Find("Wall_Back") : null;
            if (doorway == null || floor == null || wallBack == null)
            {
                Debug.LogWarning("[Gabagool] Ring 1 shop is missing doorway/floor: " + spec.BuildingName);
                return false;
            }

            float width = Mathf.Abs(floor.localScale.x);
            float depth = Mathf.Abs(floor.localScale.z);
            float ceiling = Mathf.Max(3.0f, wallBack.localScale.y);
            if (width < 6f || depth < 8f)
            {
                Debug.LogWarning("[Gabagool] Ring 1 shop too small to furnish: " + spec.BuildingName);
                return false;
            }

            var holder = new GameObject(InteriorRootName);
            holder.transform.SetParent(building, false);
            holder.transform.localPosition = Vector3.zero;
            holder.transform.localRotation = Quaternion.identity;
            holder.transform.localScale = Vector3.one;

            Transform counter = building.Find("Counter");
            var room = new Room
            {
                Root = holder.transform,
                HalfW = width * 0.5f - WallThickness - 0.04f,
                FrontZ = -depth * 0.5f + WallThickness + 0.04f,
                BackZ = depth * 0.5f - WallThickness - 0.04f,
                Ceiling = ceiling,
                MidZ = 0f,
                CounterZ = counter != null ? counter.localPosition.z : depth * 0.5f - WallThickness - 0.8f
            };
            room.MidZ = (room.FrontZ + room.BackZ) * 0.5f;

            BuildShell(room, spec);
            switch (spec.Kind)
            {
                case ShopKind.Convenience:
                    BuildConvenience(room);
                    break;
                case ShopKind.Souvenir:
                    BuildSouvenir(room);
                    break;
                case ShopKind.Diner:
                    BuildDiner(room);
                    break;
                default:
                    BuildGeneral(room);
                    break;
            }

            return true;
        }

        static void BuildShell(Room room, ShopSpec spec)
        {
            Color floorColor, wallColor, trimColor, lightColor;
            switch (spec.Kind)
            {
                case ShopKind.Convenience:
                    floorColor = new Color(0.82f, 0.84f, 0.80f);
                    wallColor = new Color(0.93f, 0.94f, 0.90f);
                    trimColor = new Color(0.10f, 0.45f, 0.22f);
                    lightColor = new Color(0.95f, 0.98f, 1f);
                    break;
                case ShopKind.Souvenir:
                    floorColor = new Color(0.28f, 0.18f, 0.12f);
                    wallColor = new Color(0.18f, 0.10f, 0.22f);
                    trimColor = new Color(1f, 0.35f, 0.75f);
                    lightColor = new Color(1f, 0.82f, 0.95f);
                    break;
                case ShopKind.Diner:
                    floorColor = new Color(0.86f, 0.82f, 0.72f);
                    wallColor = new Color(0.55f, 0.78f, 0.74f);
                    trimColor = new Color(0.80f, 0.12f, 0.14f);
                    lightColor = new Color(1f, 0.93f, 0.80f);
                    break;
                default:
                    floorColor = new Color(0.55f, 0.42f, 0.28f);
                    wallColor = new Color(0.72f, 0.62f, 0.42f);
                    trimColor = new Color(0.85f, 0.65f, 0.18f);
                    lightColor = new Color(1f, 0.90f, 0.70f);
                    break;
            }

            Material floor = Mat("floor_" + spec.Kind, floorColor, Color.black, 0.35f);
            Material wall = Mat("wall_" + spec.Kind, wallColor, Color.black, 0.25f);
            Material trim = Mat("trim_" + spec.Kind, trimColor, trimColor * 0.8f, 0.55f);
            Material ceiling = Mat("ceiling", new Color(0.12f, 0.11f, 0.13f), Color.black, 0.2f);

            float depth = room.BackZ - room.FrontZ;
            float linerH = Mathf.Min(room.Ceiling, DressingCeilingCap);
            float dressCeil = linerH;

            Box(room.Root, "FloorOverlay", new Vector3(0f, 0.012f, room.MidZ), new Vector3(room.HalfW * 2f, 0.02f, depth), floor, false);

            Box(room.Root, "WallLiner_Back", new Vector3(0f, linerH * 0.5f, room.BackZ - 0.02f), new Vector3(room.HalfW * 2f, linerH, 0.04f), wall, false);
            Box(room.Root, "WallLiner_Left", new Vector3(-room.HalfW + 0.02f, linerH * 0.5f, room.MidZ), new Vector3(0.04f, linerH, depth), wall, false);
            Box(room.Root, "WallLiner_Right", new Vector3(room.HalfW - 0.02f, linerH * 0.5f, room.MidZ), new Vector3(0.04f, linerH, depth), wall, false);

            float sideW = Mathf.Max(0.4f, room.HalfW - 1.2f);
            Box(room.Root, "WallLiner_FrontLeft", new Vector3(-1.2f - sideW * 0.5f, linerH * 0.5f, room.FrontZ + 0.02f), new Vector3(sideW, linerH, 0.04f), wall, false);
            Box(room.Root, "WallLiner_FrontRight", new Vector3(1.2f + sideW * 0.5f, linerH * 0.5f, room.FrontZ + 0.02f), new Vector3(sideW, linerH, 0.04f), wall, false);
            Box(room.Root, "WallLiner_FrontAboveDoor", new Vector3(0f, (2.8f + linerH) * 0.5f, room.FrontZ + 0.02f), new Vector3(2.4f, Mathf.Max(0.2f, linerH - 2.8f), 0.04f), wall, false);

            float bandY = Mathf.Min(3.15f, linerH - 0.25f);
            Box(room.Root, "Trim_Back", new Vector3(0f, bandY, room.BackZ - 0.06f), new Vector3(room.HalfW * 2f, 0.12f, 0.04f), trim, false);
            Box(room.Root, "Trim_Left", new Vector3(-room.HalfW + 0.06f, bandY, room.MidZ), new Vector3(0.04f, 0.12f, depth), trim, false);
            Box(room.Root, "Trim_Right", new Vector3(room.HalfW - 0.06f, bandY, room.MidZ), new Vector3(0.04f, 0.12f, depth), trim, false);

            Box(room.Root, "Ceiling", new Vector3(0f, dressCeil + 0.05f, room.MidZ), new Vector3(room.HalfW * 2f, 0.1f, depth), ceiling, false);

            Vector3[] spots =
            {
                new Vector3(-room.HalfW * 0.45f, 0f, room.FrontZ + depth * 0.28f),
                new Vector3(room.HalfW * 0.45f, 0f, room.FrontZ + depth * 0.28f),
                new Vector3(-room.HalfW * 0.45f, 0f, room.FrontZ + depth * 0.68f),
                new Vector3(room.HalfW * 0.45f, 0f, room.FrontZ + depth * 0.68f),
                new Vector3(0f, 0f, room.MidZ)
            };
            for (int i = 0; i < spots.Length; i++)
            {
                Box(room.Root, "CeilingLight_" + i, new Vector3(spots[i].x, dressCeil - 0.08f, spots[i].z), new Vector3(0.55f, 0.1f, 0.55f), trim, false);
                PointLight(room.Root, "InteriorLight_" + i, new Vector3(spots[i].x, dressCeil - 0.55f, spots[i].z), lightColor, 5.5f, 8.5f);
            }

            Sign(room.Root, "ShopSign", spec.DisplayName, new Vector3(0f, Mathf.Min(2.7f, linerH - 0.5f), room.BackZ - 0.08f), 0f, trim);
        }

        static void BuildConvenience(Room room)
        {
            Material shelf = Mat("cstore_shelf", new Color(0.75f, 0.76f, 0.78f), Color.black, 0.45f);
            Material goodsA = Mat("cstore_goods_a", new Color(0.85f, 0.25f, 0.18f), Color.black, 0.4f);
            Material goodsB = Mat("cstore_goods_b", new Color(0.20f, 0.45f, 0.85f), Color.black, 0.4f);
            Material goodsC = Mat("cstore_goods_c", new Color(0.95f, 0.78f, 0.15f), Color.black, 0.4f);
            Material cooler = Mat("cstore_cooler", new Color(0.55f, 0.75f, 0.85f), new Color(0.25f, 0.55f, 0.75f), 0.85f);
            Material counterTop = Mat("cstore_counter", new Color(0.18f, 0.18f, 0.20f), Color.black, 0.7f);

            float gondolaX = Mathf.Min(room.HalfW - 1.15f, DoorClearHalfWidth + 1.35f);
            float z0 = room.FrontZ + DoorClearDepth + 0.8f;
            float z1 = room.CounterZ - 1.6f;
            int rows = Mathf.Max(2, Mathf.FloorToInt((z1 - z0) / 2.3f));
            for (int i = 0; i < rows; i++)
            {
                float z = z0 + i * 2.3f;
                Gondola(room.Root, "Gondola_L_" + i, -gondolaX, z, shelf, i % 2 == 0 ? goodsA : goodsB);
                Gondola(room.Root, "Gondola_R_" + i, gondolaX, z, shelf, i % 2 == 0 ? goodsC : goodsA);
            }

            float coolerZ = room.BackZ - 0.48f;
            CoolerBank(room.Root, "Cooler_L", -room.HalfW + 1.7f, coolerZ, cooler);
            CoolerBank(room.Root, "Cooler_R", room.HalfW - 1.7f, coolerZ, cooler);

            Box(room.Root, "RegisterPad", new Vector3(0.95f, 1.08f, room.CounterZ), new Vector3(0.42f, 0.12f, 0.38f), counterTop, false);
            Box(room.Root, "SnackRack", new Vector3(-room.HalfW + 0.38f, 1.15f, room.FrontZ + 3.2f), new Vector3(0.55f, 2.1f, 1.4f), shelf, true);
            Box(room.Root, "DrinkFridgeFront", new Vector3(room.HalfW - 0.42f, 1.05f, room.FrontZ + 3.4f), new Vector3(0.7f, 2.1f, 1.6f), cooler, true);

            Sign(room.Root, "AisleSign", "COLD DRINKS", new Vector3(room.HalfW - 0.1f, 2.35f, room.MidZ), 90f, Mat("cstore_neon", new Color(0.15f, 0.85f, 0.35f), new Color(0.1f, 0.9f, 0.3f), 0.5f));
        }

        static void BuildSouvenir(Room room)
        {
            Material wood = Mat("gift_wood", new Color(0.38f, 0.22f, 0.12f), Color.black, 0.4f);
            Material neon = Mat("gift_neon", new Color(1f, 0.3f, 0.75f), new Color(1f, 0.2f, 0.7f), 0.55f);
            Material postcard = Mat("gift_postcard", new Color(0.95f, 0.85f, 0.35f), Color.black, 0.35f);
            Material shirt = Mat("gift_shirt", new Color(0.15f, 0.15f, 0.18f), Color.black, 0.3f);
            Material magnet = Mat("gift_magnet", new Color(0.2f, 0.7f, 0.85f), new Color(0.1f, 0.4f, 0.6f), 0.6f);

            float rackX = room.HalfW - 0.7f;
            float z = room.FrontZ + DoorClearDepth + 1.1f;
            int n = 0;
            while (z < room.CounterZ - 1.8f)
            {
                DisplayRack(room.Root, "PostcardRack_L_" + n, -rackX, z, wood, postcard);
                ShirtRack(room.Root, "ShirtRack_R_" + n, rackX, z, wood, shirt);
                z += 2.4f;
                n++;
            }

            Box(room.Root, "MagnetWall", new Vector3(-room.HalfW + 0.08f, 1.7f, room.MidZ), new Vector3(0.06f, 1.6f, 3.4f), magnet, false);
            Box(room.Root, "SnowGlobeCase", new Vector3(-2.4f, 0.55f, room.CounterZ - 1.7f), new Vector3(1.8f, 1.1f, 0.7f), wood, true);
            Box(room.Root, "MugCase", new Vector3(2.4f, 0.55f, room.CounterZ - 1.7f), new Vector3(1.8f, 1.1f, 0.7f), wood, true);
            Box(room.Root, "RegisterPad", new Vector3(0.95f, 1.08f, room.CounterZ), new Vector3(0.42f, 0.12f, 0.38f), wood, false);

            Sign(room.Root, "GiftNeon", "I ❤ VEGAS", new Vector3(-room.HalfW + 0.1f, 2.45f, room.FrontZ + 2.6f), -90f, neon);
            Sign(room.Root, "GiftNeonR", "POSTCARDS", new Vector3(room.HalfW - 0.1f, 2.45f, room.FrontZ + 2.6f), 90f, neon);
        }

        static void BuildDiner(Room room)
        {
            Material booth = Mat("diner_booth", new Color(0.75f, 0.10f, 0.12f), Color.black, 0.5f);
            Material cream = Mat("diner_cream", new Color(0.95f, 0.92f, 0.84f), Color.black, 0.5f);
            Material chrome = Mat("diner_chrome", new Color(0.75f, 0.77f, 0.80f), Color.black, 0.9f);
            Material steel = Mat("diner_steel", new Color(0.62f, 0.64f, 0.67f), Color.black, 0.8f);
            Material board = Mat("diner_board", new Color(0.05f, 0.08f, 0.06f), Color.black, 0.3f);
            Material neon = Mat("diner_neon", new Color(1f, 0.18f, 0.12f), new Color(1f, 0.12f, 0.1f), 0.5f);

            float boothX = Mathf.Max(2.3f, room.HalfW - 1.15f);
            float z = room.FrontZ + DoorClearDepth + 1.3f;
            int i = 0;
            while (z < room.CounterZ - 2.0f && i < 4)
            {
                Booth(room.Root, "Booth_L_" + i, -boothX, z, booth, cream, chrome);
                Booth(room.Root, "Booth_R_" + i, boothX, z, booth, cream, chrome);
                z += 2.35f;
                i++;
            }

            float stoolZ = room.CounterZ - 0.95f;
            float[] stoolX = { -1.45f, -1.05f, 1.05f, 1.45f };
            for (int s = 0; s < stoolX.Length; s++)
            {
                if (Mathf.Abs(stoolX[s]) + 0.25f < room.HalfW - 0.4f)
                    Cyl(room.Root, "Stool_" + s, new Vector3(stoolX[s], 0.38f, stoolZ), new Vector3(0.32f, 0.38f, 0.32f), chrome, true);
            }

            Box(room.Root, "KitchenPass", new Vector3(0f, 1.75f, room.BackZ - 0.08f), new Vector3(Mathf.Min(4.2f, room.HalfW * 1.2f), 0.9f, 0.06f), steel, false);
            Box(room.Root, "MenuBoard", new Vector3(0f, 2.7f, room.BackZ - 0.07f), new Vector3(Mathf.Min(3.2f, room.HalfW * 1.1f), 1.0f, 0.05f), board, false);
            Text(room.Root, "MenuText", "TACOS  BURRITOS  HORCHATA\nALL DAY BREAKFAST", new Vector3(0f, 2.7f, room.BackZ - 0.12f), 0f, 0.045f, new Color(1f, 0.95f, 0.8f));
            Box(room.Root, "RegisterPad", new Vector3(0.9f, 1.08f, room.CounterZ), new Vector3(0.42f, 0.12f, 0.38f), steel, false);

            Sign(room.Root, "DinerNeon", "TACOS", new Vector3(-room.HalfW + 0.1f, 2.4f, room.MidZ), -90f, neon);
        }

        static void BuildGeneral(Room room)
        {
            Material wood = Mat("gen_wood", new Color(0.42f, 0.28f, 0.16f), Color.black, 0.4f);
            Material felt = Mat("gen_felt", new Color(0.08f, 0.32f, 0.16f), Color.black, 0.25f);
            Material chip = Mat("gen_chip", new Color(0.85f, 0.15f, 0.15f), Color.black, 0.55f);
            Material gold = Mat("gen_gold", new Color(0.85f, 0.65f, 0.18f), new Color(0.9f, 0.65f, 0.15f), 0.7f);
            Material boxMat = Mat("gen_box", new Color(0.55f, 0.38f, 0.18f), Color.black, 0.35f);

            float shelfX = room.HalfW - 0.55f;
            float z = room.FrontZ + DoorClearDepth + 1.0f;
            int n = 0;
            while (z < room.CounterZ - 1.7f)
            {
                ShelfUnit(room.Root, "Shelf_L_" + n, -shelfX, z, wood, boxMat);
                ShelfUnit(room.Root, "Shelf_R_" + n, shelfX, z, wood, gold);
                z += 2.2f;
                n++;
            }

            Box(room.Root, "PokerTable", new Vector3(-2.6f, 0.38f, room.MidZ), new Vector3(1.8f, 0.76f, 1.8f), felt, true);
            Cyl(room.Root, "ChipStack_A", new Vector3(-2.9f, 0.82f, room.MidZ), new Vector3(0.18f, 0.06f, 0.18f), chip, false);
            Cyl(room.Root, "ChipStack_B", new Vector3(-2.3f, 0.82f, room.MidZ + 0.2f), new Vector3(0.18f, 0.06f, 0.18f), gold, false);
            Box(room.Root, "DiceBin", new Vector3(2.5f, 0.5f, room.MidZ - 0.4f), new Vector3(1.3f, 1.0f, 0.8f), wood, true);
            Box(room.Root, "RegisterPad", new Vector3(0.95f, 1.08f, room.CounterZ), new Vector3(0.42f, 0.12f, 0.38f), gold, false);

            Sign(room.Root, "GeneralNeon", "CHIPS DICE CARDS", new Vector3(-room.HalfW + 0.1f, 2.35f, room.MidZ), -90f, gold);
        }

        static void Gondola(Transform parent, string name, float x, float z, Material shelf, Material goods)
        {
            var g = new GameObject(name);
            g.transform.SetParent(parent, false);
            g.transform.localPosition = new Vector3(x, 0f, z);
            Box(g.transform, "Body", new Vector3(0f, 0.9f, 0f), new Vector3(1.15f, 1.8f, 1.7f), shelf, true);
            Box(g.transform, "GoodsA", new Vector3(0f, 0.55f, 0f), new Vector3(1.05f, 0.18f, 1.55f), goods, false);
            Box(g.transform, "GoodsB", new Vector3(0f, 1.05f, 0f), new Vector3(1.05f, 0.18f, 1.55f), goods, false);
            Box(g.transform, "GoodsC", new Vector3(0f, 1.55f, 0f), new Vector3(1.05f, 0.18f, 1.55f), goods, false);
        }

        static void CoolerBank(Transform parent, string name, float x, float z, Material cooler)
        {
            Box(parent, name, new Vector3(x, 1.15f, z), new Vector3(2.6f, 2.3f, 0.8f), cooler, true);
        }

        static void DisplayRack(Transform parent, string name, float x, float z, Material wood, Material goods)
        {
            var g = new GameObject(name);
            g.transform.SetParent(parent, false);
            g.transform.localPosition = new Vector3(x, 0f, z);
            Box(g.transform, "Stand", new Vector3(0f, 0.85f, 0f), new Vector3(0.7f, 1.7f, 1.5f), wood, true);
            Box(g.transform, "Cards", new Vector3(0f, 1.35f, 0f), new Vector3(0.62f, 0.7f, 1.35f), goods, false);
        }

        static void ShirtRack(Transform parent, string name, float x, float z, Material wood, Material shirt)
        {
            var g = new GameObject(name);
            g.transform.SetParent(parent, false);
            g.transform.localPosition = new Vector3(x, 0f, z);
            Box(g.transform, "Rail", new Vector3(0f, 1.55f, 0f), new Vector3(0.08f, 0.08f, 1.6f), wood, false);
            Box(g.transform, "PostA", new Vector3(0f, 0.8f, -0.75f), new Vector3(0.08f, 1.6f, 0.08f), wood, true);
            Box(g.transform, "PostB", new Vector3(0f, 0.8f, 0.75f), new Vector3(0.08f, 1.6f, 0.08f), wood, false);
            Box(g.transform, "Shirts", new Vector3(0f, 1.15f, 0f), new Vector3(0.35f, 0.85f, 1.4f), shirt, true);
        }

        static void ShelfUnit(Transform parent, string name, float x, float z, Material wood, Material goods)
        {
            var g = new GameObject(name);
            g.transform.SetParent(parent, false);
            g.transform.localPosition = new Vector3(x, 0f, z);
            Box(g.transform, "Frame", new Vector3(0f, 1.05f, 0f), new Vector3(0.7f, 2.1f, 1.6f), wood, true);
            Box(g.transform, "GoodsA", new Vector3(0f, 0.55f, 0f), new Vector3(0.6f, 0.22f, 1.45f), goods, false);
            Box(g.transform, "GoodsB", new Vector3(0f, 1.15f, 0f), new Vector3(0.6f, 0.22f, 1.45f), goods, false);
            Box(g.transform, "GoodsC", new Vector3(0f, 1.75f, 0f), new Vector3(0.6f, 0.22f, 1.45f), goods, false);
        }

        static void Booth(Transform parent, string name, float x, float z, Material seat, Material table, Material chrome)
        {
            var b = new GameObject(name);
            b.transform.SetParent(parent, false);
            b.transform.localPosition = new Vector3(x, 0f, z);
            float dir = x < 0f ? 1f : -1f;
            Box(b.transform, "SeatA", new Vector3(0f, 0.25f, -0.58f), new Vector3(1.45f, 0.5f, 0.46f), seat, true);
            Box(b.transform, "BackA", new Vector3(0f, 0.70f, -0.78f), new Vector3(1.45f, 0.5f, 0.1f), seat, false);
            Box(b.transform, "SeatB", new Vector3(0f, 0.25f, 0.58f), new Vector3(1.45f, 0.5f, 0.46f), seat, true);
            Box(b.transform, "BackB", new Vector3(0f, 0.70f, 0.78f), new Vector3(1.45f, 0.5f, 0.1f), seat, false);
            Box(b.transform, "TableTop", new Vector3(dir * 0.05f, 0.74f, 0f), new Vector3(1.25f, 0.06f, 0.64f), table, false);
            Box(b.transform, "TableLeg", new Vector3(dir * 0.05f, 0.36f, 0f), new Vector3(0.1f, 0.72f, 0.1f), chrome, false);
        }

        static GameObject Box(Transform parent, string name, Vector3 localPos, Vector3 size, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = size;
            var renderer = go.GetComponent<Renderer>();
            if (renderer != null)
                renderer.sharedMaterial = mat;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null)
                    Object.Destroy(c);
            }

            return go;
        }

        static GameObject Cyl(Transform parent, string name, Vector3 localPos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = scale;
            var renderer = go.GetComponent<Renderer>();
            if (renderer != null)
                renderer.sharedMaterial = mat;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null)
                    Object.Destroy(c);
            }

            return go;
        }

        static void PointLight(Transform parent, string name, Vector3 localPos, Color color, float intensity, float range)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = color;
            light.intensity = intensity;
            light.range = range;
            light.shadows = LightShadows.None;
        }

        static void Sign(Transform parent, string name, string text, Vector3 localPos, float yaw, Material neon)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            float w = Mathf.Max(1.4f, text.Length * 0.22f + 0.4f);
            Box(go.transform, "Back", Vector3.zero, new Vector3(w, 0.62f, 0.04f), Mat("sign_back", new Color(0.04f, 0.03f, 0.05f), Color.black, 0.4f), false);
            Box(go.transform, "BorderTop", new Vector3(0f, 0.32f, -0.01f), new Vector3(w, 0.04f, 0.05f), neon, false);
            Box(go.transform, "BorderBottom", new Vector3(0f, -0.32f, -0.01f), new Vector3(w, 0.04f, 0.05f), neon, false);
            bool facePlusZ = Mathf.Abs(Mathf.DeltaAngle(yaw, 180f)) < 1f;
            Text(go.transform, "Text", text, new Vector3(0f, 0f, facePlusZ ? 0.04f : -0.04f), facePlusZ ? 180f : 0f, 0.055f, neon.HasProperty("_EmissionColor") ? neon.GetColor("_EmissionColor") : Color.white);
        }

        static void Text(Transform parent, string name, string text, Vector3 localPos, float yaw, float charSize, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var tm = go.AddComponent<TextMesh>();
            tm.text = text;
            tm.fontSize = 64;
            tm.characterSize = charSize;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = color;
            tm.fontStyle = FontStyle.Bold;
            Font font = LoadFont();
            if (font != null)
            {
                tm.font = font;
                var mr = go.GetComponent<MeshRenderer>();
                if (mr != null)
                    mr.sharedMaterial = TextMaterial(font);
            }
        }

        static Font LoadFont()
        {
            if (_font != null)
                return _font;
            _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (_font == null)
                _font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            return _font;
        }

        static Material TextMaterial(Font font)
        {
            if (_textMat != null)
                return _textMat;
            Shader shader = Shader.Find("Sprites/Default");
            if (shader == null)
                shader = font.material.shader;
            _textMat = new Material(shader) { name = "M_Ring1InteriorText" };
            if (font.material != null)
                _textMat.mainTexture = font.material.mainTexture;
            _textMat.renderQueue = 3000;
            return _textMat;
        }

        static Material Mat(string name, Color baseColor, Color emission, float smoothness)
        {
            if (Mats.TryGetValue(name, out Material cached) && cached != null)
                return cached;
            Material mat = UrpEmissionUtil.CreateLitMaterial("M_Ring1_" + name, baseColor, emission, smoothness);
            Mats[name] = mat;
            return mat;
        }
    }
}
