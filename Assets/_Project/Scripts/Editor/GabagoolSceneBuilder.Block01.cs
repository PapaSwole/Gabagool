using System;
using System.Linq;
using Unity.Cinemachine;
using Unity.Netcode;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Networking;
using System.IO;
using System.Collections.Generic;

namespace Gabagool.Editor
{
    public static partial class GabagoolSceneBuilder
    {
        private const string Block01PlayPath = "Assets/_Project/Scenes/Block01_Play.unity";
        private const string Block01EnvironmentPath = "Assets/_Project/Environment/Block01_Environment.unity";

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

            GabagoolPedestrianBuilder.EnsurePlaySceneSetup(play);
            TimeOfDaySceneBuilder.EnsureRigInOpenScene();

            EditorSceneManager.SaveScene(play, Block01PlayPath);
            SetGameBuildSettings();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool] Built playable scene at " + Block01PlayPath);
        }

        public static void BuildBlock01WindowsDevBatch()
        {
            BuildBlock01Play();

            string buildDir = "C:/Dev/GabagoolBuilds";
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
            string buildDir = "C:/Dev/GabagoolBuilds";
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

        private static Transform FindInRoots(GameObject[] roots, string name)
        {
            foreach (var root in roots)
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    if (t.name == name)
                        return t;
            return null;
        }

    }
}
