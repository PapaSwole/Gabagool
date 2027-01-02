#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Interiors.LA.QA.Editor
{
    /// <summary>
    /// Enforces cheap interior rendering without dropping close-up quality:
    /// static batching / GI / occlusion flags, GPU instancing on shared materials,
    /// and LOD groups that keep LOD0 through normal interior camera distances.
    /// </summary>
    public static class LAInteriorPerfEnforcer
    {
        public const string InteriorsRoot = "Assets/_Project/Interiors/LA";

        static readonly StaticEditorFlags ArchitectureFlags =
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.BatchingStatic |
            StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.OccludeeStatic |
            StaticEditorFlags.ReflectionProbeStatic;

        [MenuItem("Tools/Gabagool/LA Interiors/Enforce LOD Instancing Static Flags")]
        public static void EnforceAll()
        {
            int prefabs = 0;
            int materials = 0;
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { InteriorsRoot });
            for (int i = 0; i < guids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                if (ShouldSkip(path))
                    continue;
                if (EnforcePrefab(path))
                    prefabs++;
            }

            materials = EnableInstancingOnInteriorMaterials();
            AssetDatabase.SaveAssets();
            Debug.Log("[LAInteriorPerfEnforcer] Updated " + prefabs + " prefabs and " + materials + " materials.");
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Enforce Perf On Selected Kit")]
        public static void EnforceSelection()
        {
            GameObject selected = Selection.activeGameObject;
            if (selected == null)
            {
                Debug.LogWarning("[LAInteriorPerfEnforcer] Select a kit instance or prefab root.");
                return;
            }

            EnforceHierarchy(selected);
            EnforceCasinoSlotBanks(selected);
            EditorUtility.SetDirty(selected);
        }

        public static bool EnforcePrefab(string path)
        {
            GameObject root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                EnforceHierarchy(root);
                EnforceCasinoSlotBanks(root);
                PrefabUtility.SaveAsPrefabAsset(root, path);
                return true;
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        public static void EnforceHierarchy(GameObject root)
        {
            Transform[] transforms = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < transforms.Length; i++)
            {
                GameObject go = transforms[i].gameObject;
                if (IsDynamic(go))
                    continue;

                MeshRenderer renderer = go.GetComponent<MeshRenderer>();
                if (renderer == null)
                    continue;

                GameObjectUtility.SetStaticEditorFlags(go, ArchitectureFlags);
                renderer.lightProbeUsage = LightProbeUsage.BlendProbes;
                renderer.reflectionProbeUsage = ReflectionProbeUsage.BlendProbes;
                renderer.shadowCastingMode = ShadowCastingMode.On;
                EnableInstancing(renderer.sharedMaterials);
                EnsureLodGroup(go, renderer);
            }
        }

        static void EnsureLodGroup(GameObject go, MeshRenderer renderer)
        {
            if (go.GetComponent<LODGroup>() != null)
                return;

            // Keep full mesh through typical interior distances. Cull only when the
            // prop is a tiny distant speck so close-up quality stays intact.
            LODGroup group = go.AddComponent<LODGroup>();
            var lods = new[]
            {
                new LOD(0.08f, new Renderer[] { renderer }),
                new LOD(0.015f, new Renderer[] { renderer })
            };
            group.SetLODs(lods);
            group.fadeMode = LODFadeMode.CrossFade;
            group.animateCrossFading = true;
            group.RecalculateBounds();
        }

        static int EnableInstancingOnInteriorMaterials()
        {
            int changed = 0;
            var seen = new HashSet<string>();
            string[] folders =
            {
                InteriorsRoot,
                "Assets/_Project/Interiors/Materials",
                "Assets/_Project/Art/Materials",
                "Assets/_Project/Casino/Materials"
            };

            for (int f = 0; f < folders.Length; f++)
            {
                if (!AssetDatabase.IsValidFolder(folders[f]) && !Directory.Exists(folders[f]))
                    continue;

                string[] guids = AssetDatabase.FindAssets("t:Material", new[] { folders[f] });
                for (int i = 0; i < guids.Length; i++)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                    if (!seen.Add(path))
                        continue;
                    Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
                    if (material == null || material.enableInstancing)
                        continue;
                    material.enableInstancing = true;
                    EditorUtility.SetDirty(material);
                    changed++;
                }
            }

            return changed;
        }

        static void EnableInstancing(Material[] materials)
        {
            if (materials == null)
                return;
            for (int i = 0; i < materials.Length; i++)
            {
                Material material = materials[i];
                if (material == null || material.enableInstancing)
                    continue;
                material.enableInstancing = true;
                EditorUtility.SetDirty(material);
            }
        }

        static void EnforceCasinoSlotBanks(GameObject root)
        {
            // Huge casino floors stay cheap when every slot cabinet shares one
            // instanced material set instead of a unique material per machine.
            var shared = new Dictionary<string, Material>();
            MeshRenderer[] renderers = root.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer renderer = renderers[i];
                if (renderer == null || !IsSlotPart(renderer.gameObject))
                    continue;

                Material[] materials = renderer.sharedMaterials;
                bool changed = false;
                for (int m = 0; m < materials.Length; m++)
                {
                    Material material = materials[m];
                    if (material == null)
                        continue;
                    string key = material.name.Replace(" (Instance)", string.Empty);
                    if (!shared.TryGetValue(key, out Material canonical))
                    {
                        shared[key] = material;
                        canonical = material;
                    }

                    if (canonical != material)
                    {
                        materials[m] = canonical;
                        changed = true;
                    }

                    if (!canonical.enableInstancing)
                    {
                        canonical.enableInstancing = true;
                        EditorUtility.SetDirty(canonical);
                    }
                }

                if (changed)
                    renderer.sharedMaterials = materials;

                if (!IsDynamic(renderer.gameObject) &&
                    renderer.gameObject.name.IndexOf("Reel", System.StringComparison.OrdinalIgnoreCase) < 0)
                {
                    GameObjectUtility.SetStaticEditorFlags(
                        renderer.gameObject,
                        ArchitectureFlags);
                }
            }
        }

        static bool IsSlotPart(GameObject go)
        {
            Transform current = go.transform;
            while (current != null)
            {
                string name = current.name ?? string.Empty;
                if (name.IndexOf("Slot", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return true;
                current = current.parent;
            }

            return false;
        }

        static bool IsDynamic(GameObject go)
        {
            string name = go.name ?? string.Empty;
            if (name.IndexOf("Door", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            if (name.IndexOf("Socket", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            if (go.GetComponent<Light>() != null)
                return true;
            if (go.GetComponent<Animator>() != null)
                return true;
            return false;
        }

        static bool ShouldSkip(string path)
        {
            return path.IndexOf("/QA/Fixtures/", System.StringComparison.OrdinalIgnoreCase) >= 0;
        }
    }
}
#endif
