#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Characters.Editor
{
    /// <summary>
    /// Rebuilds the character catalog, locomotion controller, and player prefab wiring.
    /// Menu: Tools > Gabagool > Characters > ...
    /// </summary>
    public static class CharacterLibraryBuilder
    {
        private const string CatalogPath = "Assets/_Project/Characters/Resources/GabagoolCharacters/CharacterCatalog.asset";
        private const string ControllerPath = "Assets/_Project/Characters/Resources/GabagoolCharacters/CharacterLocomotion.controller";
        private const string RosterSource = "Assets/_Project/Characters/Data/npc_roster.json";
        private const string RosterResources = "Assets/_Project/Characters/Resources/GabagoolCharacters/npc_roster.json";
        private const string PlayerPrefabPath = "Assets/_Project/Prefabs/Player.prefab";
        private const string UalPath = "Assets/_Project/Art/ThirdParty/Quaternius_UniversalAnimationLibrary/Unity/AnimationLibrary_Unity_Standard.fbx";

        [InitializeOnLoadMethod]
        private static void AutoBuildIfMissing()
        {
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode)
                    return;
                if (AssetDatabase.LoadAssetAtPath<CharacterCatalog>(CatalogPath) == null)
                    BuildAll();
            };
        }

        [MenuItem("Tools/Gabagool/Characters/Build Character Library")]
        public static void BuildAllMenu()
        {
            BuildAll();
        }

        [MenuItem("Tools/Gabagool/Characters/Rebuild Catalog")]
        public static void RebuildCatalogMenu()
        {
            BuildAll();
        }

        [MenuItem("Tools/Gabagool/Characters/Wire Player Prefab")]
        public static void WirePlayerMenu()
        {
            WirePlayerPrefab();
            AssetDatabase.SaveAssets();
        }

        public static void BuildAll()
        {
            EnsureFolders();
            CopyRosterToResources();
            ConfigureImporters();
            AssetDatabase.Refresh();

            AnimatorController controller = BuildController();
            CharacterCatalog catalog = BuildCatalog(controller);
            WirePlayerPrefab();
            BuildPreviewWrappers(catalog);

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool Characters] Built catalog modular=" + (catalog.modularSources != null ? catalog.modularSources.Length : 0) +
                      " complete=" + (catalog.completeSources != null ? catalog.completeSources.Length : 0) +
                      " combos~" + EstimateCombos(catalog));
        }

        private static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Characters");
            CreateFolder("Assets/_Project/Characters/Resources");
            CreateFolder("Assets/_Project/Characters/Resources/GabagoolCharacters");
            CreateFolder("Assets/_Project/Art/Prefabs/Characters");
        }

        private static void CreateFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path))
                return;
            string parent = Path.GetDirectoryName(path)?.Replace('\\', '/');
            string name = Path.GetFileName(path);
            if (!string.IsNullOrEmpty(parent) && !string.IsNullOrEmpty(name))
                AssetDatabase.CreateFolder(parent, name);
        }

        private static void CopyRosterToResources()
        {
            if (!File.Exists(RosterSource))
            {
                Debug.LogError("[Gabagool Characters] Missing roster at " + RosterSource);
                return;
            }

            File.Copy(RosterSource, RosterResources, true);
            AssetDatabase.ImportAsset(RosterResources);
        }

        private static void ConfigureImporters()
        {
            ConfigureFolder("Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularMen/FBX", true, 1f);
            ConfigureFolder("Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularWomen/FBX", true, 1f);
            ConfigureFolder("Assets/_Project/Art/ThirdParty/Quaternius_UltimateAnimatedCharacters/FBX", true, 1f);
            ConfigureModel(UalPath, true, 1f);
        }

        private static void ConfigureFolder(string folder, bool humanoid, float scale)
        {
            if (!Directory.Exists(folder))
                return;
            foreach (string file in Directory.GetFiles(folder, "*.fbx"))
                ConfigureModel(file.Replace('\\', '/'), humanoid, scale);
        }

        private static void ConfigureModel(string path, bool humanoid, float scale)
        {
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null)
                return;
            importer.animationType = humanoid ? ModelImporterAnimationType.Human : ModelImporterAnimationType.Generic;
            importer.avatarSetup = humanoid ? ModelImporterAvatarSetup.CreateFromThisModel : ModelImporterAvatarSetup.NoAvatar;
            importer.globalScale = scale;
            importer.useFileScale = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.SaveAndReimport();
        }

        private static CharacterCatalog BuildCatalog(AnimatorController controller)
        {
            var catalog = AssetDatabase.LoadAssetAtPath<CharacterCatalog>(CatalogPath);
            if (catalog == null)
            {
                catalog = ScriptableObject.CreateInstance<CharacterCatalog>();
                AssetDatabase.CreateAsset(catalog, CatalogPath);
            }

            catalog.modularSources = new[]
            {
                Modular("men_casual", CharacterGender.Male, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularMen/FBX/Casual.fbx", "casual"),
                Modular("men_casual2", CharacterGender.Male, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularMen/FBX/Casual2.fbx", "casual"),
                Modular("men_suit", CharacterGender.Male, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularMen/FBX/Suit.fbx", "suit", "formal"),
                Modular("men_worker", CharacterGender.Male, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularMen/FBX/Worker.fbx", "worker"),
                Modular("women_casual", CharacterGender.Female, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularWomen/FBX/Casual.fbx", "casual"),
                Modular("women_formal", CharacterGender.Female, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularWomen/FBX/Formal.fbx", "formal", "suit"),
                Modular("women_suit", CharacterGender.Female, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularWomen/FBX/Suit.fbx", "suit", "formal"),
                Modular("women_worker", CharacterGender.Female, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateModularWomen/FBX/Worker.fbx", "worker")
            };

            var complete = new List<CompleteCharacterSource>();
            string completeFolder = "Assets/_Project/Art/ThirdParty/Quaternius_UltimateAnimatedCharacters/FBX";
            if (Directory.Exists(completeFolder))
            {
                foreach (string file in Directory.GetFiles(completeFolder, "*.fbx"))
                {
                    string path = file.Replace('\\', '/');
                    string id = Path.GetFileNameWithoutExtension(path);
                    complete.Add(new CompleteCharacterSource
                    {
                        id = id,
                        gender = id.IndexOf("Female", System.StringComparison.OrdinalIgnoreCase) >= 0 ? CharacterGender.Female : CharacterGender.Male,
                        model = AssetDatabase.LoadAssetAtPath<GameObject>(path),
                        outfitTags = TagsForComplete(id),
                        importHeight = 1.8f
                    });
                }
            }

            catalog.completeSources = complete.ToArray();
            catalog.idleClip = FindClip("Idle_Loop");
            catalog.walkClip = FindClip("Walk_Loop");
            catalog.runClip = FindClip("Jog_Fwd_Loop");
            catalog.sprintClip = FindClip("Sprint_Loop");
            catalog.jumpStartClip = FindClip("Jump_Start");
            catalog.jumpLoopClip = FindClip("Jump_Loop");
            catalog.jumpLandClip = FindClip("Jump_Land");
            catalog.locomotionController = controller;
            catalog.rosterJson = AssetDatabase.LoadAssetAtPath<TextAsset>(RosterResources);
            catalog.targetHeight = 1.8f;
            EditorUtility.SetDirty(catalog);
            return catalog;
        }

        private static ModularCharacterSource Modular(string id, CharacterGender gender, string path, params string[] tags)
        {
            return new ModularCharacterSource
            {
                id = id,
                gender = gender,
                model = AssetDatabase.LoadAssetAtPath<GameObject>(path),
                outfitTags = tags
            };
        }

        private static string[] TagsForComplete(string id)
        {
            string lower = id.ToLowerInvariant();
            if (lower.Contains("chef")) return new[] { "chef" };
            if (lower.Contains("doctor")) return new[] { "doctor" };
            if (lower.Contains("soldier")) return new[] { "soldier", "security" };
            if (lower.Contains("suit")) return new[] { "suit", "formal" };
            if (lower.Contains("worker")) return new[] { "worker" };
            if (lower.Contains("cowboy")) return new[] { "cowboy" };
            if (lower.Contains("old") || lower.Contains("classy")) return new[] { "old", "classy" };
            if (lower.Contains("kimono")) return new[] { "formal", "casual" };
            return new[] { "casual" };
        }

        private static AnimationClip FindClip(string token)
        {
            Object[] assets = AssetDatabase.LoadAllAssetsAtPath(UalPath);
            AnimationClip fallback = null;
            for (int i = 0; i < assets.Length; i++)
            {
                var clip = assets[i] as AnimationClip;
                if (clip == null || clip.name.StartsWith("__preview"))
                    continue;
                if (clip.name.IndexOf(token, System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return clip;
                if (fallback == null)
                    fallback = clip;
            }
            return fallback;
        }

        private static AnimatorController BuildController()
        {
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);
            if (controller == null)
                controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);

            controller.parameters = new AnimatorControllerParameter[0];
            controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
            controller.AddParameter("Grounded", AnimatorControllerParameterType.Bool);
            controller.AddParameter("Jump", AnimatorControllerParameterType.Bool);

            AnimatorStateMachine sm = controller.layers[0].stateMachine;
            ClearStates(sm);

            AnimationClip idle = FindClip("Idle_Loop");
            AnimationClip walk = FindClip("Walk_Loop");
            AnimationClip run = FindClip("Sprint_Loop") ?? FindClip("Jog_Fwd_Loop");
            AnimationClip jump = FindClip("Jump_Loop") ?? FindClip("Jump_Start");

            AnimatorState idleState = sm.AddState("Idle");
            idleState.motion = idle;
            AnimatorState walkState = sm.AddState("Walk");
            walkState.motion = walk;
            AnimatorState runState = sm.AddState("Run");
            runState.motion = run;
            AnimatorState jumpState = sm.AddState("Jump");
            jumpState.motion = jump;
            sm.defaultState = idleState;

            AddTransition(idleState, walkState, "Speed", AnimatorConditionMode.Greater, 0.15f);
            AddTransition(walkState, idleState, "Speed", AnimatorConditionMode.Less, 0.15f);
            AddTransition(walkState, runState, "Speed", AnimatorConditionMode.Greater, 4.2f);
            AddTransition(runState, walkState, "Speed", AnimatorConditionMode.Less, 4.2f);
            AddTransition(idleState, runState, "Speed", AnimatorConditionMode.Greater, 4.2f);

            var jumpFromAny = sm.AddAnyStateTransition(jumpState);
            jumpFromAny.AddCondition(AnimatorConditionMode.If, 0f, "Jump");
            jumpFromAny.hasExitTime = false;
            jumpFromAny.duration = 0.08f;

            var land = jumpState.AddTransition(idleState);
            land.AddCondition(AnimatorConditionMode.IfNot, 0f, "Jump");
            land.hasExitTime = false;
            land.duration = 0.1f;

            EditorUtility.SetDirty(controller);
            return controller;
        }

        private static void ClearStates(AnimatorStateMachine sm)
        {
            var states = sm.states;
            for (int i = 0; i < states.Length; i++)
                sm.RemoveState(states[i].state);
            var any = sm.anyStateTransitions;
            for (int i = 0; i < any.Length; i++)
                sm.RemoveAnyStateTransition(any[i]);
        }

        private static void AddTransition(AnimatorState from, AnimatorState to, string param, AnimatorConditionMode mode, float threshold)
        {
            AnimatorStateTransition t = from.AddTransition(to);
            t.hasExitTime = false;
            t.duration = 0.12f;
            t.AddCondition(mode, threshold, param);
        }

        private static void WirePlayerPrefab()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPrefabPath);
            if (prefab == null)
            {
                Debug.LogWarning("[Gabagool Characters] Player prefab missing at " + PlayerPrefabPath);
                return;
            }

            GameObject root = PrefabUtility.LoadPrefabContents(PlayerPrefabPath);
            if (root.GetComponent<PlayerCharacterAppearance>() == null)
                root.AddComponent<PlayerCharacterAppearance>();
            if (root.GetComponent<CharacterVisualHost>() == null)
                root.AddComponent<CharacterVisualHost>();
            if (root.GetComponent<PlayerPoseDriver>() == null)
                root.AddComponent<PlayerPoseDriver>();
            if (root.GetComponent<PlayerEmoteInput>() == null)
                root.AddComponent<PlayerEmoteInput>();
            PrefabUtility.SaveAsPrefabAsset(root, PlayerPrefabPath);
            PrefabUtility.UnloadPrefabContents(root);
        }

        private static void BuildPreviewWrappers(CharacterCatalog catalog)
        {
            if (catalog.modularSources == null)
                return;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source == null || source.model == null)
                    continue;
                string path = "Assets/_Project/Art/Prefabs/Characters/Art_Person_" + source.id + ".prefab";
                var root = new GameObject("Art_Person_" + source.id);
                var visual = (GameObject)PrefabUtility.InstantiatePrefab(source.model);
                visual.name = "Visual";
                visual.transform.SetParent(root.transform, false);
                PrefabUtility.SaveAsPrefabAsset(root, path);
                Object.DestroyImmediate(root);
            }
        }

        private static int EstimateCombos(CharacterCatalog catalog)
        {
            int men = 0;
            int women = 0;
            if (catalog.modularSources != null)
            {
                for (int i = 0; i < catalog.modularSources.Length; i++)
                {
                    if (catalog.modularSources[i] == null) continue;
                    if (catalog.modularSources[i].gender == CharacterGender.Male) men++;
                    else women++;
                }
            }

            int modular = men * men * men * men + women * women * women * women;
            int complete = catalog.completeSources != null ? catalog.completeSources.Length : 0;
            // Color slots multiply the mesh combinations.
            return (modular + complete) * 7 * 10 * 8;
        }
    }
}
#endif
