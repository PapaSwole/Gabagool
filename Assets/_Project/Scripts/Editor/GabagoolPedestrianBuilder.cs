using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using Gabagool.NPC;

namespace Gabagool.Editor
{
    /// <summary>
    /// Adds pedestrian systems to Block01_Play without editing the partner Environment.
    /// Runtime bootstrap also creates these objects if the play scene was not rebuilt.
    /// </summary>
    public static class GabagoolPedestrianBuilder
    {
        private const string Block01PlayPath = "Assets/_Project/Scenes/Block01_Play.unity";

        [MenuItem("Gabagool/Setup Block01 Pedestrians")]
        public static void SetupFromMenu()
        {
            Scene play = EditorSceneManager.OpenScene(Block01PlayPath, OpenSceneMode.Single);
            EnsurePlaySceneSetup(play);
            EditorSceneManager.SaveScene(play, Block01PlayPath);
            AssetDatabase.SaveAssets();
            Debug.Log("[Gabagool] Block01_Play pedestrian systems are ready.");
        }

        public static void EnsurePlaySceneSetup()
        {
            EnsurePlaySceneSetup(SceneManager.GetActiveScene());
        }

        public static void EnsurePlaySceneSetup(Scene play)
        {
            if (!play.IsValid())
                return;

            GameObject systems = FindNamedRoot(play, PedestrianBootstrap.SystemsObjectName);
            if (systems == null)
            {
                systems = new GameObject(PedestrianBootstrap.SystemsObjectName);
                SceneManager.MoveGameObjectToScene(systems, play);
            }

            if (systems.GetComponent<NavMeshSurface>() == null)
                systems.AddComponent<NavMeshSurface>();
            if (systems.GetComponent<Block01NavMeshBaker>() == null)
                systems.AddComponent<Block01NavMeshBaker>();
            if (systems.GetComponent<PedestrianSpawner>() == null)
                systems.AddComponent<PedestrianSpawner>();
            if (systems.GetComponent<PedestrianCrowdSync>() == null)
                systems.AddComponent<PedestrianCrowdSync>();
            if (systems.GetComponent<PlayerNavObstacleBinder>() == null)
                systems.AddComponent<PlayerNavObstacleBinder>();

            var surface = systems.GetComponent<NavMeshSurface>();
            surface.collectObjects = CollectObjects.All;
            surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            surface.ignoreNavMeshAgent = true;
            surface.ignoreNavMeshObstacle = true;

            ValidateNavigationStaticWalkables(play);
            EditorSceneManager.MarkSceneDirty(play);
        }

        private static void ValidateNavigationStaticWalkables(Scene play)
        {
            int flagged = 0;
            int namedWalkable = 0;
            foreach (var root in play.GetRootGameObjects())
            {
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                {
#pragma warning disable 618
                    bool navStatic = GameObjectUtility.AllStaticEditorFlagsSet(
                        t.gameObject, StaticEditorFlags.NavigationStatic);
#pragma warning restore 618
                    bool named = Block01NavMeshBaker.IsWalkableSurface(t.gameObject);
                    if (navStatic)
                        flagged++;
                    if (named)
                        namedWalkable++;
                    if (navStatic != named && t.GetComponent<Collider>() != null)
                    {
                        Debug.LogWarning("[Gabagool] NavMesh walkable mismatch name=" + t.name +
                                         " navigationStatic=" + navStatic + " namedWalkable=" + named);
                    }
                }
            }

            Debug.Log("[Gabagool] NavigationStatic walkables flagged=" + flagged +
                      " namedWalkable=" + namedWalkable);
        }

        private static GameObject FindNamedRoot(Scene scene, string name)
        {
            foreach (var root in scene.GetRootGameObjects())
            {
                if (root.name == name)
                    return root;
            }
            return null;
        }
    }
}
