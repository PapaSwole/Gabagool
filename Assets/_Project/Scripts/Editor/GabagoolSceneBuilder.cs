using System.Collections.Generic;
using System.IO;
using Unity.Cinemachine;
using Unity.Netcode;
using Unity.Netcode.Components;
using Unity.Netcode.Transports.UTP;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Editor
{
    public static partial class GabagoolSceneBuilder
    {
        private const string PrefabsFolder = "Assets/_Project/Prefabs";
        private const string MaterialsFolder = "Assets/_Project/Materials";
        private const string ScenesFolder = "Assets/_Project/Scenes";
        private const string PlayerPrefabPath = "Assets/_Project/Prefabs/Player.prefab";
        private const string SandboxScenePath = "Assets/_Project/Scenes/Sandbox_Core.unity";

        [MenuItem("Gabagool/Build Core Sandbox Scene")]
        public static void BuildCoreSandboxMenu()
        {
            BuildCoreSandbox();
        }

        public static void BuildCoreSandboxBatch()
        {
            BuildCoreSandbox();
            Debug.Log("[Gabagool] BuildCoreSandboxBatch completed successfully.");
        }

        public static void BuildWindowsDevBatch()
        {
            BuildCoreSandbox();

            string buildDir = "C:/Dev/GabagoolBuilds";
            Directory.CreateDirectory(buildDir);
            string exePath = Path.Combine(buildDir, "Gabagool.exe");

            if (File.Exists(Block01EnvironmentPath) && File.Exists(Block01PlayPath))
            {
                BuildBlock01WindowsDevBatch();
                return;
            }

            var options = new BuildPlayerOptions
            {
                scenes = new[] { SandboxScenePath },
                locationPathName = exePath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.Development
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
            {
                Debug.LogError($"[Gabagool] Windows Development Build FAILED: {report.summary.result} (errors={report.summary.totalErrors})");
                EditorApplication.Exit(1);
                return;
            }

            Debug.Log($"[Gabagool] Windows Development Build SUCCEEDED: {exePath} ({report.summary.totalSize} bytes)");
        }

        public static void BuildCoreSandbox()
        {
            EnsureFolder("Assets/_Project");
            EnsureFolder(PrefabsFolder);
            EnsureFolder(MaterialsFolder);
            EnsureFolder(ScenesFolder);

            PlayerSettings.productName = "Gabagool";
            PlayerSettings.runInBackground = true;

            Material matRoad = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_Road.mat", new Color(0.18f, 0.19f, 0.21f));
            Material matSidewalk = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_Sidewalk.mat", new Color(0.68f, 0.67f, 0.64f));
            Material matStripe = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_LaneStripe.mat", new Color(0.95f, 0.80f, 0.20f));
            Material matBuilding = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_BuildingWall.mat", new Color(0.84f, 0.78f, 0.68f));
            Material matRoof = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_BuildingRoof.mat", new Color(0.35f, 0.34f, 0.36f));
            Material matCounter = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_Counter.mat", new Color(0.45f, 0.26f, 0.15f));
            Material matPlayer = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_PlayerDefault.mat", Color.white);
            Material matVisor = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_PlayerVisor.mat", new Color(0.08f, 0.08f, 0.12f));

            GameObject playerPrefab = CreatePlayerPrefab(matPlayer, matVisor);
            RegisterPlayerPrefabInDefaultList(playerPrefab);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // Lighting
            var lightObj = new GameObject("Directional Light");
            var light = lightObj.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.25f;
            light.color = new Color(1.0f, 0.96f, 0.88f);
            light.shadows = LightShadows.Soft;
            lightObj.transform.rotation = Quaternion.Euler(48f, -32f, 0f);

            // Main Camera with CinemachineBrain
            var camObj = new GameObject("Main Camera");
            camObj.tag = "MainCamera";
            var cam = camObj.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.Skybox;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 400f;
            camObj.AddComponent<AudioListener>();
            var brain = camObj.AddComponent<CinemachineBrain>();
            brain.DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut, 0.35f);
            camObj.transform.position = new Vector3(0f, 16f, -28f);
            camObj.transform.rotation = Quaternion.Euler(28f, 0f, 0f);

            // NetworkManager + Transport + Controller + Lobby UI
            var netObj = new GameObject("NetworkManager");
            var nm = netObj.AddComponent<NetworkManager>();
            var utp = netObj.AddComponent<UnityTransport>();
            utp.SetConnectionData(GameConfig.DefaultAddress, GameConfig.DefaultPort, "0.0.0.0");

            nm.NetworkConfig = new NetworkConfig
            {
                NetworkTransport = utp,
                PlayerPrefab = playerPrefab,
                ConnectionApproval = true,
                EnableSceneManagement = true
            };

            nm.NetworkConfig.Prefabs.Add(new NetworkPrefab { Prefab = playerPrefab });

            netObj.AddComponent<SteamBootstrap>();
            netObj.AddComponent<SteamNetworkingSocketsTransport>();
            netObj.AddComponent<GabagoolNetworkController>();
            netObj.AddComponent<LobbyOverlayUI>();

            // Placeholder Greybox City Block (never touches Assets/_Project/Environment)
            BuildPlaceholderCityBlock(matRoad, matSidewalk, matStripe, matBuilding, matRoof, matCounter);

            // 4 Spawn Points along the street sidewalk
            var spawnRoot = new GameObject("SpawnPoints");
            Vector3[] spawnPositions =
            {
                new Vector3(-9f, 0.25f, -7.5f),
                new Vector3(-3f, 0.25f, -7.5f),
                new Vector3(3f, 0.25f, -7.5f),
                new Vector3(9f, 0.25f, -7.5f)
            };

            for (int i = 0; i < spawnPositions.Length; i++)
            {
                var spObj = new GameObject($"SpawnPoint_{i}");
                spObj.transform.SetParent(spawnRoot.transform);
                spObj.transform.position = spawnPositions[i];
                spObj.transform.rotation = Quaternion.identity;
                var sp = spObj.AddComponent<SpawnPoint>();
                sp.slotIndex = i;
            }

            CasinoSlotMachineMenu.PlaceSlotMachinesInSandbox(openScene: false);

            EditorSceneManager.SaveScene(scene, SandboxScenePath);
            AddSceneToBuildSettings(SandboxScenePath);
            if (File.Exists("Assets/_Project/Scenes/MainMenu.unity"))
                SetGameBuildSettings();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[Gabagool] Built sandbox scene at {SandboxScenePath} and player prefab at {PlayerPrefabPath}");
        }

        private static GameObject CreatePlayerPrefab(Material matPlayer, Material matVisor)
        {
            var root = new GameObject("Player");
            var cc = root.AddComponent<CharacterController>();
            cc.height = 2.0f;
            cc.radius = 0.4f;
            cc.center = new Vector3(0f, 1.0f, 0f);

            root.AddComponent<NetworkObject>();
            var netTransform = root.AddComponent<NetworkTransform>();
            netTransform.AuthorityMode = NetworkTransform.AuthorityModes.Owner;
            netTransform.Interpolate = true;

            var visual = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            visual.name = "Visual";
            visual.transform.SetParent(root.transform);
            visual.transform.localPosition = new Vector3(0f, 1.0f, 0f);
            Object.DestroyImmediate(visual.GetComponent<Collider>());
            var bodyRenderer = visual.GetComponent<Renderer>();
            bodyRenderer.sharedMaterial = matPlayer;

            var visor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            visor.name = "Visor";
            visor.transform.SetParent(visual.transform);
            visor.transform.localPosition = new Vector3(0f, 0.42f, 0.36f);
            visor.transform.localScale = new Vector3(0.55f, 0.18f, 0.28f);
            Object.DestroyImmediate(visor.GetComponent<Collider>());
            visor.GetComponent<Renderer>().sharedMaterial = matVisor;

            var pivot = new GameObject("CameraPivot");
            pivot.transform.SetParent(root.transform);
            pivot.transform.localPosition = new Vector3(0f, 1.55f, 0f);

            var pc = root.AddComponent<PlayerController>();
            pc.cameraPivot = pivot.transform;
            pc.bodyRenderer = bodyRenderer;

            GameObject savedPrefab = PrefabUtility.SaveAsPrefabAsset(root, PlayerPrefabPath);
            Object.DestroyImmediate(root);
            return savedPrefab;
        }

        private static void RegisterPlayerPrefabInDefaultList(GameObject playerPrefab)
        {
            var list = AssetDatabase.LoadAssetAtPath<NetworkPrefabsList>("Assets/DefaultNetworkPrefabs.asset");
            if (list == null)
            {
                list = ScriptableObject.CreateInstance<NetworkPrefabsList>();
                AssetDatabase.CreateAsset(list, "Assets/DefaultNetworkPrefabs.asset");
            }

            bool exists = false;
            foreach (var entry in list.PrefabList)
            {
                if (entry.Prefab == playerPrefab)
                {
                    exists = true;
                    break;
                }
            }

            if (!exists)
            {
                list.Add(new NetworkPrefab { Prefab = playerPrefab });
                EditorUtility.SetDirty(list);
            }
        }

        private static void BuildPlaceholderCityBlock(
            Material matRoad,
            Material matSidewalk,
            Material matStripe,
            Material matBuilding,
            Material matRoof,
            Material matCounter)
        {
            var root = new GameObject("PlaceholderBlockout");

            // Main asphalt ground / street
            CreateBox("Ground_Asphalt", root.transform, new Vector3(0f, -0.5f, 0f), new Vector3(120f, 1f, 80f), matRoad);

            // Center dashed road stripes
            for (int x = -50; x <= 50; x += 10)
            {
                CreateBox($"RoadStripe_{x}", root.transform, new Vector3(x, 0.02f, 0f), new Vector3(4.5f, 0.04f, 0.35f), matStripe);
            }

            // North & South Sidewalks
            CreateBox("Sidewalk_North", root.transform, new Vector3(0f, 0.08f, 10f), new Vector3(120f, 0.16f, 6f), matSidewalk);
            CreateBox("Sidewalk_South", root.transform, new Vector3(0f, 0.08f, -10f), new Vector3(120f, 0.16f, 6f), matSidewalk);

            // 4 Hollow Enterable Buildings with open doorways and counters inside
            BuildHollowBuilding("Building_01_NorthWest", root.transform, new Vector3(-16f, 0f, 20f), false, matBuilding, matRoof, matCounter, matSidewalk);
            BuildHollowBuilding("Building_02_NorthEast", root.transform, new Vector3(16f, 0f, 20f), false, matBuilding, matRoof, matCounter, matSidewalk);
            BuildHollowBuilding("Building_03_SouthWest", root.transform, new Vector3(-16f, 0f, -20f), true, matBuilding, matRoof, matCounter, matSidewalk);
            BuildHollowBuilding("Building_04_SouthEast", root.transform, new Vector3(16f, 0f, -20f), true, matBuilding, matRoof, matCounter, matSidewalk);
        }

        private static void BuildHollowBuilding(
            string name,
            Transform parent,
            Vector3 center,
            bool faceNorth,
            Material matWall,
            Material matRoof,
            Material matCounter,
            Material matFloor)
        {
            var bldg = new GameObject(name);
            bldg.transform.SetParent(parent);
            bldg.transform.position = center;
            bldg.transform.rotation = faceNorth ? Quaternion.identity : Quaternion.Euler(0f, 180f, 0f);

            // Dimensions: 12m wide (X), 12m deep (Z), 8m tall (Y)
            // Front wall is at +Z (facing the street), with a 2.4m wide x 2.8m tall open doorway
            float w = 12f;
            float d = 12f;
            float h = 8f;
            float t = 0.4f;

            // Floor slab
            CreateBox("Floor", bldg.transform, new Vector3(0f, 0.08f, 0f), new Vector3(w, 0.16f, d), matFloor);
            // Roof
            CreateBox("Roof", bldg.transform, new Vector3(0f, h + 0.2f, 0f), new Vector3(w + 0.4f, 0.4f, d + 0.4f), matRoof);
            // Back wall (-Z)
            CreateBox("Wall_Back", bldg.transform, new Vector3(0f, h * 0.5f, -d * 0.5f + t * 0.5f), new Vector3(w, h, t), matWall);
            // Left wall (-X)
            CreateBox("Wall_Left", bldg.transform, new Vector3(-w * 0.5f + t * 0.5f, h * 0.5f, 0f), new Vector3(t, h, d), matWall);
            // Right wall (+X)
            CreateBox("Wall_Right", bldg.transform, new Vector3(w * 0.5f - t * 0.5f, h * 0.5f, 0f), new Vector3(t, h, d), matWall);

            // Front wall (+Z) split around the standard 2.4m wide x 2.8m tall open doorway
            const float doorW = 2.4f;
            const float doorH = 2.8f;
            float sideWallW = (w - doorW) * 0.5f; // 4.8m each
            CreateBox("Wall_Front_Left", bldg.transform, new Vector3(-(doorW * 0.5f + sideWallW * 0.5f), h * 0.5f, d * 0.5f - t * 0.5f), new Vector3(sideWallW, h, t), matWall);
            CreateBox("Wall_Front_Right", bldg.transform, new Vector3(doorW * 0.5f + sideWallW * 0.5f, h * 0.5f, d * 0.5f - t * 0.5f), new Vector3(sideWallW, h, t), matWall);
            // Header above doorway
            float headerH = h - doorH;
            CreateBox("Wall_Front_Header", bldg.transform, new Vector3(0f, doorH + headerH * 0.5f, d * 0.5f - t * 0.5f), new Vector3(doorW, headerH, t), matWall);

            // Service counter inside near the back wall
            CreateBox("Counter", bldg.transform, new Vector3(0f, 0.65f, -2.5f), new Vector3(5.0f, 1.0f, 1.1f), matCounter);
        }

        private static GameObject CreateBox(string name, Transform parent, Vector3 localPos, Vector3 scale, Material mat)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        private static Material CreateOrUpdateUrpMaterial(string path, Color color)
        {
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");

            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            else
            {
                mat.shader = shader;
            }

            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);

            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static void EnsureFolder(string folderPath)
        {
            if (AssetDatabase.IsValidFolder(folderPath)) return;
            string parent = Path.GetDirectoryName(folderPath).Replace('\\', '/');
            string name = Path.GetFileName(folderPath);
            if (!AssetDatabase.IsValidFolder(parent))
                EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, name);
        }

        private static void AddSceneToBuildSettings(string scenePath)
        {
            var scenes = new List<EditorBuildSettingsScene>();
            scenes.Add(new EditorBuildSettingsScene(scenePath, true));
            foreach (var existing in EditorBuildSettings.scenes)
            {
                if (existing.path != scenePath)
                    scenes.Add(existing);
            }
            EditorBuildSettings.scenes = scenes.ToArray();
            if (File.Exists(Block01PlayPath))
                SetGameBuildSettings();
        }
    }
}
