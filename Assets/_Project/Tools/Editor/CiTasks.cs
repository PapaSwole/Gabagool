#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.EditorTools
{
    /// <summary>
    /// Headless CI / cloud-agent entry points. Invoke with:
    ///   scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.OpenProjectAndCheckCompile
    /// Lives outside Assets/_Project/Scripts/ so gameplay ownership stays unchanged.
    /// </summary>
    public static class CiTasks
    {
        const string FremontCellsFolder = "Assets/_Project/City/Fremont/Cells";

        [MenuItem("Tools/Gabagool/CI/Open Project And Check Compile")]
        public static void OpenProjectAndCheckCompile()
        {
            FailIfCompileFailed();
            Debug.Log("[CiTasks] Project opened and scripts compiled.");
        }

        [MenuItem("Tools/Gabagool/CI/Build Block01")]
        public static void BuildBlock01()
        {
            FailIfCompileFailed();
            InvokeStatic("Block01EnvironmentBuilder", "Build");
            AssetDatabase.SaveAssets();
            Debug.Log("[CiTasks] Build Block01 completed.");
        }

        [MenuItem("Tools/Gabagool/CI/Validate Block01")]
        public static void ValidateBlock01()
        {
            FailIfCompileFailed();
            string report = InvokeStaticString("Block01EnvironmentBuilder", "Validate");
            Debug.Log(report);
            FailIfValidationFailed(report, "Block01");
        }

        [MenuItem("Tools/Gabagool/CI/Build Fremont")]
        public static void BuildFremont()
        {
            FailIfCompileFailed();
            RequireType("CityDistrictBuilder", "Fremont rebuild needs Assets/_Project/City/Editor/CityDistrictBuilder.cs (PR #2).");
            InvokeStatic("CityDistrictBuilder", "BuildDistrict", "fremont");
            AssetDatabase.SaveAssets();
            Debug.Log("[CiTasks] Fremont district rebuild completed.");
        }

        [MenuItem("Tools/Gabagool/CI/Validate Fremont")]
        public static void ValidateFremont()
        {
            FailIfCompileFailed();
            RequireType("CityDistrictValidator", "Fremont validation needs Assets/_Project/City/Editor/CityDistrictValidator.cs (PR #2).");
            string report = InvokeStaticString("CityDistrictValidator", "Validate");
            Debug.Log(report);
            FailIfValidationFailed(report, "Fremont");
        }

        [MenuItem("Tools/Gabagool/CI/Bake Fremont NavMesh")]
        public static void BakeFremontNavMesh()
        {
            FailIfCompileFailed();
            if (!Directory.Exists(FremontCellsFolder))
            {
                Fail("Fremont cell scenes are not in this checkout. Merge or check out the Fremont district branch first.");
            }

            string[] cells = Directory.GetFiles(FremontCellsFolder, "Fremont_Cell_*.unity");
            if (cells.Length == 0)
            {
                Fail("No Fremont_Cell_*.unity scenes found under " + FremontCellsFolder);
            }

            int baked = 0;
            foreach (string cellPath in cells.OrderBy(p => p, StringComparer.Ordinal))
            {
                string assetPath = cellPath.Replace('\\', '/');
                Scene scene = EditorSceneManager.OpenScene(assetPath, OpenSceneMode.Single);
                BakeOpenSceneNavMesh(scene);
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                baked++;
                Debug.Log("[CiTasks] Baked NavMesh for " + assetPath);
            }

            AssetDatabase.SaveAssets();
            Debug.Log("[CiTasks] Baked NavMesh for " + baked + " Fremont cell scenes.");
        }

        [MenuItem("Tools/Gabagool/CI/Run EditMode Tests")]
        public static void RunEditModeTests()
        {
            FailIfCompileFailed();
            if (!TestFrameworkPresent())
            {
                Debug.Log("[CiTasks] Unity Test Framework is not installed; skipping EditMode tests.");
                return;
            }

            Fail("Run EditMode tests from the command line: scripts/unity-batch.sh --tests EditMode");
        }

        [MenuItem("Tools/Gabagool/CI/Run PlayMode Tests")]
        public static void RunPlayModeTests()
        {
            FailIfCompileFailed();
            if (!TestFrameworkPresent())
            {
                Debug.Log("[CiTasks] Unity Test Framework is not installed; skipping PlayMode tests.");
                return;
            }

            Fail("Run PlayMode tests from the command line: scripts/unity-batch.sh --tests PlayMode");
        }

        [MenuItem("Tools/Gabagool/CI/Validate All")]
        public static void ValidateAll()
        {
            FailIfCompileFailed();
            ValidateBlock01();

            if (TypeExists("CityDistrictValidator"))
            {
                ValidateFremont();
            }
            else
            {
                Debug.Log("[CiTasks] Fremont validator not present; skipped.");
            }

            if (!TestFrameworkPresent())
            {
                Debug.Log("[CiTasks] Unity Test Framework is not installed; skipped tests.");
            }
            else
            {
                Debug.Log("[CiTasks] Test Framework present. Run scripts/unity-batch.sh --tests EditMode,PlayMode");
            }

            Debug.Log("[CiTasks] ValidateAll completed.");
        }

        static void BakeOpenSceneNavMesh(Scene scene)
        {
            Type surfaceType = FindType("Unity.AI.Navigation.NavMeshSurface");
            if (surfaceType != null)
            {
                GameObject host = FindOrCreateBakeHost(scene);
                Component surface = host.GetComponent(surfaceType) ?? host.AddComponent(surfaceType);
                SetEnumProperty(surface, "collectObjects", "All");
                SetEnumProperty(surface, "useGeometry", "PhysicsColliders");
                MethodInfo build = surfaceType.GetMethod("BuildNavMesh", BindingFlags.Instance | BindingFlags.Public);
                if (build == null)
                {
                    Fail("NavMeshSurface.BuildNavMesh was not found.");
                }
                build.Invoke(surface, null);
                return;
            }

            // Fallback for projects that still bake from Navigation Static flags.
            UnityEditor.AI.NavMeshBuilder.ClearAllNavMeshes();
            UnityEditor.AI.NavMeshBuilder.BuildNavMesh();
        }

        static GameObject FindOrCreateBakeHost(Scene scene)
        {
            foreach (GameObject root in scene.GetRootGameObjects())
            {
                if (root.name == "NavMeshBake")
                {
                    return root;
                }
            }

            var host = new GameObject("NavMeshBake");
            SceneManager.MoveGameObjectToScene(host, scene);
            return host;
        }

        static void SetEnumProperty(object target, string propertyName, string enumName)
        {
            PropertyInfo prop = target.GetType().GetProperty(propertyName, BindingFlags.Instance | BindingFlags.Public);
            if (prop == null || !prop.PropertyType.IsEnum)
            {
                return;
            }

            object value = Enum.Parse(prop.PropertyType, enumName);
            prop.SetValue(target, value);
        }

        static void FailIfCompileFailed()
        {
            if (EditorUtility.scriptCompilationFailed)
            {
                Fail("Script compilation failed.");
            }
        }

        static void FailIfValidationFailed(string report, string label)
        {
            if (string.IsNullOrEmpty(report))
            {
                Fail(label + " validation returned an empty report.");
            }

            if (report.IndexOf("FAIL:", StringComparison.Ordinal) >= 0 ||
                report.IndexOf("check(s) failed", StringComparison.Ordinal) >= 0)
            {
                Fail(label + " validation failed.\n" + report);
            }
        }

        static bool TestFrameworkPresent()
        {
            return FindType("UnityEditor.TestTools.TestRunner.Api.TestRunnerApi") != null
                || Directory.Exists("Packages") && File.Exists("Packages/manifest.json")
                && File.ReadAllText("Packages/manifest.json").IndexOf("com.unity.test-framework", StringComparison.Ordinal) >= 0;
        }

        static void RequireType(string typeName, string message)
        {
            if (!TypeExists(typeName))
            {
                Fail(message);
            }
        }

        static bool TypeExists(string typeName)
        {
            return FindType(typeName) != null;
        }

        static Type FindType(string typeName)
        {
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                Type type = assembly.GetType(typeName);
                if (type != null)
                {
                    return type;
                }

                try
                {
                    type = assembly.GetTypes().FirstOrDefault(t => t.Name == typeName || t.FullName == typeName);
                    if (type != null)
                    {
                        return type;
                    }
                }
                catch (ReflectionTypeLoadException)
                {
                    // Ignore assemblies that cannot be fully loaded in batchmode.
                }
            }

            return null;
        }

        static void InvokeStatic(string typeName, string methodName, params object[] args)
        {
            Type type = FindType(typeName);
            if (type == null)
            {
                Fail("Type not found: " + typeName);
            }

            MethodInfo method = type.GetMethod(methodName, BindingFlags.Public | BindingFlags.Static);
            if (method == null)
            {
                Fail("Method not found: " + typeName + "." + methodName);
            }

            try
            {
                method.Invoke(null, args);
            }
            catch (TargetInvocationException ex)
            {
                Fail(typeName + "." + methodName + " threw: " + (ex.InnerException ?? ex).Message);
            }
        }

        static string InvokeStaticString(string typeName, string methodName)
        {
            Type type = FindType(typeName);
            if (type == null)
            {
                Fail("Type not found: " + typeName);
            }

            MethodInfo method = type.GetMethod(methodName, BindingFlags.Public | BindingFlags.Static);
            if (method == null)
            {
                Fail("Method not found: " + typeName + "." + methodName);
            }

            try
            {
                return method.Invoke(null, null) as string;
            }
            catch (TargetInvocationException ex)
            {
                Fail(typeName + "." + methodName + " threw: " + (ex.InnerException ?? ex).Message);
                return null;
            }
        }

        static void Fail(string message)
        {
            Debug.LogError("[CiTasks] " + message);
            if (Application.isBatchMode)
            {
                EditorApplication.Exit(1);
            }

            throw new InvalidOperationException(message);
        }
    }
}
#endif
