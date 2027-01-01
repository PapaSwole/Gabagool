using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.World;

namespace Gabagool.Editor
{
    /// <summary>
    /// Adds the networked TimeOfDay rig to Block01_Play. Called from the Block01
    /// scene builder so regenerating the play scene keeps the clock, lighting, and HUD.
    /// </summary>
    public static class TimeOfDaySceneBuilder
    {
        public const string PlayScenePath = "Assets/_Project/Scenes/Block01_Play.unity";

        [MenuItem("Gabagool/Add Time Of Day Rig")]
        public static void AddRigMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!scene.IsValid() || !scene.isLoaded)
            {
                EditorUtility.DisplayDialog("Gabagool", "Open Block01_Play (or another playable scene) first.", "OK");
                return;
            }

            bool created = EnsureRigInOpenScene();
            if (created)
            {
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
            }

            EditorUtility.DisplayDialog(
                "Gabagool Time Of Day",
                created
                    ? "Added the TimeOfDay rig to " + scene.name + "."
                    : "TimeOfDay rig is already present in " + scene.name + ".",
                "OK");
        }

        [MenuItem("Gabagool/Add Time Of Day Rig To Block01 Play")]
        public static void AddRigToBlock01PlayMenu()
        {
            if (!System.IO.File.Exists(PlayScenePath))
            {
                EditorUtility.DisplayDialog("Gabagool", "Block01_Play.unity was not found. Run Gabagool/Build Block01 Play Scene first.", "OK");
                return;
            }

            Scene scene = EditorSceneManager.OpenScene(PlayScenePath, OpenSceneMode.Single);
            bool created = EnsureRigInOpenScene();
            if (created)
            {
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene, PlayScenePath);
            }

            Debug.Log("[Gabagool] TimeOfDay rig " + (created ? "added to" : "already in") + " " + PlayScenePath);
        }

        /// <summary>
        /// Adds the rig to the currently open scene if it is missing.
        /// Returns true when a new rig was created.
        /// </summary>
        public static bool EnsureRigInOpenScene()
        {
            TimeOfDayManager existing = TimeOfDayRigFactory.FindExisting();
            if (existing != null)
            {
                EnsureCompanions(existing.gameObject);
                return false;
            }

            GameObject rig = TimeOfDayRigFactory.CreateRigGameObject();
            Undo.RegisterCreatedObjectUndo(rig, "Add Time Of Day Rig");
            Scene scene = SceneManager.GetActiveScene();
            if (scene.IsValid())
                SceneManager.MoveGameObjectToScene(rig, scene);

            Debug.Log("[Gabagool] Added TimeOfDay rig to scene " + scene.name);
            return true;
        }

        private static void EnsureCompanions(GameObject rig)
        {
            if (rig.GetComponent<Unity.Netcode.NetworkObject>() == null)
                rig.AddComponent<Unity.Netcode.NetworkObject>();
            if (rig.GetComponent<DayNightLightingController>() == null)
                rig.AddComponent<DayNightLightingController>();
            if (rig.GetComponent<StreetLightPlacer>() == null)
                rig.AddComponent<StreetLightPlacer>();
            if (rig.GetComponent<NeonSignDresser>() == null)
                rig.AddComponent<NeonSignDresser>();
            if (rig.GetComponent<VegasNightVolume>() == null)
                rig.AddComponent<VegasNightVolume>();
            if (rig.GetComponent<TimeOfDayHud>() == null)
                rig.AddComponent<TimeOfDayHud>();
        }
    }
}
