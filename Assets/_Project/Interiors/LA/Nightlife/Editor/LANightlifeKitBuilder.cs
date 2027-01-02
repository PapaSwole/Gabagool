using System.IO;
using Gabagool.Interiors.LA;
using Gabagool.Interiors.LA.Nightlife;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Nightlife.Editor
{
    /// <summary>
    /// Rebuilds the LA nightclub and bar kits as plain prefabs.
    /// Menu: Tools > Gabagool > LA Interiors > Build Nightlife Kits
    /// Cloud YAML for the same kits is emitted by Nightlife/Tools/generate_nightlife_kits.py
    /// because this VM has no Unity license.
    /// </summary>
    public static class LANightlifeKitBuilder
    {
        private const string Root = "Assets/_Project/Interiors/LA/Nightlife";
        private const string PrefabFolder = Root + "/Prefabs";
        private const string KitFolder = Root + "/Kits";
        private const string MatFolder = Root + "/Materials";
        private const string Quat = "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/";

        private const float DoorW = 2.4f;
        private const float DoorH = 2.8f;
        private const float WallT = 0.16f;
        private const float Ceiling = 3.6f;

        [MenuItem("Tools/Gabagool/LA Interiors/Build Nightlife Kits")]
        public static void BuildMenu()
        {
            BuildAll();
        }

        public static void BuildAll()
        {
            EnsureFolders();
            string[] sizes = { "S", "M", "L" };
            foreach (string size in sizes)
            {
                BuildOne(LAInteriorCategory.Nightclub, size, "Strip");
                BuildOne(LAInteriorCategory.Nightclub, size, "Mega");
                BuildOne(LAInteriorCategory.Bar, size, "Fremont");
                BuildOne(LAInteriorCategory.Bar, size, "Lounge");
                BuildOne(LAInteriorCategory.Bar, size, "Sports");
            }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LA Nightlife] Built 15 Vegas nightclub/bar kits.");
        }

        private static void BuildOne(LAInteriorCategory category, string size, string variant)
        {
            bool club = category == LAInteriorCategory.Nightclub;
            string name = "LA_" + (club ? "Nightclub" : "Bar") + "_" + size + "_" + variant;
            var root = new GameObject(name);
            try
            {
                float w, d, h;
                Footprint(size, out w, out d, out h);
                Palette pal = MakePalette(club, variant);
                float backX = 0f;
                BuildShell(root.transform, w, d, h, pal, backX);
                if (club)
                    DressNightclub(root.transform, size, variant, w, d, h, pal);
                else
                    DressBar(root.transform, size, variant, w, d, h, pal);

                AddSocket(root.transform, "DoorSocket", Vector3.zero, 0f, true);
                AddSocket(root.transform, "DoorSocket_Back", new Vector3(backX, 0f, d), 180f, false);

                var hook = root.AddComponent<LAInteriorOwnershipHook>();
                hook.businessId = name;
                hook.category = category;
                hook.leasePerDay = Lease(club, size);
                hook.purchasePrice = Price(club, size);
                hook.leasable = true;
                hook.purchasable = true;
                root.AddComponent<LANightlifeLookRandomizer>();

                SetStatic(root);
                string prefabPath = PrefabFolder + "/" + name + ".prefab";
                GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
                WriteKit(name, category, size, variant, prefab, w, h, d, hook.leasePerDay, hook.purchasePrice);
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        private static void Footprint(string size, out float w, out float d, out float h)
        {
            if (size == "S") { w = 6f; d = 8f; h = Ceiling; }
            else if (size == "M") { w = 10f; d = 14f; h = Ceiling; }
            else { w = 16f; d = 24f; h = 7.2f; }
        }

        private static int Lease(bool club, string size)
        {
            if (club) return size == "S" ? 220 : size == "M" ? 410 : 860;
            return size == "S" ? 140 : size == "M" ? 260 : 490;
        }

        private static int Price(bool club, string size)
        {
            if (club) return size == "S" ? 32000 : size == "M" ? 68000 : 145000;
            return size == "S" ? 20000 : size == "M" ? 42000 : 90000;
        }

        private struct Palette
        {
            public Material floor, wall, trim, neonA, neonB, barBody, barTop, velvet, dance, stage, glass, chrome, bottle, ceiling, gold;
            public Color light;
        }

        private static Palette MakePalette(bool club, string variant)
        {
            bool mega = variant == "Mega";
            bool fremont = variant == "Fremont";
            bool sports = variant == "Sports";
            var p = new Palette();
            if (club)
            {
                p.floor = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Casino_Carpet.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_Floor.mat");
                p.wall = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Casino_Wall.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_Wall.mat");
                p.trim = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Casino_Gold.mat" : "Assets/_Project/City/Materials/M_City_Neon.mat");
                p.neonA = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Neon_Gold.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_Neon.mat");
                p.neonB = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Neon_Red.mat" : "Assets/_Project/Interiors/Materials/M_Neon_Cyan.mat");
                p.barBody = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Casino_Wood.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_BarBody.mat");
                p.barTop = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Casino_BarTop.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_BarTop.mat");
                p.velvet = LoadMat(mega ? "Assets/_Project/Interiors/Materials/M_Diner_Booth.mat" : "Assets/_Project/Interiors/Materials/M_Lounge_Velvet.mat");
                p.dance = LoadMat(MatFolder + (mega ? "/M_Nightlife_Dance_Hollywood.mat" : "/M_Nightlife_Dance_Sunset.mat"));
                p.light = mega ? new Color(1f, 0.55f, 0.25f) : new Color(1f, 0.28f, 0.72f);
            }
            else if (fremont)
            {
                p.floor = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Wall.mat");
                p.trim = LoadMat("Assets/_Project/City/Materials/M_City_Neon.mat");
                p.neonA = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Red.mat");
                p.neonB = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Cyan.mat");
                p.barBody = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
                p.barTop = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_BarTop.mat");
                p.velvet = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Booth.mat");
                p.dance = LoadMat(MatFolder + "/M_Nightlife_PoolFelt.mat");
                p.light = new Color(1f, 0.35f, 0.45f);
            }
            else if (sports)
            {
                p.floor = LoadMat("Assets/_Project/City/Materials/M_City_Interior.mat");
                p.wall = LoadMat("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Stucco_White.mat");
                p.trim = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Gold.mat");
                p.neonA = p.trim;
                p.neonB = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Green.mat");
                p.barBody = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
                p.barTop = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_BarTop.mat");
                p.velvet = LoadMat("Assets/_Project/Interiors/Materials/M_Diner_Booth.mat");
                p.dance = LoadMat(MatFolder + "/M_Nightlife_PoolFelt.mat");
                p.light = new Color(1f, 0.88f, 0.62f);
            }
            else
            {
                p.floor = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_Floor.mat");
                p.wall = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_Wall.mat");
                p.trim = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
                p.neonA = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_Neon.mat");
                p.neonB = LoadMat("Assets/_Project/Interiors/Materials/M_Neon_Gold.mat");
                p.barBody = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_BarBody.mat");
                p.barTop = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_BarTop.mat");
                p.velvet = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_Velvet.mat");
                p.dance = LoadMat(MatFolder + "/M_Nightlife_PoolFelt.mat");
                p.light = new Color(0.95f, 0.45f, 0.7f);
            }
            p.stage = LoadMat("Assets/_Project/Interiors/Materials/M_Lounge_Stage.mat");
            p.glass = LoadMat("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Glass_Curtain.mat");
            p.chrome = LoadMat("Assets/_Project/Interiors/Materials/M_Chrome.mat");
            p.bottle = LoadMat("Assets/_Project/Interiors/Materials/M_Bottle.mat");
            p.ceiling = LoadMat("Assets/_Project/Interiors/Materials/M_Ceiling.mat");
            p.gold = LoadMat("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
            return p;
        }

        private static void BuildShell(Transform r, float w, float d, float h, Palette pal, float backX)
        {
            Box(r, "Floor", new Vector3(0f, -0.05f, d * 0.5f), new Vector3(w, 0.1f, d), pal.floor, true);
            Box(r, "Ceiling", new Vector3(0f, h + 0.05f, d * 0.5f), new Vector3(w, 0.1f, d), pal.ceiling, false);
            Box(r, "Wall_L", new Vector3(-w * 0.5f + WallT * 0.5f, h * 0.5f, d * 0.5f), new Vector3(WallT, h, d), pal.wall, true);
            Box(r, "Wall_R", new Vector3(w * 0.5f - WallT * 0.5f, h * 0.5f, d * 0.5f), new Vector3(WallT, h, d), pal.wall, true);
            float side = (w - DoorW) * 0.5f;
            Box(r, "Wall_Front_L", new Vector3(-DoorW * 0.5f - side * 0.5f, h * 0.5f, WallT * 0.5f), new Vector3(side, h, WallT), pal.wall, true);
            Box(r, "Wall_Front_R", new Vector3(DoorW * 0.5f + side * 0.5f, h * 0.5f, WallT * 0.5f), new Vector3(side, h, WallT), pal.wall, true);
            Box(r, "Wall_Front_Header", new Vector3(0f, DoorH + (h - DoorH) * 0.5f, WallT * 0.5f), new Vector3(DoorW, h - DoorH, WallT), pal.wall, false);
            float leftW = (backX - DoorW * 0.5f) - (-w * 0.5f);
            float rightW = (w * 0.5f) - (backX + DoorW * 0.5f);
            if (leftW > 0.05f)
                Box(r, "Wall_Back_L", new Vector3(-w * 0.5f + leftW * 0.5f, h * 0.5f, d - WallT * 0.5f), new Vector3(leftW, h, WallT), pal.wall, true);
            if (rightW > 0.05f)
                Box(r, "Wall_Back_R", new Vector3(w * 0.5f - rightW * 0.5f, h * 0.5f, d - WallT * 0.5f), new Vector3(rightW, h, WallT), pal.wall, true);
            Box(r, "Wall_Back_Header", new Vector3(backX, DoorH + (h - DoorH) * 0.5f, d - WallT * 0.5f), new Vector3(DoorW, h - DoorH, WallT), pal.wall, false);
            Box(r, "NeonBand_L", new Vector3(-w * 0.5f + 0.1f, 3.15f, d * 0.5f), new Vector3(0.04f, 0.08f, d - 0.3f), pal.trim, false);
            Box(r, "NeonBand_R", new Vector3(w * 0.5f - 0.1f, 3.15f, d * 0.5f), new Vector3(0.04f, 0.08f, d - 0.3f), pal.trim, false);
            Model(r, "DoorFrame_Main", Quat + "Door_Double.fbx", new Vector3(0f, 0f, 0.02f), 0f);
            Model(r, "DoorFrame_Back", Quat + "Door_1.fbx", new Vector3(backX, 0f, d - 0.02f), 180f);
        }

        private static void DressNightclub(Transform r, string size, string variant, float w, float d, float h, Palette pal)
        {
            Cyl(r, "Stanchion_A", new Vector3(-1.7f, 0.5f, -0.55f), new Vector3(0.08f, 0.5f, 0.08f), pal.gold, true);
            Cyl(r, "Stanchion_B", new Vector3(-1.7f, 0.5f, -1.45f), new Vector3(0.08f, 0.5f, 0.08f), pal.gold, true);
            Box(r, "VelvetRope", new Vector3(-1.7f, 0.85f, -1.0f), new Vector3(0.06f, 0.06f, 0.9f), LoadMat(MatFolder + "/M_Nightlife_Rope.mat"), false);
            Box(r, "BouncerPodium", new Vector3(-2.15f, 0.55f, -0.7f), new Vector3(0.45f, 1.1f, 0.4f), pal.barBody, true);
            var counter = new GameObject("CounterAnchor");
            counter.transform.SetParent(r, false);
            counter.transform.localPosition = new Vector3(1.15f, 0f, 3.4f);

            float coatZ = 2.35f;
            LodBox(r, "CoatCheck_Counter", new Vector3(-w * 0.5f + 0.7f, 0.55f, coatZ), new Vector3(1.0f, 1.1f, 1.3f), pal.barBody, true);
            Box(r, "CoatCheck_Rail", new Vector3(-w * 0.5f + 0.28f, 1.5f, coatZ + 0.9f), new Vector3(0.08f, 0.08f, 1.4f), pal.chrome, false);
            Box(r, "CoatCheck_Neon", new Vector3(-w * 0.5f + 0.12f, 2.3f, coatZ), new Vector3(0.04f, 0.18f, 1.1f), pal.neonA, false);

            float barLen = size == "S" ? 2.2f : size == "M" ? 5.2f : 8.0f;
            float barZ = 2.2f + barLen * 0.5f;
            LodBox(r, "Bar_Body", new Vector3(w * 0.5f - 0.7f, 0.55f, barZ), new Vector3(0.85f, 1.1f, barLen), pal.barBody, true);
            Box(r, "Bar_Top", new Vector3(w * 0.5f - 0.65f, 1.13f, barZ), new Vector3(1.05f, 0.06f, barLen + 0.15f), pal.barTop, false);
            Box(r, "Bar_Neon", new Vector3(w * 0.5f - 1.15f, 0.95f, barZ), new Vector3(0.03f, 0.05f, barLen), pal.neonB, false);
            int stools = size == "S" ? 3 : size == "M" ? 5 : 8;
            for (int i = 0; i < stools; i++)
            {
                float z = barZ - barLen * 0.4f + i * (barLen * 0.8f / Mathf.Max(1, stools - 1));
                Model(r, "BarStool_" + i, Quat + "Stool.fbx", new Vector3(w * 0.5f - 1.55f, 0f, z), 90f);
            }

            float danceW = size == "S" ? 2.2f : size == "M" ? 4.2f : 7.0f;
            float danceD = size == "S" ? 2.0f : size == "M" ? 4.0f : 7.5f;
            float danceZ = size == "S" ? 4.55f : size == "M" ? 7.6f : 12.4f;
            Box(r, "DanceFloor", new Vector3(0f, 0.02f, danceZ), new Vector3(danceW, 0.04f, danceD), pal.dance, false);
            Box(r, "DanceNeon", new Vector3(0f, 0.05f, danceZ), new Vector3(danceW + 0.12f, 0.02f, danceD + 0.12f), pal.neonA, false);
            float djZ = size == "S" ? 5.85f : size == "M" ? 11.15f : 19.6f;
            float djX = -w * 0.5f + (size == "S" ? 1.35f : 2.1f);
            LodBox(r, "DJ_Booth", new Vector3(djX, 0.55f, djZ), new Vector3(size == "S" ? 1.6f : 2.2f, 1.1f, 0.7f), pal.stage, true);
            Box(r, "DJ_Deck", new Vector3(djX, 1.14f, djZ), new Vector3(size == "S" ? 1.3f : 1.8f, 0.08f, 0.5f), pal.chrome, false);
            Box(r, "DJ_Neon", new Vector3(djX, 2.4f, d - 0.2f), new Vector3(size == "S" ? 1.8f : 2.8f, 0.12f, 0.04f), pal.neonB, false);
            Box(r, "Speaker_L", new Vector3(djX - 0.85f, 0.7f, djZ), new Vector3(0.32f, 1.4f, 0.32f), pal.stage, true);
            Box(r, "Speaker_R", new Vector3(djX + 0.7f, 0.7f, djZ), new Vector3(0.32f, 1.4f, 0.32f), pal.stage, true);

            float rrW = size == "S" ? 1.35f : 2.2f;
            Box(r, "Restroom_Wall", new Vector3(-w * 0.5f + rrW, 1.5f, d - 2.55f), new Vector3(0.1f, 3.0f, 1.8f), pal.wall, true);
            Box(r, "Restroom_Front", new Vector3(-w * 0.5f + rrW * 0.28f, 1.5f, d - 3.45f), new Vector3(rrW * 0.42f, 3.0f, 0.1f), pal.wall, true);
            Box(r, "Restroom_Sign", new Vector3(-w * 0.5f + 0.8f, 2.4f, d - 3.37f), new Vector3(0.7f, 0.18f, 0.04f), pal.neonB, false);
            Model(r, "RestroomTrash", Quat + "Trashcan_Small1.fbx", new Vector3(-w * 0.5f + 0.4f, 0f, d - 2.7f), 0f);

            int vip = size == "S" ? 1 : size == "M" ? 2 : 3;
            for (int i = 0; i < vip; i++)
                VipBooth(r, "VIPBooth_" + i, new Vector3(-w * 0.5f + 1.15f, 0f, 3.7f + i * 2.1f), 90f, pal);

            if (size == "L")
            {
                Box(r, "Mezzanine_Floor_L", new Vector3(-5.4f, 3.55f, d * 0.5f), new Vector3(4.8f, 0.18f, d - 1.2f), pal.floor, true);
                Box(r, "Mezzanine_Floor_R", new Vector3(5.4f, 3.55f, d * 0.5f), new Vector3(4.8f, 0.18f, d - 1.2f), pal.floor, true);
                Box(r, "Mezzanine_Floor_Back", new Vector3(0f, 3.55f, d - 2.2f), new Vector3(6.4f, 0.18f, 3.2f), pal.floor, true);
                Box(r, "Rail_L", new Vector3(-3.05f, 4.15f, d * 0.5f), new Vector3(0.08f, 1.0f, d - 1.4f), pal.glass, false);
                Box(r, "Rail_R", new Vector3(3.05f, 4.15f, d * 0.5f), new Vector3(0.08f, 1.0f, d - 1.4f), pal.glass, false);
                Box(r, "Stair", new Vector3(-6.6f, 1.7f, 3.2f), new Vector3(1.4f, 3.4f, 2.4f), pal.stage, true);
                for (int i = 0; i < 3; i++)
                    VipBooth(r, "MezzVIP_" + i, new Vector3(-5.6f, 3.64f, 8.0f + i * 3.2f), 90f, pal);
                Box(r, "DayclubPool", new Vector3(5.5f, 3.72f, 10.5f), new Vector3(3.4f, 0.16f, 5.2f), LoadMat(MatFolder + "/M_Nightlife_PoolWater.mat"), false);
                Box(r, "DayclubDeck", new Vector3(5.5f, 3.64f, 10.5f), new Vector3(4.2f, 0.06f, 6.0f), pal.floor, false);
                Box(r, "Cabana_A", new Vector3(6.6f, 4.15f, 7.4f), new Vector3(1.4f, 0.9f, 1.4f), pal.velvet, true);
                Box(r, "Cabana_B", new Vector3(6.6f, 4.15f, 13.6f), new Vector3(1.4f, 0.9f, 1.4f), pal.velvet, true);
                Box(r, "TerraceRail", new Vector3(7.7f, 4.2f, 10.5f), new Vector3(0.08f, 1.0f, 6.2f), pal.glass, false);
                Box(r, "SkyNeon", new Vector3(0f, 6.6f, d * 0.5f), new Vector3(8.0f, 0.08f, 0.08f), pal.neonA, false);
            }

            PlaceLights(r, size, h, pal, true, danceZ);
            Box(r, "HeroNeon", new Vector3(0f, 2.7f, d - 0.18f), new Vector3(size == "S" ? 2.4f : 3.6f, 0.28f, 0.05f), pal.neonA, false);
        }

        private static void DressBar(Transform r, string size, string variant, float w, float d, float h, Palette pal)
        {
            var counter = new GameObject("CounterAnchor");
            counter.transform.SetParent(r, false);
            counter.transform.localPosition = new Vector3(-1.15f, 0f, 3.4f);
            float barLen = size == "S" ? 2.7f : size == "M" ? 7.4f : 12.0f;
            float barZ = 2.0f + barLen * 0.5f;
            LodBox(r, "LongBar_Body", new Vector3(-w * 0.5f + 0.7f, 0.55f, barZ), new Vector3(0.9f, 1.1f, barLen), pal.barBody, true);
            Box(r, "LongBar_Top", new Vector3(-w * 0.5f + 0.65f, 1.13f, barZ), new Vector3(1.1f, 0.06f, barLen + 0.2f), pal.barTop, false);
            Box(r, "LongBar_Neon", new Vector3(-w * 0.5f + 1.18f, 0.95f, barZ), new Vector3(0.03f, 0.05f, barLen), pal.neonA, false);
            int stools = size == "S" ? 4 : size == "M" ? 7 : 11;
            for (int i = 0; i < stools; i++)
            {
                float z = barZ - barLen * 0.4f + i * (barLen * 0.8f / Mathf.Max(1, stools - 1));
                Model(r, "BarStool_" + i, Quat + "Stool.fbx", new Vector3(-w * 0.5f + 1.6f, 0f, z), -90f);
            }

            int booths = size == "S" ? 2 : size == "M" ? 3 : 5;
            for (int i = 0; i < booths; i++)
            {
                float z = size == "S" ? 2.40f + i * 1.05f : 2.45f + i * 2.05f;
                BarBooth(r, "Booth_" + i, new Vector3(w * 0.5f - 1.25f, 0f, z), pal);
            }

            float poolZ = size == "S" ? 5.55f : size == "M" ? 9.2f : 15.2f;
            float poolX = size == "S" ? -1.35f : -0.4f;
            float poolSX = size == "S" ? 1.28f : size == "M" ? 2.3f : 2.6f;
            float poolSZ = size == "S" ? 0.84f : size == "M" ? 1.25f : 1.4f;
            PoolTable(r, "PoolTable", new Vector3(poolX, 0f, poolZ), poolSX, poolSZ, pal);
            if (size == "L")
                PoolTable(r, "PoolTable_B", new Vector3(3.8f, 0f, poolZ), poolSX, poolSZ, pal);

            var juke = new GameObject("Jukebox");
            juke.transform.SetParent(r, false);
            juke.transform.localPosition = new Vector3(w * 0.5f - 0.55f, 0f, 1.85f);
            juke.transform.localRotation = Quaternion.Euler(0f, -90f, 0f);
            LodBox(juke.transform, "Body", new Vector3(0f, 0.85f, 0f), new Vector3(0.7f, 1.7f, 0.45f), pal.barBody, true);
            Box(juke.transform, "Neon", new Vector3(0f, 1.45f, 0.24f), new Vector3(0.55f, 0.12f, 0.04f), pal.neonA, false);
            Box(juke.transform, "Screen", new Vector3(0f, 1.05f, 0.24f), new Vector3(0.4f, 0.35f, 0.03f), pal.neonB, false);

            if (variant == "Fremont")
            {
                Box(r, "CanopyVault", new Vector3(0f, 3.35f, d * 0.5f), new Vector3(w - 0.6f, 0.08f, d - 0.8f), LoadMat(MatFolder + "/M_Nightlife_CanopyLed.mat"), false);
                Box(r, "CanopyRib_A", new Vector3(0f, 3.28f, d * 0.35f), new Vector3(w - 0.8f, 0.05f, 0.08f), LoadMat("Assets/_Project/City/Materials/M_City_Metal.mat"), false);
                Box(r, "CanopyRib_B", new Vector3(0f, 3.28f, d * 0.65f), new Vector3(w - 0.8f, 0.05f, 0.08f), LoadMat("Assets/_Project/City/Materials/M_City_Metal.mat"), false);
                Box(r, "FremontNeon", new Vector3(0f, 2.55f, d - 0.2f), new Vector3(size == "S" ? 2.0f : 3.2f, 0.22f, 0.05f), LoadMat("Assets/_Project/City/Materials/M_City_Neon.mat"), false);
            }
            else if (variant == "Sports")
            {
                Box(r, "TV_Wall_A", new Vector3(w * 0.5f - 0.12f, 2.3f, 4.2f), new Vector3(0.06f, 0.9f, 1.5f), pal.neonB, false);
                Box(r, "TV_Wall_B", new Vector3(w * 0.5f - 0.12f, 2.3f, size != "S" ? 6.2f : 5.4f), new Vector3(0.06f, 0.9f, 1.5f), pal.neonA, false);
                Box(r, "OddsBoard", new Vector3(0f, 2.6f, d - 0.2f), new Vector3(size == "S" ? 2.2f : 3.4f, 0.7f, 0.05f), pal.stage, false);
            }
            else
            {
                Box(r, "LoungeNeon", new Vector3(0f, 2.55f, d - 0.2f), new Vector3(size == "S" ? 2.0f : 3.0f, 0.2f, 0.05f), pal.neonA, false);
            }

            float officeW = size == "S" ? 1.10f : 2.6f;
            Box(r, "Office_Wall", new Vector3(-w * 0.5f + officeW, 1.5f, d - 2.55f), new Vector3(0.1f, 3.0f, 1.8f), pal.wall, true);
            Box(r, "Office_Front", new Vector3(-w * 0.5f + officeW * 0.30f, 1.5f, d - 3.45f), new Vector3(officeW * 0.48f, 3.0f, 0.1f), pal.wall, true);
            LodBox(r, "Office_Desk", new Vector3(-w * 0.5f + 0.7f, 0.4f, d - 2.7f), new Vector3(0.9f, 0.8f, 0.5f), pal.barBody, true);
            Model(r, "OfficeChair", Quat + "Chair_1.fbx", new Vector3(-w * 0.5f + 0.7f, 0f, d - 3.15f), 0f);
            Model(r, "OfficeShelf", Quat + "Shelf_1.fbx", new Vector3(-w * 0.5f + 0.32f, 0f, d - 2.55f), 90f);

            if (size == "L")
            {
                Box(r, "Mezzanine_Floor", new Vector3(0f, 3.55f, d - 4.0f), new Vector3(w - 1.2f, 0.18f, 6.4f), pal.floor, true);
                Box(r, "MezzRail", new Vector3(0f, 4.15f, d - 7.15f), new Vector3(w - 1.6f, 1.0f, 0.08f), pal.glass, false);
                Box(r, "RoofBar", new Vector3(-3.4f, 4.2f, d - 3.2f), new Vector3(4.2f, 1.1f, 0.8f), pal.barBody, true);
                Box(r, "SkyNeon", new Vector3(0f, 6.6f, d * 0.5f), new Vector3(7.0f, 0.08f, 0.08f), pal.neonB, false);
                Box(r, "Planter_L", new Vector3(-6.8f, 0.3f, 4.0f), new Vector3(0.7f, 0.6f, 1.6f), LoadMat("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Concrete_Board.mat"), true);
                Box(r, "Planter_R", new Vector3(6.8f, 0.3f, 4.0f), new Vector3(0.7f, 0.6f, 1.6f), LoadMat("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Concrete_Board.mat"), true);
            }

            PlaceLights(r, size, h, pal, false, poolZ);
            Box(r, "HeroNeon", new Vector3(0f, 2.65f, d - 0.18f), new Vector3(size == "S" ? 2.2f : 3.4f, 0.26f, 0.05f), pal.neonA, false);
        }

        private static void PlaceLights(Transform r, string size, float h, Palette pal, bool club, float featureZ)
        {
            Vector3[] spots;
            if (size == "S")
                spots = new[] { new Vector3(-1.5f, 3.3f, 2.5f), new Vector3(1.5f, 3.3f, 2.5f), new Vector3(0f, 3.3f, 5.5f), new Vector3(0f, 3.3f, 7.1f) };
            else if (size == "M")
                spots = new[] { new Vector3(-3f, 3.3f, 3.5f), new Vector3(3f, 3.3f, 3.5f), new Vector3(-3f, 3.3f, 8.5f), new Vector3(3f, 3.3f, 8.5f), new Vector3(0f, 3.3f, 12f) };
            else
                spots = new[] { new Vector3(-5f, 6.8f, 5f), new Vector3(5f, 6.8f, 5f), new Vector3(-5f, 6.8f, 14f), new Vector3(5f, 6.8f, 14f), new Vector3(0f, 6.8f, 20f) };

            int realtime = 0;
            for (int i = 0; i < spots.Length; i++)
            {
                Model(r, "CeilingLight_" + i, Quat + "Light_Ceiling1.fbx", new Vector3(spots[i].x, h, spots[i].z), 0f);
                bool live = i < 3 && realtime < 3;
                AddLight(r, (club ? "ClubLight_" : "BarLight_") + i, spots[i], pal.light, live ? 4.2f : 3.2f, 8f, live);
                if (live) realtime++;
            }
            if (club && realtime < 4)
                AddLight(r, "DanceGlow", new Vector3(0f, 2.8f, featureZ), pal.light, 5f, 7f, true);
        }

        private static void VipBooth(Transform r, string name, Vector3 pos, float yaw, Palette pal)
        {
            var g = new GameObject(name);
            g.transform.SetParent(r, false);
            g.transform.localPosition = pos;
            g.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            LodBox(g.transform, "Seat", new Vector3(0f, 0.28f, 0f), new Vector3(1.8f, 0.5f, 0.7f), pal.velvet, true);
            Box(g.transform, "Back", new Vector3(0f, 0.72f, 0.32f), new Vector3(1.8f, 0.55f, 0.12f), pal.velvet, false);
            Box(g.transform, "Table", new Vector3(0f, 0.42f, -0.7f), new Vector3(0.7f, 0.06f, 0.7f), pal.glass, false);
        }

        private static void BarBooth(Transform r, string name, Vector3 pos, Palette pal)
        {
            var g = new GameObject(name);
            g.transform.SetParent(r, false);
            g.transform.localPosition = pos;
            LodBox(g.transform, "SeatA", new Vector3(0f, 0.25f, -0.55f), new Vector3(1.5f, 0.5f, 0.45f), pal.velvet, true);
            Box(g.transform, "SeatB", new Vector3(0f, 0.25f, 0.55f), new Vector3(1.5f, 0.5f, 0.45f), pal.velvet, true);
            Box(g.transform, "Table", new Vector3(0f, 0.72f, 0f), new Vector3(1.3f, 0.06f, 0.6f), pal.barTop, false);
        }

        private static void PoolTable(Transform r, string name, Vector3 pos, float sx, float sz, Palette pal)
        {
            var g = new GameObject(name);
            g.transform.SetParent(r, false);
            g.transform.localPosition = pos;
            LodBox(g.transform, "Body", new Vector3(0f, 0.4f, 0f), new Vector3(sx, 0.8f, sz), pal.barBody, true);
            Box(g.transform, "Felt", new Vector3(0f, 0.82f, 0f), new Vector3(sx - 0.16f, 0.04f, sz - 0.16f), pal.dance, false);
        }

        private static void AddSocket(Transform r, string name, Vector3 pos, float yaw, bool main)
        {
            var go = new GameObject(name);
            go.transform.SetParent(r, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var socket = go.AddComponent<LAInteriorDoorSocket>();
            socket.openingSize = new Vector2(DoorW, DoorH);
            socket.isMainEntrance = main;
        }

        private static void WriteKit(string name, LAInteriorCategory category, string size, string variant, GameObject prefab, float w, float h, float d, int lease, int price)
        {
            string path = KitFolder + "/" + name + ".asset";
            var kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(path);
            if (kit == null)
            {
                kit = ScriptableObject.CreateInstance<LAInteriorKit>();
                AssetDatabase.CreateAsset(kit, path);
            }
            kit.category = category;
            kit.size = size == "S" ? LAInteriorSize.S : size == "M" ? LAInteriorSize.M : LAInteriorSize.L;
            kit.variantId = variant;
            kit.prefab = prefab;
            kit.footprint = new Vector3(w, h, d);
            kit.defaultLeasePerDay = lease;
            kit.defaultPurchasePrice = price;
            kit.mapMarkers = new[] { "N" };
            EditorUtility.SetDirty(kit);
        }

        private static GameObject Box(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            if (!collider)
                Object.DestroyImmediate(go.GetComponent<Collider>());
            go.isStatic = true;
            return go;
        }

        private static void LodBox(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.localPosition = pos;
            var lod0 = Box(root.transform, name + "_LOD0", Vector3.zero, scale, mat, collider);
            var lod1 = Box(root.transform, name + "_LOD1", Vector3.zero, scale * 0.92f, mat, false);
            var group = root.AddComponent<LODGroup>();
            group.SetLODs(new[]
            {
                new LOD(0.18f, new[] { lod0.GetComponent<Renderer>() }),
                new LOD(0.04f, new[] { lod1.GetComponent<Renderer>() })
            });
            group.RecalculateBounds();
        }

        private static void Cyl(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            if (!collider)
                Object.DestroyImmediate(go.GetComponent<Collider>());
            go.isStatic = true;
        }

        private static void Model(Transform parent, string name, string path, Vector3 pos, float yaw)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            GameObject go;
            if (src != null)
                go = (GameObject)PrefabUtility.InstantiatePrefab(src);
            else
                go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
        }

        private static void AddLight(Transform parent, string name, Vector3 pos, Color color, float intensity, float range, bool realtime)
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
            light.lightmapBakeType = realtime ? LightmapBakeType.Realtime : LightmapBakeType.Baked;
        }

        private static Material LoadMat(string path)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat != null) return mat;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            return new Material(shader != null ? shader : Shader.Find("Standard"));
        }

        private static void SetStatic(GameObject root)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (t.GetComponent<Light>() != null || t.GetComponent<LAInteriorDoorSocket>() != null)
                    continue;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject,
                    StaticEditorFlags.ContributeGI |
                    StaticEditorFlags.BatchingStatic);
            }
        }

        private static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Interiors", "LA");
            CreateFolder("Assets/_Project/Interiors/LA", "Nightlife");
            CreateFolder(Root, "Prefabs");
            CreateFolder(Root, "Kits");
            CreateFolder(Root, "Materials");
            CreateFolder(Root, "Editor");
        }

        private static void CreateFolder(string parent, string name)
        {
            if (!AssetDatabase.IsValidFolder(parent + "/" + name))
                AssetDatabase.CreateFolder(parent, name);
        }
    }
}
