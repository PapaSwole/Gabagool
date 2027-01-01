using System;
using System.Linq;
using Unity.Cinemachine;
using Unity.Netcode;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Networking;
using Gabagool.World;
using System.IO;
using System.Collections.Generic;

namespace Gabagool.Editor
{
    public static partial class GabagoolSceneBuilder
    {
        private const string Block01PlayPath = "Assets/_Project/Scenes/Block01_Play.unity";
        private const string Block01EnvironmentPath = "Assets/_Project/Environment/Block01_Environment.unity";

        private readonly struct BusinessSeed
        {
            public readonly string BuildingName;
            public readonly string DisplayName;
            public readonly int Price;
            public readonly int IncomePerTick;

            public BusinessSeed(string buildingName, string displayName, int price, int incomePerTick)
            {
                BuildingName = buildingName;
                DisplayName = displayName;
                Price = price;
                IncomePerTick = incomePerTick;
            }
        }

        private static readonly BusinessSeed[] Block01BusinessSeeds =
        {
            new BusinessSeed("Building_01", "Lucky 7 Diner", 2500, 250),
            new BusinessSeed("Building_02", "Neon Lounge", 4000, 450),
            new BusinessSeed("Building_03", "High Roller Pawn", 6000, 700),
            new BusinessSeed("Building_04", "Golden Gabagool Club", 8000, 1000),
        };

        // Copies the partner's complete layout, lighting and linked prefab instances into our own scene.
        // The partner's scene is only read.
        [MenuItem("Gabagool/Build Block01 Play Scene")]
        public static void BuildBlock01Play()
        {
            Scene env = EditorSceneManager.OpenScene(Block01EnvironmentPath, OpenSceneMode.Single);
            if (!EditorSceneManager.SaveScene(env, Block01PlayPath, true))
                throw new Exception("Could not copy " + Block01EnvironmentPath + " to " + Block01PlayPath);

            Scene play = EditorSceneManager.OpenScene(Block01PlayPath, OpenSceneMode.Single);
            Scene sandbox = EditorSceneManager.OpenScene(SandboxScenePath, OpenSceneMode.Additive);
            GameObject networkRoot = sandbox.GetRootGameObjects().FirstOrDefault(r => r.GetComponent<NetworkManager>() != null);
            if (networkRoot == null)
                throw new Exception("NetworkManager not found in " + SandboxScenePath);

            SceneManager.MoveGameObjectToScene(networkRoot, play);
            EditorSceneManager.CloseScene(sandbox, true);
            SceneManager.SetActiveScene(play);

            GameObject[] roots = play.GetRootGameObjects();
            Transform sidewalk = FindInRoots(roots, "Sidewalk_North");
            if (sidewalk == null)
                throw new Exception("Sidewalk_North not found in partner environment");
            var sidewalkCollider = sidewalk.GetComponent<Collider>();
            Bounds sidewalkBounds = sidewalkCollider != null ? sidewalkCollider.bounds : sidewalk.GetComponent<Renderer>().bounds;

            var spawnRoot = new GameObject("SpawnPoints");
            SceneManager.MoveGameObjectToScene(spawnRoot, play);
            for (int i = 0; i < 4; i++)
            {
                Transform building = FindInRoots(roots, "Building_0" + (i + 1));
                if (building == null)
                    throw new Exception("Building_0" + (i + 1) + " not found in partner environment");

                var spObj = new GameObject("SpawnPoint_" + i);
                spObj.transform.SetParent(spawnRoot.transform);
                Vector3 pos = new Vector3(
                    Mathf.Clamp(building.position.x, sidewalkBounds.min.x + 1f, sidewalkBounds.max.x - 1f),
                    sidewalkBounds.max.y + 0.05f,
                    sidewalkBounds.center.z);
                spObj.transform.position = pos;
                Vector3 toward = building.position - pos;
                toward.y = 0f;
                spObj.transform.rotation = Quaternion.LookRotation(toward.normalized, Vector3.up);
                spObj.AddComponent<SpawnPoint>().slotIndex = i;
                Debug.Log("[Gabagool] Block01_Play spawn " + i + " at " + pos + " facing " + building.name +
                    ", prefab=" + PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(building.gameObject));
            }

            // Server-authoritative economy manager (root scene NetworkObject)
            var economyObj = new GameObject("CompanyEconomyManager");
            SceneManager.MoveGameObjectToScene(economyObj, play);
            economyObj.AddComponent<NetworkObject>();
            var economy = economyObj.AddComponent<CompanyEconomyManager>();
            economy.startingCash = GameConfig.StartingCash;
            economy.incomeTickInterval = GameConfig.IncomeTickIntervalSeconds;

            // Business properties placed at each building's RegisterPoint as root scene NetworkObjects
            // (keeps partner's Building_01..04 prefabs completely untouched).
            for (int i = 0; i < Block01BusinessSeeds.Length; i++)
            {
                BusinessSeed seed = Block01BusinessSeeds[i];
                Transform building = FindInRoots(roots, seed.BuildingName);
                if (building == null)
                    throw new Exception(seed.BuildingName + " not found in partner environment");

                Transform registerPoint = FindChildNamed(building, "RegisterPoint");
                if (registerPoint == null)
                    throw new Exception("RegisterPoint not found under " + seed.BuildingName);

                var bizObj = new GameObject("Business_0" + (i + 1));
                SceneManager.MoveGameObjectToScene(bizObj, play);
                bizObj.transform.position = registerPoint.position;
                bizObj.transform.rotation = registerPoint.rotation;
                bizObj.AddComponent<NetworkObject>();

                var prop = bizObj.AddComponent<BusinessProperty>();
                prop.businessIndex = i;
                prop.businessName = seed.DisplayName;
                prop.purchasePrice = seed.Price;
                prop.incomePerTick = seed.IncomePerTick;
                prop.interactRange = GameConfig.BusinessInteractRange;

                // Small primitive owner color indicator hovering above the register
                var beacon = GameObject.CreatePrimitive(PrimitiveType.Cube);
                beacon.name = "OwnerBeacon";
                var beaconCollider = beacon.GetComponent<Collider>();
                if (beaconCollider != null) UnityEngine.Object.DestroyImmediate(beaconCollider);
                beacon.transform.SetParent(bizObj.transform, false);
                beacon.transform.localPosition = new Vector3(0f, 0.65f, 0f);
                beacon.transform.localScale = new Vector3(0.35f, 0.35f, 0.35f);
                prop.ownerBeaconRenderer = beacon.GetComponent<Renderer>();

                Debug.Log($"[Gabagool] Block01_Play business {i}: \"{seed.DisplayName}\" price=${seed.Price} income=${seed.IncomePerTick}/5s at {registerPoint.position}");
            }

            Camera camera = roots.SelectMany(r => r.GetComponentsInChildren<Camera>(true)).FirstOrDefault(c => c.CompareTag("MainCamera"));
            if (camera == null)
                throw new Exception("Main Camera not found in partner environment");
            camera.nearClipPlane = 0.1f;
            var brain = camera.GetComponent<CinemachineBrain>();
            if (brain == null) brain = camera.gameObject.AddComponent<CinemachineBrain>();
            brain.DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut, 0.2f);

            var monitor = new GameObject("Block01PlayMonitor");
            SceneManager.MoveGameObjectToScene(monitor, play);
            monitor.AddComponent<Block01PlayMonitor>();

            TimeOfDaySceneBuilder.EnsureRigInOpenScene();
            GabagoolPedestrianBuilder.EnsurePlaySceneSetup(play);
            PlaceSlotMachinesInBuilding04(play, roots);
            PlaceTimmyBillboard(play, roots, sidewalkBounds);

            EditorSceneManager.SaveScene(play, Block01PlayPath);
            SetGameBuildSettings();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool] Built playable scene at " + Block01PlayPath);
        }

        public static void BuildBlock01WindowsDevBatch()
        {
            BuildBlock01Play();
            BuildMainMenu();

            string buildDir = GetCommandLineArgValue("-buildDir", "C:/Dev/GabagoolBuilds");
            Directory.CreateDirectory(buildDir);
            string exePath = Path.Combine(buildDir, "Gabagool.exe");

            var options = new BuildPlayerOptions
            {
                scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
                locationPathName = exePath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.Development
            };
            foreach (var s in options.scenes)
                Debug.Log("[Gabagool] Build scene: " + s);

            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
            {
                Debug.LogError("[Gabagool] Windows Development Build FAILED: " + report.summary.result + " (errors=" + report.summary.totalErrors + ")");
                EditorApplication.Exit(1);
                return;
            }
            Debug.Log("[Gabagool] Windows Development Build SUCCEEDED: " + exePath + " (" + report.summary.totalSize + " bytes)");
        }

        // Builds the Windows player from the scenes already in Build Settings, without regenerating any scene.
        public static void BuildWindowsPlayerOnlyBatch()
        {
            string buildDir = GetCommandLineArgValue("-buildDir", "C:/Dev/GabagoolBuilds");
            Directory.CreateDirectory(buildDir);
            string exePath = Path.Combine(buildDir, "Gabagool.exe");

            var options = new BuildPlayerOptions
            {
                scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
                locationPathName = exePath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.Development
            };
            foreach (var s in options.scenes)
                Debug.Log("[Gabagool] Build scene: " + s);

            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
            {
                Debug.LogError("[Gabagool] Windows Development Build FAILED: " + report.summary.result + " (errors=" + report.summary.totalErrors + ")");
                EditorApplication.Exit(1);
                return;
            }
            Debug.Log("[Gabagool] Windows Development Build SUCCEEDED: " + exePath + " (" + report.summary.totalSize + " bytes)");
        }

        private static string GetCommandLineArgValue(string flag, string defaultValue)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (string.Equals(args[i], flag, StringComparison.OrdinalIgnoreCase) && !string.IsNullOrWhiteSpace(args[i + 1]))
                    return args[i + 1];
            }
            return defaultValue;
        }

        private static void SetGameBuildSettings()
        {
            var ordered = new List<string>();
            const string mainMenuPath = "Assets/_Project/Scenes/MainMenu.unity";
            if (File.Exists(mainMenuPath))
                ordered.Add(mainMenuPath);
            ordered.Add(Block01PlayPath);
            ordered.Add(SandboxScenePath);
            var scenes = new List<EditorBuildSettingsScene>();
            foreach (var p in ordered)
            {
                if (File.Exists(p))
                    scenes.Add(new EditorBuildSettingsScene(p, true));
            }
            foreach (var existing in EditorBuildSettings.scenes)
            {
                if (!ordered.Contains(existing.path) && existing.path != Block01EnvironmentPath)
                    scenes.Add(existing);
            }
            EditorBuildSettings.scenes = scenes.ToArray();
        }

        private static void PlaceSlotMachinesInBuilding04(Scene play, GameObject[] roots)
        {
            Transform b4 = FindInRoots(roots, "Building_04");
            if (b4 == null) return;
            Transform reg = FindChildNamed(b4, "RegisterPoint");
            Vector3 anchor = reg != null ? reg.position : b4.position;
            Vector3 right = reg != null ? reg.right : Vector3.right;
            Vector3 forward = reg != null ? reg.forward : Vector3.forward;

            if (!File.Exists(CasinoSlotMachineMenu.PrefabPath))
                CasinoSlotMachineMenu.CreateSlotMachinePrefab();

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(CasinoSlotMachineMenu.PrefabPath);
            if (prefab == null) return;

            for (int k = 0; k < 3; k++)
            {
                GameObject slot = (GameObject)PrefabUtility.InstantiatePrefab(prefab, play);
                slot.name = "SlotMachine_0" + (k + 1);
                Vector3 pos = anchor + right * (-2.0f + k * 2.0f) + forward * 2.2f;
                pos.y = 0f;
                slot.transform.position = pos;
                slot.transform.rotation = Quaternion.LookRotation(-forward, Vector3.up);
            }
            Debug.Log("[Gabagool] Placed 3 slot machines inside Building_04 (Golden Gabagool Club).");
        }

        private static void PlaceTimmyBillboard(Scene play, GameObject[] roots, Bounds sidewalkBounds)
        {
            Transform b4 = FindInRoots(roots, "Building_04");
            Bounds b4Bounds = new Bounds(b4 != null ? b4.position : new Vector3(18f, 4f, sidewalkBounds.max.z + 8f), new Vector3(10f, 8f, 10f));
            if (b4 != null)
            {
                var renderers = b4.GetComponentsInChildren<Renderer>(true);
                bool hasBounds = false;
                foreach (var r in renderers)
                {
                    if (!hasBounds) { b4Bounds = r.bounds; hasBounds = true; }
                    else { b4Bounds.Encapsulate(r.bounds); }
                }
            }

            Vector3 spawnSidewalkFront = new Vector3(
                Mathf.Clamp(b4Bounds.center.x, sidewalkBounds.min.x + 2f, sidewalkBounds.max.x - 2f),
                sidewalkBounds.max.y,
                sidewalkBounds.center.z
            );
            Vector3 towardStreet = spawnSidewalkFront - new Vector3(b4Bounds.center.x, spawnSidewalkFront.y, b4Bounds.center.z);
            towardStreet.y = 0f;
            if (towardStreet.sqrMagnitude < 0.01f) towardStreet = Vector3.back;
            towardStreet.Normalize();

            var bbObj = new GameObject("TimmyBillboard");
            SceneManager.MoveGameObjectToScene(bbObj, play);
            // Mount on top of Building_04 (Golden Gabagool Club) roof near the street-facing front edge
            Vector3 roofPos = new Vector3(
                b4Bounds.center.x,
                b4Bounds.max.y - 0.1f,
                Mathf.Lerp(b4Bounds.center.z, sidewalkBounds.max.z, 0.35f)
            );
            bbObj.transform.position = roofPos;
            bbObj.transform.rotation = Quaternion.LookRotation(towardStreet, Vector3.up);

            var bb = bbObj.AddComponent<TimmyBillboard>();
            bb.flyerCenterWorld = spawnSidewalkFront;
            bb.spawnFlyers = true;
            bb.flyerCount = 16;

            Texture2D tex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/Textures/Billboards/timmy.png");
            bb.photoTexture = tex;
            Debug.Log("[Gabagool] Placed TimmyBillboard on Building_04 roof at " + roofPos + " flyersAt=" + spawnSidewalkFront + " photo=" + (tex != null ? tex.name : "none"));
        }

        private static Transform FindInRoots(GameObject[] roots, string name)
        {
            foreach (var root in roots)
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    if (t.name == name)
                        return t;
            return null;
        }

        private static Transform FindChildNamed(Transform parent, string name)
        {
            foreach (var t in parent.GetComponentsInChildren<Transform>(true))
                if (t.name == name)
                    return t;
            return null;
        }
    }
}
