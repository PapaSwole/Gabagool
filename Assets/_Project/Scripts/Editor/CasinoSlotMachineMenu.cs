using System.IO;
using Unity.Netcode;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Casino;

namespace Gabagool.Editor
{
    /// <summary>
    /// Generates the slot prefab, default paytable, and Sandbox_Core placements.
    /// Never opens or writes Assets/_Project/Environment.
    /// </summary>
    public static class CasinoSlotMachineMenu
    {
        public const string PrefabPath = "Assets/_Project/Prefabs/SlotMachine.prefab";
        public const string PaytablePath = "Assets/_Project/Casino/SlotPaytable_Default.asset";
        public const string CasinoFolder = "Assets/_Project/Casino";
        public const string MaterialsFolder = "Assets/_Project/Casino/Materials";
        public const string PrefabsFolder = "Assets/_Project/Prefabs";
        public const string SandboxScenePath = "Assets/_Project/Scenes/Sandbox_Core.unity";
        public const string DefaultNetworkPrefabsPath = "Assets/DefaultNetworkPrefabs.asset";

        private static readonly Vector3[] SandboxPositions =
        {
            new Vector3(-18.1f, 0f, 16.2f),
            new Vector3(-16.0f, 0f, 16.2f),
            new Vector3(-13.9f, 0f, 16.2f)
        };

        [InitializeOnLoadMethod]
        private static void EnsureContentAfterReload()
        {
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode) return;
                if (EditorApplication.isCompiling) return;
                if (!File.Exists(PrefabPath) || !File.Exists(PaytablePath))
                    CreateSlotMachinePrefab();
            };
        }

        [MenuItem("Gabagool/Create Slot Machine Prefab")]
        public static void CreateSlotMachinePrefab()
        {
            EnsureFolder("Assets/_Project");
            EnsureFolder(CasinoFolder);
            EnsureFolder(MaterialsFolder);
            EnsureFolder(PrefabsFolder);

            SlotPaytable paytable = CreateOrUpdatePaytable();
            GameObject root = SlotMachineFactory.Create(paytable, SlotMachine.DefaultBet);
            PersistMaterials(root);

            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            Object.DestroyImmediate(root);

            RegisterNetworkPrefab(prefab);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool] Slot machine prefab ready at " + PrefabPath);
        }

        [MenuItem("Gabagool/Place Slot Machines in Sandbox_Core")]
        public static void PlaceSlotMachinesInSandboxMenu()
        {
            PlaceSlotMachinesInSandbox(openScene: true);
        }

        /// <summary>
        /// Drops 3 cabinets into the open sandbox, or opens Sandbox_Core first.
        /// Safe to call from GabagoolSceneBuilder.BuildCoreSandbox after the greybox exists.
        /// </summary>
        public static void PlaceSlotMachinesInSandbox(bool openScene)
        {
            if (!File.Exists(PrefabPath))
                CreateSlotMachinePrefab();

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
            if (prefab == null)
            {
                Debug.LogError("[Gabagool] Could not load slot machine prefab at " + PrefabPath);
                return;
            }

            Scene scene;
            if (openScene)
            {
                if (!File.Exists(SandboxScenePath))
                {
                    Debug.LogError("[Gabagool] Sandbox scene missing at " + SandboxScenePath + ". Run Gabagool > Build Core Sandbox Scene first.");
                    return;
                }

                scene = EditorSceneManager.OpenScene(SandboxScenePath, OpenSceneMode.Single);
            }
            else
            {
                scene = SceneManager.GetActiveScene();
            }

            RemoveExistingMachines(scene);

            for (int i = 0; i < SandboxPositions.Length; i++)
            {
                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                instance.name = "SlotMachine_" + i;
                instance.transform.SetPositionAndRotation(SandboxPositions[i], Quaternion.Euler(0f, 180f, 0f));
            }

            EditorSceneManager.MarkSceneDirty(scene);
            if (!string.IsNullOrEmpty(scene.path))
                EditorSceneManager.SaveScene(scene);
            Debug.Log("[Gabagool] Placed 3 slot machines in " + (string.IsNullOrEmpty(scene.path) ? scene.name : scene.path));
        }

        private static void RemoveExistingMachines(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i] != null && roots[i].GetComponent<SlotMachine>() != null)
                    Object.DestroyImmediate(roots[i]);
            }
        }

        private static SlotPaytable CreateOrUpdatePaytable()
        {
            SlotPaytable paytable = AssetDatabase.LoadAssetAtPath<SlotPaytable>(PaytablePath);
            if (paytable == null)
            {
                paytable = ScriptableObject.CreateInstance<SlotPaytable>();
                paytable.ApplyDefaults();
                AssetDatabase.CreateAsset(paytable, PaytablePath);
            }

            return paytable;
        }

        private static void PersistMaterials(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i].GetComponent<TextMesh>() != null) continue;

                Material source = renderers[i].sharedMaterial;
                if (source == null) continue;

                string path = MaterialsFolder + "/" + source.name + ".mat";
                Material asset = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (asset == null)
                {
                    asset = new Material(source);
                    AssetDatabase.CreateAsset(asset, path);
                }
                else
                {
                    asset.shader = source.shader;
                    if (source.HasProperty("_BaseColor") && asset.HasProperty("_BaseColor"))
                        asset.SetColor("_BaseColor", source.GetColor("_BaseColor"));
                    else if (source.HasProperty("_Color") && asset.HasProperty("_Color"))
                        asset.SetColor("_Color", source.GetColor("_Color"));
                    EditorUtility.SetDirty(asset);
                }

                renderers[i].sharedMaterial = asset;
            }
        }

        private static void RegisterNetworkPrefab(GameObject prefab)
        {
            var list = AssetDatabase.LoadAssetAtPath<NetworkPrefabsList>(DefaultNetworkPrefabsPath);
            if (list == null)
            {
                list = ScriptableObject.CreateInstance<NetworkPrefabsList>();
                AssetDatabase.CreateAsset(list, DefaultNetworkPrefabsPath);
            }

            foreach (var entry in list.PrefabList)
            {
                if (entry.Prefab == prefab)
                    return;
            }

            list.Add(new NetworkPrefab { Prefab = prefab });
            EditorUtility.SetDirty(list);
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
    }
}
