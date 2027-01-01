using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.NPC
{
    /// <summary>
    /// Ensures Block01_Play gets a runtime NavMesh bake and pedestrian crowd even
    /// if the play scene has not been rebuilt. Does not touch Environment assets.
    /// </summary>
    public static class PedestrianBootstrap
    {
        public const string SystemsObjectName = "PedestrianSystems";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            TryEnsure(SceneManager.GetActiveScene());
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            TryEnsure(scene);
        }

        public static bool SceneHasBlock01CrowdHooks(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return false;

            bool sidewalk = false;
            bool register = false;
            foreach (var root in scene.GetRootGameObjects())
            {
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name == "Sidewalk_North" || t.name == "Sidewalk_South")
                        sidewalk = true;
                    if (t.name == "RegisterPoint")
                        register = true;
                    if (sidewalk && register)
                        return true;
                }
            }

            return false;
        }

        public static GameObject TryEnsure(Scene scene)
        {
            if (!SceneHasBlock01CrowdHooks(scene))
                return null;

            PedestrianSpawner existing = Object.FindAnyObjectByType<PedestrianSpawner>();
            if (existing != null)
                return existing.gameObject;

            var systems = new GameObject(SystemsObjectName);
            SceneManager.MoveGameObjectToScene(systems, scene);
            systems.AddComponent<Block01NavMeshBaker>();
            systems.AddComponent<PedestrianSpawner>();
            systems.AddComponent<PedestrianCrowdSync>();
            systems.AddComponent<PlayerNavObstacleBinder>();
            Debug.Log("[Gabagool] PedestrianSystems created for scene=" + scene.name);
            return systems;
        }
    }
}
