using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Places the story cast at fitting city / Block01 spots without editing scenes.
    /// </summary>
    public static class StoryCastSpawner
    {
        public static void SpawnOrRelocate(Transform root, List<StoryCastActor> actors)
        {
            StoryCastCatalog.EnsureLoaded();
            StoryCastCharacter[] cast = StoryCastCatalog.Characters;
            if (cast == null || root == null)
                return;

            for (int i = 0; i < cast.Length; i++)
            {
                StoryCastCharacter data = cast[i];
                if (data == null || string.IsNullOrEmpty(data.id))
                    continue;

                StoryCastActor actor = FindActor(actors, data.id);
                if (actor == null)
                {
                    var go = new GameObject("StoryCast_" + data.id);
                    go.transform.SetParent(root, false);
                    actor = go.AddComponent<StoryCastActor>();
                    actor.Bind(data);
                    actors.Add(actor);
                }

                Vector3 position = ResolvePosition(data);
                actor.Place(position, data.yawDegrees);
            }
        }

        public static Vector3 ResolvePosition(StoryCastCharacter data)
        {
            bool city = IsCityLoaded();
            Vector3 fallback = city ? data.CityPosition : data.Block01Position;

            Transform anchor = FindNamed(data.anchorName);
            if (anchor == null && city)
                anchor = FindNamed("SpawnSlot_0");
            if (anchor == null && !city)
                anchor = FindNamed("SpawnPoint_0");

            Vector3 guess = anchor != null ? anchor.position + data.AnchorOffset : fallback;
            return SnapToGround(guess);
        }

        public static bool IsPlayWorldLoaded()
        {
            Scene active = SceneManager.GetActiveScene();
            if (GameFlow.IsMainMenuScene(active))
                return false;
            if (GameFlow.IsPlayScene(active))
                return true;
            if (IsCityLoaded())
                return true;
            return FindNamed("Building_01") != null || FindNamed("SpawnPoint_0") != null;
        }

        private static bool IsCityLoaded()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && scene.name == GameFlow.CityDistrictSceneName)
                    return true;
            }

            return FindNamed("SpawnSlot_0") != null;
        }

        private static Transform FindNamed(string objectName)
        {
            if (string.IsNullOrEmpty(objectName))
                return null;

            Transform[] transforms = Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            for (int i = 0; i < transforms.Length; i++)
            {
                Transform t = transforms[i];
                if (t != null && t.name == objectName)
                    return t;
            }

            return null;
        }

        private static Vector3 SnapToGround(Vector3 guess)
        {
            Vector3 origin = guess + Vector3.up * 4f;
            if (Physics.Raycast(origin, Vector3.down, out RaycastHit hit, 12f))
                return hit.point;
            return guess;
        }

        private static StoryCastActor FindActor(List<StoryCastActor> actors, string id)
        {
            for (int i = 0; i < actors.Count; i++)
            {
                if (actors[i] != null && actors[i].CharacterId == id)
                    return actors[i];
            }

            return null;
        }
    }
}
