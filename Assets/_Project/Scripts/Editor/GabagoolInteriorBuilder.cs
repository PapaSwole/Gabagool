using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Editor
{
    /// <summary>
    /// Builds Vegas-style interiors for the four ownable Block01 businesses inside the
    /// existing building shells of Block01_Play. Re-runnable: the generated
    /// "GabagoolInteriors" root is deleted and rebuilt each time. Never edits
    /// Assets/_Project/Environment.
    /// Local coordinates are building-local: doorway on -Z, register counter at the back (+Z ~3.9).
    /// </summary>
    public static class GabagoolInteriorBuilder
    {
        private const string PlayScenePath = "Assets/_Project/Scenes/Block01_Play.unity";
        private const string RootName = "GabagoolInteriors";
        private const string Folder = "Assets/_Project/Interiors";
        private const string MatFolder = "Assets/_Project/Interiors/Materials";
        private const string PrefabFolder = "Assets/_Project/Interiors/Prefabs";
        private const string Quat = "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/";
        private const string Kenney = "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/";

        private const float InnerHalfX = 5.68f;
        private const float InnerFrontZ = -4.68f;
        private const float InnerBackZ = 4.68f;
        private const float CeilingY = 4.4f;

        private static readonly string[] Buildings = { "Building_01", "Building_02", "Building_03", "Building_04" };

        private static Dictionary<string, Material> _mats;

        [MenuItem("Gabagool/Build Business Interiors")]
        public static void BuildMenu()
        {
            BuildBusinessInteriors();
        }

        public static void BuildBusinessInteriorsBatch()
        {
            BuildBusinessInteriors();
        }

        /// <summary>
        /// Rebuilds only High Roller Pawn (Building_03) so other interiors stay untouched.
        /// </summary>
        public static void BuildPawnInteriorBatch()
        {
            EnsureFolders();
            _mats = new Dictionary<string, Material>();

            Scene play = EditorSceneManager.OpenScene(PlayScenePath, OpenSceneMode.Single);
            GameObject root = FindRoot(play, RootName);
            if (root == null)
                throw new System.Exception(RootName + " not found in " + PlayScenePath);

            Transform building = FindInScene(play, "Building_03");
            if (building == null)
                throw new System.Exception("Building_03 not found in " + PlayScenePath);

            Transform existing = root.transform.Find("Interior_Building_03");
            if (existing != null)
                Object.DestroyImmediate(existing.gameObject);

            var holder = new GameObject("Interior_Building_03");
            holder.transform.SetParent(root.transform, false);
            holder.transform.SetPositionAndRotation(building.position, building.rotation);
            BuildShell(holder.transform, 2);
            BuildPawn(holder.transform);
            SavePrefab(holder, PrefabFolder + "/Interior_Building_03.prefab");

            EditorSceneManager.MarkSceneDirty(play);
            EditorSceneManager.SaveScene(play, PlayScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log("[Gabagool] Rebuilt High Roller Pawn interior children=" + CountDescendants(holder.transform));
        }

        public static void BuildBusinessInteriors()
        {
            EnsureFolders();
            _mats = new Dictionary<string, Material>();

            Scene play = EditorSceneManager.OpenScene(PlayScenePath, OpenSceneMode.Single);
            GameObject existing = FindRoot(play, RootName);
            if (existing != null)
                Object.DestroyImmediate(existing);

            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, play);

            for (int i = 0; i < Buildings.Length; i++)
            {
                Transform building = FindInScene(play, Buildings[i]);
                if (building == null)
                    throw new System.Exception(Buildings[i] + " not found in " + PlayScenePath);

                var holder = new GameObject("Interior_" + Buildings[i]);
                holder.transform.SetParent(root.transform, false);
                holder.transform.SetPositionAndRotation(building.position, building.rotation);

                BuildShell(holder.transform, i);
                switch (i)
                {
                    case 0: BuildDiner(holder.transform); break;
                    case 1: BuildLounge(holder.transform); break;
                    case 2: BuildPawn(holder.transform); break;
                    case 3: BuildCasino(holder.transform); break;
                }
                SavePrefab(holder, PrefabFolder + "/Interior_" + Buildings[i] + ".prefab");
                Debug.Log("[Gabagool] Built interior for " + Buildings[i] + " children=" + CountDescendants(holder.transform));
            }

            EditorSceneManager.MarkSceneDirty(play);
            EditorSceneManager.SaveScene(play, PlayScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log("[Gabagool] Business interiors built in " + PlayScenePath);
        }

        // ---------- shell: floor, wall liners, ceiling, lights ----------

        private static void BuildShell(Transform h, int index)
        {
            Material floor, wall, ceiling, trim;
            switch (index)
            {
                case 0:
                    floor = Mat("Diner_Floor", new Color(0.86f, 0.82f, 0.72f), Color.black, 0f, 0.45f);
                    wall = Mat("Diner_Wall", new Color(0.55f, 0.80f, 0.76f), Color.black, 0f, 0.3f);
                    trim = Mat("Diner_Trim", new Color(0.80f, 0.12f, 0.14f), new Color(0.9f, 0.1f, 0.1f), 0.6f, 0.5f);
                    break;
                case 1:
                    floor = Mat("Lounge_Floor", new Color(0.16f, 0.08f, 0.20f), Color.black, 0f, 0.2f);
                    wall = Mat("Lounge_Wall", new Color(0.20f, 0.10f, 0.26f), Color.black, 0f, 0.3f);
                    trim = Mat("Lounge_Neon", new Color(1f, 0.2f, 0.8f), new Color(1f, 0.15f, 0.75f), 3f, 0.6f);
                    break;
                case 2:
                    floor = Mat("Pawn_Floor", new Color(0.42f, 0.28f, 0.16f), Color.black, 0f, 0.35f);
                    wall = Mat("Pawn_Wall", new Color(0.36f, 0.42f, 0.30f), Color.black, 0f, 0.25f);
                    trim = Mat("Pawn_Trim", new Color(0.85f, 0.65f, 0.18f), new Color(0.9f, 0.65f, 0.15f), 0.8f, 0.6f);
                    break;
                default:
                    floor = Mat("Casino_Carpet", new Color(0.45f, 0.05f, 0.08f), Color.black, 0f, 0.15f);
                    wall = Mat("Casino_Wall", new Color(0.30f, 0.06f, 0.10f), Color.black, 0f, 0.3f);
                    trim = Mat("Casino_Gold", new Color(0.95f, 0.76f, 0.25f), new Color(1f, 0.78f, 0.25f), 1.2f, 0.8f);
                    break;
            }
            ceiling = Mat("Ceiling", new Color(0.12f, 0.11f, 0.13f), Color.black, 0f, 0.2f);

            float depth = InnerBackZ - InnerFrontZ;
            float midZ = (InnerBackZ + InnerFrontZ) * 0.5f;

            // Floor overlay (no collider: the partner Floor stays the walkable NavMesh surface)
            Box(h, "FloorOverlay", new Vector3(0f, 0.012f, midZ), new Vector3(InnerHalfX * 2f, 0.02f, depth), floor, false);

            // Casino carpet gold border inlay
            if (index == 3)
            {
                Box(h, "CarpetBorder_L", new Vector3(-4.6f, 0.026f, midZ), new Vector3(0.18f, 0.01f, depth - 0.6f), trim, false);
                Box(h, "CarpetBorder_R", new Vector3(4.6f, 0.026f, midZ), new Vector3(0.18f, 0.01f, depth - 0.6f), trim, false);
            }
            // Diner checker accent strip
            if (index == 0)
            {
                Material black = Mat("Diner_Tile_Black", new Color(0.08f, 0.08f, 0.09f), Color.black, 0f, 0.6f);
                for (int k = 0; k < 14; k++)
                {
                    float x = -5.2f + k * 0.8f;
                    Box(h, "TileStrip_" + k, new Vector3(x, 0.026f, -3.9f), new Vector3(0.4f, 0.01f, 0.4f), black, false);
                    Box(h, "TileStripB_" + k, new Vector3(x + 0.4f, 0.026f, -3.5f), new Vector3(0.4f, 0.01f, 0.4f), black, false);
                }
            }

            // Wall liners (visual only, no colliders so the doorway and NavMesh are untouched)
            float linerH = CeilingY;
            Box(h, "WallLiner_Back", new Vector3(0f, linerH * 0.5f, InnerBackZ - 0.02f), new Vector3(InnerHalfX * 2f, linerH, 0.04f), wall, false);
            Box(h, "WallLiner_Left", new Vector3(-InnerHalfX + 0.02f, linerH * 0.5f, midZ), new Vector3(0.04f, linerH, depth), wall, false);
            Box(h, "WallLiner_Right", new Vector3(InnerHalfX - 0.02f, linerH * 0.5f, midZ), new Vector3(0.04f, linerH, depth), wall, false);
            float sideW = InnerHalfX - 1.2f;
            Box(h, "WallLiner_FrontLeft", new Vector3(-1.2f - sideW * 0.5f, linerH * 0.5f, InnerFrontZ + 0.02f), new Vector3(sideW, linerH, 0.04f), wall, false);
            Box(h, "WallLiner_FrontRight", new Vector3(1.2f + sideW * 0.5f, linerH * 0.5f, InnerFrontZ + 0.02f), new Vector3(sideW, linerH, 0.04f), wall, false);
            Box(h, "WallLiner_FrontAboveDoor", new Vector3(0f, (2.8f + linerH) * 0.5f, InnerFrontZ + 0.02f), new Vector3(2.4f, linerH - 2.8f, 0.04f), wall, false);

            // Trim band / neon strip around the walls at 3.2 m
            float bandY = 3.2f;
            Box(h, "Trim_Back", new Vector3(0f, bandY, InnerBackZ - 0.06f), new Vector3(InnerHalfX * 2f, 0.12f, 0.04f), trim, false);
            Box(h, "Trim_Left", new Vector3(-InnerHalfX + 0.06f, bandY, midZ), new Vector3(0.04f, 0.12f, depth), trim, false);
            Box(h, "Trim_Right", new Vector3(InnerHalfX - 0.06f, bandY, midZ), new Vector3(0.04f, 0.12f, depth), trim, false);

            // Drop ceiling
            Box(h, "Ceiling", new Vector3(0f, CeilingY + 0.05f, midZ), new Vector3(InnerHalfX * 2f, 0.1f, depth), ceiling, false);

            // Ceiling light fixtures + interior lights
            Color lightColor;
            float intensity;
            switch (index)
            {
                case 0: lightColor = new Color(1f, 0.93f, 0.80f); intensity = 7f; break;
                case 1: lightColor = new Color(0.85f, 0.45f, 1f); intensity = 5f; break;
                case 2: lightColor = new Color(1f, 0.90f, 0.70f); intensity = 6.5f; break;
                default: lightColor = new Color(1f, 0.82f, 0.55f); intensity = 7f; break;
            }
            Vector3[] spots = { new Vector3(-2.8f, 0f, -2.2f), new Vector3(2.8f, 0f, -2.2f), new Vector3(-2.8f, 0f, 1.8f), new Vector3(2.8f, 0f, 1.8f), new Vector3(0f, 0f, 0f) };
            for (int s = 0; s < spots.Length; s++)
            {
                var fixture = Model(h, Quat + "Light_Ceiling1.fbx", "CeilingLight_" + s, new Vector3(spots[s].x, CeilingY, spots[s].z), 0f, 1f, false, true);
                if (fixture == null)
                    Box(h, "CeilingLight_" + s, new Vector3(spots[s].x, CeilingY - 0.08f, spots[s].z), new Vector3(0.5f, 0.12f, 0.5f), trim, false);
                PointLight(h, "InteriorLight_" + s, new Vector3(spots[s].x, CeilingY - 0.6f, spots[s].z), lightColor, intensity, 9f);
            }
        }

        // ---------- Lucky 7 Diner ----------

        private static void BuildDiner(Transform h)
        {
            Material red = Mat("Diner_Booth", new Color(0.75f, 0.10f, 0.12f), Color.black, 0f, 0.5f);
            Material cream = Mat("Diner_Cream", new Color(0.95f, 0.92f, 0.84f), Color.black, 0f, 0.5f);
            Material chrome = Mat("Chrome", new Color(0.75f, 0.77f, 0.80f), Color.black, 0f, 0.9f);
            Material board = Mat("MenuBoard", new Color(0.05f, 0.08f, 0.06f), Color.black, 0f, 0.3f);
            Material steel = Mat("Steel", new Color(0.62f, 0.64f, 0.67f), Color.black, 0f, 0.8f);
            Material neonRed = Mat("Neon_Red", new Color(1f, 0.15f, 0.12f), new Color(1f, 0.12f, 0.1f), 3.5f, 0.5f);
            Material neonCyan = Mat("Neon_Cyan", new Color(0.2f, 0.9f, 1f), new Color(0.15f, 0.85f, 1f), 3.5f, 0.5f);

            // Booths along left and right walls (table + two bench seats), clear of the center aisle
            float[] boothZ = { -2.6f, -0.2f, 2.0f };
            foreach (float z in boothZ)
            {
                Booth(h, "Booth_L_" + z, -4.35f, z, red, cream, chrome);
                Booth(h, "Booth_R_" + z, 4.35f, z, red, cream, chrome);
            }

            // Counter stools in front of the existing counter, leaving the middle open for the register
            float[] stoolX = { -1.25f, -0.65f, 0.65f, 1.25f };
            foreach (float x in stoolX)
                Model(h, Quat + "Stool.fbx", "CounterStool_" + x, new Vector3(x, 0f, 2.95f), 0f, 1f, true, true);

            // Kitchen pass and cabinets on the back wall, either side of the counter
            Box(h, "KitchenPass_L", new Vector3(-3.4f, 1.75f, InnerBackZ - 0.08f), new Vector3(2.6f, 0.9f, 0.06f), steel, false);
            Box(h, "KitchenPass_R", new Vector3(3.4f, 1.75f, InnerBackZ - 0.08f), new Vector3(2.6f, 0.9f, 0.06f), steel, false);
            Box(h, "KitchenPassShelf_L", new Vector3(-3.4f, 1.28f, InnerBackZ - 0.25f), new Vector3(2.6f, 0.06f, 0.4f), steel, false);
            Box(h, "KitchenPassShelf_R", new Vector3(3.4f, 1.28f, InnerBackZ - 0.25f), new Vector3(2.6f, 0.06f, 0.4f), steel, false);
            Model(h, Quat + "Kitchen_Cabinet1.fbx", "KitchenCabinet_L", new Vector3(-4.9f, 0f, 4.05f), 180f, 1f, true, true);
            Model(h, Quat + "Kitchen_Cabinet2.fbx", "KitchenCabinet_R", new Vector3(4.9f, 0f, 4.05f), 180f, 1f, true, true);
            Model(h, Kenney + "cash-register.fbx", "DinerRegister", new Vector3(1.05f, 1.05f, 3.9f), 180f, 0.32f, false, false);

            // Menu boards above the counter
            Box(h, "MenuBoard_C", new Vector3(0f, 2.75f, InnerBackZ - 0.07f), new Vector3(3.0f, 1.1f, 0.05f), board, false);
            Text(h, "MenuText_C", "LUCKY 7 DINER\nBurgers  Steaks  Shakes\nAll-day breakfast", new Vector3(0f, 2.75f, InnerBackZ - 0.11f), 0f, 0.055f, new Color(1f, 0.95f, 0.8f));
            Box(h, "MenuBoard_L", new Vector3(-3.4f, 2.85f, InnerBackZ - 0.07f), new Vector3(2.4f, 0.9f, 0.05f), board, false);
            Text(h, "MenuText_L", "PIES & COFFEE", new Vector3(-3.4f, 2.85f, InnerBackZ - 0.11f), 0f, 0.06f, new Color(0.6f, 1f, 1f));
            Box(h, "MenuBoard_R", new Vector3(3.4f, 2.85f, InnerBackZ - 0.07f), new Vector3(2.4f, 0.9f, 0.05f), board, false);
            Text(h, "MenuText_R", "BLUE PLATE $7.77", new Vector3(3.4f, 2.85f, InnerBackZ - 0.11f), 0f, 0.06f, new Color(1f, 0.6f, 0.6f));

            // Neon signs on side walls
            NeonSign(h, "Neon_Lucky7_L", new Vector3(-InnerHalfX + 0.08f, 2.4f, -0.4f), -90f, "LUCKY 7", neonRed);
            NeonSign(h, "Neon_Eats_R", new Vector3(InnerHalfX - 0.08f, 2.4f, -0.4f), 90f, "EAT", neonCyan);

            Model(h, Quat + "Trashcan_Small1.fbx", "Trashcan", new Vector3(-5.1f, 0f, -4.1f), 0f, 1f, false, true);
        }

        private static void Booth(Transform h, string name, float x, float z, Material seat, Material table, Material chrome)
        {
            var b = new GameObject(name);
            b.transform.SetParent(h, false);
            b.transform.localPosition = new Vector3(x, 0f, z);
            float dir = x < 0 ? 1f : -1f; // toward the room
            // bench seats on both sides of the table (along z)
            Box(b.transform, "SeatA", new Vector3(0f, 0.25f, -0.62f), new Vector3(1.7f, 0.5f, 0.5f), seat, true);
            Box(b.transform, "BackA", new Vector3(0f, 0.72f, -0.84f), new Vector3(1.7f, 0.55f, 0.1f), seat, false);
            Box(b.transform, "SeatB", new Vector3(0f, 0.25f, 0.62f), new Vector3(1.7f, 0.5f, 0.5f), seat, true);
            Box(b.transform, "BackB", new Vector3(0f, 0.72f, 0.84f), new Vector3(1.7f, 0.55f, 0.1f), seat, false);
            Box(b.transform, "TableTop", new Vector3(dir * 0.05f, 0.74f, 0f), new Vector3(1.5f, 0.06f, 0.7f), table, false);
            Box(b.transform, "TableLeg", new Vector3(dir * 0.05f, 0.36f, 0f), new Vector3(0.1f, 0.72f, 0.1f), chrome, false);
        }

        // ---------- Neon Lounge ----------

        private static void BuildLounge(Transform h)
        {
            Material barTop = Mat("Lounge_BarTop", new Color(0.08f, 0.06f, 0.10f), Color.black, 0f, 0.85f);
            Material barBody = Mat("Lounge_BarBody", new Color(0.25f, 0.12f, 0.30f), Color.black, 0f, 0.4f);
            Material velvet = Mat("Lounge_Velvet", new Color(0.45f, 0.05f, 0.35f), Color.black, 0f, 0.25f);
            Material stage = Mat("Lounge_Stage", new Color(0.10f, 0.08f, 0.10f), Color.black, 0f, 0.6f);
            Material curtain = Mat("Lounge_Curtain", new Color(0.35f, 0.02f, 0.12f), Color.black, 0f, 0.2f);
            Material neonPink = Mat("Lounge_Neon", new Color(1f, 0.2f, 0.8f), new Color(1f, 0.15f, 0.75f), 3f, 0.6f);
            Material neonBlue = Mat("Neon_Blue", new Color(0.2f, 0.5f, 1f), new Color(0.15f, 0.45f, 1f), 3.5f, 0.5f);
            Material bottle = Mat("Bottle", new Color(0.2f, 0.7f, 0.4f), new Color(0.1f, 0.5f, 0.3f), 0.6f, 0.8f);
            Material glassTop = Mat("Lounge_Glass", new Color(0.15f, 0.12f, 0.18f), Color.black, 0f, 0.95f);

            // Bar along the left wall
            Box(h, "Bar_Body", new Vector3(-4.75f, 0.55f, -0.4f), new Vector3(0.9f, 1.1f, 5.2f), barBody, true);
            Box(h, "Bar_Top", new Vector3(-4.7f, 1.13f, -0.4f), new Vector3(1.15f, 0.06f, 5.4f), barTop, false);
            Box(h, "Bar_NeonEdge", new Vector3(-4.15f, 0.95f, -0.4f), new Vector3(0.03f, 0.06f, 5.2f), neonPink, false);
            float[] barStoolZ = { -2.4f, -1.4f, -0.4f, 0.6f, 1.6f };
            foreach (float z in barStoolZ)
                Model(h, Quat + "Stool.fbx", "BarStool_" + z, new Vector3(-3.75f, 0f, z), 90f, 1f, true, true);

            // Back bar shelves with bottles on the left part of the back wall
            Box(h, "BackBar_Shelf1", new Vector3(-3.5f, 1.6f, InnerBackZ - 0.25f), new Vector3(3.2f, 0.05f, 0.4f), barTop, false);
            Box(h, "BackBar_Shelf2", new Vector3(-3.5f, 2.2f, InnerBackZ - 0.25f), new Vector3(3.2f, 0.05f, 0.4f), barTop, false);
            for (int k = 0; k < 9; k++)
            {
                float x = -4.9f + k * 0.35f;
                Cyl(h, "Bottle_A" + k, new Vector3(x, 1.8f, InnerBackZ - 0.25f), new Vector3(0.1f, 0.18f, 0.1f), bottle, false);
                Cyl(h, "Bottle_B" + k, new Vector3(x, 2.4f, InnerBackZ - 0.25f), new Vector3(0.1f, 0.18f, 0.1f), bottle, false);
            }

            // Lounge seating on the right: sofas + cocktail tables
            Sofa(h, "Sofa_R1", new Vector3(4.75f, 0f, -2.2f), -90f, velvet);
            Sofa(h, "Sofa_R2", new Vector3(4.75f, 0f, 0.4f), -90f, velvet);
            LoungeTable(h, "CocktailTable_1", new Vector3(3.3f, 0f, -2.2f), glassTop);
            LoungeTable(h, "CocktailTable_2", new Vector3(3.3f, 0f, 0.4f), glassTop);
            Model(h, Quat + "Chair_1.fbx", "LoungeChair_1", new Vector3(3.3f, 0f, -1.1f), 0f, 1f, false, true);
            Model(h, Quat + "Table_RoundSmall.fbx", "LoungeRoundTable", new Vector3(3.6f, 0f, 2.2f), 0f, 0.8f, true, true);
            Model(h, Quat + "Chair_1.fbx", "LoungeChair_2", new Vector3(4.5f, 0f, 2.2f), -90f, 1f, false, true);

            // Small stage at the back right, with curtain and neon frame
            Box(h, "Stage", new Vector3(3.6f, 0.2f, 3.75f), new Vector3(3.4f, 0.4f, 1.7f), stage, true);
            Box(h, "StageCurtain", new Vector3(3.6f, 2.2f, InnerBackZ - 0.07f), new Vector3(3.4f, 3.2f, 0.05f), curtain, false);
            Box(h, "StageNeonTop", new Vector3(3.6f, 3.75f, InnerBackZ - 0.11f), new Vector3(3.5f, 0.07f, 0.04f), neonBlue, false);
            Cyl(h, "MicStand", new Vector3(3.6f, 1.0f, 3.6f), new Vector3(0.04f, 0.6f, 0.04f), stage, false);
            PointLight(h, "StageSpot", new Vector3(3.6f, 3.6f, 3.2f), new Color(1f, 0.4f, 0.9f), 8f, 6f);

            // Register on the existing counter + neon signage
            Model(h, Kenney + "cash-register.fbx", "LoungeRegister", new Vector3(1.05f, 1.05f, 3.9f), 180f, 0.3f, false, false);
            NeonSign(h, "Neon_Lounge", new Vector3(0f, 2.75f, InnerBackZ - 0.08f), 0f, "NEON LOUNGE", neonPink);
            NeonSign(h, "Neon_Live", new Vector3(InnerHalfX - 0.08f, 2.5f, -3.2f), -90f, "LIVE MUSIC", neonBlue);
            PointLight(h, "LoungeGlow_Bar", new Vector3(-4.0f, 2.2f, -0.4f), new Color(1f, 0.2f, 0.8f), 4f, 6f);
        }

        private static void Sofa(Transform h, string name, Vector3 pos, float yaw, Material velvet)
        {
            var s = new GameObject(name);
            s.transform.SetParent(h, false);
            s.transform.localPosition = pos;
            s.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            Box(s.transform, "Seat", new Vector3(0f, 0.25f, 0f), new Vector3(2.0f, 0.5f, 0.85f), velvet, true);
            Box(s.transform, "Back", new Vector3(0f, 0.7f, 0.36f), new Vector3(2.0f, 0.6f, 0.16f), velvet, false);
            Box(s.transform, "ArmL", new Vector3(-0.95f, 0.55f, 0f), new Vector3(0.14f, 0.3f, 0.85f), velvet, false);
            Box(s.transform, "ArmR", new Vector3(0.95f, 0.55f, 0f), new Vector3(0.14f, 0.3f, 0.85f), velvet, false);
        }

        private static void LoungeTable(Transform h, string name, Vector3 pos, Material top)
        {
            Cyl(h, name + "_Top", pos + new Vector3(0f, 0.55f, 0f), new Vector3(0.7f, 0.025f, 0.7f), top, false);
            Cyl(h, name + "_Leg", pos + new Vector3(0f, 0.27f, 0f), new Vector3(0.08f, 0.27f, 0.08f), top, true);
        }

        // ---------- High Roller Pawn ----------

        private static void BuildPawn(Transform h)
        {
            Material glass = Mat("Pawn_Glass", new Color(0.65f, 0.80f, 0.85f), new Color(0.2f, 0.3f, 0.35f), 0.3f, 0.95f);
            MakeTransparent(glass, 0.28f);
            Material caseFrame = Mat("Pawn_CaseFrame", new Color(0.25f, 0.18f, 0.10f), Color.black, 0f, 0.4f);
            Material gold = Mat("Pawn_Trim", new Color(0.85f, 0.65f, 0.18f), new Color(0.9f, 0.65f, 0.15f), 0.8f, 0.6f);
            Material office = Mat("Pawn_OfficeWall", new Color(0.28f, 0.24f, 0.20f), Color.black, 0f, 0.3f);
            Material item = Mat("Pawn_Item", new Color(0.9f, 0.75f, 0.3f), new Color(0.6f, 0.45f, 0.1f), 0.4f, 0.8f);
            Material neonGreen = Mat("Neon_Green", new Color(0.3f, 1f, 0.4f), new Color(0.2f, 1f, 0.35f), 3.2f, 0.5f);

            // Glass display cases in front of the counter, left and right of the aisle
            DisplayCase(h, "DisplayCase_L", new Vector3(-3.0f, 0f, 2.6f), glass, caseFrame, item);
            DisplayCase(h, "DisplayCase_R", new Vector3(3.0f, 0f, 2.6f), glass, caseFrame, item);
            DisplayCase(h, "DisplayCase_FrontL", new Vector3(-3.6f, 0f, -2.6f), glass, caseFrame, item);
            DisplayCase(h, "DisplayCase_FrontR", new Vector3(3.6f, 0f, -2.6f), glass, caseFrame, item);

            // Wall racks: matching bays, backs flush to the side-wall liners, goods seated on the shelves.
            Material rackMetal = Mat("Pawn_RackMetal", new Color(0.18f, 0.18f, 0.20f), Color.black, 0f, 0.55f);
            Material rackShelf = Mat("Pawn_CaseFrame", new Color(0.25f, 0.18f, 0.10f), Color.black, 0f, 0.4f);
            Material goodsGold = Mat("Pawn_Item", new Color(0.9f, 0.75f, 0.3f), new Color(0.6f, 0.45f, 0.1f), 0.4f, 0.8f);
            Material goodsSilver = Mat("Pawn_GoodsSilver", new Color(0.72f, 0.74f, 0.78f), Color.black, 0f, 0.85f);
            Material goodsDark = Mat("Pawn_GoodsDark", new Color(0.12f, 0.12f, 0.14f), Color.black, 0f, 0.45f);
            Material goodsBox = Mat("Pawn_GoodsBox", new Color(0.42f, 0.28f, 0.16f), Color.black, 0f, 0.3f);
            Material[] goods = { goodsGold, goodsSilver, goodsDark, goodsBox };

            const float rackDepth = 0.40f;
            const float wallGap = 0.015f;
            float leftX = -InnerHalfX + 0.04f + wallGap + rackDepth * 0.5f;
            float rightX = InnerHalfX - 0.04f - wallGap - rackDepth * 0.5f;
            // Left wall: three even bays between the front cases and the back-office partition (z = 2.45).
            float[] leftZ = { -3.12f, -1.18f, 0.76f };
            for (int i = 0; i < leftZ.Length; i++)
                PawnWallRack(h, "WallRack_L" + (i + 1), new Vector3(leftX, 0f, leftZ[i]), 90f, rackMetal, rackShelf, goods, i);
            // Right wall: two even bays clear of the WE BUY GOLD sign and the back display.
            float[] rightZ = { -1.18f, 0.76f };
            for (int i = 0; i < rightZ.Length; i++)
                PawnWallRack(h, "WallRack_R" + (i + 1), new Vector3(rightX, 0f, rightZ[i]), -90f, rackMetal, rackShelf, goods, i + 1);

            // Register on the counter
            Model(h, Kenney + "cash-register.fbx", "PawnRegister", new Vector3(0.9f, 1.05f, 3.9f), 180f, 0.32f, false, false);
            Box(h, "CounterTrim", new Vector3(0f, 1.0f, 3.53f), new Vector3(3.0f, 0.08f, 0.03f), gold, false);

            // Back office in the back-left corner: partition walls with a doorway gap, desk + chair
            Box(h, "Office_WallSide", new Vector3(-2.3f, 1.5f, 3.55f), new Vector3(0.1f, 3.0f, 2.2f), office, true);
            Box(h, "Office_WallFront", new Vector3(-4.6f, 1.5f, 2.45f), new Vector3(2.1f, 3.0f, 0.1f), office, true);
            Box(h, "Office_DoorHeader", new Vector3(-3.0f, 2.6f, 2.45f), new Vector3(1.1f, 0.8f, 0.1f), office, false);
            Model(h, Quat + "Table_RoundSmall.fbx", "OfficeDesk", new Vector3(-4.0f, 0f, 3.6f), 0f, 0.75f, true, true);
            Model(h, Quat + "Chair_1.fbx", "OfficeChair", new Vector3(-4.0f, 0f, 4.25f), 180f, 1f, false, true);
            Text(h, "OfficeLabel", "BACK OFFICE", new Vector3(-4.0f, 2.75f, 2.38f), 0f, 0.05f, new Color(1f, 0.85f, 0.4f));

            // Signage
            NeonSign(h, "Neon_Pawn", new Vector3(2.2f, 2.75f, InnerBackZ - 0.08f), 0f, "HIGH ROLLER PAWN", neonGreen);
            NeonSign(h, "Neon_WeBuy", new Vector3(InnerHalfX - 0.08f, 2.6f, -3.3f), 90f, "WE BUY GOLD", gold);
            Model(h, Kenney + "display-cans.fbx", "PawnGoods_Back", new Vector3(3.6f, 0f, 4.0f), 180f, 0.8f, true, true);
        }

        /// <summary>
        /// Floor-standing pawn wall rack. Local +Z faces into the room; the back sits on local -Z.
        /// Merchandise is parented to the shelf tops so nothing floats or clips the wall.
        /// </summary>
        private static void PawnWallRack(Transform h, string name, Vector3 pos, float yaw, Material metal, Material shelfMat, Material[] goods, int seed)
        {
            const float width = 1.72f;
            const float depth = 0.40f;
            const float height = 2.28f;
            const float post = 0.045f;
            const float shelfT = 0.035f;
            const float backT = 0.02f;
            float[] shelfY = { 0.22f, 0.74f, 1.26f, 1.78f };

            var rack = new GameObject(name);
            rack.transform.SetParent(h, false);
            rack.transform.localPosition = pos;
            rack.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);

            Box(rack.transform, "Back", new Vector3(0f, height * 0.5f, -depth * 0.5f + backT * 0.5f), new Vector3(width, height, backT), metal, false);
            Box(rack.transform, "Post_L", new Vector3(-width * 0.5f + post * 0.5f, height * 0.5f, 0f), new Vector3(post, height, depth), metal, false);
            Box(rack.transform, "Post_R", new Vector3(width * 0.5f - post * 0.5f, height * 0.5f, 0f), new Vector3(post, height, depth), metal, false);
            Box(rack.transform, "Cap", new Vector3(0f, height - shelfT * 0.5f, 0f), new Vector3(width, shelfT, depth), metal, false);
            Box(rack.transform, "Plinth", new Vector3(0f, 0.04f, 0f), new Vector3(width, 0.08f, depth), metal, false);

            float innerW = width - post * 2f - 0.04f;
            for (int s = 0; s < shelfY.Length; s++)
            {
                float y = shelfY[s];
                Box(rack.transform, "Shelf_" + s, new Vector3(0f, y, 0.01f), new Vector3(innerW, shelfT, depth - 0.04f), shelfMat, false);

                int count = 4;
                float span = innerW - 0.16f;
                float step = span / (count - 1);
                float x0 = -span * 0.5f;
                for (int k = 0; k < count; k++)
                {
                    int kind = (seed + s + k) % 4;
                    Material mat = goods[kind];
                    float x = x0 + k * step;
                    float shelfTop = y + shelfT * 0.5f;
                    if (kind == 0)
                    {
                        // Gold lot: low tray with a smaller piece centered on it.
                        Box(rack.transform, "Goods_" + s + "_" + k, new Vector3(x, shelfTop + 0.025f, 0.02f), new Vector3(0.22f, 0.05f, 0.16f), mat, false);
                        Box(rack.transform, "GoodsTop_" + s + "_" + k, new Vector3(x, shelfTop + 0.07f, 0.02f), new Vector3(0.10f, 0.04f, 0.08f), mat, false);
                    }
                    else if (kind == 1)
                    {
                        Cyl(rack.transform, "Goods_" + s + "_" + k, new Vector3(x, shelfTop + 0.07f, 0.02f), new Vector3(0.09f, 0.07f, 0.09f), mat, false);
                    }
                    else if (kind == 2)
                    {
                        Box(rack.transform, "Goods_" + s + "_" + k, new Vector3(x, shelfTop + 0.08f, 0.02f), new Vector3(0.20f, 0.16f, 0.14f), mat, false);
                    }
                    else
                    {
                        Box(rack.transform, "Goods_" + s + "_" + k, new Vector3(x, shelfTop + 0.06f, 0.02f), new Vector3(0.24f, 0.12f, 0.16f), mat, false);
                    }
                }
            }

            var bc = rack.AddComponent<BoxCollider>();
            bc.center = new Vector3(0f, height * 0.5f, 0f);
            bc.size = new Vector3(width, height, depth);
        }

        private static void DisplayCase(Transform h, string name, Vector3 pos, Material glass, Material frame, Material item)
        {
            var c = new GameObject(name);
            c.transform.SetParent(h, false);
            c.transform.localPosition = pos;
            Box(c.transform, "Base", new Vector3(0f, 0.4f, 0f), new Vector3(2.2f, 0.8f, 0.8f), frame, true);
            Box(c.transform, "Glass", new Vector3(0f, 1.0f, 0f), new Vector3(2.2f, 0.4f, 0.8f), glass, false);
            Box(c.transform, "Top", new Vector3(0f, 1.22f, 0f), new Vector3(2.26f, 0.04f, 0.86f), frame, false);
            for (int k = 0; k < 4; k++)
                Box(c.transform, "Item_" + k, new Vector3(-0.8f + k * 0.53f, 0.86f, 0f), new Vector3(0.18f, 0.1f, 0.18f), item, false);
        }

        // ---------- Golden Gabagool Club ----------

        private static void BuildCasino(Transform h)
        {
            Material gold = Mat("Casino_Gold", new Color(0.95f, 0.76f, 0.25f), new Color(1f, 0.78f, 0.25f), 1.2f, 0.8f);
            Material felt = Mat("Casino_Felt", new Color(0.05f, 0.35f, 0.15f), Color.black, 0f, 0.2f);
            Material wood = Mat("Casino_Wood", new Color(0.30f, 0.16f, 0.08f), Color.black, 0f, 0.5f);
            Material slotBody = Mat("Casino_SlotBody", new Color(0.55f, 0.08f, 0.10f), Color.black, 0f, 0.6f);
            Material slotScreen = Mat("Casino_SlotScreen", new Color(0.1f, 0.1f, 0.15f), new Color(0.3f, 0.8f, 1f), 1.8f, 0.7f);
            Material cage = Mat("Casino_CageBars", new Color(0.85f, 0.70f, 0.30f), new Color(0.9f, 0.7f, 0.25f), 0.5f, 0.85f);
            Material barTop = Mat("Casino_BarTop", new Color(0.06f, 0.05f, 0.05f), Color.black, 0f, 0.9f);
            Material neonGold = Mat("Neon_Gold", new Color(1f, 0.82f, 0.3f), new Color(1f, 0.78f, 0.2f), 3f, 0.6f);
            Material neonRed = Mat("Neon_Red", new Color(1f, 0.15f, 0.12f), new Color(1f, 0.12f, 0.1f), 3.5f, 0.5f);
            Material chip = Mat("Casino_Chip", new Color(0.9f, 0.9f, 0.95f), Color.black, 0f, 0.5f);

            // Existing networked slot machines sit at local x -2, 0, 2 / z ~2.05. Add prop slot banks along both side walls.
            float[] bankZ = { -2.8f, -1.6f, -0.4f, 0.8f };
            foreach (float z in bankZ)
            {
                SlotProp(h, "SlotBank_L_" + z, new Vector3(-5.1f, 0f, z), 90f, slotBody, slotScreen, gold);
                SlotProp(h, "SlotBank_R_" + z, new Vector3(5.1f, 0f, z), -90f, slotBody, slotScreen, gold);
            }

            // Gaming tables (blackjack / roulette props) toward the front sides
            GameTable(h, "BlackjackTable_L", new Vector3(-3.1f, 0f, -3.3f), felt, wood, chip);
            GameTable(h, "BlackjackTable_R", new Vector3(3.1f, 0f, -3.3f), felt, wood, chip);
            RouletteTable(h, "RouletteTable_R", new Vector3(3.3f, 0f, 3.3f), felt, wood, gold);

            // Cashier cage on the left side of the back wall
            // Kept against the left wall and the back wall so the aisle around the existing slots stays open to the register.
            Box(h, "Cage_Counter", new Vector3(-4.55f, 0.55f, 4.05f), new Vector3(2.0f, 1.1f, 0.65f), wood, true);
            Box(h, "Cage_Top", new Vector3(-4.55f, 1.12f, 4.05f), new Vector3(2.1f, 0.05f, 0.75f), gold, false);
            for (int k = 0; k < 7; k++)
                Cyl(h, "Cage_Bar_" + k, new Vector3(-5.45f + k * 0.3f, 2.15f, 3.78f), new Vector3(0.035f, 1.0f, 0.035f), cage, false);
            Box(h, "Cage_BarTop", new Vector3(-4.55f, 3.15f, 3.78f), new Vector3(2.0f, 0.06f, 0.06f), cage, false);
            Text(h, "CageLabel", "CASHIER", new Vector3(-4.55f, 3.35f, 3.74f), 0f, 0.06f, new Color(1f, 0.85f, 0.4f));

            // Bar along the right side of the back wall
            Box(h, "Bar_Body", new Vector3(3.8f, 0.55f, 4.15f), new Vector3(3.0f, 1.1f, 0.8f), wood, true);
            Box(h, "Bar_Top", new Vector3(3.8f, 1.13f, 4.1f), new Vector3(3.2f, 0.06f, 0.95f), barTop, false);
            Box(h, "Bar_Neon", new Vector3(3.8f, 0.95f, 3.72f), new Vector3(3.0f, 0.05f, 0.03f), neonRed, false);
            Model(h, Quat + "Stool.fbx", "BarStool_1", new Vector3(3.1f, 0f, 3.35f), 0f, 1f, true, true);
            Model(h, Quat + "Stool.fbx", "BarStool_2", new Vector3(4.5f, 0f, 3.35f), 0f, 1f, true, true);
            Box(h, "Bar_BackShelf", new Vector3(3.8f, 2.0f, InnerBackZ - 0.2f), new Vector3(2.8f, 0.05f, 0.35f), barTop, false);

            // Neon signage
            NeonSign(h, "Neon_Club", new Vector3(0f, 2.85f, InnerBackZ - 0.08f), 0f, "GOLDEN GABAGOOL CLUB", neonGold);
            NeonSign(h, "Neon_Jackpot_L", new Vector3(-InnerHalfX + 0.08f, 2.6f, 2.6f), -90f, "JACKPOT", neonRed);
            NeonSign(h, "Neon_Jackpot_R", new Vector3(InnerHalfX - 0.08f, 2.6f, 2.6f), 90f, "JACKPOT", neonRed);
        }

        private static void SlotProp(Transform h, string name, Vector3 pos, float yaw, Material body, Material screen, Material gold)
        {
            var s = new GameObject(name);
            s.transform.SetParent(h, false);
            s.transform.localPosition = pos;
            s.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            Box(s.transform, "Body", new Vector3(0f, 0.75f, 0f), new Vector3(0.9f, 1.5f, 0.8f), body, true);
            Box(s.transform, "Screen", new Vector3(0f, 1.15f, 0.41f), new Vector3(0.7f, 0.45f, 0.03f), screen, false);
            Box(s.transform, "Topper", new Vector3(0f, 1.65f, 0f), new Vector3(0.95f, 0.3f, 0.82f), gold, false);
            Box(s.transform, "Tray", new Vector3(0f, 0.72f, 0.45f), new Vector3(0.6f, 0.08f, 0.12f), gold, false);
        }

        private static void GameTable(Transform h, string name, Vector3 pos, Material felt, Material wood, Material chip)
        {
            var t = new GameObject(name);
            t.transform.SetParent(h, false);
            t.transform.localPosition = pos;
            Box(t.transform, "Base", new Vector3(0f, 0.38f, 0f), new Vector3(2.2f, 0.76f, 1.2f), wood, true);
            Box(t.transform, "Felt", new Vector3(0f, 0.78f, 0f), new Vector3(2.1f, 0.04f, 1.1f), felt, false);
            Box(t.transform, "Rail", new Vector3(0f, 0.82f, -0.58f), new Vector3(2.2f, 0.08f, 0.08f), wood, false);
            for (int k = 0; k < 3; k++)
                Cyl(t.transform, "Chips_" + k, new Vector3(-0.4f + k * 0.4f, 0.83f, 0.2f), new Vector3(0.12f, 0.03f, 0.12f), chip, false);
        }

        private static void RouletteTable(Transform h, string name, Vector3 pos, Material felt, Material wood, Material gold)
        {
            var t = new GameObject(name);
            t.transform.SetParent(h, false);
            t.transform.localPosition = pos;
            Box(t.transform, "Base", new Vector3(0f, 0.38f, 0f), new Vector3(2.6f, 0.76f, 1.3f), wood, true);
            Box(t.transform, "Felt", new Vector3(0f, 0.78f, 0f), new Vector3(2.5f, 0.04f, 1.2f), felt, false);
            Cyl(t.transform, "Wheel", new Vector3(-0.75f, 0.84f, 0f), new Vector3(0.7f, 0.05f, 0.7f), gold, false);
        }

        // ---------- helpers ----------

        private static GameObject Box(Transform parent, string name, Vector3 localPos, Vector3 size, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.DestroyImmediate(c);
            }
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        private static GameObject Cyl(Transform parent, string name, Vector3 localPos, Vector3 scale, Material mat, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.DestroyImmediate(c);
            }
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        /// <summary>
        /// Places a CC0 model so its bottom sits on y = floorY and its footprint is centered on localPos (x,z).
        /// Quaternius house models import Z-up, so they get an extra -90 X rotation.
        /// </summary>
        private static GameObject Model(Transform parent, string path, string name, Vector3 localPos, float yaw, float scale, bool collider, bool zUp, float extraYaw = 0f)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (asset == null)
            {
                Debug.LogWarning("[Gabagool] Interior model missing: " + path);
                return null;
            }
            var pivot = new GameObject(name);
            pivot.transform.SetParent(parent, false);
            pivot.transform.localPosition = new Vector3(localPos.x, 0f, localPos.z);
            pivot.transform.localRotation = Quaternion.Euler(0f, yaw + extraYaw, 0f);

            var inst = (GameObject)PrefabUtility.InstantiatePrefab(asset, pivot.transform);
            inst.transform.localPosition = Vector3.zero;
            inst.transform.localRotation = zUp ? Quaternion.Euler(-90f, 0f, 0f) : Quaternion.identity;
            inst.transform.localScale = inst.transform.localScale * scale;

            var rs = inst.GetComponentsInChildren<Renderer>(true);
            if (rs.Length > 0)
            {
                Bounds b = rs[0].bounds;
                foreach (var r in rs) b.Encapsulate(r.bounds);
                Vector3 centerLocal = pivot.transform.InverseTransformPoint(b.center);
                float bottomWorld = b.min.y;
                float floorWorld = pivot.transform.position.y + localPos.y;
                inst.transform.position += new Vector3(
                    pivot.transform.position.x - b.center.x,
                    floorWorld - bottomWorld,
                    pivot.transform.position.z - b.center.z);
                if (collider)
                {
                    var bc = pivot.AddComponent<BoxCollider>();
                    Bounds lb = new Bounds(pivot.transform.InverseTransformPoint(b.center), Vector3.zero);
                    Vector3 e = b.extents;
                    for (int sx = -1; sx <= 1; sx += 2)
                        for (int sy = -1; sy <= 1; sy += 2)
                            for (int sz = -1; sz <= 1; sz += 2)
                                lb.Encapsulate(pivot.transform.InverseTransformPoint(b.center + new Vector3(sx * e.x, sy * e.y, sz * e.z)));
                    bc.center = lb.center;
                    bc.size = lb.size;
                }
            }
            return pivot;
        }

        private static void MakeTransparent(Material mat, float alpha)
        {
            Color c = mat.GetColor("_BaseColor");
            c.a = alpha;
            mat.SetColor("_BaseColor", c);
            mat.SetFloat("_Surface", 1f);
            mat.SetFloat("_Blend", 0f);
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.SetOverrideTag("RenderType", "Transparent");
            mat.renderQueue = 3000;
            EditorUtility.SetDirty(mat);
        }

        private static void PointLight(Transform parent, string name, Vector3 localPos, Color color, float intensity, float range)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = color;
            l.intensity = intensity;
            l.range = range;
            l.shadows = LightShadows.None;
        }

        private static void NeonSign(Transform parent, string name, Vector3 localPos, float yaw, string text, Material neon)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            float w = Mathf.Max(1.2f, text.Length * 0.28f + 0.4f);
            Box(go.transform, "Back", Vector3.zero, new Vector3(w, 0.7f, 0.04f), Mat("SignBack", new Color(0.04f, 0.03f, 0.05f), Color.black, 0f, 0.4f), false);
            Box(go.transform, "BorderTop", new Vector3(0f, 0.36f, -0.01f), new Vector3(w, 0.04f, 0.05f), neon, false);
            Box(go.transform, "BorderBottom", new Vector3(0f, -0.36f, -0.01f), new Vector3(w, 0.04f, 0.05f), neon, false);
            Color tc = neon.HasProperty("_EmissionColor") ? neon.GetColor("_EmissionColor") : Color.white;
            // Put the lettering on whichever face of the backing board points into the room.
            bool facePlusZ = Mathf.Abs(Mathf.DeltaAngle(yaw, -90f)) < 1f && localPos.x > 0f
                          || Mathf.Abs(Mathf.DeltaAngle(yaw, 90f)) < 1f && localPos.x < 0f;
            if (facePlusZ)
                Text(go.transform, "Text", text, new Vector3(0f, 0f, 0.04f), 180f, 0.07f, tc);
            else
                Text(go.transform, "Text", text, new Vector3(0f, 0f, -0.04f), 0f, 0.07f, tc);
            PointLight(go.transform, "Glow", new Vector3(0f, 0f, -0.6f), neon.color, 2.5f, 4f);
        }

        private static void Text(Transform parent, string name, string text, Vector3 localPos, float yaw, float charSize, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            // TextMesh faces -Z by default; yaw 0 should face the doorway (-Z), so no flip needed.
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var tm = go.AddComponent<TextMesh>();
            tm.text = text.Replace("\\n", "\n");
            tm.fontSize = 64;
            tm.characterSize = charSize * 0.8f;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = color;
            tm.fontStyle = FontStyle.Bold;
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (font != null)
            {
                tm.font = font;
                go.GetComponent<MeshRenderer>().sharedMaterial = DepthTextMaterial(font);
            }
        }


        // Built-in font material uses ZTest Always, so text shows through walls into neighbouring buildings.
        // Use our own copy with depth testing on.
        private static Material DepthTextMaterial(Font font)
        {
            string path = MatFolder + "/M_InteriorText.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(font.material);
                AssetDatabase.CreateAsset(mat, path);
            }
            // GUI/Text Shader hardcodes ZTest Always; Sprites/Default depth-tests and uses the font alpha.
            Shader depthShader = Shader.Find("Sprites/Default");
            mat.shader = depthShader != null ? depthShader : font.material.shader;
            mat.mainTexture = font.material.mainTexture;
            mat.renderQueue = 3000;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static Material Mat(string name, Color baseColor, Color emission, float emissionIntensity, float smoothness)
        {
            if (_mats != null && _mats.TryGetValue(name, out Material cached) && cached != null)
                return cached;
            string path = MatFolder + "/M_" + name + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.shader = shader;
            mat.SetColor("_BaseColor", baseColor);
            mat.SetFloat("_Smoothness", smoothness);
            if (emissionIntensity > 0f)
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", emission * emissionIntensity);
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            else
            {
                mat.DisableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", Color.black);
            }
            EditorUtility.SetDirty(mat);
            if (_mats != null) _mats[name] = mat;
            return mat;
        }

        private static void SavePrefab(GameObject holder, string path)
        {
            PrefabUtility.SaveAsPrefabAsset(holder, path);
        }

        private static void EnsureFolders()
        {
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/_Project", "Interiors");
            if (!AssetDatabase.IsValidFolder(MatFolder)) AssetDatabase.CreateFolder(Folder, "Materials");
            if (!AssetDatabase.IsValidFolder(PrefabFolder)) AssetDatabase.CreateFolder(Folder, "Prefabs");
        }

        private static GameObject FindRoot(Scene scene, string name)
        {
            foreach (var r in scene.GetRootGameObjects())
                if (r.name == name) return r;
            return null;
        }

        private static Transform FindInScene(Scene scene, string name)
        {
            foreach (var r in scene.GetRootGameObjects())
                foreach (var t in r.GetComponentsInChildren<Transform>(true))
                    if (t.name == name) return t;
            return null;
        }

        private static int CountDescendants(Transform t)
        {
            return t.GetComponentsInChildren<Transform>(true).Length - 1;
        }

        // ---------- screenshots ----------

        public static void CaptureInteriorsBatch()
        {
            string outDir = "C:/Dev/GabagoolBuilds-shots/interiors";
            foreach (var arg in System.Environment.GetCommandLineArgs())
            {
                if (arg.StartsWith("-shotDir=")) outDir = arg.Substring("-shotDir=".Length);
            }
            Directory.CreateDirectory(outDir);
            Scene play = EditorSceneManager.OpenScene(PlayScenePath, OpenSceneMode.Single);

            var camObj = new GameObject("InteriorShotCamera");
            var cam = camObj.AddComponent<Camera>();
            cam.fieldOfView = 70f;
            cam.nearClipPlane = 0.05f;
            cam.clearFlags = CameraClearFlags.Skybox;

            string[] labels = { "lucky7_diner", "neon_lounge", "high_roller_pawn", "golden_gabagool_club" };
            for (int i = 0; i < Buildings.Length; i++)
            {
                Transform b = FindInScene(play, Buildings[i]);
                if (b == null) continue;
                Vector3 eye = b.TransformPoint(new Vector3(0.3f, 1.9f, -4.2f));
                Vector3 target = b.TransformPoint(new Vector3(0f, 1.3f, 3.5f));
                cam.transform.position = eye;
                cam.transform.rotation = Quaternion.LookRotation(target - eye, Vector3.up);
                RenderToPng(cam, Path.Combine(outDir, labels[i] + ".png"));

                // second angle from the back corner looking toward the door
                Vector3 eye2 = b.TransformPoint(new Vector3(4.8f, 2.6f, 3.6f));
                Vector3 target2 = b.TransformPoint(new Vector3(-1.5f, 1.0f, -3.8f));
                cam.transform.position = eye2;
                cam.transform.rotation = Quaternion.LookRotation(target2 - eye2, Vector3.up);
                RenderToPng(cam, Path.Combine(outDir, labels[i] + "_reverse.png"));
            }

            // close-ups of the side-wall neon signs, camera 3 m out from the wall
            var sideShots = new (int b, string sign, string file)[]
            {
                (0, "Neon_Eats_R", "sign_diner_eat"),
                (0, "Neon_Lucky7_L", "sign_diner_lucky7"),
                (1, "Neon_Live", "sign_lounge_live"),
                (2, "Neon_WeBuy", "sign_pawn_webuy"),
                (3, "Neon_Jackpot_L", "sign_casino_jackpot_l"),
                (3, "Neon_Jackpot_R", "sign_casino_jackpot_r"),
            };
            foreach (var s in sideShots)
            {
                Transform b = FindInScene(play, Buildings[s.b]);
                if (b == null) continue;
                Transform sign = null;
                foreach (var t in b.GetComponentsInChildren<Transform>(true)) { }
                var root = FindRoot(play, "GabagoolInteriors");
                if (root == null) continue;
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    if (t.name == s.sign && t.IsChildOf(root.transform.Find("Interior_" + Buildings[s.b]) ?? root.transform)) { sign = t; break; }
                if (sign == null)
                {
                    foreach (var t in root.GetComponentsInChildren<Transform>(true))
                        if (t.name == s.sign) { sign = t; break; }
                }
                if (sign == null) { Debug.LogWarning("[Gabagool] sign missing " + s.sign); continue; }
                Vector3 inward = b.position - sign.position; inward.y = 0f;
                // aim from the room side: use building center
                Vector3 center = b.position;
                Vector3 dir = center - sign.position; dir.y = 0f;
                dir = dir.normalized;
                // side walls: move mostly along X toward center
                Vector3 eye = sign.position + new Vector3(Mathf.Sign(center.x - sign.position.x) * 3.2f, 0.1f, 0.6f);
                cam.transform.position = eye;
                cam.transform.rotation = Quaternion.LookRotation(sign.position - eye, Vector3.up);
                RenderToPng(cam, Path.Combine(outDir, s.file + ".png"));
                var txt = sign.Find("Text");
                Debug.Log("[Gabagool] sign " + s.sign + " pos=" + sign.localPosition.ToString("F2") + " yaw=" + sign.localEulerAngles.y.ToString("F0") + (txt != null ? " textLocal=" + txt.localPosition.ToString("F2") + " textYaw=" + txt.localEulerAngles.y.ToString("F0") : " no text"));
            }
            Object.DestroyImmediate(camObj);
            Debug.Log("[Gabagool] Interior screenshots written to " + outDir);
        }

        public static void CapturePawnRacksBatch()
        {
            string outDir = "Logs/pawn-racks";
            foreach (var arg in System.Environment.GetCommandLineArgs())
            {
                if (arg.StartsWith("-shotDir=")) outDir = arg.Substring("-shotDir=".Length);
            }
            Directory.CreateDirectory(outDir);
            Scene play = EditorSceneManager.OpenScene(PlayScenePath, OpenSceneMode.Single);
            Transform b = FindInScene(play, "Building_03");
            if (b == null)
                throw new System.Exception("Building_03 not found in " + PlayScenePath);

            var camObj = new GameObject("PawnRackShotCamera");
            var cam = camObj.AddComponent<Camera>();
            cam.fieldOfView = 65f;
            cam.nearClipPlane = 0.05f;
            cam.clearFlags = CameraClearFlags.Skybox;

            void Shot(string file, Vector3 localEye, Vector3 localTarget)
            {
                Vector3 eye = b.TransformPoint(localEye);
                Vector3 target = b.TransformPoint(localTarget);
                cam.transform.position = eye;
                cam.transform.rotation = Quaternion.LookRotation(target - eye, Vector3.up);
                RenderToPng(cam, Path.Combine(outDir, file));
            }

            Shot("pawn_overview.png", new Vector3(0.3f, 1.9f, -4.2f), new Vector3(0f, 1.3f, 3.5f));
            Shot("pawn_left_racks.png", new Vector3(-1.6f, 1.7f, -1.2f), new Vector3(-5.4f, 1.2f, -1.1f));
            Shot("pawn_right_racks.png", new Vector3(1.6f, 1.7f, -0.4f), new Vector3(5.4f, 1.2f, -0.2f));
            Shot("pawn_reverse.png", new Vector3(4.6f, 2.4f, 3.4f), new Vector3(-1.2f, 1.0f, -3.6f));

            Object.DestroyImmediate(camObj);
            Debug.Log("[Gabagool] Pawn rack screenshots written to " + outDir);
        }

        private static void RenderToPng(Camera cam, string path)
        {
            var rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32);
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1600, 900, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0);
            tex.Apply();
            File.WriteAllBytes(path, tex.EncodeToPNG());
            cam.targetTexture = null;
            RenderTexture.active = null;
            Object.DestroyImmediate(rt);
            Object.DestroyImmediate(tex);
        }
    }
}
